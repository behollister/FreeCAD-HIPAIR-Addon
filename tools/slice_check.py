# -*- coding: utf-8 -*-
# Headless check for Add HIPAIR Slice… (#33) — adding a slice to an existing
# part (a part with multiple extrusions).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# Run under FreeCAD's headless interpreter:
#
#   freecadcmd tools/slice_check.py
#
# Seeds a part, adds a SECOND slice via seed.add_slice (which fuses the two
# extrusions via Part::MultiFuse, transfers the DOF props + HipairSlices to the
# fuse, and swaps it into the App::Part container), draws both boundaries,
# validates, exports, re-imports, re-exports, and compares — asserting the part
# ends up with 2 slices and the round-trip is stable.

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD
import Part

from hipair.importer import seed, assembly
from hipair.exporter import validate, exporter, roundtrip
from hipair.shared import reader


def _log(msg):
    FreeCAD.Console.PrintMessage(str(msg) + "\n")


def _square(sketch, lo, hi):
    x0, y0 = lo
    x1, y1 = hi

    def V(x, y):
        return FreeCAD.Vector(x, y, 0.0)

    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        sketch.addGeometry(
            Part.LineSegment(V(*cs[i]), V(*cs[(i + 1) % 4])), False)


def main():
    fail = []

    def check(cond, msg):
        _log(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fail.append(msg)

    doc = FreeCAD.newDocument("slice_test")
    seed.new_assembly(doc)

    # one rotate part with a single base slice (a 2x2 square)
    c, s0 = seed.add_part(doc, "P", motion="rotate",
                          origin=(0.0, 0.0), axis=(1.0, 0.0), height=1.0)
    _square(seed._sketch_of(s0), (-1.0, -1.0), (1.0, 1.0))
    seed._sketch_of(s0).recompute()
    doc.recompute()
    check(s0.TypeId == "Part::Extrusion" and len(list(s0.HipairSlices)) == 1,
          "the base part is a single-slice Extrusion")

    # add a second slice (a smaller square at z=2..3) — must fuse via MultiFuse
    sk2, ext2, solid2 = seed.add_slice(doc, c, 2.0, 3.0)
    _square(sk2, (-0.5, -0.5), (0.5, 0.5))
    sk2.recompute()
    doc.recompute()
    check(solid2.TypeId == "Part::MultiFuse",
          "after add_slice the solid is a Part::MultiFuse")
    check(len(list(solid2.HipairSlices)) == 2,
          "HipairSlices lists both slice extrusions in order")
    check("HipairMotion" in solid2.PropertiesList and solid2.HipairMotion == "rotate",
          "the DOF props transferred to the fused solid")
    check("HipairSlices" not in s0.PropertiesList,
          "the old single-slice extrusion no longer carries HipairSlices")
    from hipair.exporter import exporter as _exp
    check(_exp._find_solid(c) is solid2,
          "exporter._find_solid resolves to the fused solid, not the old extrusion")

    # the new sketch is a hipair sketch the rebuild will pick up
    check(sk2 is not None and "HipairLoopSizes" in sk2.PropertiesList,
          "the new slice's sketch carries the loop-bookkeeping placeholders")

    # validate (the #28 rebuild derives both slices' bookkeeping)
    findings = validate.validate_document(doc)
    errors = [f for f in findings if f["severity"] == "error"]
    _log("validation: %d error(s), %d warning(s)" %
         (len(errors), len([f for f in findings if f["severity"] == "warning"])))
    for f in findings:
        _log("  [%s] %s" % (f["severity"], f["message"][:110]))
    check(len(errors) == 0, "validation passes for the two-slice part")

    # export + round-trip (the part must carry 2 slices through)
    text1 = exporter.export_text(doc)
    m1 = reader.parse_model(text1)
    check(len(m1["parts"]) == 1 and len(m1["parts"][0]["slices"]) == 2,
          "the exported model has 1 part with 2 slices")
    doc2 = FreeCAD.newDocument("slice_rt")
    assembly.build_assembly(m1, doc=doc2)
    doc2.recompute()
    text2 = exporter.export_text(doc2)
    m2 = reader.parse_model(text2)
    ok, diffs, max_dev = roundtrip.compare_models(m1, m2)
    _log("round-trip: ok=%s max_dev=%.2e diffs=%d" % (ok, max_dev, len(diffs)))
    for d in diffs[:6]:
        _log("  " + str(d))
    check(ok, "the two-slice part export round-trips")

    _log("%d failure(s)" % len(fail))
    return 1 if fail else 0


sys.exit(main())