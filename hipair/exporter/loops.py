# -*- coding: utf-8 -*-
# hipair/exporter/loops.py — rebuild the hipair loop bookkeeping from the live
# sketch geometry (#28).  (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (claude-fable-5).
#
# The importer stamps each slice sketch with HipairLoopSizes / HipairEdgeIdx /
# HipairEdgeIn (+ the HipairCircleSeams / HipairArcCircles parity caches) — all
# POSITIONAL over sketch.Geometry.  Editing the sketch in Sketcher (adding,
# deleting, or replacing edges) permutes that list, so the stored bookkeeping
# mis-slices the loops: replacing an arc with a line keeps the geometry COUNT
# equal, slides the full circle into the wrong loop, and leaves the new line as
# a bogus singleton "loop" (Brad's 3arc case).  This module re-derives the
# structure from the geometry itself:
#
#   * chain line/arc edges into closed loops by endpoint proximity at the
#     importer's own weld tolerance (assembly._weld_loops uses 1e-4; source
#     .hip files legitimately carry gaps up to that);
#   * each full circle is a loop of its own;
#   * loops are ordered OUTER first (largest enclosing polygon), holes after —
#     the hipair format's convention (reader.py: loops[0] is the outer
#     boundary);
#   * the per-edge `in` flag is derived from the MATERIAL SIDE, mirroring the
#     core's Feature.set_normals (cs.C:350): for a line, in=1 means the
#     outward normal is t->h rotated -90 deg (material on the left); for an
#     arc/circle, in=1 means the material is inside the circle (convex
#     boundary; a hole circle gets in=0).  Verified empirically against every
#     edge of all 25 ex/*.hip (2007/2008; the one mismatch is a known
#     self-inconsistent flag in intermittent.hip);
#   * the per-edge index is renumbered sequentially — the core's read_feature
#     (system.C:972) discards it (and sa/ea), so it is cosmetic;
#   * Sketcher constraints reference geometry indices, so the geometry list is
#     NEVER reordered.  Instead the emission order is stored in a new
#     HipairLoopOrder property (geometry indices, grouped per HipairLoopSizes);
#     the exporter and validator slice loops through it (identity when the
#     property is absent — pristine imports are untouched);
#   * the HipairCircleSeams / HipairArcCircles parity caches are DROPPED on a
#     rebuild: they are keyed by (stale) geometry indices and only exist to
#     reproduce an unedited import byte-for-byte — a structurally edited
#     sketch is no longer parity material.

import math

import FreeCAD

# The importer's weld tolerance (assembly._weld_loops): what the hipair format
# itself tolerates as "the same point".  validate._CLOSE_TOL matches it.
WELD_TOL = 1e-4

_SUPPORTED = ("Part::GeomLineSegment", "Part::GeomArcOfCircle",
              "Part::GeomCircle")


def _is_construction(sketch, i, geom):
    """Mirror validate._is_construction across FreeCAD versions."""
    try:
        return bool(sketch.getConstruction(i))
    except Exception:
        pass
    return bool(getattr(geom, "Construction", False))


_sampling = None


def _samp():
    """Lazily import the curve-sampling service (#39)."""
    global _sampling
    if _sampling is None:
        try:
            from . import sampling as s
        except Exception:                        # pragma: no cover - dev fallback
            import sampling as s
        _sampling = s
    return _sampling


def _sample_poly(g, n=24):
    """A polyline (x, y) for a non-native curve, for loop ranking / material
    tests (a modest fixed density is enough here — the EXPORT tolerance is
    applied separately in exporter._feature_from_geom)."""
    try:
        return [(p.x, p.y) for p in g.toShape().discretize(Number=int(n) + 1)]
    except Exception:
        t, h = _endpoints(g)
        return [t, h]


def _kind(g):
    if g.TypeId == "Part::GeomLineSegment":
        return "line"
    if g.TypeId == "Part::GeomArcOfCircle":
        return "arc"
    if g.TypeId == "Part::GeomCircle":
        # ArcOfCircle also reports a Circle attribute; a FULL circle has no
        # StartPoint of its own
        return "circle" if not hasattr(g, "StartPoint") else "arc"
    if _samp().is_sampleable(g):                  # Bezier/BSpline/... -> sampled (#39)
        return "curve"
    return None


def _endpoints(g):
    """World-CCW (t, h) of a line/arc — mirrors exporter._feature_from_geom:
    a sketcher arc with a -z axis runs EndPoint -> StartPoint world-CCW."""
    t, h = g.StartPoint, g.EndPoint
    if _kind(g) == "arc":
        circ = g.Circle if hasattr(g, "Circle") else g
        if circ.Axis.z < 0.0:
            t, h = h, t
    return (t.x, t.y), (h.x, h.y)


def loop_order(sketch, ngeoms):
    """The loop emission order: geometry indices grouped per HipairLoopSizes.
    Identity when HipairLoopOrder is absent or inconsistent (pristine imports
    have no order property — their geometry list IS the loop order)."""
    if "HipairLoopOrder" in sketch.PropertiesList:
        order = [int(v) for v in sketch.HipairLoopOrder]
        if sorted(order) == list(range(ngeoms)):
            return order
    return list(range(ngeoms))


def _slices_ok(sketch, geoms, sizes, order):
    """Do the stored sizes (sliced through `order`) describe sane, closed
    loops of the CURRENT geometry?"""
    if sum(sizes) != len(geoms):
        return False
    k = 0
    for sz in sizes:
        idxs = order[k:k + sz]
        k += sz
        kinds = [_kind(geoms[gi]) for gi in idxs]
        if "circle" in kinds:
            if len(idxs) != 1:
                return False                      # circle must be alone
            continue
        # every endpoint must pair with exactly one other within the weld tol
        pts = []
        for gi in idxs:
            t, h = _endpoints(geoms[gi])
            pts.append(t)
            pts.append(h)
        used = [False] * len(pts)
        for a in range(len(pts)):
            if used[a]:
                continue
            hit = False
            for b in range(a + 1, len(pts)):
                if used[b]:
                    continue
                if (abs(pts[a][0] - pts[b][0]) <= WELD_TOL
                        and abs(pts[a][1] - pts[b][1]) <= WELD_TOL):
                    used[a] = used[b] = True
                    hit = True
                    break
            if not hit:
                return False
    return True


def is_stale(sketch):
    """True when the stored bookkeeping no longer describes the live geometry
    AND a rebuild could fix it (all geometry supported, non-construction).
    Unsupported/construction geometry is validation's business, not ours —
    and an EMPTY sketch is invalid, not rebuildable (rebuilding it to zero
    loops would mask the error the validator must report)."""
    geoms = sketch.Geometry
    if not geoms:
        return False
    for i, g in enumerate(geoms):
        if _kind(g) is None or _is_construction(sketch, i, g):
            return False
    for p in ("HipairLoopSizes", "HipairEdgeIdx", "HipairEdgeIn"):
        if p not in sketch.PropertiesList:
            return False                          # not an importer sketch
    sizes = list(sketch.HipairLoopSizes)
    order = loop_order(sketch, len(geoms))
    if len(order) != len(geoms):
        return True
    return not _slices_ok(sketch, geoms, sizes, order)


# ── rebuild ───────────────────────────────────────────────────────────────────

def _chain(geoms, idxs):
    """Chain line/arc geometry indices into loops by endpoint proximity.
    Returns a list of loops, each a list of (gi, flipped) in traversal order.
    An unclosable chain still becomes a loop (validation reports the gap)."""
    loops = []
    unused = list(idxs)
    while unused:
        gi = unused.pop(0)
        loop = [(gi, False)]
        t0, cur = _endpoints(geoms[gi])
        guard = len(unused) + 1
        while guard > 0:
            guard -= 1
            # closed?
            if (abs(cur[0] - t0[0]) <= WELD_TOL
                    and abs(cur[1] - t0[1]) <= WELD_TOL and len(loop) > 1):
                break
            best = None
            for j, gj in enumerate(unused):
                t, h = _endpoints(geoms[gj])
                dt = math.hypot(t[0] - cur[0], t[1] - cur[1])
                dh = math.hypot(h[0] - cur[0], h[1] - cur[1])
                if dt <= WELD_TOL and (best is None or dt < best[0]):
                    best = (dt, j, False, h)
                if dh <= WELD_TOL and (best is None or dh < best[0]):
                    best = (dh, j, True, t)
            if best is None:
                break                             # open chain — leave as-is
            _, j, flipped, nxt = best
            loop.append((unused.pop(j), flipped))
            cur = nxt
        loops.append(loop)
    return loops


def _discretize(geoms, loop, n=24):
    """Polygon (point list) of a chained loop, arcs sampled world-CCW."""
    pts = []
    for gi, flipped in loop:
        g = geoms[gi]
        k = _kind(g)
        if k == "line":
            t, h = _endpoints(g)
            seg = [t, h]
        elif k == "circle":
            c, r = (g.Center.x, g.Center.y), g.Radius
            seg = [(c[0] + r * math.cos(2 * math.pi * i / n),
                    c[1] + r * math.sin(2 * math.pi * i / n))
                   for i in range(n + 1)]
        elif k == "arc":
            (tx, ty), (hx, hy) = _endpoints(g)
            circ = g.Circle if hasattr(g, "Circle") else g
            c, r = (circ.Center.x, circ.Center.y), circ.Radius
            a0 = math.atan2(ty - c[1], tx - c[0])
            a1 = math.atan2(hy - c[1], hx - c[0])
            while a1 <= a0:
                a1 += 2 * math.pi
            seg = [(c[0] + r * math.cos(a0 + (a1 - a0) * i / n),
                    c[1] + r * math.sin(a0 + (a1 - a0) * i / n))
                   for i in range(n + 1)]
        else:                                    # non-native curve (#39)
            seg = _sample_poly(g, n)
        if flipped:
            seg = list(reversed(seg))
        pts.extend(seg[:-1])
    return pts


def _pip(poly, x, y):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xin > x:
                inside = not inside
    return inside


def _derive_in(geoms, gi, in_material, eps):
    """The in flag by the material-side rule (Feature.set_normals): probe the
    edge midpoint ± the in=1 candidate's outward normal."""
    g = geoms[gi]
    k = _kind(g)
    if k == "line":
        (tx, ty), (hx, hy) = _endpoints(g)
        mx, my = 0.5 * (tx + hx), 0.5 * (ty + hy)
        dl = math.hypot(hx - tx, hy - ty) or 1.0
        nx, ny = (hy - ty) / dl, (tx - hx) / dl   # in=1: t->h rotated -90°
    elif k == "curve":                            # non-native curve (#39)
        poly = _sample_poly(g)
        m = len(poly) // 2
        mx, my = poly[m]
        ax, ay = poly[max(0, m - 1)]
        bx, by = poly[min(len(poly) - 1, m + 1)]
        dl = math.hypot(bx - ax, by - ay) or 1.0
        nx, ny = (by - ay) / dl, (ax - bx) / dl   # tangent rotated -90° (line rule)
    else:
        circ = g.Circle if hasattr(g, "Circle") else g
        c, r = (circ.Center.x, circ.Center.y), circ.Radius
        if k == "circle":
            mx, my = c[0] + r, c[1]
        else:
            (tx, ty), (hx, hy) = _endpoints(g)
            a0 = math.atan2(ty - c[1], tx - c[0])
            a1 = math.atan2(hy - c[1], hx - c[0])
            while a1 <= a0:
                a1 += 2 * math.pi
            am = 0.5 * (a0 + a1)
            mx, my = c[0] + r * math.cos(am), c[1] + r * math.sin(am)
        dl = math.hypot(mx - c[0], my - c[1]) or 1.0
        nx, ny = (mx - c[0]) / dl, (my - c[1]) / dl  # in=1: radial outward
    for e in (eps, 10.0 * eps):
        out_ok = not in_material(mx + e * nx, my + e * ny)
        in_ok = in_material(mx - e * nx, my - e * ny)
        if out_ok and in_ok:
            return True
        if not out_ok and not in_ok:
            return False
    return out_ok                                  # tangent-ish: outward wins


def rebuild(sketch):
    """Re-derive HipairLoopSizes / HipairEdgeIdx / HipairEdgeIn (+ the
    HipairLoopOrder emission order) from the live geometry and write them back
    to the sketch, translating Sketcher edits into the model document's hipair
    data (#28).  Drops the parity caches.  Returns True on success."""
    geoms = sketch.Geometry
    for i, g in enumerate(geoms):
        if _kind(g) is None or _is_construction(sketch, i, g):
            return False
    circles = [i for i, g in enumerate(geoms) if _kind(g) == "circle"]
    others = [i for i, g in enumerate(geoms) if _kind(g) != "circle"]

    loops = _chain(geoms, others)
    loops += [[(ci, False)] for ci in circles]

    # outer boundary first (hipair convention: loops[0] is the outer), by
    # descending polygon area — then the material test is outer minus holes.
    polys = [_discretize(geoms, lp) for lp in loops]

    def area(poly):
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return 0.5 * s

    ranked = sorted(range(len(loops)), key=lambda i: -abs(area(polys[i])))
    loops = [loops[i] for i in ranked]
    polys = [polys[i] for i in ranked]

    def in_material(x, y):
        if not polys or not _pip(polys[0], x, y):
            return False
        for hp in polys[1:]:
            if _pip(hp, x, y):
                return False
        return True

    xs = [p[0] for p in polys[0]] if polys else [0.0]
    ys = [p[1] for p in polys[0]] if polys else [0.0]
    eps = 1e-4 * max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)

    sizes = [len(lp) for lp in loops]
    order = [gi for lp in loops for gi, _f in lp]
    n = len(geoms)
    idxs = [0] * n
    ins = [0] * n
    for j, gi in enumerate(order):
        idxs[gi] = j                               # cosmetic (core discards it)
        ins[gi] = 1 if _derive_in(geoms, gi, in_material, eps) else 0

    sketch.HipairLoopSizes = sizes
    sketch.HipairEdgeIdx = idxs
    sketch.HipairEdgeIn = ins
    if "HipairLoopOrder" not in sketch.PropertiesList:
        sketch.addProperty("App::PropertyIntegerList", "HipairLoopOrder",
                           "hipair",
                           "loop emission order over the geometry indices "
                           "(grouped per HipairLoopSizes); written by the "
                           "bookkeeping rebuild")
    sketch.HipairLoopOrder = order
    # stale parity caches: keyed by old geometry indices, only meaningful for
    # an unedited import
    for prop in ("HipairCircleSeams", "HipairArcCircles"):
        if prop in sketch.PropertiesList:
            setattr(sketch, prop, "{}")
    FreeCAD.Console.PrintMessage(
        "hipair: rebuilt loop bookkeeping of sketch '%s' (%d loop(s): %s)\n"
        % (sketch.Name, len(sizes), sizes))
    return True


def rebuild_if_stale(sketch):
    """Rebuild the sketch's bookkeeping when the stored data no longer
    describes the live geometry.  Pristine imports are left untouched (their
    stored structure still chains closed, so is_stale is False and the
    byte-parity caches survive)."""
    if is_stale(sketch):
        return rebuild(sketch)
    return False


def rebuild_document(doc):
    """rebuild_if_stale over every hipair slice sketch in the document.
    Called by the exporter before validation, so Sketcher edits are folded
    into the embedded hipair data ahead of the checks (#28)."""
    changed = []
    for obj in doc.Objects:
        if obj.TypeId != "Sketcher::SketchObject":
            continue
        if "HipairLoopSizes" not in obj.PropertiesList:
            continue
        try:
            if rebuild_if_stale(obj):
                changed.append(obj.Name)
        except Exception as e:                     # never break the export
            FreeCAD.Console.PrintWarning(
                "hipair: bookkeeping rebuild failed for '%s': %s\n"
                % (obj.Name, e))
    return changed
