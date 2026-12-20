# -*- coding: utf-8 -*-
# Headless check for the from-scratch walk-through (#33): run the tour steps
# for a curated set of ex/ mechanisms (including multi-slice ones, which
# exercise Add HIPAIR Slice…) and assert the result matches importing the file.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
#   freecadcmd tools/walkthru_check.py

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.shared import reader, examples
from hipair.importer import seed, assembly
from hipair.guide import walkthru, tour_panel
from hipair.exporter import exporter, roundtrip

_STALE_HEADER = ("nfpairs", "nlinkages")

# a small spread: single-slice, multi-slice (2 & 3 slices), multi-pair.
_CANDIDATES = ("dwellgear.hip", "geneva.hip", "6arc.hip", "sector.hip", "3arc.hip",
               "camera.hip",
               # multi-span motion programs: the walk-thru's Set Motion step
               # must carry EVERY span (escapement alternates its pallet,
               # reciprocating reverses) — not just the first
               "escapement.hip", "reciprocating.hip")


def _log(msg):
    FreeCAD.Console.PrintMessage(str(msg) + "\n")


def _filter_stale(diffs):
    return [d for d in diffs if not any(d.startswith(k + ":") for k in _STALE_HEADER)]


def main():
    ex_dir = os.path.join(os.path.dirname(_HERE), "..", "..", "ex")
    ex_dir = os.path.abspath(ex_dir)
    files = examples.collect_files([])
    by_name = {os.path.basename(p): p for p in files}
    chosen = [(n, by_name[n]) for n in _CANDIDATES if n in by_name]
    if not chosen:
        sys.stderr.write("no ex/ candidates found\n")
        sys.exit(2)
    fails = 0
    _log("walk-through check on %d mechanisms" % len(chosen))
    for name, path in chosen:
        doc = doc2 = None
        try:
            model = reader.model_for_file(path)

            # run the walk-through (headless show_tour_dock runs every step)
            doc = FreeCAD.newDocument("wt_%s" % name)
            steps = walkthru.build_walkthru(doc, model, name=name)
            _log("  %s: %d tour steps" % (name, len(steps)))
            tour_panel.show_tour_dock(steps)         # headless: runs all actions
            doc.recompute()
            text_seed = exporter.export_text(doc)
            m_seed = reader.parse_model(text_seed)

            # the Set Motion step must carry the ORIGINAL file's complete
            # program — every span (escapement alternates, reciprocating
            # reverses; collapsing to span 1 loses the looping motion)
            def _mnorm(ms):
                return [{"time": float(s["time"]),
                         "elts": [[int(e[0]), float(e[1])] for e in s["elts"]]}
                        for s in (ms or [])]
            if _mnorm(m_seed.get("motions")) != _mnorm(model.get("motions")):
                fails += 1
                _log("FAIL  %-16s motion program differs from the original\n"
                     "  original: %s\n  seeded:   %s"
                     % (name, _mnorm(model.get("motions")),
                        _mnorm(m_seed.get("motions"))))

            # ground truth: import the same file
            doc2 = FreeCAD.newDocument("imp_%s" % name)
            assembly.build_assembly(model, doc=doc2)
            doc2.recompute()
            text_imp = exporter.export_text(doc2)
            m_imp = reader.parse_model(text_imp)

            ok, diffs, max_dev = roundtrip.compare_models(m_imp, m_seed)
            diffs = _filter_stale(diffs)
            ok = not diffs
            nparts = len(m_seed["parts"])
            npairs = len(m_seed["pairs"])
            multi = any(len(p["slices"]) > 1 for p in m_seed["parts"])
            if ok:
                _log("PASS  %-16s nparts=%d npairs=%d multi=%s (max_dev=%.2e)"
                     % (name, nparts, npairs, multi, max_dev))
            else:
                fails += 1
                _log("FAIL  %-16s %d diff(s)" % (name, len(diffs)))
                for d in diffs[:8]:
                    _log("  " + str(d))
        except Exception as e:
            fails += 1
            _log("ERROR %-16s %s" % (name, e))
        finally:
            for d in (doc, doc2):
                if d is not None:
                    try:
                        FreeCAD.closeDocument(d.Name)
                    except Exception:
                        pass
    _log("%d/%d pass, %d failure(s)" % (len(chosen) - fails, len(chosen), fails))
    sys.exit(1 if fails else 0)


sys.exit(main())