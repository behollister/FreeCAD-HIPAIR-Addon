# -*- coding: utf-8 -*-
# Headless check for the guided box + circle walk-through (#56): run the
# tour's steps on a fresh document and assert everything its narration bakes
# in — the seeded parts (translate box 2x2 along x / translate circle r 1
# along y, both at slide -2.2, the starter's colors), the bbox-derived slide
# ranges, the pair, the starter's motion program, a clean validate (no
# errors), the c-space numbers (1 free region / 2 contact chains, the plot
# auto-windowed to the blocked island +- 2.4, the config dot apart, a live
# trajectory), a .hip round-trip carrying motions + c0, and the chips/Back
# wiring.  The example is the hipair project's starter (js_v2's "Custom"
# template, shared/starter.js), with the circle as ONE full-circle arc (#57).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude Fable 5.
#
#   freecadcmd tools/box_circle_check.py

import os
import re
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.guide import box_circle, tour_panel
from hipair.cspace import cspace
from hipair.exporter import exporter, validate
from hipair.shared import reader

FAILS = 0

#: step indices of the 9-step tour
STEP_OVERVIEW = 0
STEP_NEW = 1
STEP_BOX = 2
STEP_CIRCLE = 3
STEP_BBOX = 4
STEP_PAIR = 5
STEP_MOTIONS = 6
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
    doc = FreeCAD.newDocument("BoxCircleCheck")
    try:
        steps = box_circle.build_box_circle_walkthru(doc)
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

        # run the build actions in order (Show C-Space is a GUI no-op)
        for st in steps:
            if st.action is not None:
                st.action()
        doc.recompute()

        root = exporter._find_root(doc)
        check(root is not None and len(root.HipairParts) == 2,
              "2 parts seeded")
        motions_axes = []
        for nm in root.HipairParts:
            c = doc.getObject(nm)
            sol = exporter._find_solid(c)
            motions_axes.append((c.Label, str(sol.HipairMotion),
                                 tuple(round(v, 6)
                                       for v in sol.HipairAxis)[:2]))
        check(motions_axes[0][1] == "translate"
              and motions_axes[0][2] == (1.0, 0.0)
              and motions_axes[1][1] == "translate"
              and motions_axes[1][2] == (0.0, 1.0),
              "DOFs translate x / translate y (%s)" % motions_axes)
        for idx in (0, 1):
            sol = exporter._find_solid(doc.getObject(root.HipairParts[idx]))
            pars = list(sol.HipairPars)
            check(abs(pars[4] + 6.0) < 1e-9 and abs(pars[5] - 6.0) < 1e-9,
                  "part %d slide range -6 ... 6 from the bbox (got %s, %s)"
                  % (idx, pars[4], pars[5]))
        import ast
        pairs = ast.literal_eval(str(root.HipairPairs) or "[]")
        rec = pairs[0] if pairs else None
        check(rec is not None and int(rec[0]) == 0 and int(rec[1]) == 1
              and abs(float(rec[2]) - box_circle.ACCURACY) < 1e-12,
              "pair box <-> circle declared (acc %.3g): %r"
              % (box_circle.ACCURACY, rec))
        check("4.4" in str(root.HipairMotions),
              "motion program stored on the root")

        findings = validate.validate_document(doc)
        errors = [f for f in findings
                  if str(f.get("severity", f)) == "error"]
        check(not errors, "validate: no errors (%d findings)"
              % len(findings))

        res = cspace.compute_document(doc)
        pr = res["pairs"][0]
        check(len(pr["regions"]) == box_circle.REGIONS,
              "free regions = %d" % box_circle.REGIONS)
        check(len(pr["curves"]) == box_circle.CURVES,
              "contact chains = %d" % box_circle.CURVES)
        x0, x1, y0, y1 = pr["bbox"]
        check(all(abs(abs(v) - box_circle.WINDOW) < 0.05
                  for v in (x0, x1, y0, y1)),
              "plot auto-windowed to the island +-%.2g (got %s)"
              % (box_circle.WINDOW,
                 ["%.2f" % v for v in (x0, x1, y0, y1)]))
        cfg, apart = pr["config"], pr["apart"]
        check(apart
              and abs(cfg[0] - box_circle.START_CONFIG) < 1e-6
              and abs(cfg[1] - box_circle.START_CONFIG) < 1e-6,
              "config dot apart at (%.2g, %.2g) (%s, %s)"
              % (box_circle.START_CONFIG, box_circle.START_CONFIG,
                 cfg, apart))
        traj = res.get("traj") or []
        rows = len(traj) // (len(res["parts"]) + 1)
        check(rows > 1, "live trajectory from the motion program "
                        "(%d rows)" % rows)

        # the assembly round-trips to a parseable .hip with the same shape
        text = exporter.export_text(doc)
        model = reader.parse_model(text)
        check(len(model["parts"]) == 2 and len(model["pairs"]) == 1,
              "exports to a parseable .hip (2 parts, 1 pair)")
        check(model.get("motions")
              and abs(model["motions"][0]["time"] - 4.4) < 1e-9,
              "motions round-trip (%s)" % model.get("motions"))
        check(model.get("c0") == [box_circle.START_CONFIG] * 2,
              "c0 round-trips (%s)" % model.get("c0"))
        # the "two trailing floats" line must carry EXACTLY two tokens.  A
        # from-scratch seeded assembly leaves HipairFloat2 empty; a blank line
        # there drops two tokens and desyncs the js_v2 reader onto the bbox, so
        # its view window collapses (y0==y1) and the parts vanish on load.
        _lines = text.splitlines()
        _f2 = None
        for _i, _ln in enumerate(_lines):
            if "two trailing floats" in _ln:
                for _nxt in _lines[_i + 1:]:
                    if not _nxt.strip().startswith("#"):
                        _f2 = _nxt.split()
                        break
                break
        check(_f2 is not None and len(_f2) == 2,
              "export tail: two-floats line has exactly 2 tokens (got %r) — "
              "guards the seeded-export view-window desync" % _f2)
        # and the re-parsed text still computes the same c-space
        s2, _c0, _m = cspace._parse(text)
        check(s2.pairs[0].regions is not None
              and len(s2.pairs[0].regions) == box_circle.REGIONS,
              "re-parsed export computes %d region(s) — the #57 arc "
              "inversion stays out of this path" % box_circle.REGIONS)
    finally:
        FreeCAD.closeDocument(doc.Name)

    _log("box+circle check: %s"
         % ("OK" if FAILS == 0 else "%d FAILURE(S)" % FAILS))
    return 1 if FAILS else 0


sys.exit(main())
