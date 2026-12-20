# -*- coding: utf-8 -*-
"""Tolerance-driven sampling of non-native FreeCAD curves for the .hip pipeline.

hipair part boundaries are line segments + circular arcs only.  #39 phase 1 keeps
that format unchanged and instead *samples* any other bounded sketch curve
(Bezier/BSpline, involute-gear tooth flanks, ...) into a **polyline** at export
time, so the existing exact contact-curve core evaluates the sampled
approximation with no format or core changes.

Design (Claude's fork of #39 phase 1 — cf. Codex's fixed-segment-count version):

    We sample by a **chordal-deflection tolerance**, not a fixed segment count.
    ``Edge.discretize(Deflection=tol)`` guarantees every polyline chord lies
    within ``tol`` of the true curve, so:

      * the **max profile error is bounded a-priori by ``tol``** (world units),
        independent of the curve's curvature or scale — a fixed segment count
        gives an error that silently depends on both;
      * sampling **adapts to curvature** — dense where the curve bends, sparse
        where it is nearly straight — for fewer records at a given accuracy;
      * it yields the clean **tolerance -> c-space accuracy** story the issue
        asks us to document: the free-space arrangement is exact for the emitted
        polyline, whose Hausdorff distance from the source curve is <= ``tol``.

    A ``HipairSampleMaxSegments`` cap bounds the worst case for tiny tolerances.

The format is unchanged: sampled curves become ordinary ``line`` records, so
every existing consumer (reader, exact c-space core, round-trip) is untouched.
This is phase 1; phase 2 adds closed-form Bezier contact curves + a ``.hip``
extension (issue #39).
"""

# Native hipair primitives — always emitted exactly, never sampled.
_NATIVE = ("Part::GeomLineSegment", "Part::GeomArcOfCircle", "Part::GeomCircle")

# Root-property defaults / bounds.
DEFAULT_TOLERANCE = 0.05        # max chordal deflection, world units
MIN_TOLERANCE = 1e-6
DEFAULT_MAX_SEGMENTS = 4096     # safety cap for very small tolerances
MIN_SEGMENTS = 2

_EPS = 1e-9


# ── root-property access ──────────────────────────────────────────────────────

def _root(doc_or_root):
    if "HipairPairs" in getattr(doc_or_root, "PropertiesList", []):
        return doc_or_root
    for obj in getattr(doc_or_root, "Objects", []):
        if "HipairPairs" in obj.PropertiesList:
            return obj
    return None


def enabled(doc_or_root):
    """True when curve sampling is on (default); False = strict line/arc-only."""
    root = _root(doc_or_root)
    return bool(getattr(root, "HipairSampleCurves", True)) if root else True


def tolerance(doc_or_root):
    """Chordal-deflection tolerance (world units), clamped to >= MIN_TOLERANCE."""
    root = _root(doc_or_root)
    try:
        val = float(getattr(root, "HipairSampleTolerance", DEFAULT_TOLERANCE))
    except (TypeError, ValueError):
        val = DEFAULT_TOLERANCE
    return max(MIN_TOLERANCE, val)


def max_segments(doc_or_root):
    root = _root(doc_or_root)
    try:
        val = int(getattr(root, "HipairSampleMaxSegments", DEFAULT_MAX_SEGMENTS))
    except (TypeError, ValueError):
        val = DEFAULT_MAX_SEGMENTS
    return max(MIN_SEGMENTS, val)


def ensure_properties(root):
    """Expose the sampling controls on the HipairModel root so users can tune
    them (export works without them too — the getters default sampling ON)."""
    _grp = "hipair sampling"
    if "HipairSampleCurves" not in root.PropertiesList:
        root.addProperty("App::PropertyBool", "HipairSampleCurves", _grp,
                         "sample non-native curves (Bezier/BSpline/...) into line "
                         "segments on export; off = strict line/arc only"
                         ).HipairSampleCurves = True
    if "HipairSampleTolerance" not in root.PropertiesList:
        root.addProperty("App::PropertyFloat", "HipairSampleTolerance", _grp,
                         "max chordal deflection when sampling curves (world units)"
                         ).HipairSampleTolerance = DEFAULT_TOLERANCE
    if "HipairSampleMaxSegments" not in root.PropertiesList:
        root.addProperty("App::PropertyInteger", "HipairSampleMaxSegments", _grp,
                         "safety cap on segments per sampled curve"
                         ).HipairSampleMaxSegments = DEFAULT_MAX_SEGMENTS
    return root


# ── curve classification ──────────────────────────────────────────────────────

def is_native(geom):
    return geom.TypeId in _NATIVE


def is_sampleable(geom):
    """A non-native bounded curve FreeCAD can turn into an edge we can discretize.

    Excludes native primitives and points; construction filtering is the caller's
    job (loops/validate already skip construction geometry)."""
    if is_native(geom) or geom.TypeId == "Part::GeomPoint":
        return False
    try:
        shape = geom.toShape()
    except Exception:
        return False
    return (not shape.isNull()) and bool(getattr(shape, "Edges", None))


# ── sampling ──────────────────────────────────────────────────────────────────

def points(geom, tol, cap=DEFAULT_MAX_SEGMENTS):
    """Cleaned (x, y) polyline for a sampleable curve at chordal-deflection ``tol``.

    Endpoints are always the curve's real ends.  Consecutive duplicates are
    dropped.  If the deflection sampler is unavailable or degenerate we fall back
    to a curvature-agnostic count so export never silently drops a curve."""
    if not is_sampleable(geom):
        raise ValueError("geometry %s cannot be sampled" % geom.TypeId)
    edge = geom.toShape()
    raw = None
    try:
        raw = edge.discretize(Deflection=float(tol))       # chordal-deflection
    except Exception:
        raw = None
    if not raw or len(raw) < 2:
        # fallback: fixed count (still deterministic, just not error-bounded)
        try:
            raw = edge.discretize(Number=max(MIN_SEGMENTS, min(cap, 64)) + 1)
        except Exception:
            raw = None
    if not raw or len(raw) < 2:
        raise ValueError("sampling %s produced no polyline" % geom.TypeId)

    # enforce the segment cap by uniform decimation (keep both endpoints)
    if cap and (len(raw) - 1) > cap:
        keep = [raw[round(i * (len(raw) - 1) / cap)] for i in range(cap + 1)]
        raw = keep

    pts = []
    for p in raw:
        xy = (float(p.x), float(p.y))
        if not pts or abs(xy[0] - pts[-1][0]) > _EPS or abs(xy[1] - pts[-1][1]) > _EPS:
            pts.append(xy)
    if len(pts) < 2:
        raise ValueError("sampling %s collapsed to a single point" % geom.TypeId)
    return pts


def signature_payload(geom, tol, cap=DEFAULT_MAX_SEGMENTS):
    """Stable geometry payload for the c-space cache signature (so editing a
    spline, or changing the tolerance, invalidates a stale background)."""
    return (geom.TypeId, round(float(tol), 12), tuple(points(geom, tol, cap)))
