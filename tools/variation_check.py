# -*- coding: utf-8 -*-
# Headless check for the intro profile-variation walk-through (#38): run the
# demo steps on 3arc.hip and assert each scripted edit produces the c-space
# change the narration promises (3 -> 5 -> 7 free regions, then the follower
# pocket RESHAPES the boundary at constant count — the raw arrangement emits
# 9 but two are phantom slivers dropped by the exact-predicate validation,
# addon #43), that it round-trips to a valid .hip, and that the tour path
# matches a direct (non-tour) build + the same three edits.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude Fable 5.
#
#   freecadcmd tools/variation_check.py

import math
import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.shared import reader, examples
from hipair.importer import assembly
from hipair.guide import variation, tour_panel
from hipair.exporter import exporter, roundtrip
from hipair.cspace import cspace


def _log(msg):
    FreeCAD.Console.PrintMessage(str(msg) + "\n")


def _tri_area(t):
    (ax, ay), (bx, by), (cx, cy) = t
    return abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) / 2.0


def _summary(doc):
    """(regions, curves, free_area) of the document's single pair."""
    res = cspace.compute_document(doc)
    pr = res["pairs"][0]
    area = sum(_tri_area(t) for reg in pr["regions"]
               for t in reg.get("triangles", []))
    return len(pr["regions"]), len(pr.get("curves", [])), area


def _arc_radii(model):
    """Sorted radii of part 0's outer-loop arc segments (t != h)."""
    out = []
    for e in model["parts"][0]["slices"][0]["loops"][0]:
        if e.get("kind") != "arc":
            continue
        p0, p1 = e["p0"], e["p1"]
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 1e-7:
            continue                                   # full circle (hub)
        out.append(float(e["radius"]))
    return sorted(out)


#: the c-space region count expected after each tour step's action runs
#: (build / show-before / radius edit / recompute / cam flat / follower
#: pocket / where-next).  Compute is direct (compute_document), so a step
#: that only opens the dock (headless no-op) leaves the prior count.
_STEP_REGIONS = [
    variation.REGIONS_BEFORE,        # 0 build
    variation.REGIONS_BEFORE,        # 1 show c-space before
    variation.REGIONS_AFTER,         # 2 radius edit (geometry changed)
    variation.REGIONS_AFTER,         # 3 recompute after radius
    variation.REGIONS_AFTER_CAM,     # 4 add cam flat
    variation.REGIONS_AFTER_FOLLOWER,  # 5 add follower pocket
    variation.REGIONS_AFTER_FOLLOWER,  # 6 where to go next (no action)
]


def main():
    files = examples.collect_files([])
    by_name = {os.path.basename(p): p for p in files}
    path = by_name.get(variation.EXAMPLE)
    if path is None:
        sys.stderr.write("%s not found\n" % variation.EXAMPLE)
        return 2
    model = reader.model_for_file(path)
    fails = 0

    def check(ok, what):
        nonlocal fails
        _log("%s  %s" % ("PASS " if ok else "FAIL ", what))
        if not ok:
            fails += 1

    # baseline: a plain import of the untouched example
    doc = FreeCAD.newDocument("var_base")
    try:
        assembly.build_assembly(model, doc=doc)
        doc.recompute()
        nreg0, ncrv0, area0 = _summary(doc)
        check(nreg0 == variation.REGIONS_BEFORE and ncrv0 == variation.REGIONS_BEFORE,
              "baseline c-space: regions=%d curves=%d (expected %d/%d)"
              % (nreg0, ncrv0, variation.REGIONS_BEFORE, variation.REGIONS_BEFORE))
    finally:
        FreeCAD.closeDocument(doc.Name)

    # the demo tour, run step by step (headless: show_tour_dock runs every
    # action, but we run them one at a time to assert each stage's count)
    doc = FreeCAD.newDocument("var_tour")
    try:
        steps = variation.build_variation_walkthru(doc, model,
                                                   name=variation.EXAMPLE)
        check(len(steps) == len(_STEP_REGIONS),
              "tour has %d steps (expected %d)"
              % (len(steps), len(_STEP_REGIONS)))
        areas = []
        for i, step in enumerate(steps):
            if step.action is not None:
                step.action()
            doc.recompute()
            nreg, ncrv, ar = _summary(doc)
            areas.append(ar)
            want = _STEP_REGIONS[i] if i < len(_STEP_REGIONS) else None
            check(want is not None and nreg == want and ncrv == want,
                  "step %d '%s': regions=%d curves=%d (expected %d)"
                  % (i, step.title, nreg, ncrv, want if want is not None else -1))

        nreg1, ncrv1, area1 = _summary(doc)
        # the three edits nearly cancel in net free area (a fatter lobe blocks
        # more, a flatter lobe and a cavity pocket open room back up), so the
        # baseline -> final area delta is ~0 by coincidence — assert the area
        # SWUNG during the edits instead (the c-space genuinely reorganized,
        # not just relabeled with the same triangles).
        check(max(areas) - min(areas) > 1.0,
              "free area swung across edits: %.5g -> %.5g (delta %.5g)"
              % (min(areas), max(areas), max(areas) - min(areas)))
        check(nreg1 != nreg0 and ncrv1 != ncrv0,
              "c-space structure changed: %d/%d -> %d/%d"
              % (nreg0, ncrv0, nreg1, ncrv1))

        # the jammed cam's trajectory must cover BOTH reaches of the motion
        # through the rest config (bidirectional simulation, #41) — the rest
        # config is x=0.54; the forward jam is ~1.28, the backward ~-0.46.
        res1 = cspace.compute_document(doc)

        # addon #43: after the pocket edit the raw arrangement emits 9 faces,
        # two of them phantom "free" slivers whose interiors truly overlap
        # (degenerate contact curves; the original C++ reproduces this).  The
        # exact-predicate validation must drop exactly those two...
        ndrop = getattr(res1["cache"].system, "phantom_regions_dropped", -1)
        check(ndrop == 2,
              "phantom sliver regions dropped by exact validation: %d "
              "(expected 2)" % ndrop)
        # ...and Brad's live-test config (1.432, -0.9537) — formerly ON a
        # phantom sliver's boundary, mislabeled CONTACT — must classify
        # PENETRATING: not in a free region AND not near any real branch.
        pr1 = res1["pairs"][0]
        pair1 = res1["cache"].system.pairs[0]
        breg = pair1.enclosing_region(cspace._core.Point(1.432, -0.9537))
        _bi, bd = cspace.active_branch(pr1, (1.432, -0.9537))
        check(breg is None and bd is not None and bd > cspace.ON_CURVE_TOL,
              "(1.432, -0.9537) classifies PENETRATING (apart=%s, "
              "branch dist %.4f > ON_CURVE_TOL)" % (breg is not None,
                                                    bd if bd else -1.0))
        tx = [p[0] for s_ in (res1["pairs"][0].get("trajectory") or [])
              for p in s_]
        check(bool(tx) and min(tx) < 0.3 and max(tx) > 1.2,
              "post-edit trajectory spans both reaches: x in [%.3f, %.3f]"
              % (min(tx) if tx else float("nan"),
                 max(tx) if tx else float("nan")))

        # the edits round-trip: the exported cam carries the edited lobe as
        # two r=5 arcs (the flat splits it) plus the two untouched r=8.66
        # lobes, and the follower's inner cavity gained the pocket's 4 edges.
        m_out = reader.parse_model(exporter.export_text(doc))
        radii = _arc_radii(m_out)
        want = sorted([variation.NEW_RADIUS, variation.NEW_RADIUS,
                       variation.OLD_RADIUS, variation.OLD_RADIUS])
        check(len(radii) == 4
              and all(abs(a - b) < 1e-6 for a, b in zip(radii, want)),
              "exported cam arc radii %s (expected %s)"
              % (["%.6g" % r for r in radii], ["%.6g" % r for r in want]))
        floops = [len(lp) for lp in m_out["parts"][1]["slices"][0]["loops"]]
        check(floops == [4, 8],
              "exported follower loops %s (expected [4, 8] — pocket +4 edges)"
              % floops)

        # tour path == direct path (build + all three scripted edits, no tour)
        doc2 = FreeCAD.newDocument("var_direct")
        try:
            assembly.build_assembly(model, doc=doc2)
            doc2.recompute()
            sk = variation._cam_sketch(doc2)
            variation.change_arc_radius(sk, variation.find_arc(sk),
                                         variation.NEW_RADIUS)
            doc2.recompute()
            sk = variation._cam_sketch(doc2)
            variation.truncate_lobe_tip(sk, variation.find_edited_lobe(sk))
            fsk = variation._follower_sketch(doc2)
            variation.add_cavity_pocket(fsk,
                                        variation.find_cavity_wall(fsk, "top"),
                                        variation.FOLLOWER_POCKET_X0,
                                        variation.FOLLOWER_POCKET_X1)
            doc2.recompute()
            m_direct = reader.parse_model(exporter.export_text(doc2))
            ok, diffs, max_dev = roundtrip.compare_models(m_direct, m_out)
            check(ok, "tour result == direct edit (max_dev=%.2e%s)"
                  % (max_dev, "" if ok else "; " + "; ".join(diffs[:3])))
        finally:
            FreeCAD.closeDocument(doc2.Name)
    finally:
        FreeCAD.closeDocument(doc.Name)

    _log("variation check: %s" % ("OK" if fails == 0 else "%d FAILURE(S)" % fails))
    return 1 if fails else 0


sys.exit(main())