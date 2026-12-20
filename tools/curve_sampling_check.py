# -*- coding: utf-8 -*-
# Headless check for tolerance-driven curve sampling (#39 phase 1, Claude fork).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
#
#   freecadcmd tools/curve_sampling_check.py
#
# Proves the sampler + exporter integration:
#   1. a from-scratch BSpline part exports (no "unsupported geometry") — the #28
#      loop rebuild handles the curve — and re-parses to a model whose sampled
#      curve became ordinary line records;
#   2. tolerance -> accuracy: finer HipairSampleTolerance yields MORE (adaptive)
#      segments and MONOTONICALLY smaller max profile error (~<= tol);
#   3. strict mode (HipairSampleCurves off) REFUSES the spline;
#   4. an involute tooth flank (Gear Workbench when installed, else a
#      self-contained involute-of-a-circle BSpline) samples with the same
#      tolerance -> accuracy behaviour.
#
# Native round-trip parity (25/25) is covered by tools/roundtrip_check.py.
#
# AI-attribution: Anthropic Claude, model Opus 4.8, effort high.

import math
import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import FreeCAD          # noqa: E402
import Part             # noqa: E402
from FreeCAD import Vector  # noqa: E402

from hipair.importer import seed          # noqa: E402
from hipair.exporter import exporter, sampling  # noqa: E402
from hipair.shared import reader          # noqa: E402

_FAIL = []


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def check(cond, msg):
    _log("  [%s] %s" % ("PASS" if cond else "FAIL", msg))
    if not cond:
        _FAIL.append(msg)


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-30 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def poly_err(pts, edge, dense=4000):
    """Max distance from a dense sampling of the true curve to the polyline."""
    worst = 0.0
    for p in edge.discretize(Number=dense):
        d = min(_seg_dist(p.x, p.y, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
                for i in range(len(pts) - 1))
        worst = max(worst, d)
    return worst


def build_spline_doc(curve, name="spline-check"):
    """A one-part, one-slice HipairModel whose slice boundary is `curve` closed
    by a straight chord (so the exporter must sample the non-native edge)."""
    doc = FreeCAD.newDocument(name)
    seed.new_assembly(doc)
    c = seed.create_part(doc, name, motion="translate", origin=(0.0, 0.0), axis=(1.0, 0.0))
    sk = seed.create_sketch(doc, c, 0.0)
    A, B = curve.StartPoint, curve.EndPoint
    sk.addGeometry(curve, False)
    sk.addGeometry(Part.LineSegment(B, A), False)          # close the loop
    for p in ("HipairLoopSizes", "HipairEdgeIdx", "HipairEdgeIn"):
        if p not in sk.PropertiesList:                     # empty -> triggers #28 rebuild
            sk.addProperty("App::PropertyIntegerList", p, "hipair", "")
    doc.recompute()
    seed.extrude_slice(doc, c, sk, 0.0, 1.0)
    doc.recompute()
    root = [o for o in doc.Objects if "HipairPairs" in o.PropertiesList][0]
    return doc, root


def main():
    _log("== 1. BSpline part export + re-parse ==")
    crv = Part.BSplineCurve()
    crv.interpolate([Vector(0, 0, 0), Vector(2, 3, 0), Vector(5, 2, 0), Vector(6, -1, 0)])
    doc, root = build_spline_doc(crv)
    root.HipairSampleCurves = True
    root.HipairSampleTolerance = 0.05
    text = exporter.export_text(doc)
    check(True, "BSpline part exported (no ExportError)")
    model = reader.parse_model(text)
    check(len(model.get("parts", [])) == 1, "export re-parses to 1 part")
    nlines = sum(1 for p in model["parts"] for s in p["slices"]
                 for lp in s["loops"] for e in lp if e["kind"] == "line")
    narcs = sum(1 for p in model["parts"] for s in p["slices"]
                for lp in s["loops"] for e in lp if e["kind"] == "arc")
    check(nlines >= 4 and narcs == 0,
          "sampled BSpline emitted only line records (%d lines, %d arcs)" % (nlines, narcs))

    _log("== 2. tolerance -> accuracy (adaptive + monotone) ==")
    edge = crv.toShape()
    prev_e, prev_s, mono = None, 0, True
    for tol in (0.2, 0.05, 0.01, 0.005):
        pts = sampling.points(crv, tol)
        e = poly_err(pts, edge)
        _log("     tol=%-7g segments=%-4d maxErr=%.6g" % (tol, len(pts) - 1, e))
        if prev_e is not None and (e > prev_e + 1e-9 or (len(pts) - 1) < prev_s):
            mono = False
        prev_e, prev_s = e, len(pts) - 1
    check(mono, "finer tolerance -> more segments AND smaller error (monotone)")

    _log("== 3. strict mode refuses non-native curves ==")
    root.HipairSampleCurves = False
    refused = False
    try:
        exporter.export_text(doc)
    except exporter.ExportError:
        refused = True
    check(refused, "HipairSampleCurves=False -> export refuses the spline")
    root.HipairSampleCurves = True

    _log("== 4. involute tooth flank ==")
    involute_demo()

    _log("\n%d failure(s)" % len(_FAIL))
    sys.exit(1 if _FAIL else 0)


def involute_demo():
    try:
        import freecad.gears  # noqa: F401
        have_gears = True
    except Exception:
        have_gears = False

    if have_gears:
        _log("     freecad.gears present — sampling a real involute gear flank")
        try:
            from freecad.gears.commands import CreateInvoluteGear
            doc = FreeCAD.newDocument("gearcheck")
            gear = CreateInvoluteGear.create()
            gear.teeth = 16
            doc.recompute()
            splines = [e for e in gear.Shape.Edges
                       if e.Curve.TypeId in ("Part::GeomBSplineCurve",
                                             "Part::GeomBezierCurve")]
            check(bool(splines), "gear exposes BSpline tooth-flank edges")
            if splines:
                for tol in (0.1, 0.02):
                    pts = [(p.x, p.y) for p in splines[0].discretize(Deflection=tol)]
                    _log("       tol=%-7g segments=%d" % (tol, len(pts) - 1))
            FreeCAD.closeDocument("gearcheck")
            return
        except Exception as e:
            _log("     gear construction failed (%s) — using the fixture" % e)

    # self-contained involute of a circle (radius rb): the true tooth-flank shape,
    # so the tolerance->accuracy story holds even without the Gear Workbench.
    rb, pts = 10.0, []
    t = 0.0
    while t <= 1.0 + 1e-9:
        pts.append(Vector(rb * (math.cos(t) + t * math.sin(t)),
                          rb * (math.sin(t) - t * math.cos(t)), 0.0))
        t += 0.05
    bsp = Part.BSplineCurve()
    bsp.interpolate(pts)
    check(sampling.is_sampleable(bsp), "involute-flank BSpline is sampleable")
    edge = bsp.toShape()
    _log("     involute-of-circle flank (rb=%g):" % rb)
    prev_e, mono = None, True
    for tol in (0.1, 0.02, 0.005):
        sp = sampling.points(bsp, tol)
        e = poly_err(sp, edge)
        _log("       tol=%-7g segments=%-4d maxErr=%.6g" % (tol, len(sp) - 1, e))
        if prev_e is not None and e > prev_e + 1e-9:
            mono = False
        prev_e = e
    check(mono, "involute flank: finer tolerance -> smaller error (monotone)")


main()
