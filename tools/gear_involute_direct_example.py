# -*- coding: utf-8 -*-
# Two involute gears sampled DIRECTLY from the analytic involute -> exact
# c-space, and a flank-fidelity comparison against the Gear-Workbench B-spline
# path (#39 phase 1).  (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
#
#   freecadcmd tools/gear_involute_direct_example.py
#     HIPAIR_GEAR_TEETH=8,8  HIPAIR_GEAR_MODULE=3  HIPAIR_GEAR_OUT=/tmp/gears_direct.hip
#
# There are two ways to feed a real involute gear to the exact (line + arc)
# c-space core:
#
#   B-SPLINE path  (tools/gear_cspace_example.py, the guided tour): the Gear
#     Workbench fits a B-spline through ~20 analytic involute points per flank,
#     the HIPAIR part carries that B-spline, and the exporter samples it to line
#     segments at HipairSampleTolerance.  TWO approximation stages
#     (involute -> B-spline -> polyline); general — works for ANY non-native
#     curve a user draws.
#
#   ANALYTIC-DIRECT path (this example): sample the TRUE involute itself
#     (pygears' InvoluteTooth) into a line-segment polyline, so every vertex
#     lies exactly on the analytic curve and the exporter samples nothing.  ONE
#     approximation stage (involute -> polyline); gear-specific, and tighter per
#     vertex.
#
# This example builds the analytic-direct gears, computes the c-space, and
# quantifies the flank fidelity of both paths against a dense true-involute
# reference.  Requires freecad.gears; SKIPs cleanly otherwise.
#
# AI-attribution: Anthropic Claude, model Opus 4.8, effort xhigh.

import math
import os
import sys
import time

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import FreeCAD          # noqa: E402
import Part             # noqa: E402


def log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def _teeth():
    v = os.environ.get("HIPAIR_GEAR_TEETH", "8,8").split(",")
    return int(v[0]), int(v[-1])


def _module():
    return float(os.environ.get("HIPAIR_GEAR_MODULE", "3"))


def _pt_seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-18:
        return math.hypot(p[0] - ax, p[1] - ay)
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def _max_dev(ref, poly):
    """Greatest distance from the dense reference points to the polyline."""
    return max(min(_pt_seg_dist(r, poly[i], poly[i + 1])
                   for i in range(len(poly) - 1)) for r in ref)


def _flank(module, num, pressure_angle_deg=20.0):
    """One involute flank as (x,y) points, sampled at `num` (pygears)."""
    from pygears.involute_tooth import InvoluteTooth
    g = InvoluteTooth()
    g.m_n = float(module)
    g.pressure_angle = pressure_angle_deg * math.pi / 180.0
    g.undercut = False
    g.shift = 0.0                                      # match the Workbench size
    g.clearance = 0.25
    g.num_teeth = 20
    g._update()
    return [(float(p[0]), float(p[1])) for p in g.involute_points(num=int(num))]


def flank_comparison(module):
    """Compare involute-flank fidelity of the analytic-direct path vs the
    B-spline (Gear-Workbench-style) path against a dense true-involute
    reference, for a few densities."""
    ref = _flank(module, 400)                          # dense ground truth
    log("\n  involute-flank fidelity vs a dense true-involute reference "
        "(module %g):" % module)
    log("  %-8s | %-22s | %-22s" % ("", "analytic-direct", "B-spline path"))
    log("  %-8s | %-10s %-10s | %-10s %-10s"
        % ("target", "segs", "max dev", "segs", "max dev"))
    out = {"direct": [], "bspline": []}
    for num, tol in ((6, 0.2), (10, 0.05), (20, 0.01)):
        direct = _flank(module, num)                   # vertices ON the involute
        d_dev = _max_dev(ref, direct)
        # B-spline path: workbench fits a spline through ~20 pts, exporter
        # samples THAT at `tol`
        bs = Part.BSplineCurve()
        bs.interpolate([FreeCAD.Vector(x, y, 0) for x, y in _flank(module, 20)])
        bpoly = [(v.x, v.y) for v in bs.toShape().discretize(Deflection=tol)]
        b_dev = _max_dev(ref, bpoly)
        out["direct"].append(d_dev)
        out["bspline"].append(b_dev)
        log("  %-8s | %-10d %-10.4f | %-10d %-10.4f"
            % ("N=%d" % num, len(direct) - 1, d_dev, len(bpoly) - 1, b_dev))
    return out


def main():
    from hipair.guide import gears
    if not gears.gears_available():
        log("SKIP: freecad.gears (Gear Workbench) is not installed — install it "
            "via the Addon Manager to run this example.")
        return 0

    from hipair.importer import seed
    from hipair.exporter import exporter
    from hipair.cspace import cspace
    from hipair.shared import reader

    tA, tB = _teeth()
    module = _module()
    rA, rB = tA * module / 2.0, tB * module / 2.0
    cd = rA + rB
    log("== analytic-direct involute gears: %dT + %dT, module %g -> center "
        "distance %.1f ==" % (tA, tB, module, cd))

    doc = FreeCAD.newDocument("gear_direct")
    seed.new_assembly(doc)
    phase = math.pi / tB
    gears.build_analytic_gear_part(doc, tA, module, (0.0, 0.0), "gearA", num=6)
    gears.build_analytic_gear_part(doc, tB, module, (cd, 0.0), "gearB",
                                   config_val=phase, num=6)
    seed.add_pair(doc, 0, 1, 0.05)
    doc.recompute()

    t0 = time.time()
    text = exporter.export_text(doc, validate=False)
    m = reader.parse_model(text)
    segs = sum(len(lp) for p in m["parts"] for s in p["slices"] for lp in s["loops"])
    te = time.time() - t0
    t1 = time.time()
    res = cspace.compute_document(doc, validate=False)
    tc = time.time() - t1
    pr = res["pairs"][0]
    log("  EXPORT %.2fs | native line segments (no sampling) = %d" % (te, segs))
    log("  CSPACE %.2fs | %d free regions, %d contact curves"
        % (tc, len(pr.get("regions", [])), len(pr.get("curves", []))))

    out = os.environ.get("HIPAIR_GEAR_OUT")
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        log("  wrote .hip -> %s" % out)

    devs = flank_comparison(module)

    log("\n  Both paths yield an exact c-space for their polyline; they differ "
        "in fidelity to the TRUE involute IN KIND, not degree:")
    log("  - analytic-direct places every vertex ON the involute, so its error "
        "falls without bound as the sample count grows (%.4f -> %.4f above)."
        % (devs["direct"][0], devs["direct"][-1]))
    log("  - the B-spline path is capped by the Gear Workbench's fixed ~20-point "
        "spline FIT: sampling that spline finer resolves the spline, not the "
        "involute, so its error FLOORS OUT (~%.4f here) no matter how fine the "
        "export tolerance." % min(devs["bspline"]))
    log("  - the B-spline path is the GENERAL one — it samples ANY non-native "
        "curve a user draws; analytic-direct applies only where the analytic "
        "curve is in hand (the involute).")

    fails = []
    # the outline is genuinely native (line segments): it must export even in
    # STRICT mode (sampling off), where any non-native curve would be refused
    from hipair.exporter import sampling as _samp
    root = exporter._find_root(doc)
    _samp.ensure_properties(root)
    root.HipairSampleCurves = False
    try:
        exporter.export_text(doc, validate=False)
    except Exception as e:
        fails.append("analytic-direct not native (strict-mode export failed: %s)"
                     % str(e)[:50])
    root.HipairSampleCurves = True
    if not (devs["direct"][0] > devs["direct"][-1]):
        fails.append("analytic-direct deviation did not fall with N")
    if not (min(devs["bspline"]) > devs["direct"][-1]):
        fails.append("analytic-direct did not beat the B-spline residual floor")
    if len(pr.get("regions", [])) < 1:
        fails.append("no c-space regions")
    for f in fails:
        log("  FAIL: " + f)
    log("\n  %s — analytic-direct gear c-space computed."
        % ("OK" if not fails else "FAILURES"))
    return 1 if fails else 0


sys.exit(main())
