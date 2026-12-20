# -*- coding: utf-8 -*-
# Headless check for the tooth-geometry walk-through (#59): run the tour's steps
# on a fresh document and assert what its narration bakes in — nine steps, the
# chip/back_stop/on_back placement, six rotate parts (three pairs), a clean
# square bbox, three declared pairs, and the c-space contrast (involute regular,
# triangle fragmented, pegged loose).  SKIPs when freecad.gears is absent.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort xhigh).
#
#   freecadcmd tools/gear_tooth_walkthru_check.py

import os
import re
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.guide import gears, tour_panel
from hipair.cspace import cspace
from hipair.exporter import exporter

FAILS = 0

STEP_OVERVIEW = 0
STEP_NEW = 1
STEP_CSPACE = 7
NSTEPS = 9


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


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


def _regions(res, ia, ib):
    for pr in res["pairs"]:
        if {pr["ia"], pr["ib"]} == {ia, ib}:
            return pr
    return None


def main():
    if not gears.gears_available():
        _log("SKIP: freecad.gears (Gear Workbench) is not installed.")
        return 0

    doc = FreeCAD.newDocument("ToothWalkthruCheck")
    try:
        steps = gears.build_tooth_geometry_walkthru(doc)
        check(len(steps) == NSTEPS, "%d tour steps (got %d)" % (NSTEPS, len(steps)))

        for i, st in enumerate(steps):
            check((tour_panel.CSPACE_WARNINGS_NOTE in st.narration) == (i == STEP_OVERVIEW),
                  "step %d note chip" % i)
            check((tour_panel.CSPACE_WARNINGS_REMINDER in st.narration) == (i == STEP_CSPACE),
                  "step %d reminder chip" % i)
            check(bool(st.back_stop) == (i == STEP_NEW), "step %d back_stop" % i)
            check((st.on_back is not None) == (i == STEP_CSPACE), "step %d on_back" % i)
            check(balanced(st.narration), "step %d narration HTML balanced" % i)
            body = (st.narration
                    .replace(tour_panel.CSPACE_WARNINGS_NOTE, "")
                    .replace(tour_panel.CSPACE_WARNINGS_REMINDER, ""))
            check(not re.search(r"#\d|github|issue", body, re.I),
                  "step %d has no tracker refs" % i)

        for st in steps:
            if st.action is not None:
                st.action()
        doc.recompute()

        root = exporter._find_root(doc)
        check(root is not None and len(root.HipairParts) == 6,
              "6 gear parts (three pairs) seeded")
        for nm in root.HipairParts:
            sol = exporter._find_solid(doc.getObject(nm))
            check(str(sol.HipairMotion) == "rotate", "%s rotate" % nm)

        bb = tuple(round(v, 4) for v in root.HipairBBox)
        exp = tuple(round(v, 4) for v in gears.tooth_demo_bbox())
        check(bb == exp, "square workspace bbox = %s" % (exp,))
        check(abs((bb[1] - bb[0]) - (bb[3] - bb[2])) < 1e-6, "bbox is square")

        import ast
        pairs = ast.literal_eval(str(root.HipairPairs) or "[]")
        check(len(pairs) == 3, "three contact pairs declared (%d)" % len(pairs))

        res = cspace.compute_document(doc, validate=False)
        check(len(res["pairs"]) == 3, "three c-space pairs")
        inv = _regions(res, 0, 1)
        tri = _regions(res, 2, 3)
        peg = _regions(res, 4, 5)
        ni, nt, npg = (len(inv["regions"]), len(tri["regions"]), len(peg["regions"]))
        check(ni >= 1, "involute pair has free regions (%d)" % ni)
        check(nt > ni, "triangle fragments more than involute (%d > %d)" % (nt, ni))
        check(npg >= 1, "pegged pair computes (%d region(s), apart=%s)"
              % (npg, peg["apart"]))
        _log("  (involute %d / triangle %d / pegged %d regions)" % (ni, nt, npg))
    finally:
        FreeCAD.closeDocument(doc.Name)

    _log("\n%s — %d failure(s)" % ("OK" if FAILS == 0 else "FAILURES", FAILS))
    return 1 if FAILS else 0


sys.exit(main())
