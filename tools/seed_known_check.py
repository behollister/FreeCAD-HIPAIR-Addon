# -*- coding: utf-8 -*-
# Headless Phase-3 check: seed EVERY ex/ mechanism from scratch and round-trip it
# (#33 Phase 3).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# Run under FreeCAD's headless interpreter:
#
#   freecadcmd tools/seed_known_check.py            # all ex/ (HIPAIR_EX or baked-in)
#   freecadcmd tools/seed_known_check.py file.hip … # a subset
#
# For each ex/ mechanism: parse_model -> seed it from scratch (parts with their
# slices + loops + DOF + pars + rgba + rest config, the pairs, the bbox, and the
# root header/motions/float2/tail), export, RE-IMPORT that export, RE-EXPORT it,
# and structurally compare the two exports.  A stable round-trip is the
# Phase-3 criterion.  This exercises multi-slice parts (multiple extrusions in
# one part) and the full from-scratch -> export -> import -> export path.
#
# A second check compares the from-scratch model to the original file's model
# on the mechanism STRUCTURE (parts' geometry/DOF, the pairs, bbox, motions,
# c0, float2, tail) — tolerating the stale `nfpairs`/`nlinkages` header fields
# some ex/ files carry (the from-scratch flow writes the *correct* counts;
# the import path preserves the file's).  So a PASS means: the from-scratch
# export round-trips AND its structure matches the original mechanism.

import os
import sys
import json

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.shared import reader, examples
from hipair.importer import seed, assembly
from hipair.exporter import exporter, roundtrip

# header count fields some ex/ files carry stale (the from-scratch flow writes
# the correct len(pairs)/len(motions); the import preserves the file's value).
_STALE_HEADER = ("nfpairs", "nlinkages")


def _log(msg):
    FreeCAD.Console.PrintMessage(str(msg) + "\n")


def _seed_from_model(doc, model):
    """Rebuild `model` from scratch via the seed API: the root header +
    motions/float2/tail/bbox, every part (slices + loops + DOF + pars + rgba +
    rest config), and every pair."""
    bbox = model.get("bbox") or list(seed.DEFAULT_BBOX)
    seed.new_assembly(doc, bbox=bbox)
    root = seed.assembly.find_hipair_root(doc)
    if root is not None:
        if "type" in model:
            root.HipairType = int(model["type"])
        if "version" in model:
            root.HipairVersion = int(model["version"])
        if "nlinkages" in model:
            root.HipairNLinkages = int(model["nlinkages"])
        if "motions" in model:
            root.HipairMotions = json.dumps(model["motions"])
        if "float2" in model:
            root.HipairFloat2 = [float(v) for v in model["float2"]]
        if "tail" in model:
            root.HipairTail = [float(v) for v in model["tail"]]
    c0 = model.get("c0") or []
    for i, part in enumerate(model["parts"]):
        cv = float(c0[i]) if i < len(c0) else 0.0
        seed.add_part(
            doc, part["name"], motion=part["motion"],
            origin=part["origin"], axis=part["axis"],
            slices=part["slices"], config_val=cv,
            pars=part.get("pars"), rgba=part.get("rgba"))
    for pair in model["pairs"]:
        seed.add_pair(doc, int(pair[0]), int(pair[1]), acc=float(pair[2]))


def _filter_stale(diffs):
    return [d for d in diffs if not any(d.startswith(k + ":") for k in _STALE_HEADER)]


def main():
    files = examples.collect_files(sys.argv[1:])
    if not files:
        sys.stderr.write("no .hip inputs: pass files/dirs or set HIPAIR_EX\n")
        sys.exit(2)
    fails = 0
    _log("seeding + round-tripping %d ex/ mechanisms" % len(files))
    for path in files:
        name = os.path.basename(path)
        doc = doc2 = None
        try:
            model = reader.model_for_file(path)

            # from-scratch path: seed the mechanism, export
            doc = FreeCAD.newDocument("seed_%s" % name)
            _seed_from_model(doc, model)
            doc.recompute()
            text1 = exporter.export_text(doc)
            m1 = reader.parse_model(text1)

            # round-trip: re-import the from-scratch export, re-export
            doc2 = FreeCAD.newDocument("rt_%s" % name)
            assembly.build_assembly(reader.parse_model(text1), doc=doc2)
            doc2.recompute()
            text2 = exporter.export_text(doc2)
            m2 = reader.parse_model(text2)

            # 1) self-consistency: the from-scratch export must round-trip
            ok_rt, diffs_rt, max_dev = roundtrip.compare_models(m1, m2)
            # 2) structure matches the original file (tolerate stale header counts)
            ok_struct, diffs_struct, _ = roundtrip.compare_models(model, m1)
            diffs_struct = _filter_stale(diffs_struct)
            ok_struct = not diffs_struct

            if ok_rt and ok_struct:
                _log("PASS  %-22s nparts=%d npairs=%d (max_dev=%.2e)"
                     % (name, len(m1["parts"]), len(m1["pairs"]), max_dev))
            else:
                fails += 1
                why = []
                if not ok_rt:
                    why.append("round-trip: %d diff(s)" % len(diffs_rt))
                if not ok_struct:
                    why.append("struct: %d diff(s)" % len(diffs_struct))
                _log("FAIL  %-22s %s" % (name, "; ".join(why)))
                for d in (diffs_rt + diffs_struct)[:8]:
                    _log("  " + str(d))
        except Exception as e:
            fails += 1
            _log("ERROR %-22s %s" % (name, e))
        finally:
            if doc is not None:
                try:
                    FreeCAD.closeDocument(doc.Name)
                except Exception:
                    pass
            if doc2 is not None:
                try:
                    FreeCAD.closeDocument(doc2.Name)
                except Exception:
                    pass
    _log("%d/%d pass, %d failure(s)" % (len(files) - fails, len(files), fails))
    sys.exit(1 if fails else 0)


main()