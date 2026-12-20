# -*- coding: utf-8 -*-
# Headless Phase-2 check for the from-scratch assembly seeding (#33).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# Run under FreeCAD's headless interpreter:
#
#   freecadcmd tools/pair_check.py
#
# Seeds a two-part assembly, draws both boundaries, sets the workspace bbox,
# declares a contact pair, validates, exports, re-imports, re-exports, and
# structurally compares — then computes the c-space on both the from-scratch
# and the re-imported document and asserts the arrangements match.  A clean
# validation + a stable round-trip + matching c-space is the Phase-2 criterion.

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD
import Part

from hipair.importer import seed, assembly
from hipair.exporter import validate, exporter, roundtrip
from hipair.shared import reader
from hipair.cspace import cspace


def _log(msg):
    FreeCAD.Console.PrintMessage(str(msg) + "\n")


def _square(sketch, lo, hi):
    """Draw a closed axis-aligned square (lo)-(hi) in the sketch."""
    x0, y0 = lo
    x1, y1 = hi

    def V(x, y):
        return FreeCAD.Vector(x, y, 0.0)

    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        sketch.addGeometry(
            Part.LineSegment(V(*corners[i]), V(*corners[(i + 1) % 4])), False)


def _nfpairs(doc):
    """root.HipairNFPairs (the count the pair editor keeps in sync)."""
    root = seed.assembly.find_hipair_root(doc) if seed.assembly is not None else None
    return int(root.HipairNFPairs) if root is not None else 0


def main():
    fail = []

    def check(cond, msg):
        _log(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fail.append(msg)

    doc = FreeCAD.newDocument("pair_test")
    seed.new_assembly(doc)

    # part 0 — rotate about the origin, a 2x2 square centered at (0,0)
    c0, s0 = seed.add_part(doc, "A", motion="rotate",
                           origin=(0.0, 0.0), axis=(1.0, 0.0), height=1.0)
    _square(seed._sketch_of(s0), (-1.0, -1.0), (1.0, 1.0))

    # part 1 — rotate about (2.5,0), a 2x2 square centered at (2.5,0).  The
    # separation 2.5 is between the inradius sum (2) and the circumradius sum
    # (2*sqrt(2) ~ 2.83), so the squares PARTIALLY overlap as they spin -> a
    # non-trivial c-space with contact curves and free + blocked regions.
    c1, s1 = seed.add_part(doc, "B", motion="rotate",
                           origin=(2.5, 0.0), axis=(1.0, 0.0), height=1.0)
    _square(seed._sketch_of(s1), (-1.0, -1.0), (1.0, 1.0))

    seed.set_bbox(doc, (-5.0, 5.0, -5.0, 5.0))
    for sk in (seed._sketch_of(s0), seed._sketch_of(s1)):
        sk.recompute()
    doc.recompute()

    # declare the contact pair
    seed.add_pair(doc, 0, 1, acc=0.01)
    pairs = seed.list_pairs(doc)
    check(len(pairs) == 1 and pairs[0]["ia"] == 0 and pairs[0]["ib"] == 1,
          "add_pair declared [0, 1, 0.01]")
    check(pairs[0]["name_a"] == "A" and pairs[0]["name_b"] == "B",
          "list_pairs resolves part labels")

    # exercise remove_pair: add a second pair, then delete it — HipairNFPairs
    # and the list must return to the single [0,1] pair.
    seed.add_pair(doc, 1, 0, acc=0.0)
    check(len(seed.list_pairs(doc)) == 2 and _nfpairs(doc) == 2,
          "add_pair bumped HipairNFPairs to 2")
    seed.remove_pair(doc, 1)
    pairs = seed.list_pairs(doc)
    check(len(pairs) == 1 and pairs[0]["ia"] == 0 and pairs[0]["ib"] == 1
          and _nfpairs(doc) == 1,
          "remove_pair dropped the second pair and decremented HipairNFPairs")

    # validate (the #28 rebuild derives the loop bookkeeping for both sketches)
    findings = validate.validate_document(doc)
    errors = [f for f in findings if f["severity"] == "error"]
    _log("validation findings: %d error(s), %d warning(s)" %
         (len(errors), len([f for f in findings if f["severity"] == "warning"])))
    for f in findings:
        _log("  [%s] %s: %s" % (f["severity"], f.get("where", ""), f["message"][:120]))
    check(len(errors) == 0, "validation passes (no errors) for the two-part assembly")

    # export + round-trip (the pair must survive)
    text1 = exporter.export_text(doc)
    m1 = reader.parse_model(text1)
    check(len(m1["parts"]) == 2, "exported model has 2 parts")
    check(len(m1["pairs"]) == 1 and list(m1["pairs"][0][:2]) == [0, 1]
          and abs(float(m1["pairs"][0][2]) - 0.01) < 1e-9,
          "exported model preserves the [0, 1, acc=0.01] pair")
    doc2 = FreeCAD.newDocument("pair_rt")
    assembly.build_assembly(m1, doc=doc2)
    text2 = exporter.export_text(doc2)
    m2 = reader.parse_model(text2)
    ok, diffs, max_dev = roundtrip.compare_models(m1, m2)
    _log("round-trip compare: ok=%s max_dev=%g diffs=%d" % (ok, max_dev, len(diffs)))
    for d in diffs[:8]:
        _log("  diff: %s" % d)
    check(ok, "from-scratch two-part export round-trips")

    # c-space: compute on both docs and compare the per-pair arrangement
    r1 = cspace.compute_document(doc)
    r2 = cspace.compute_document(doc2)
    check(len(r1["pairs"]) == 1 and len(r2["pairs"]) == 1,
          "c-space computed 1 pair on both docs")
    p1, p2 = r1["pairs"][0], r2["pairs"][0]
    ncurves1, ncurves2 = len(p1.get("curves", [])), len(p2.get("curves", []))
    nreg1, nreg2 = len(p1.get("regions", [])), len(p2.get("regions", []))
    _log("c-space: from-scratch curves=%d regions=%d ; re-imported curves=%d regions=%d"
         % (ncurves1, nreg1, ncurves2, nreg2))
    check(ncurves1 > 0, "the from-scratch c-space has contact curves (non-trivial)")
    check(ncurves1 == ncurves2 and nreg1 == nreg2,
          "c-space matches between from-scratch and re-imported docs")

    _log("%d failure(s)" % len(fail))
    return 1 if fail else 0


sys.exit(main())