# -*- coding: utf-8 -*-
# Headless regression for hipair #47: a ROTATING part whose boundary includes an
# arc concentric with its rotation axis (a pin/lantern gear's hub circle) used to
# divide by zero in the rotate-arc contact core (cs.py rarp_endpoints ->
# circle_intersections, denominator 2*r1*d with d == 0).  The core now skips the
# degenerate parameterization, so the c-space computes instead of crashing.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort xhigh).
#
#   freecadcmd tools/concentric_arc_check.py

import math
import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD
import Part

from hipair.importer import seed
from hipair.cspace import cspace

FAILS = 0


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def check(ok, what):
    global FAILS
    _log("%s   %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS += 1


def _pin_wire(n, module):
    """A pin/lantern gear outline: a hub circle CONCENTRIC with the origin plus
    n pins.  Its OuterWire carries arcs of the hub circle centered on (0,0)."""
    rp = n * module / 2.0
    rpin = 0.9 * module
    solid = Part.makeCylinder(rp - 0.5 * rpin, 2.0)
    for k in range(n):
        a = 2.0 * math.pi * k / n
        solid = solid.fuse(Part.makeCylinder(
            rpin, 2.0, FreeCAD.Vector(rp * math.cos(a), rp * math.sin(a), 0.0)))
    solid = solid.removeSplitter()
    bottom = min([f for f in solid.Faces if abs(f.normalAt(0, 0).z) > 0.9],
                 key=lambda f: f.CenterOfMass.z)
    return bottom.OuterWire


def _build(doc, wire, origin, name, cfg=0.0):
    c = seed.create_part(doc, name, motion="rotate", origin=origin, config_val=cfg)
    sk = seed.create_sketch(doc, c, 0.0)
    for e in wire.OrderedEdges:
        cc = e.Curve
        if cc.TypeId == "Part::GeomLine":
            sk.addGeometry(Part.LineSegment(e.Vertexes[0].Point,
                                            e.Vertexes[-1].Point), False)
        elif cc.TypeId == "Part::GeomCircle":
            if abs((e.LastParameter - e.FirstParameter) - 2 * math.pi) < 1e-6:
                sk.addGeometry(Part.Circle(cc.Center, cc.Axis, cc.Radius), False)
            else:
                sk.addGeometry(Part.ArcOfCircle(cc, e.FirstParameter,
                                                e.LastParameter), False)
        else:
            sk.addGeometry(cc, False)
    for p in ("HipairLoopSizes", "HipairEdgeIdx", "HipairEdgeIn"):
        if p not in sk.PropertiesList:
            sk.addProperty("App::PropertyIntegerList", p, "hipair", "")
    doc.recompute()
    seed.extrude_slice(doc, c, sk, 0.0, 2.0)
    return c


def main():
    n, module = 8, 3.0
    rp = n * module / 2.0
    cd = 2.0 * rp
    doc = FreeCAD.newDocument("ConcentricArc47")
    try:
        seed.new_assembly(doc)
        _build(doc, _pin_wire(n, module), (0.0, 0.0), "pinA")
        _build(doc, _pin_wire(n, module), (cd, 0.0), "pinB", math.pi / n)
        seed.add_pair(doc, 0, 1, 0.05)
        doc.recompute()
        crashed = False
        try:
            res = cspace.compute_document(doc, validate=False)
        except ZeroDivisionError:
            crashed = True
        check(not crashed,
              "pin-gear pair (concentric hub arcs) computes without a "
              "ZeroDivisionError")
        if not crashed:
            check(len(res["pairs"]) == 1, "one c-space pair computed")
    finally:
        FreeCAD.closeDocument(doc.Name)

    _log("\n%s — %d failure(s)" % ("OK" if FAILS == 0 else "FAILURES", FAILS))
    return 1 if FAILS else 0


sys.exit(main())
