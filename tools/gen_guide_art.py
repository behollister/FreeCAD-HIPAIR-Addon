# -*- coding: utf-8 -*-
# Regenerate the guide's design-cycle art (hipair/guide/art/*.png) from the
# shipped `filter` sample (#53).  The three images recreate — from the addon's
# OWN computation, not scans — the panels of figure 7.1 in Sacks & Joskowicz,
# The Configuration Space Method for Kinematic Design of Mechanisms, MIT
# Press, 2010 (section 7.1 "Kinematic Design Cycle"); the mechanism is the
# optical filter of the original HIPAIR paper (Joskowicz & Sacks,
# "Configuration space computation for mechanism design", Proc. IEEE ICRA
# 1994).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude Fable 5.
#
#   QT_QPA_PLATFORM=offscreen freecadcmd tools/gen_guide_art.py
#
#   design_cycle_schematic.svg — the design requirements as a stick sketch
#                                (driver / follower arm / filter disk /
#                                lens + rotation arrows), after fig. 7.1(a)
#   design_cycle_parts.svg     — the nominal design: the parts' actual
#                                boundaries, after fig. 7.1(b)
#   design_cycle_function.svg  — follower angle vs driver angle from the
#                                event simulation, after fig. 7.1(c)
#   design_cycle_cspace.svg    — the first pair's exact partition, after
#                                fig. 7.1(d)
#
# The panels are VECTOR art (QSvgGenerator; Brad 2026-07-10 — the PNGs
# scaled poorly in the docks): Qt's rich text rasterizes an SVG <img> at
# its intrinsic size with anti-aliasing, so each panel's intrinsic size ==
# the width the tour and Help display it at (DISPLAY px, 1:1, no
# rescaling), with strokes/labels tuned for that size.
#
# (The fig. references above orient developers only — per Brad (2026-07-09)
# the addon's USER-FACING text cites the sources but never names the book's
# figures, and the panels are always our own drawings, never reproductions.)

import math
import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from PySide import QtGui, QtCore, QtSvg

from hipair.shared import reader, examples
from hipair.importer import assembly
from hipair.cspace import cspace

ART_DIR = os.path.join(_HERE, "hipair", "guide", "art")

#: parts drawn in the schematic: name -> (label, label anchor offset in world)
EXAMPLE = "filter.hip"

GREY = QtGui.QColor("#cccccc")
WHITE = QtGui.QColor("white")
BLACK = QtGui.QColor("black")
LABEL = QtGui.QColor("#222222")

#: the panels' intrinsic (and displayed) pixel width — the tour and Help
#: show the SVGs at exactly this width so Qt rasterizes them 1:1
DISPLAY = 360


def _log(msg):
    FreeCAD.Console.PrintMessage(str(msg) + "\n")


def _sample_edge(e, narc=48):
    """Polyline sample of a reader edge dict (arc = CCW p0→h about center;
    p0 == p1 means a full circle)."""
    if e["kind"] == "line":
        return [e["p0"], e["p1"]]
    (x0, y0), (x1, y1) = e["p0"], e["p1"]
    (cx, cy), r = e["center"], e["radius"]
    a0 = math.atan2(y0 - cy, x0 - cx)
    a1 = math.atan2(y1 - cy, x1 - cx)
    if math.hypot(x1 - x0, y1 - y0) < 1e-9:            # full circle
        a1 = a0 + 2.0 * math.pi
    else:
        while a1 <= a0:                                # CCW from p0 to p1
            a1 += 2.0 * math.pi
    n = max(2, int(narc * (a1 - a0) / (2.0 * math.pi)) + 1)
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
             cy + r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def _part_polylines(part):
    """All boundary polylines of a part (every slice, every loop)."""
    out = []
    for sl in part["slices"]:
        for loop in sl["loops"]:
            pts = []
            for e in loop:
                seg = _sample_edge(e)
                if pts and math.hypot(seg[0][0] - pts[-1][0],
                                      seg[0][1] - pts[-1][1]) > 1e-6:
                    out.append(pts)
                    pts = []
                pts.extend(seg if not pts else seg[1:])
            if pts:
                out.append(pts)
    return out


class _Canvas:
    """A world-rect → vector-SVG painter with y up.  `w`/`h` are the SVG's
    intrinsic pixel size (== the docks' display size); pen widths are px
    and font sizes pt at that size."""

    def __init__(self, out, w, h, x0, x1, y0, y1, margin=16, bg=WHITE):
        self.gen = QtSvg.QSvgGenerator()
        self.gen.setFileName(out)
        self.gen.setSize(QtCore.QSize(w, h))
        self.gen.setViewBox(QtCore.QRect(0, 0, w, h))
        self.gen.setResolution(96)
        self.gen.setTitle("HIPAIR design-loop panel")
        self.gen.setDescription(
            "Drawn by tools/gen_guide_art.py from the shipped filter sample")
        self.p = QtGui.QPainter(self.gen)
        self.p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        self.p.fillRect(QtCore.QRect(0, 0, w, h), QtGui.QBrush(bg))
        m = margin
        sx = (w - 2.0 * m) / (x1 - x0)
        sy = (h - 2.0 * m) / (y1 - y0)
        self.s = min(sx, sy)
        self.x0, self.y1, self.m = x0, y1, m
        self.w, self.h = w, h
        self.out = out
        # world-space view window (for keeping labels on-canvas)
        self.win = (x0, x0 + w / self.s, y1 - h / self.s, y1)
        self._obstacles = []          # world points of drawn linework
        self._labels = []             # world rects of placed labels

    def pt(self, x, y):
        return QtCore.QPointF(self.m + (x - self.x0) * self.s,
                              self.m + (self.y1 - y) * self.s)

    def polyline(self, pts, color=BLACK, width=1.4):
        pen = QtGui.QPen(color)
        pen.setWidthF(width)
        self.p.setPen(pen)
        poly = QtGui.QPolygonF([self.pt(x, y) for x, y in pts])
        self.p.drawPolyline(poly)
        # densify long segments so the label placer's point test can't slip
        # a text box across the middle of a straight edge
        step = 6.0 / self.s
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            d = math.hypot(bx - ax, by - ay)
            n = max(1, int(d / step))
            self._obstacles.extend(
                (ax + (bx - ax) * i / n, ay + (by - ay) * i / n)
                for i in range(n + 1))

    def polygon(self, pts, color, obstacle=False):
        self.p.setPen(QtCore.Qt.NoPen)
        self.p.setBrush(QtGui.QBrush(color))
        self.p.drawPolygon(QtGui.QPolygonF([self.pt(x, y) for x, y in pts]))
        self.p.setBrush(QtCore.Qt.NoBrush)
        if obstacle:                      # arrowheads yes; region fills no
            self._obstacles.extend(pts)

    def text(self, x, y, s, color=LABEL, size=13, anchor="w"):
        f = self.p.font()
        f.setPointSizeF(size)
        self.p.setFont(f)
        self.p.setPen(QtGui.QPen(color))
        pt = self.pt(x, y)
        fm = QtGui.QFontMetrics(f)
        dx = -fm.horizontalAdvance(s) / 2.0 if anchor == "c" else (
            -fm.horizontalAdvance(s) if anchor == "e" else 0.0)
        self.p.drawText(QtCore.QPointF(pt.x() + dx, pt.y()), s)

    def label(self, x, y, s, prefer=(0.0, 0.0), size=13, color=LABEL):
        """Place `s` near world point (x, y), preferring the (dx, dy) offset,
        but sliding to the nearest spot where its text box overlaps neither
        the drawn linework, nor an already-placed label, nor the canvas
        edge — labels stay close to what they name without covering it."""
        f = self.p.font()
        f.setPointSizeF(size)
        fm = QtGui.QFontMetrics(f)
        tw = fm.horizontalAdvance(s) / self.s          # world text size
        th = fm.height() / self.s
        pad = th * 0.25

        def rect_at(cx, cy):
            return (cx - tw / 2 - pad, cx + tw / 2 + pad,
                    cy - th / 2 - pad, cy + th / 2 + pad)

        def free(r):
            rx0, rx1, ry0, ry1 = r
            wx0, wx1, wy0, wy1 = self.win
            if rx0 < wx0 or rx1 > wx1 or ry0 < wy0 or ry1 > wy1:
                return False
            for lx0, lx1, ly0, ly1 in self._labels:
                if rx0 < lx1 and rx1 > lx0 and ry0 < ly1 and ry1 > ly0:
                    return False
            for px, py in self._obstacles:
                if rx0 <= px <= rx1 and ry0 <= py <= ry1:
                    return False
            return True

        base = math.hypot(*prefer) or th * 1.2
        ux, uy = ((prefer[0] / base, prefer[1] / base)
                  if prefer != (0.0, 0.0) else (0.0, -1.0))
        dirs = [(ux, uy), (-uy, ux), (uy, -ux), (-ux, -uy),
                (0, 1), (0, -1), (1, 0), (-1, 0),
                (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)]
        cand = [(x + prefer[0], y + prefer[1])]
        for k in (1.0, 1.35, 1.8, 2.4, 3.1):
            for dx, dy in dirs:
                cand.append((x + dx * base * k, y + dy * base * k))
        best = cand[0]
        for cx, cy in cand:
            if free(rect_at(cx, cy)):
                best = (cx, cy)
                break
        if os.environ.get("ART_DEBUG"):
            r0 = rect_at(*cand[0])
            hits = [(round(px, 2), round(py, 2)) for px, py in self._obstacles
                    if r0[0] <= px <= r0[1] and r0[2] <= py <= r0[3]][:4]
            wx0, wx1, wy0, wy1 = self.win
            inwin = (r0[0] >= wx0 and r0[1] <= wx1
                     and r0[2] >= wy0 and r0[3] <= wy1)
            _log("label %-10r want=(%.1f,%.1f) got=(%.1f,%.1f) rect=%s "
                 "inwin=%s hits=%s"
                 % (s, cand[0][0], cand[0][1], best[0], best[1],
                    tuple(round(v, 1) for v in r0), inwin, hits))
        r = rect_at(*best)
        self._labels.append(r)
        self.p.setFont(f)
        self.p.setPen(QtGui.QPen(color))
        pt = self.pt(*best)
        self.p.drawText(QtCore.QPointF(pt.x() - fm.horizontalAdvance(s) / 2.0,
                                       pt.y() + fm.ascent() - fm.height() / 2.0),
                        s)

    def save(self):
        self.p.end()
        _log("wrote %s (%dx%d svg)" % (self.out, self.w, self.h))


def _model():
    files = examples.collect_files([])
    path = next((p for p in files if os.path.basename(p) == EXAMPLE), None)
    if path is None:
        raise RuntimeError("%s not found among the sample files" % EXAMPLE)
    return reader.model_for_file(path)


def _full_circles(part):
    """(center, radius) of every full-circle edge of a part."""
    out = []
    for sl in part["slices"]:
        for loop in sl["loops"]:
            for e in loop:
                if e["kind"] != "arc":
                    continue
                (x0, y0), (x1, y1) = e["p0"], e["p1"]
                if math.hypot(x1 - x0, y1 - y0) < 1e-9:
                    out.append((e["center"], e["radius"]))
    return out


def _circle_pts(cx, cy, r, a0=0.0, a1=2.0 * math.pi, n=64):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
             cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def _placer(part, u):
    """world = place(local) at configuration `u` — a rotate part turns by u
    about its local origin then sits at its world `origin`; a translate part
    slides u along its axis (the loops are stored in the part's LOCAL frame;
    Brad 2026-07-10 — the panels must show the NOMINAL world placement, as
    the built assembly does)."""
    ox, oy = part["origin"]
    if part["motion"] == "rotate":
        c, sn = math.cos(u), math.sin(u)

        def place(p):
            return (ox + p[0] * c - p[1] * sn, oy + p[0] * sn + p[1] * c)
    else:
        ax, ay = part.get("axis", (1.0, 0.0))

        def place(p):
            return (ox + p[0] + u * ax, oy + p[1] + u * ay)
    return place


def _rest_placers(model):
    """name -> world-placement fn at the file's rest configuration c0."""
    c0 = model.get("c0") or []
    out = {}
    for i, part in enumerate(model["parts"]):
        u = float(c0[i]) if i < len(c0) else 0.0
        out[part["name"]] = _placer(part, u)
    return out


def draw_schematic(model, out):
    """Fig. 7.1(a) equivalent: the design requirements as a stick sketch at
    the NOMINAL world placement — the driver's locking disk + pin about its
    real axis, the follower as an arm from its true pivot to the filter
    disk, the lens where it actually sits — every position and radius taken
    from the shipped sample placed at its rest configuration."""
    parts = {p["name"]: p for p in model["parts"]}
    place = _rest_placers(model)
    drv, fol, lens = parts["triple-cam"], parts["folllower1"], parts["lens"]
    pd, pf, pl = place["triple-cam"], place["folllower1"], place["lens"]

    # true feature geometry (local), then placed to world
    lens_c0, lens_r = _full_circles(lens)[0]
    circles = _full_circles(fol)
    ap_c0, ap_r = max(circles, key=lambda cr: cr[1])          # filter disk
    piv_c0 = min(circles, key=lambda cr: cr[1])[0]            # pivot hole
    # driver: hub (full circle at the axis), one pin, and the locking-disk
    # radius (the arc centered at the axis on the boundary loop)
    hub_r = max(r for (c, r) in _full_circles(drv)
                if math.hypot(c[0], c[1]) < 1e-6)
    pin_c0, pin_r = next((c, r) for (c, r) in _full_circles(drv)
                         if math.hypot(c[0], c[1]) > 1e-6)
    lock_r = max(e["radius"] for sl in drv["slices"] for lp in sl["loops"]
                 for e in lp if e["kind"] == "arc"
                 and math.hypot(e["center"][0], e["center"][1]) < 1e-6
                 and math.hypot(e["p1"][0] - e["p0"][0],
                                e["p1"][1] - e["p0"][1]) > 1e-9)

    drv_o = pd((0.0, 0.0))
    pin_c = pd(pin_c0)
    piv = pf(piv_c0)
    ap_c = pf(ap_c0)
    lens_c = pl(lens_c0)

    xs = [drv_o[0] - lock_r, drv_o[0] + lock_r, pin_c[0] - 8.0, piv[0],
          lens_c[0] - lens_r, lens_c[0] + lens_r,
          ap_c[0] - ap_r, ap_c[0] + ap_r]
    # reserve room under the driver for its rotation arrow + label
    ys = [drv_o[1] - lock_r - 9.0, drv_o[1] + lock_r, pin_c[1], piv[1],
          lens_c[1] - lens_r, lens_c[1] + lens_r,
          ap_c[1] - ap_r, ap_c[1] + ap_r]
    pad = 5.5
    cv = _Canvas(out, DISPLAY, DISPLAY, min(xs) - pad, max(xs) + pad,
                 min(ys) - pad, max(ys) + pad)

    def arrow_arc(cx, cy, r, a0, a1, head="end"):
        pts = _circle_pts(cx, cy, r, a0, a1, 32)
        cv.polyline(pts, width=1.8)
        # arrowhead at one end, tangent along the sweep ("end" = the a1 end
        # pointing counterclockwise; "start" = the a0 end pointing clockwise)
        if head == "end":
            a, (hx, hy) = a1, pts[-1]
            tx, ty = -math.sin(a), math.cos(a)
        else:
            a, (hx, hy) = a0, pts[0]
            tx, ty = math.sin(a), -math.cos(a)
        w = r * 0.34
        cv.polygon([(hx + tx * w, hy + ty * w),
                    (hx - tx * w * 0.4 + ty * w * 0.5,
                     hy - ty * w * 0.4 - tx * w * 0.5),
                    (hx - tx * w * 0.4 - ty * w * 0.5,
                     hy - ty * w * 0.4 + tx * w * 0.5)], BLACK,
                   obstacle=True)

    # driver: the locking disk + hub + the drive pin, about the real axis
    cv.polyline(_circle_pts(drv_o[0], drv_o[1], lock_r), width=2.0)
    cv.polyline(_circle_pts(drv_o[0], drv_o[1], hub_r), width=1.6)
    cv.polyline(_circle_pts(pin_c[0], pin_c[1], pin_r), width=2.0)
    arrow_arc(drv_o[0], drv_o[1], lock_r + 2.6,
              math.radians(215), math.radians(325))
    cv.label(drv_o[0], drv_o[1], "driver",
             prefer=(0.0, -(lock_r + 2.6) - 7.5))
    cv.label(pin_c[0], pin_c[1], "pin", prefer=(-5.0, -1.0), size=11)
    # follower: pivot dot, arm to the filter disk's EDGE (leaving the disk
    # interior clear for its label), filter disk, swing arrow
    # (the swing arrow sits on the ARM side of the pivot, away from the
    # driver, so it cannot read as part of the driver)
    cv.polyline(_circle_pts(piv[0], piv[1], 1.0), width=1.6)
    dx, dy = ap_c[0] - piv[0], ap_c[1] - piv[1]
    dlen = math.hypot(dx, dy) or 1.0
    edge = (ap_c[0] - dx / dlen * ap_r, ap_c[1] - dy / dlen * ap_r)
    cv.polyline([piv, edge], width=2.0)
    cv.polyline(_circle_pts(ap_c[0], ap_c[1], ap_r), width=2.0)
    # swing arrow on the lens side of the arm, clockwise — the direction
    # that carries the filter over the lens
    arrow_arc(piv[0], piv[1], 4.6, math.radians(-30), math.radians(80),
              head="start")
    mid = ((piv[0] + ap_c[0]) / 2.0, (piv[1] + ap_c[1]) / 2.0)
    cv.label(mid[0], mid[1], "follower", prefer=(6.0, 1.5))
    cv.label(ap_c[0], ap_c[1], "filter", prefer=(0.0, 2.0), size=12)
    # the lens, fixed
    cv.polyline(_circle_pts(lens_c[0], lens_c[1], lens_r), width=2.0)
    cv.label(lens_c[0], lens_c[1], "lens", prefer=(0.0, 0.0))
    cv.save()


def draw_parts(model, out):
    """Fig. 7.1(b) equivalent: the parts' actual boundaries at the NOMINAL
    world placement (each part's loops placed at the rest configuration —
    the follower locked on the driver's disk, slot away, the filter clear
    of the lens).  The three followers are identical shapes on one pivot
    (one per driver layer) — draw just the first to keep it readable."""
    parts = {p["name"]: p for p in model["parts"]}
    place = _rest_placers(model)
    shown = ("lens", "triple-cam", "folllower1")
    polys = {}
    for n in shown:
        pn = place[n]
        polys[n] = [[pn(pt) for pt in pl] for pl in _part_polylines(parts[n])]
    xs = [x for pls in polys.values() for pl in pls for x, _ in pl]
    ys = [y for pls in polys.values() for pl in pls for _, y in pl]
    pad = 3.4
    cv = _Canvas(out, DISPLAY, DISPLAY, min(xs) - pad, max(xs) + pad,
                 min(ys) - pad, max(ys) + pad)
    for pls in polys.values():
        for pl in pls:
            cv.polyline(pl, width=1.8)
    # labels sit clear of the outlines, near their items (world positions)
    drv_o = place["triple-cam"]((0.0, 0.0))
    cv.label(drv_o[0], drv_o[1], "driver", prefer=(-2.0, -8.5))
    circles = _full_circles(parts["folllower1"])
    piv = place["folllower1"](min(circles, key=lambda cr: cr[1])[0])
    cv.label(piv[0], piv[1], "follower", prefer=(7.0, -1.0))
    ap_c0, ap_r = max(circles, key=lambda cr: cr[1])
    ap = place["folllower1"](ap_c0)
    cv.label(ap[0], ap[1], "filter aperture", prefer=(0.0, 0.0), size=11.5)
    lens_edge = parts["lens"]["slices"][0]["loops"][0][0]
    lc = place["lens"](lens_edge["center"])
    cv.label(lc[0], lc[1], "lens", prefer=(0.0, 0.0))
    cv.save()


def _sim_rows(doc, res):
    """(driver, follower1) angle pairs from the flat sim trajectory."""
    traj = res.get("traj") or []
    names = res["parts"]                          # part NAMES, sim-state order
    stride = len(names) + 1                       # [t, x_part0, x_part1, …]
    rows = [traj[i:i + stride] for i in range(0, len(traj), stride)]
    ia = names.index("triple-cam")
    ib = names.index("folllower1")
    return [(r[1 + ia], r[1 + ib]) for r in rows if len(r) == stride]


def draw_function(pts, out):
    """Fig. 7.1(c) equivalent: follower angle vs driver angle."""
    cv = _Canvas(out, DISPLAY, 270, -math.pi, math.pi, -math.pi, math.pi)
    ax = QtGui.QColor("#808080")
    cv.polyline([(-math.pi, 0), (math.pi, 0)], color=ax, width=1.0)
    cv.polyline([(0, -math.pi), (0, math.pi)], color=ax, width=1.0)
    seg = []
    for i, (x, y) in enumerate(pts):
        if seg and (abs(x - seg[-1][0]) > math.pi
                    or abs(y - seg[-1][1]) > math.pi):
            if len(seg) > 1:
                cv.polyline(seg, width=2.6)
            seg = []
        seg.append((x, y))
    if len(seg) > 1:
        cv.polyline(seg, width=2.6)
    cv.label(math.pi, 0.0, "driver angle", prefer=(-1.4, -0.45), size=12)
    cv.label(0.0, math.pi, "follower angle", prefer=(1.7, -0.4), size=12)
    cv.save()


def draw_cspace(pr, out):
    """Fig. 7.1(d) equivalent: the pair's exact partition — white free
    regions and black contact chains on the blocked grey."""
    x0, x1, y0, y1 = pr["bbox"]
    cv = _Canvas(out, DISPLAY, DISPLAY, x0, x1, y0, y1, bg=GREY)
    for reg in pr["regions"]:
        for t in reg.get("triangles", []):
            cv.polygon(list(t), WHITE)
    for loop in pr.get("curves", []):
        if len(loop) > 1:
            cv.polyline(loop, width=1.5)
    cv.label(x1, y0, "driver angle", prefer=(-1.5, 0.5), size=12)
    cv.label(x0, y1, "follower angle", prefer=(1.8, -0.5), size=12)
    cv.save()


def main():
    if not os.path.isdir(ART_DIR):
        os.makedirs(ART_DIR)
    model = _model()
    app = QtGui.QApplication.instance() or QtGui.QApplication([])
    draw_schematic(model, os.path.join(ART_DIR,
                                       "design_cycle_schematic.svg"))
    draw_parts(model, os.path.join(ART_DIR, "design_cycle_parts.svg"))
    doc = FreeCAD.newDocument("GuideArt")
    try:
        assembly.build_assembly(model, doc=doc)
        doc.recompute()
        res = cspace.compute_document(doc)
        pts = _sim_rows(doc, res)
        if len(pts) < 2:
            raise RuntimeError("no simulation trajectory for %s" % EXAMPLE)
        draw_function(pts, os.path.join(ART_DIR,
                                        "design_cycle_function.svg"))
        draw_cspace(res["pairs"][0],
                    os.path.join(ART_DIR, "design_cycle_cspace.svg"))
    finally:
        FreeCAD.closeDocument(doc.Name)
    _log("gen_guide_art: OK")
    return 0


sys.exit(main())
