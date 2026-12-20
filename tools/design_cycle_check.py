# -*- coding: utf-8 -*-
# Headless check for the kinematic-design-cycle walk-through (#53): build the
# tour on the shipped filter.hip and assert every number its narration bakes
# in — 5 parts / 3 pairs, per-pair free regions (5, 4, 5) nominal and
# (6, 4, 5) blocked, the follower's trajectory swing (full station-to-station
# when driven, collapsed to the play when the grown pin blocks, restored by
# the revision) — plus the outset note + compute-step reminder chips on the
# right steps, balanced narration HTML, the shipped design-scenario art
# (hipair/guide/art/, tools/gen_guide_art.py), and the Help panel's resolved
# art + citations.  The tour summarizes Sacks & Joskowicz, The Configuration
# Space Method for Kinematic Design of Mechanisms (MIT Press, 2010), section
# 7.1; the mechanism is the optical filter of the original HIPAIR paper
# (Joskowicz & Sacks, ICRA 1994).  User-facing narration cites the sources
# but never names the book's figures (checked below).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude Fable 5.
#
#   freecadcmd tools/design_cycle_check.py

import os
import re
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.shared import reader, examples
from hipair.guide import design_cycle, tour_panel
from hipair.cspace import cspace

FAILS = 0

#: step indices (0-based) of the 9-step tour
STEP_OVERVIEW = 0
STEP_REQUIREMENTS = 1
STEP_CONCEPT = 2
STEP_BUILD = 3
STEP_ANALYSIS = 4
STEP_CATCHES = 5
STEP_BLOCK = 6
STEP_FIX = 7
STEP_CLOSE = 8
COMPUTE_STEPS = (STEP_ANALYSIS, STEP_BLOCK, STEP_FIX)


def _log(msg):
    FreeCAD.Console.PrintMessage(str(msg) + "\n")


def check(ok, what):
    global FAILS
    _log("%s   %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS += 1


def balanced(html):
    for tag in ("ul", "li", "b", "i", "p", "span", "table", "tr", "td"):
        if len(re.findall(r"<%s[ >]" % tag, html)) != html.count("</%s>" % tag):
            return False
    return True


def follower1_swing(res):
    """Width of follower1's simulated angle range (rad)."""
    traj = res.get("traj") or []
    stride = len(res["parts"]) + 1
    ib = res["parts"].index("folllower1")
    vals = [traj[i + 1 + ib] for i in range(0, len(traj), stride)
            if i + 1 + ib < len(traj)]
    return (max(vals) - min(vals)) if vals else 0.0


def main():
    files = examples.collect_files([])
    path = next((p for p in files
                 if os.path.basename(p) == design_cycle.EXAMPLE), None)
    check(path is not None, "%s among the sample files" % design_cycle.EXAMPLE)
    if path is None:
        return 1
    model = reader.model_for_file(path)

    check(len(model["parts"]) == design_cycle.NPARTS,
          "parts = %d" % design_cycle.NPARTS)
    check(len(model["pairs"]) == design_cycle.NPAIRS,
          "pairs = %d" % design_cycle.NPAIRS)

    # the shipped art the narration + Help embed
    art = os.path.join(_HERE, "hipair", "guide", "art")
    for name in ("design_cycle_schematic.svg", "design_cycle_parts.svg",
                 "design_cycle_function.svg", "design_cycle_cspace.svg"):
        p = os.path.join(art, name)
        check(os.path.isfile(p) and os.path.getsize(p) > 1000,
              "art shipped: %s" % name)

    doc = FreeCAD.newDocument("DesignCycleCheck")
    try:
        steps = design_cycle.build_design_cycle_walkthru(
            doc, model, design_cycle.EXAMPLE)
        check(len(steps) == 9, "9 tour steps (got %d)" % len(steps))

        # chips: full note on the overview step, reminder on exactly the
        # steps that compute a c-space (analysis, block, fix; #51).
        for i, st in enumerate(steps):
            has_note = tour_panel.CSPACE_WARNINGS_NOTE in st.narration
            has_rem = tour_panel.CSPACE_WARNINGS_REMINDER in st.narration
            check(has_note == (i == STEP_OVERVIEW),
                  "step %d note chip %s"
                  % (i, "present" if i == STEP_OVERVIEW else "absent"))
            check(has_rem == (i in COMPUTE_STEPS),
                  "step %d reminder chip %s"
                  % (i, "present" if i in COMPUTE_STEPS else "absent"))
            check(balanced(st.narration), "step %d narration HTML balanced" % i)
            check(not re.search(r"fig(ure|\.)", st.narration, re.I),
                  "step %d names no book figure" % i)

        # Back wiring (#53): users may back the design changes out to
        # compare c-spaces — but never across the one-shot build.
        for i, st in enumerate(steps):
            check(bool(st.back_stop) == (i == STEP_BUILD),
                  "step %d back_stop %s"
                  % (i, "set" if i == STEP_BUILD else "clear"))
            wants_hook = i in (STEP_ANALYSIS, STEP_CATCHES, STEP_BLOCK,
                               STEP_FIX)
            check((st.on_back is not None) == wants_hook,
                  "step %d on_back %s"
                  % (i, "set" if wants_hook else "clear"))
            wants_own_view = i in (STEP_CATCHES, STEP_BLOCK, STEP_FIX)
            check(st.fit_view == (not wants_own_view),
                  "step %d fit_view %s"
                  % (i, "off (own pin zoom)" if wants_own_view else "on"))

        # citations on the overview step; art embedded where narrated
        check(design_cycle.CITATION_BOOK in steps[STEP_OVERVIEW].narration
              and design_cycle.CITATION_PAPER in steps[STEP_OVERVIEW].narration,
              "overview step cites the book + the ICRA paper")
        for i, name in ((STEP_REQUIREMENTS, "design_cycle_schematic.svg"),
                        (STEP_CONCEPT, "design_cycle_function.svg"),
                        (STEP_BUILD, "design_cycle_parts.svg"),
                        (STEP_ANALYSIS, "design_cycle_cspace.svg")):
            check(design_cycle.art_url(name) in steps[i].narration,
                  "step %d embeds %s" % (i, name))

        # actions: build, then the nominal analysis numbers + full swing
        steps[STEP_BUILD].action()
        res = cspace.compute_document(doc)
        got = tuple(len(pr["regions"]) for pr in res["pairs"])
        check(got == design_cycle.PAIR_REGIONS,
              "nominal per-pair free regions %s (narrated %s)"
              % (got, design_cycle.PAIR_REGIONS))
        check(len(res["pairs"][0]["curves"]) == design_cycle.PAIR0_CURVES,
              "nominal pair-0 contact chains = %d" % design_cycle.PAIR0_CURVES)
        sw = follower1_swing(res)
        check(sw > design_cycle.SWING_DRIVEN_MIN,
              "nominal trajectory swings %.2f rad (> %.2f)"
              % (sw, design_cycle.SWING_DRIVEN_MIN))

        # two locking stations: the two dominant channels' y-band centers
        def area(reg):
            s = 0.0
            for (a, b, c) in reg.get("triangles", []):
                s += abs((b[0] - a[0]) * (c[1] - a[1])
                         - (c[0] - a[0]) * (b[1] - a[1])) / 2.0
            return s
        pr0 = res["pairs"][0]
        big = sorted(pr0["regions"], key=area, reverse=True)[:2]
        ys = []
        for reg in big:
            yy = [p[1] for t in reg["triangles"] for p in t]
            ys.append(0.5 * (min(yy) + max(yy)))
        check(len(ys) == design_cycle.STATIONS
              and abs(ys[0] - ys[1]) > 0.5,
              "two distinct locking stations (channel centers %.2f / %.2f)"
              % (ys[0], ys[1]))

        # the blocking design change: pin past the slot half-width — the
        # transition leaves free space, pair 0 splits, the trajectory
        # collapses to the play
        steps[STEP_BLOCK].action()
        res = cspace.compute_document(doc)
        got = tuple(len(pr["regions"]) for pr in res["pairs"])
        check(got == design_cycle.PAIR_REGIONS_BLOCKED,
              "blocked per-pair free regions %s (narrated %s)"
              % (got, design_cycle.PAIR_REGIONS_BLOCKED))
        check(len(res["pairs"][0]["curves"])
              == design_cycle.PAIR0_CURVES_BLOCKED,
              "blocked pair-0 contact chains = %d"
              % design_cycle.PAIR0_CURVES_BLOCKED)
        sw = follower1_swing(res)
        check(sw < design_cycle.SWING_BLOCKED_MAX,
              "blocked trajectory collapses to %.2f rad (< %.2f)"
              % (sw, design_cycle.SWING_BLOCKED_MAX))

        # the synthesis revision restores the function with tightened play
        steps[STEP_FIX].action()
        res = cspace.compute_document(doc)
        got = tuple(len(pr["regions"]) for pr in res["pairs"])
        check(got == design_cycle.PAIR_REGIONS,
              "revised per-pair free regions %s (narrated %s)"
              % (got, design_cycle.PAIR_REGIONS))
        sw = follower1_swing(res)
        check(sw > design_cycle.SWING_DRIVEN_MIN,
              "revised trajectory swings %.2f rad again (> %.2f)"
              % (sw, design_cycle.SWING_DRIVEN_MIN))
        sk, gi = design_cycle.find_pin(doc)
        check(abs(sk.Geometry[gi].Radius - design_cycle.PIN_FIXED) < 1e-9,
              "pin ends at the revised radius %.3g" % design_cycle.PIN_FIXED)
        check(sk.Label == "drive pin (r = %.3g)" % design_cycle.PIN_FIXED,
              "pin sketch label shows the radius in the assembly panel"
              " (%r)" % sk.Label)

        # the narration never says "the book" — cite properly instead
        for i, st in enumerate(steps):
            check("the book" not in st.narration.lower(),
                  "step %d cites sources, never 'the book'" % i)
        from hipair.guide import help_panel as _hp
        check("the book" not in _hp._HELP_HTML.lower(),
              "help panel cites sources, never 'the book'")

        # the Help panel resolved its art tokens, carries the citations,
        # and names no book figure
        from hipair.guide import help_panel
        check("__ART_" not in help_panel._HELP_HTML,
              "help panel art tokens resolved")
        for name in ("design_cycle_schematic.svg", "design_cycle_parts.svg",
                     "design_cycle_function.svg", "design_cycle_cspace.svg"):
            check(design_cycle.art_url(name) in help_panel._HELP_HTML,
                  "help panel embeds %s" % name)
        check("MIT Press" in help_panel._HELP_HTML
              and "ICRA" in help_panel._HELP_HTML,
              "help panel carries both citations")
        check(not re.search(r"fig(ure|\.)\s*(&nbsp;)?7?\.?1",
                            help_panel._HELP_HTML, re.I),
              "help panel names no book figure")
    finally:
        FreeCAD.closeDocument(doc.Name)

    _log("design-cycle check: %s"
         % ("OK" if FAILS == 0 else "%d FAILURE(S)" % FAILS))
    return 1 if FAILS else 0


sys.exit(main())
