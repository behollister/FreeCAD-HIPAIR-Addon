# -*- coding: utf-8 -*-
# FreeCAD -> hipair round-trip exporter (importer issue #3 / hipair issue #36).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (Fable 5).
#
# Writes a hipair configuration-space input file back out of a FreeCAD document
# that was built by assembly.build_assembly(). The GEOMETRY comes from the live
# document — sketch edges, extrusion heights, part placements — so edits made in
# FreeCAD flow into the export; the data a hipair file needs that geometry cannot
# express (contact pairs, header fields, motion records, per-feature idx/in
# flags, raw colors, the trailing bbox block) comes from the "hipair" properties
# the importer embeds on the objects (see assembly.py):
#
#   HipairModel root : HipairType/Version/NLinkages/NFPairs, HipairPairs,
#                      HipairMotions, HipairFloat2, HipairBBox, HipairTail,
#                      HipairParts (container names in file order)
#   part solid       : HipairName, HipairMotion/Origin/Axis (DOF),
#                      HipairMotionCode, HipairPars, HipairColor, HipairSlices,
#                      HipairSkippedSlices (degenerate, kept verbatim)
#   slice sketch     : HipairLoopSizes, HipairEdgeIdx, HipairEdgeIn,
#                      HipairCircleSeams, HipairArcCircles
#
# The export is NORMALIZED relative to the source file: the importer bakes the
# per-part rotation th (pars[3]) and the offset replication into the geometry,
# so the export emits th = 0 and every boundary as one group with a single 0.0
# offset. reader.parse_model() of the export therefore yields the same model as
# parse_model() of the original — which is the round-trip parity standard
# (structural compare, NOT a text diff: '#' comments are legal for js_v2 and
# this importer but not for the original C++ parser).
#
# Each part's CONFIG is derived from its container's live Placement (inverse of
# assembly._rest_placement), so moving a part in FreeCAD moves its c0 in the
# export.

import json
import math
import re

import FreeCAD

_EPS = 1e-7
_TWO_PI = 2.0 * math.pi
_NATIVE_TYPES = ("Part::GeomLineSegment", "Part::GeomArcOfCircle",
                 "Part::GeomCircle")
_sampling = None            # curve-sampler module, bound lazily by export_text (#39)


class ExportError(Exception):
    pass


def _fmt(v):
    """One numeric token. Floats use repr (shortest exact round-trip); integral
    values that arrived as ints stay ints (pair indices, colors, counts)."""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    return repr(float(v))


def _find_root(doc):
    roots = [o for o in doc.Objects if "HipairPairs" in o.PropertiesList]
    if not roots:
        raise ExportError("document has no HipairModel root object — was it "
                          "imported by the hipair importer (with the embedded "
                          "hipair model data)?")
    if len(roots) > 1:
        FreeCAD.Console.PrintWarning(
            "hipair export: %d HipairModel roots, using '%s'\n"
            % (len(roots), roots[0].Name))
    return roots[0]


def _find_solid(container):
    for o in container.Group:
        if "HipairSlices" in o.PropertiesList:
            return o
    raise ExportError("part container '%s' has no solid with hipair slice data"
                      % container.Name)


def _config_of(container, solid):
    """Invert assembly._rest_placement(): read the part's current config off its
    live Placement. rotate -> signed rotation angle about +z; translate ->
    displacement from the DOF origin projected on the DOF axis."""
    pl = container.Placement
    if solid.HipairMotion == "rotate":
        rot = pl.Rotation
        # Rotation.Angle is SIGNED (a -0.24 rad placement reads back as
        # Angle=-0.24, Axis=+z), and an equivalent flipped-axis form also occurs
        if abs(rot.Angle) < _EPS:
            return 0.0
        return rot.Angle if rot.Axis.z >= 0.0 else -rot.Angle
    o, a = solid.HipairOrigin, solid.HipairAxis
    return (pl.Base.x - o.x) * a.x + (pl.Base.y - o.y) * a.y


def set_config(container, solid, value):
    """Forward of _config_of (mirrors assembly._rest_placement): set the part's
    live Placement so _config_of(container, solid) reads back `value`, driven
    from the solid's DOF (HipairMotion/Origin/Axis).  rotate -> rotate `value`
    rad about +z at the origin; translate -> displace `value` along the DOF axis
    from the origin.  Used to drive the 3D parts from a dragged c-space point
    (#21).  Scope: the single-DOF rotate/translate parts the current hipair
    format supports."""
    o, a = solid.HipairOrigin, solid.HipairAxis
    if solid.HipairMotion == "rotate":
        base = FreeCAD.Vector(o.x, o.y, 0.0)
        rot = FreeCAD.Rotation(FreeCAD.Vector(0, 0, 1), math.degrees(value))
    else:
        base = FreeCAD.Vector(o.x + value * a.x, o.y + value * a.y, 0.0)
        rot = FreeCAD.Rotation()
    container.Placement = FreeCAD.Placement(base, rot)


def label_name(container, solid):
    """The part's name as the user sees it: the container's live Label, unless
    the Label is just FreeCAD's duplicate-label uniquification of the original
    hipair name (name -> name001, follower1 -> follower002 — FreeCAD strips
    trailing digits before appending its counter), in which case the embedded
    HipairName wins. A deliberate user rename that only changes trailing digits
    is indistinguishable from the mangle and comes back as the original.
    part_name() turns this into the token the export writes."""
    label = container.Label
    if "HipairName" not in solid.PropertiesList or not solid.HipairName:
        return label
    orig = solid.HipairName
    if label == orig or label.rstrip("0123456789") == orig.rstrip("0123456789"):
        return orig
    return label


_NOT_IN_TOKEN = re.compile(r"[\s#]+")


def part_name(container, solid):
    """The part-name token the export writes (#81).  A hipair part name is ONE
    whitespace-delimited token, and the js_v2 and importer readers start a
    comment at '#'.  A Label such as 'Driver Gear 3' (a rename, or a name typed
    into Add HIPAIR Part) would otherwise be read back as the name 'Driver'
    followed by 'Gear' and '3' where the slice count and color belong, and the
    file could not be read.  Each run of whitespace or '#' becomes one '_'
    ('Driver Gear 3' -> 'Driver_Gear_3'); a name with nothing left falls back
    to the container's object Name, which is always one token.  Export
    Validate warns when the written name differs from label_name()."""
    token = _NOT_IN_TOKEN.sub("_", label_name(container, solid).strip())
    return token or container.Name


def _geom_kind(g):
    t = g.TypeId
    if t == "Part::GeomLineSegment":
        return "line"
    if t == "Part::GeomArcOfCircle":
        return "arc"
    if t == "Part::GeomCircle":
        return "circle"
    raise ExportError("unsupported sketch geometry %s (hipair parts are lines, "
                      "arcs and circles only)" % t)


def _native_feature(g, idx, in_, seam, raw_circle=None):
    """One hipair feature record from a NATIVE (line/arc/circle) sketch geometry:
    idx circle t.x t.y h.x h.y in [o.x o.y r sa ea]."""
    kind = _geom_kind(g)
    if kind == "line":
        t, h = g.StartPoint, g.EndPoint
        return [idx, 0, t.x, t.y, h.x, h.y, in_], "line"
    if kind == "arc":
        t, h = g.StartPoint, g.EndPoint
        circ = g.Circle if hasattr(g, "Circle") else g
        c, r = circ.Center, circ.Radius
        if circ.Axis.z < 0.0:
            # sketcher arcs are CCW about their own axis; a -z axis means the
            # world-CCW arc runs EndPoint -> StartPoint (not produced by the
            # importer, but a user-drawn arc can be)
            t, h = h, t
        cx, cy, rr = c.x, c.y, r
        if raw_circle is not None:
            # Some source files declare arcs whose endpoints are NOT on the
            # stored circle (up to ~1e-2); the importer had to build the arc on
            # the bisector-projected circle instead (see assembly.py). If the
            # live arc is still EXACTLY that projection of the raw circle, the
            # arc is unedited — emit the file's raw center/radius for parity.
            # Any user edit breaks the equality and the live values win.
            (rcx, rcy), rr0 = raw_circle
            mx, my = 0.5 * (t.x + h.x), 0.5 * (t.y + h.y)
            dx, dy = h.x - t.x, h.y - t.y
            dl = math.hypot(dx, dy)
            if dl > _EPS:
                nx, ny = -dy / dl, dx / dl
                tb = (rcx - mx) * nx + (rcy - my) * ny
                pcx, pcy = mx + tb * nx, my + tb * ny
                pr = math.hypot(t.x - pcx, t.y - pcy)
                tolr = 1e-7 * max(1.0, pr)
                if (abs(pcx - cx) <= tolr and abs(pcy - cy) <= tolr
                        and abs(pr - rr) <= tolr):
                    cx, cy, rr = rcx, rcy, rr0
        sa = math.atan2(t.y - cy, t.x - cx)
        ea = math.atan2(h.y - cy, h.x - cx)
        return [idx, 1, t.x, t.y, h.x, h.y, in_, cx, cy, rr, sa, ea], "arc"
    # full circle: no endpoints on the geometry — take the seam point (t == h)
    # the importer stored, re-projected onto the (possibly edited) circle
    c, r = g.Center, g.Radius
    if seam is not None:
        sx, sy = seam[0]
        vx, vy = sx - c.x, sy - c.y
        d = math.hypot(vx, vy)
        if d > _EPS and abs(d - r) > 1e-6:
            sx, sy = c.x + r * vx / d, c.y + r * vy / d   # circle was edited
        elif d <= _EPS:
            sx, sy = c.x + r, c.y
    else:
        sx, sy = c.x + r, c.y
    return [idx, 1, sx, sy, sx, sy, in_, c.x, c.y, r, -math.pi, math.pi], "circle"


def _feature_from_geom(g, idx, in_, seam, raw_circle=None, sampler=None):
    """One or more (record, kind) tuples from a live sketch geometry.

    Native line/arc/circle -> exactly one record, exact geometry (unchanged).
    Any other bounded curve (Bezier/BSpline/involute flank/...) -> a run of
    `line` records sampling the curve at a chordal-deflection tolerance (#39
    phase 1). `sampler` is (enabled, tolerance, max_segments) or None."""
    if g.TypeId in _NATIVE_TYPES:
        return [_native_feature(g, idx, in_, seam, raw_circle)]
    if sampler and sampler[0] and _sampling is not None and _sampling.is_sampleable(g):
        _tol, _cap = sampler[1], sampler[2]
        pts = _sampling.points(g, _tol, _cap)
        return [([idx, 0, a[0], a[1], b[0], b[1], in_], "line")
                for a, b in zip(pts, pts[1:])]
    raise ExportError(
        "unsupported sketch geometry %s (hipair parts are lines, arcs and circles;"
        " enable HipairSampleCurves to export other curves as sampled line "
        "segments)" % g.TypeId)


def _feature_from_raw(edge):
    """One feature record from a verbatim (degenerate-slice) edge dict."""
    idx, in_ = int(edge.get("idx", 0)), 1 if edge.get("in_") else 0
    t, h = edge["p0"], edge["p1"]
    if edge["kind"] == "line":
        return [idx, 0, t[0], t[1], h[0], h[1], in_], "line"
    c, r = edge["center"], edge["radius"]
    if math.hypot(h[0] - t[0], h[1] - t[1]) < _EPS:
        return [idx, 1, t[0], t[1], h[0], h[1], in_, c[0], c[1], r,
                -math.pi, math.pi], "circle"
    sa = math.atan2(t[1] - c[1], t[0] - c[0])
    ea = math.atan2(h[1] - c[1], h[0] - c[0])
    return [idx, 1, t[0], t[1], h[0], h[1], in_, c[0], c[1], r, sa, ea], "arc"


#: only weld shared vertices that already coincide to within this (well below
#: any real edge length, so non-adjacent endpoints are never pulled together;
#: well below the round-trip parity tolerance, so the corpus is undisturbed)
_WELD_EPS = 1e-9


def _weld_loop(feats):
    """Snap consecutive edges of a CLOSED loop to bit-EXACT shared endpoints:
    where an edge's head already coincides with the next edge's tail (to within
    `_WELD_EPS`), set the head equal to that tail.  Live sketch geometry carries
    ~1e-16 float noise, so a shared vertex read from two adjacent edges' endpoints
    differs by a hair; the EXACT c-space arrangement (no tolerance) then sees an
    open loop and forms no regions.  A 180-degree arc pair (a circle drawn as two
    half-arcs) is the classic trigger.  Only near-coincident endpoints are
    touched, so genuinely distinct endpoints (or a non-sequential emission order)
    are left exactly as-is.  (#57)"""
    n = len(feats)
    if n < 2:
        return
    for i in range(n):
        rec = feats[i][0]
        nxt = feats[(i + 1) % n][0]
        if (abs(rec[4] - nxt[2]) < _WELD_EPS
                and abs(rec[5] - nxt[3]) < _WELD_EPS):
            rec[4], rec[5] = nxt[2], nxt[3]    # head <- next tail (record[2..5])


def _emit_loops(out, loops):
    """Emit one slice's boundaries. Each loop -> one boundary of ONE group with a
    single 0.0 offset (the importer expanded the source file's offsets into real
    geometry, so none remain). loops = [(loop_comment, [(record, kind), ...])]."""
    for li, (loop_comment, feats) in enumerate(loops):
        _weld_loop(feats)                      # bit-exact shared vertices (#57)
        role = "outer boundary" if li == 0 else "hole"
        out.append("#   boundary %d (%s): %s" % (li, role, loop_comment))
        out.append("1        # 1 segment group (offsets were expanded on import)")
        out.append("%d        # segments in this boundary" % len(feats))
        for rec, kind in feats:
            if kind == "line":
                out.append("# line: t -> h, in=%s" % rec[6])
            elif kind == "arc":
                out.append("# arc: CCW t -> h about o, radius r, in=%s" % rec[6])
            else:
                out.append("# full circle (t == h is the seam point), in=%s" % rec[6])
            out.append(" ".join(_fmt(v) for v in rec))
        out.append("1 0.0    # 1 offset, 0.0 (no replication)")


def export_text(doc, validate=True):
    """Serialize `doc` (an assembly built by the hipair importer) to hipair
    input-file text, with comments mapping every block back to the FreeCAD
    object it came from.

    Validation (importer #4 / hipair #37) runs first by default: findings with
    severity "error" mean the document no longer translates to hipair — the
    export refuses with the full report; warnings are annotated into the file
    header. Pass validate=False to skip (e.g. when the caller already ran it)."""
    global _sampling
    try:
        from . import loops as _loops, sampling as _samp
    except Exception:                            # pragma: no cover - dev fallback
        import loops as _loops
        import sampling as _samp
    _sampling = _samp
    # Fold Sketcher edits into the embedded hipair data FIRST (#28): rebuild
    # any slice sketch whose loop bookkeeping no longer describes the live
    # geometry (edges added/removed/replaced), so validation and the emission
    # below see the re-derived structure.  Pristine imports are untouched.
    _loops.rebuild_document(doc)

    warnings = []
    if validate:
        try:
            from . import validate as _validate
        except Exception:                        # pragma: no cover - dev fallback
            import validate as _validate
        findings = _validate.validate_document(doc)
        errors = [f for f in findings if f["severity"] == "error"]
        if errors:
            raise ExportError(
                "document does not validate for hipair export (%d error(s)):\n%s"
                % (len(errors),
                   _validate.format_report(findings, doc.Label or doc.Name)))
        warnings = [f for f in findings if f["severity"] == "warning"]

    root = _find_root(doc)
    sampler = (_sampling.enabled(root), _sampling.tolerance(root),
               _sampling.max_segments(root))
    pairs = json.loads(root.HipairPairs)
    motions = json.loads(root.HipairMotions)
    part_names = list(root.HipairParts)
    if any(n == "" for n in part_names):
        raise ExportError("a part failed to build at import time — the document "
                          "does not contain the whole model")
    containers = []
    for n in part_names:
        obj = doc.getObject(n)
        if obj is None:
            raise ExportError("part container '%s' is missing from the document" % n)
        containers.append(obj)

    out = []
    out.append("# hipair configuration-space input — exported from FreeCAD")
    out.append("# document '%s' by the FreeCAD-HIPAIR-Addon" % doc.Name)
    out.append("# (validated round-trip export).")
    out.append("#")
    out.append("# How FreeCAD maps to hipair:")
    out.append("#   App::Part container   -> one hipair part (Placement = its config c0)")
    out.append("#   Sketcher sketch       -> one slice's boundary curves (z = slice lb)")
    out.append("#   Part::Extrusion       -> the slice's lb..ub extent")
    out.append("#   sketch line/arc/circle-> hipair line/arc features (exact, closed form)")
    if sampler[0]:
        out.append("#   other sketch curves   -> line-segment SAMPLED at chordal-"
                   "deflection tol=%s" % _fmt(sampler[1]))
        out.append("#                            (Bezier/BSpline/...; the c-space is "
                   "EXACT for the emitted polyline, #39 phase 1)")
    out.append("#   'hipair' properties   -> everything geometry can't express: contact")
    out.append("#                            pairs, motion code, in flags, raw colors ...")
    out.append("# '#' comments are understood by the js_v2 and importer parsers")
    out.append("# (NOT by the original C++ parser — strip them for that).")
    for w in warnings:
        out.append("# VALIDATION WARNING [%s]: %s" % (w["where"], w["message"]))
    out.append("")
    out.append("# header: type version nparts npairs nlinkages nfpairs")
    out.append(" ".join(_fmt(v) for v in [
        int(root.HipairType), int(root.HipairVersion),
        len(containers), len(pairs),
        int(root.HipairNLinkages), int(root.HipairNFPairs)]))

    configs = []
    for pi, container in enumerate(containers):
        solid = _find_solid(container)
        configs.append(_config_of(container, solid))
        name = part_name(container, solid)
        out.append("")
        out.append("# ── part %d: FreeCAD container '%s' (object %s) ──" %
                   (pi, container.Label, container.Name))

        rgba = list(solid.HipairColor) if "HipairColor" in solid.PropertiesList \
            else [204, 204, 204, 255]
        pars = list(solid.HipairPars) if "HipairPars" in solid.PropertiesList \
            else [3.0 if solid.HipairMotion == "rotate" else 1.0,
                  0.0, 0.0, 0.0, -math.pi, math.pi, 0.0]
        mcode = pars[0]
        o, a = solid.HipairOrigin, solid.HipairAxis
        pars[1], pars[2] = o.x, o.y                    # live DOF origin
        if solid.HipairMotion != "rotate":
            pars[3] = 0.0                              # th was baked into geometry
            if mcode == 4.0:
                pars[6] = math.atan2(a.y, a.x)         # live DOF axis angle

        # merge live slices (file order) with any degenerate slices kept verbatim
        live = [doc.getObject(n) for n in solid.HipairSlices]
        skipped = json.loads(solid.HipairSkippedSlices) \
            if "HipairSkippedSlices" in solid.PropertiesList else []
        nslices = len(live) + len(skipped)
        slots = [None] * nslices
        for s in skipped:
            slots[int(s["si"])] = ("raw", s)
        it = iter(live)
        for si in range(nslices):
            if slots[si] is None:
                slots[si] = ("live", next(it))

        motion_desc = "rotation about origin" if solid.HipairMotion == "rotate" \
            else "translation along axis (%s, %s)" % (_fmt(a.x), _fmt(a.y))
        out.append("# name nslices  r g b a   p0..p6")
        out.append("#   motion p0=%s (%s), origin (p1,p2) <- HipairOrigin," %
                   (_fmt(mcode), motion_desc))
        out.append("#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)")
        out.append(" ".join([name, _fmt(nslices)] +
                            [_fmt(int(v)) for v in rgba] +
                            [_fmt(float(v)) for v in pars]))

        for si, (src, payload) in enumerate(slots):
            if src == "live":
                ext = payload
                sketch = ext.Base
                lb = sketch.Placement.Base.z
                length = ext.LengthFwd.Value if hasattr(ext.LengthFwd, "Value") \
                    else float(ext.LengthFwd)
                ub = lb - length if ext.Reversed else lb + length
                sizes = list(sketch.HipairLoopSizes)
                idxs = list(sketch.HipairEdgeIdx)
                ins = list(sketch.HipairEdgeIn)
                seams = json.loads(sketch.HipairCircleSeams) \
                    if "HipairCircleSeams" in sketch.PropertiesList else {}
                raw_arcs = json.loads(sketch.HipairArcCircles) \
                    if "HipairArcCircles" in sketch.PropertiesList else {}
                geoms = sketch.Geometry
                if len(geoms) != sum(sizes):
                    raise ExportError(
                        "sketch '%s': %d geometry elements but loop sizes say %d "
                        "(edges were added or removed — hipair loop data is stale)"
                        % (sketch.Name, len(geoms), sum(sizes)))
                # loop membership goes through the emission order — identity on
                # pristine imports, the rebuilt HipairLoopOrder after Sketcher
                # edits (the geometry list is never reordered: constraints
                # reference its indices) (#28)
                order = _loops.loop_order(sketch, len(geoms))
                loops, k = [], 0
                for sz in sizes:
                    feats = []
                    for j in range(k, k + sz):
                        gi = order[j]
                        feats.extend(_feature_from_geom(
                            geoms[gi], idxs[gi], ins[gi], seams.get(str(gi)),
                            raw_arcs.get(str(gi)), sampler))
                    loops.append(("sketch '%s' edges %s"
                                  % (sketch.Name, order[k:k + sz]), feats))
                    k += sz
                out.append("# slice %d <- Part::Extrusion '%s' (sketch '%s'): "
                           "z %s .. %s" % (si, ext.Name, sketch.Name,
                                           _fmt(lb), _fmt(ub)))
                out.append("# nboundaries lb ub")
                out.append("%s %s %s" % (_fmt(len(loops)), _fmt(lb), _fmt(ub)))
                _emit_loops(out, loops)
            else:
                s = payload
                loops = [("kept verbatim (degenerate slice, no 3D geometry)",
                          [_feature_from_raw(e) for e in loop])
                         for loop in s["loops"]]
                out.append("# slice %d: DEGENERATE (lb == ub) — no FreeCAD "
                           "geometry; re-emitted verbatim from import" % si)
                out.append("%s %s %s" % (_fmt(len(loops)),
                                         _fmt(float(s["lb"])), _fmt(float(s["ub"]))))
                _emit_loops(out, loops)

    out.append("")
    out.append("# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at")
    out.append("# import: FreeCAD assemblies don't model which part pairs interact)")
    for ia, ib, acc in pairs:
        out.append("# pair: '%s' <-> '%s'" %
                   (containers[int(ia)].Label, containers[int(ib)].Label))
        out.append("%s %s %s" % (_fmt(int(ia)), _fmt(int(ib)), _fmt(float(acc))))

    # The motions/c0/bbox tail is optional in the format (the reader tolerates a
    # file that ends after the pairs) — emit it only if the source had one, or
    # the round-trip would grow structure the original lacks.
    if len(list(root.HipairBBox)) == 4:
        out.append("")
        out.append("# motion/animation records <- HipairModel.HipairMotions")
        out.append("%s        # number of motion records" % _fmt(len(motions)))
        for m in motions:
            toks = [_fmt(float(m["time"])), _fmt(len(m["elts"]))]
            for aj, vj in m["elts"]:
                toks += [_fmt(int(aj)), _fmt(float(vj))]
            out.append(" ".join(toks))

        out.append("")
        out.append("# initial configuration c0[i] — derived from each part's LIVE")
        out.append("# Placement (move a part in FreeCAD and its c0 moves here)")
        out.append(" ".join(_fmt(c) for c in configs))
        # The format has EXACTLY two floats here between c0 and the bbox (the
        # C++/js_v2 readers consume two unconditionally).  A from-scratch seeded
        # assembly leaves HipairFloat2 empty; emitting a blank line drops those
        # two tokens and desyncs the reader onto the bbox (the view window then
        # collapses — parts vanish in the js_v2 viewer).  Always emit two.
        f2 = [float(v) for v in root.HipairFloat2][:2]
        while len(f2) < 2:
            f2.append(0.0)
        out.append("# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)")
        out.append(" ".join(_fmt(v) for v in f2))
        out.append("# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox")
        out.append(" ".join(_fmt(float(v)) for v in root.HipairBBox))
        if list(root.HipairTail):
            out.append("# trailing tokens <- HipairModel.HipairTail (kept verbatim)")
            out.append(" ".join(_fmt(float(v)) for v in root.HipairTail))
    out.append("")
    # The '#' comments quote object Labels, and a Label may hold a line break
    # (FreeCAD accepts any string): the comment would end there and the rest of
    # the Label would be read as data tokens (#81).  No data line holds one.
    return "\n".join(ln.replace("\r", " ").replace("\n", " ") for ln in out)


def export_file(doc, path):
    text = export_text(doc)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    FreeCAD.Console.PrintMessage("hipair export: wrote %s\n" % path)
    return path
