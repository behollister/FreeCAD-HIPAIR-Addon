# -*- coding: utf-8 -*-
# Headless Phase-1 check for the from-scratch assembly seeding (#33).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# Run under FreeCAD's headless interpreter:
#
#   freecadcmd tools/seed_check.py
#
# Seeds an empty HIPAIR assembly, adds a single-slice rotate part, draws a
# closed square boundary in its sketch, validates (the #28 rebuild derives the
# loop bookkeeping), exports, re-imports, re-exports, and structurally
# compares.  A clean validation (no errors) + a stable round-trip is the
# Phase-1 success criterion.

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


def main():
    fail = []

    def check(cond, msg):
        _log(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            fail.append(msg)

    # 1. seed an empty assembly in a fresh document
    doc = FreeCAD.newDocument("seed_test")
    root = seed.new_assembly(doc)
    check(root is not None and "HipairParts" in root.PropertiesList,
          "new_assembly created the HipairModel root")
    check(list(root.HipairParts) == [], "fresh assembly has no parts")
    check(root.HipairPairs == "[]", "fresh assembly has no pairs")

    # 2. add a single-slice rotate part
    container, solid = seed.add_part(
        doc, "testpart", motion="rotate",
        origin=(0.0, 0.0), axis=(1.0, 0.0), height=1.0)
    check(container is not None and solid is not None,
          "add_part built the container + solid")
    check("HipairMotion" in solid.PropertiesList and solid.HipairMotion == "rotate",
          "DOF motion stamped on the solid")
    check("HipairSlices" in solid.PropertiesList
          and len(list(solid.HipairSlices)) == 1, "HipairSlices has 1 slice")
    check(list(root.HipairParts) == [container.Name],
          "part appended to root.HipairParts")

    # 3. draw a closed square boundary in the part's sketch (the user's GUI job)
    sketch = seed._sketch_of(solid)
    check(sketch is not None and sketch.TypeId == "Sketcher::SketchObject",
          "the slice sketch exists")

    def V(x, y):
        return FreeCAD.Vector(x, y, 0.0)

    sq = [(0, 0), (2, 0), (2, 2), (0, 2)]
    for i in range(4):
        sketch.addGeometry(Part.LineSegment(V(*sq[i]), V(*sq[(i + 1) % 4])), False)
    sketch.recompute()
    doc.recompute()
    check(len(sketch.Geometry) == 4, "sketch has 4 line edges (the square)")

    # 4. validate (the #28 rebuild derives the loop bookkeeping first)
    findings = validate.validate_document(doc)
    errors = [f for f in findings if f["severity"] == "error"]
    warnings = [f for f in findings if f["severity"] == "warning"]
    _log("validation findings: %d error(s), %d warning(s)" % (len(errors), len(warnings)))
    for f in findings:
        _log("  [%s] %s: %s" % (f["severity"], f.get("where", ""), f["message"][:120]))
    check(len(errors) == 0, "validation passes (no errors) after drawing the boundary")
    check("HipairLoopSizes" in sketch.PropertiesList
          and list(sketch.HipairLoopSizes) == [4],
          "rebuild derived HipairLoopSizes=[4] from the live geometry")

    # 5. export the from-scratch assembly
    text1 = exporter.export_text(doc)
    check(bool(text1) and "testpart" in text1,
          "export produced text mentioning the part")
    m1 = reader.parse_model(text1)
    check(len(m1.get("parts", [])) == 1, "exported model has 1 part")
    check(len(m1["parts"][0]["slices"]) == 1, "exported part has 1 slice")

    # 6. round-trip: re-import the export, re-export, structurally compare
    doc2 = FreeCAD.newDocument("seed_rt")
    assembly.build_assembly(reader.parse_model(text1), doc=doc2)
    text2 = exporter.export_text(doc2)
    m2 = reader.parse_model(text2)
    check(len(m2.get("parts", [])) == 1, "re-imported model has 1 part")
    ok, diffs, max_dev = roundtrip.compare_models(m1, m2)
    _log("round-trip compare: ok=%s max_dev=%g diffs=%d" % (ok, max_dev, len(diffs)))
    for d in diffs[:8]:
        _log("  diff: %s" % d)
    check(ok, "from-scratch export round-trips (re-import -> re-export matches)")

    _log("%d failure(s)" % len(fail))
    return 1 if fail else 0


sys.exit(main())