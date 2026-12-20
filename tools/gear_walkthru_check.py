# -*- coding: utf-8 -*-
# Headless check for the guided two-involute-gear walk-through: run the tour's
# steps on a fresh document and assert everything its narration bakes in — the
# two rotate gear parts (built from Gear-Workbench outlines), the sampling
# tolerance, the workspace bbox, the contact pair, a clean validate, sampled
# flank line segments in the export, and a computed c-space (free regions +
# contact curves).  SKIPs cleanly when freecad.gears is not installed.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort high).
#
#   freecadcmd tools/gear_walkthru_check.py

import os
import re
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.guide import gears, tour_panel
from hipair.cspace import cspace
from hipair.exporter import exporter, validate
from hipair.shared import reader

FAILS = 0

#: step indices of the 9-step tour
STEP_OVERVIEW = 0
STEP_NEW = 1
STEP_TOL = 2
STEP_DRIVER = 3
STEP_DRIVEN = 4
STEP_BBOX = 5
STEP_PAIR = 6
STEP_CSPACE = 7
STEP_WRAP = 8


def _log(msg):
    FreeCAD.Console.PrintMessage(str(msg) + "\n")


def check(ok, what):
    global FAILS
    _log("%s   %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS += 1


def balanced(html):
    for tag in ("ul", "li", "b", "i", "p", "table", "tr", "td"):
        if len(re.findall(r"<%s[ >]" % tag, html)) != html.count("</%s>" % tag):
            return False
    return True


def main():
    if not gears.gears_available():
        _log("SKIP: freecad.gears (Gear Workbench) is not installed.")
        return 0

    doc = FreeCAD.newDocument("GearWalkthruCheck")
    try:
        steps = gears.build_gear_walkthru(doc)
        check(len(steps) == 9, "9 tour steps (got %d)" % len(steps))

        for i, st in enumerate(steps):
            has_note = tour_panel.CSPACE_WARNINGS_NOTE in st.narration
            has_rem = tour_panel.CSPACE_WARNINGS_REMINDER in st.narration
            check(has_note == (i == STEP_OVERVIEW),
                  "step %d note chip %s"
                  % (i, "present" if i == STEP_OVERVIEW else "absent"))
            check(has_rem == (i == STEP_CSPACE),
                  "step %d reminder chip %s"
                  % (i, "present" if i == STEP_CSPACE else "absent"))
            check(bool(st.back_stop) == (i == STEP_NEW),
                  "step %d back_stop %s"
                  % (i, "set" if i == STEP_NEW else "clear"))
            check((st.on_back is not None) == (i == STEP_CSPACE),
                  "step %d on_back %s"
                  % (i, "set" if i == STEP_CSPACE else "clear"))
            check(balanced(st.narration), "step %d narration HTML balanced" % i)
            check(not re.search(r"fig(ure|\.)|the book", st.narration, re.I),
                  "step %d cites nothing improperly" % i)
            # tracker CITATIONS only (#NN / github) in the AUTHORED narration:
            # strip the pre-vetted shared warning chips first (their amber CSS
            # carries hex colors like #7a4a00, and they use the word "issue")
            body = (st.narration
                    .replace(tour_panel.CSPACE_WARNINGS_NOTE, "")
                    .replace(tour_panel.CSPACE_WARNINGS_REMINDER, ""))
            check(not re.search(r"#\d|github|issue", body, re.I),
                  "step %d has no issue-tracker refs" % i)

        # run the build actions in order (Show C-Space is a GUI no-op headless)
        for st in steps:
            if st.action is not None:
                st.action()
        doc.recompute()

        root = exporter._find_root(doc)
        check(root is not None and len(root.HipairParts) == 2,
              "2 gear parts seeded")
        for nm in root.HipairParts:
            sol = exporter._find_solid(doc.getObject(nm))
            check(str(sol.HipairMotion) == "rotate",
                  "%s DOF rotate" % nm)

        check(bool(root.HipairSampleCurves)
              and abs(float(root.HipairSampleTolerance) - gears.TOLERANCE) < 1e-9,
              "sampling on, tolerance = %g" % gears.TOLERANCE)

        cd = gears.center_distance()
        exp_bbox = gears.derived_bbox()
        check(tuple(round(v, 4) for v in root.HipairBBox)
              == tuple(round(v, 4) for v in exp_bbox),
              "workspace bbox = %s" % (tuple(round(v, 3) for v in exp_bbox),))

        import ast
        pairs = ast.literal_eval(str(root.HipairPairs) or "[]")
        rec = pairs[0] if pairs else None
        check(rec is not None and int(rec[0]) == 0 and int(rec[1]) == 1
              and abs(float(rec[2]) - gears.ACCURACY) < 1e-12,
              "pair gearA <-> gearB declared (acc %.3g): %r"
              % (gears.ACCURACY, rec))

        findings = validate.validate_document(doc)
        errors = [f for f in findings
                  if str(f.get("severity", f)) == "error"]
        check(not errors, "validate: no errors (%d findings)" % len(findings))

        text = exporter.export_text(doc, validate=False)
        m = reader.parse_model(text)
        segs = sum(len(lp) for p in m["parts"]
                   for s in p["slices"] for lp in s["loops"])
        # each gear outline is line + BSpline edges; sampling the flanks
        # yields many more segments than the handful of native edges
        check(segs > 40, "flanks sampled to line segments (total %d)" % segs)

        res = cspace.compute_document(doc, validate=False)
        check(len(res["pairs"]) == 1, "one c-space pair")
        pr = res["pairs"][0]
        check(len(pr.get("regions", [])) >= 1,
              "c-space has free regions (%d)" % len(pr.get("regions", [])))
        check(len(pr.get("curves", [])) >= 1,
              "c-space has contact curves (%d)" % len(pr.get("curves", [])))
        _log("  (mesh: %dT+%dT module %g, center distance %g; %d segments; "
             "%d regions / %d curves)"
             % (gears.TEETH[0], gears.TEETH[1], gears.MODULE, cd, segs,
                len(pr.get("regions", [])), len(pr.get("curves", []))))
    finally:
        FreeCAD.closeDocument(doc.Name)

    _log("\n%s — %d failure(s)"
         % ("OK" if FAILS == 0 else "FAILURES", FAILS))
    return 1 if FAILS else 0


sys.exit(main())
