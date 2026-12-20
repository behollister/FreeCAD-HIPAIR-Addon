# -*- coding: utf-8 -*-
# FreeCAD -> hipair pre-export geometry validation (importer #4 / hipair #37).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (Fable 5).
#
# hipair parts are strictly 2.5D: per-slice CLOSED boundary loops of line
# segments and circular arcs only, extruded straight along +z, each part moving
# in a single planar DOF (rotation about +z, or in-plane translation). FreeCAD
# lets a user do far more than that to an imported assembly — this module walks
# the document BEFORE export and reports, per object, every change that will
# not translate to a hipair file, instead of failing mid-export or silently
# writing a wrong file.
#
# validate_document(doc) returns a list of findings:
#   {"severity": "error"|"warning", "obj": <object Name or "">, "where": <human
#    location>, "message": <what and why>}
# ERRORS make the export unrepresentable (exporter.py refuses); WARNINGS export
# but deserve attention. format_report() renders the list for the GUI dock /
# console; the "Export Validate…" workbench command shows it interactively.

import json
import math

import FreeCAD

_EPS = 1e-7
_TOL = 1e-6          # geometric consistency tolerance (placements etc.)
# Loop-closure pairing tolerance.  The importer itself welds imported loops at
# this tolerance (assembly._weld_loops(tol=1e-4)) because source .hip files
# legitimately carry endpoint gaps up to ~1e-4 — the hipair format tolerates
# them.  The export check must accept what the format (and our own importer)
# accepts: a (re)drawn Sketcher segment that closes to snap precision was being
# rejected by the old strict 1e-6 pairing ("not connected") (#28).
_CLOSE_TOL = 1e-4

_ROOT_PROPS = ("HipairType", "HipairVersion", "HipairNLinkages", "HipairNFPairs",
               "HipairPairs", "HipairMotions", "HipairFloat2", "HipairBBox",
               "HipairTail", "HipairParts")
_SOLID_ERROR_PROPS = ("HipairMotion", "HipairOrigin", "HipairAxis", "HipairSlices")
_SOLID_WARN_PROPS = ("HipairName", "HipairMotionCode", "HipairPars", "HipairColor")
_SKETCH_PROPS = ("HipairLoopSizes", "HipairEdgeIdx", "HipairEdgeIn")

_SUPPORTED_GEOM = ("Part::GeomLineSegment", "Part::GeomArcOfCircle",
                   "Part::GeomCircle")


class _Report:
    def __init__(self):
        self.findings = []

    def error(self, obj, where, message):
        self.findings.append({"severity": "error", "obj": obj, "where": where,
                              "message": message})

    def warning(self, obj, where, message):
        self.findings.append({"severity": "warning", "obj": obj, "where": where,
                              "message": message})


def _is_construction(sketch, i, geom):
    """Best-effort construction-geometry detection across FreeCAD versions."""
    try:
        return bool(sketch.GeometryFacadeList[i].Construction)
    except Exception:
        pass
    try:
        return bool(geom.Construction)
    except Exception:
        return False


def _check_loop_closed(rep, sketch, li, edges):
    """A hipair boundary must be a closed wire: every endpoint shared by exactly
    two edges (a lone full circle closes by itself). `edges` = [(index, geom)]."""
    circles = [(i, g) for i, g in edges if g.TypeId == "Part::GeomCircle"]
    others = [(i, g) for i, g in edges if g.TypeId != "Part::GeomCircle"]
    where = "%s / loop %d" % (sketch.Label, li)
    if circles and (others or len(circles) > 1):
        rep.error(sketch.Name, where,
                  "a full circle must be a boundary loop on its own (loop mixes "
                  "a circle with %d other edge(s))" % (len(edges) - 1))
        return
    if circles:
        return                                        # single circle: closed
    pts = []
    for i, g in others:
        try:
            pts.append(g.StartPoint)
            pts.append(g.EndPoint)
        except Exception:
            return                                    # unsupported type: reported elsewhere
    unmatched = []
    used = [False] * len(pts)
    for a in range(len(pts)):
        if used[a]:
            continue
        for b in range(a + 1, len(pts)):
            if used[b]:
                continue
            if (abs(pts[a].x - pts[b].x) <= _CLOSE_TOL
                    and abs(pts[a].y - pts[b].y) <= _CLOSE_TOL):
                used[a] = used[b] = True
                break
        if not used[a]:
            used[a] = True
            unmatched.append((a, pts[a]))
    for a, p in unmatched:
        # report the MEASURED nearest gap so the user can see how far off the
        # endpoint is (vs. the old bare "no partner within tol") (#28)
        gap = None
        for b in range(len(pts)):
            if b == a:
                continue
            d = math.hypot(pts[b].x - p.x, pts[b].y - p.y)
            if gap is None or d < gap:
                gap = d
        rep.error(sketch.Name, where,
                  "boundary is not closed: edge endpoint (%.6g, %.6g) has no "
                  "partner within %g — nearest endpoint is %s away (an "
                  "endpoint was moved or an edge deleted?)"
                  % (p.x, p.y, _CLOSE_TOL,
                     ("%.3g" % gap) if gap is not None else "n/a"))


def _check_sketch(rep, sketch, part_label):
    where = "%s (part '%s')" % (sketch.Label, part_label)

    # slice plane: the sketch may sit at z = lb but must not move in x/y or tilt
    pl = sketch.Placement
    if abs(pl.Base.x) > _TOL or abs(pl.Base.y) > _TOL:
        rep.error(sketch.Name, where,
                  "sketch plane moved in x/y (%.6g, %.6g): hipair slices live in "
                  "the world xy-plane at z = lb" % (pl.Base.x, pl.Base.y))
    if abs(pl.Rotation.Angle) > _TOL:
        rep.error(sketch.Name, where,
                  "sketch plane is rotated (%.6g rad): hipair slices must stay "
                  "parallel to the xy-plane" % pl.Rotation.Angle)

    try:
        from . import sampling as _sampling
    except Exception:                            # pragma: no cover - dev fallback
        import sampling as _sampling
    sample_on = _sampling.enabled(sketch.Document)

    geoms = sketch.Geometry
    for i, g in enumerate(geoms):
        if g.TypeId not in _SUPPORTED_GEOM:
            if sample_on and _sampling.is_sampleable(g):
                rep.warning(sketch.Name, where,
                            "edge %d is a %s: it will be SAMPLED into line segments "
                            "at chordal-deflection tol=%g — the c-space is EXACT for "
                            "that polyline, not the source curve"
                            % (i, g.TypeId.replace("Part::Geom", ""),
                               _sampling.tolerance(sketch.Document)))
            else:
                rep.error(sketch.Name, where,
                          "edge %d is a %s: hipair boundaries are line segments and "
                          "circular arcs only (enable HipairSampleCurves to export "
                          "other curves as sampled line segments)"
                          % (i, g.TypeId.replace("Part::Geom", "")))
        elif _is_construction(sketch, i, g):
            rep.error(sketch.Name, where,
                      "edge %d is construction geometry: it has no hipair "
                      "counterpart and breaks the loop bookkeeping (delete it "
                      "or make it normal geometry)" % i)
        elif g.TypeId == "Part::GeomLineSegment":
            if g.StartPoint.distanceToPoint(g.EndPoint) < _EPS:
                rep.error(sketch.Name, where,
                          "edge %d is a zero-length line" % i)
        else:
            try:
                r = g.Radius
            except Exception:
                r = None
            if r is not None and r < _EPS:
                rep.error(sketch.Name, where,
                          "edge %d has zero radius" % i)

    # bookkeeping: the importer's loop structure must still match the geometry
    missing = [p for p in _SKETCH_PROPS if p not in sketch.PropertiesList]
    if missing:
        rep.error(sketch.Name, where,
                  "missing hipair properties %s — the sketch was not created by "
                  "the importer (or the properties were deleted); the exporter "
                  "cannot recover the boundary loops" % ", ".join(missing))
        return
    sizes = list(sketch.HipairLoopSizes)
    n = sum(sizes)
    if len(geoms) != n:
        rep.error(sketch.Name, where,
                  "sketch has %d edges but HipairLoopSizes records %d: edges "
                  "were added or deleted, so the loop bookkeeping is stale and "
                  "the boundaries cannot be reconstructed (re-import, or undo "
                  "the topology change)" % (len(geoms), n))
        return
    for prop in ("HipairEdgeIdx", "HipairEdgeIn"):
        if len(list(getattr(sketch, prop))) != n:
            rep.error(sketch.Name, where,
                      "%s records %d entries for %d edges (stale)"
                      % (prop, len(list(getattr(sketch, prop))), n))
    # loop membership goes through the emission order (HipairLoopOrder after a
    # bookkeeping rebuild, identity on pristine imports) — same slicing as the
    # exporter (#28)
    try:
        from . import loops as _loops
    except Exception:                            # pragma: no cover - dev fallback
        import loops as _loops
    order = _loops.loop_order(sketch, len(geoms))
    k = 0
    for li, sz in enumerate(sizes):
        _check_loop_closed(rep, sketch, li,
                           [(gi, geoms[gi]) for gi in order[k:k + sz]])
        k += sz


def _check_extrusion(rep, ext, part_label):
    where = "%s (part '%s')" % (ext.Label, part_label)
    if ext.TypeId != "Part::Extrusion":
        rep.error(ext.Name, where,
                  "slice object is a %s, expected Part::Extrusion" % ext.TypeId)
        return None
    if str(ext.DirMode) != "Normal":
        rep.error(ext.Name, where,
                  "extrusion DirMode is '%s': hipair slices extrude along the "
                  "sketch normal (+z) only" % ext.DirMode)
    try:
        taper = float(ext.TaperAngle)
    except Exception:
        taper = ext.TaperAngle.Value
    if abs(taper) > _TOL:
        rep.error(ext.Name, where,
                  "extrusion is tapered (%.6g deg): hipair slices are straight "
                  "prisms" % taper)
    if not ext.Solid:
        rep.error(ext.Name, where, "extrusion is not Solid")
    length = ext.LengthFwd.Value if hasattr(ext.LengthFwd, "Value") \
        else float(ext.LengthFwd)
    if abs(length) < _EPS:
        rep.warning(ext.Name, where,
                    "extrusion length is 0: the slice exports with lb == ub "
                    "(no 3D extent)")
    return ext.Base


def _check_part_placement(rep, container, solid):
    where = "container '%s'" % container.Label
    pl = container.Placement
    motion = solid.HipairMotion
    o, a = solid.HipairOrigin, solid.HipairAxis
    if abs(pl.Base.z) > _TOL:
        rep.error(container.Name, where,
                  "part is offset in z by %.6g: hipair is planar (z is only the "
                  "slice stacking axis; parts cannot move in z)" % pl.Base.z)
    rot = pl.Rotation
    if abs(rot.Angle) > _TOL and abs(abs(rot.Axis.z) - 1.0) > _TOL:
        rep.error(container.Name, where,
                  "part is rotated about a non-z axis (axis %.3g, %.3g, %.3g): "
                  "hipair rotation is about +z only"
                  % (rot.Axis.x, rot.Axis.y, rot.Axis.z))
        return
    if motion == "rotate":
        if abs(pl.Base.x - o.x) > _TOL or abs(pl.Base.y - o.y) > _TOL:
            rep.error(container.Name, where,
                      "rotate part's placement base (%.6g, %.6g) drifted off its "
                      "DOF origin (%.6g, %.6g): a rotate part can only spin about "
                      "HipairOrigin — its config is the rotation angle"
                      % (pl.Base.x, pl.Base.y, o.x, o.y))
    else:
        if abs(rot.Angle) > _TOL:
            rep.error(container.Name, where,
                      "translate part is rotated by %.6g rad: its only DOF is "
                      "translation along HipairAxis" % rot.Angle)
        dx, dy = pl.Base.x - o.x, pl.Base.y - o.y
        perp = -dy * a.x + dx * a.y                   # component off the axis
        if abs(perp) > _TOL:
            rep.error(container.Name, where,
                      "translate part moved %.6g off its DOF axis (%.3g, %.3g): "
                      "only motion ALONG the axis is a hipair config"
                      % (perp, a.x, a.y))


def _check_part(rep, container, index):
    where = "container '%s' (part %d)" % (container.Label, index)
    solids = [o for o in container.Group if "HipairSlices" in o.PropertiesList]
    if not solids:
        rep.error(container.Name, where,
                  "no solid with hipair slice data inside the container (was it "
                  "deleted, or the properties removed?)")
        return
    solid = solids[0]
    missing = [p for p in _SOLID_ERROR_PROPS if p not in solid.PropertiesList]
    if missing:
        rep.error(solid.Name, where,
                  "solid is missing hipair properties: %s" % ", ".join(missing))
        return
    for p in _SOLID_WARN_PROPS:
        if p not in solid.PropertiesList:
            rep.warning(solid.Name, where,
                        "solid is missing optional hipair property %s (the "
                        "export falls back to a default)" % p)

    _check_part_placement(rep, container, solid)

    # #81: a part name is one hipair token; the exporter maps whitespace and
    # '#' to '_' so the file stays readable, and says so here
    try:
        from . import exporter as _exporter
    except Exception:                            # pragma: no cover - dev fallback
        import exporter as _exporter
    named = _exporter.label_name(container, solid)
    written = _exporter.part_name(container, solid)
    if written != named:
        rep.warning(container.Name, where,
                    "part name %r is not a single hipair token (a hipair part "
                    "name cannot hold spaces or '#'): it is exported as '%s'"
                    % (named, written))

    expected = set()
    slice_names = list(solid.HipairSlices)
    for n in slice_names:
        ext = container.Document.getObject(n)
        if ext is None:
            rep.error(solid.Name, where,
                      "slice extrusion '%s' is missing from the document" % n)
            continue
        expected.add(ext.Name)
        sketch = _check_extrusion(rep, ext, container.Label)
        if sketch is None:
            continue
        expected.add(sketch.Name)
        _check_sketch(rep, sketch, container.Label)

    expected.add(solid.Name)
    for o in container.Group:
        if o.Name not in expected and o.TypeId != "App::Origin" \
                and not o.Name.startswith("Origin"):
            rep.warning(o.Name, where,
                        "object '%s' (%s) is not part of the imported hipair "
                        "structure and will NOT be exported" % (o.Label, o.TypeId))


def find_root(doc):
    roots = [o for o in doc.Objects if "HipairPairs" in o.PropertiesList]
    return roots[0] if roots else None


def validate_document(doc, rebuild=True):
    """Validate `doc` for hipair export. Returns the findings list (empty =
    fully exportable, nothing to report).

    By default this first folds any Sketcher edits into the embedded hipair
    data (#28): slice sketches whose loop bookkeeping no longer describes the
    live geometry are rebuilt (loops re-chained, in flags re-derived) before
    the checks — so every validation entry point (the Export Validate command,
    the exporter, harnesses) sees and reports the SAME normalized state the
    export would emit.  Pass rebuild=False for a strictly read-only pass."""
    if rebuild:
        try:
            from . import loops as _loops
        except Exception:                        # pragma: no cover - dev fallback
            import loops as _loops
        _loops.rebuild_document(doc)
    rep = _Report()
    root = find_root(doc)
    if root is None:
        rep.error("", "document '%s'" % (doc.Label or doc.Name),
                  "no HipairModel root object: the document was not created by "
                  "the hipair importer (or the object was deleted) — pairs, "
                  "header and motion data are unavailable, so it cannot be "
                  "exported")
        return rep.findings
    missing = [p for p in _ROOT_PROPS if p not in root.PropertiesList]
    if missing:
        rep.error(root.Name, "HipairModel root",
                  "missing hipair properties: %s" % ", ".join(missing))
        return rep.findings

    part_names = list(root.HipairParts)
    containers = []
    for i, n in enumerate(part_names):
        if n == "":
            rep.error(root.Name, "HipairModel root",
                      "part %d failed to build at import time — the document "
                      "does not contain the whole model" % i)
            containers.append(None)
            continue
        obj = doc.getObject(n)
        if obj is None:
            rep.error(root.Name, "HipairModel root",
                      "part container '%s' (part %d) is missing from the "
                      "document" % (n, i))
        containers.append(obj)

    try:
        pairs = json.loads(root.HipairPairs)
        for pi, rec in enumerate(pairs):
            ia, ib = int(rec[0]), int(rec[1])
            for pidx in (ia, ib):
                if pidx < 0 or pidx >= len(part_names):
                    rep.error(root.Name, "HipairModel root",
                              "pair %d references part index %d but the model "
                              "has %d part(s)" % (pi, pidx, len(part_names)))
    except (ValueError, TypeError, IndexError) as e:
        rep.error(root.Name, "HipairModel root",
                  "HipairPairs is not parseable JSON pair records: %s" % e)

    for i, container in enumerate(containers):
        if container is not None:
            _check_part(rep, container, i)
    return rep.findings


def format_report(findings, doc_name=""):
    """Human-readable report for the console / the Export Validate dock."""
    errors = [f for f in findings if f["severity"] == "error"]
    warnings = [f for f in findings if f["severity"] == "warning"]
    L = []
    L.append("hipair export validation%s" % (" — %s" % doc_name if doc_name else ""))
    L.append("=" * 52)
    if not findings:
        L.append("OK: no problems found — the document exports to hipair as-is.")
        return "\n".join(L)
    L.append("%d error(s), %d warning(s)" % (len(errors), len(warnings)))
    if errors:
        L.append("")
        L.append("ERRORS (block the export):")
        for f in errors:
            L.append("  [%s]" % f["where"])
            L.append("      %s" % f["message"])
    if warnings:
        L.append("")
        L.append("WARNINGS (export continues, but check these):")
        for f in warnings:
            L.append("  [%s]" % f["where"])
            L.append("      %s" % f["message"])
    return "\n".join(L)


def validate_active_document():
    """GUI helper: validate the active document; returns (findings, text)."""
    doc = FreeCAD.ActiveDocument
    if doc is None:
        return None, "No active document — import a hipair file first."
    findings = validate_document(doc)
    return findings, format_report(findings, doc.Label or doc.Name)
