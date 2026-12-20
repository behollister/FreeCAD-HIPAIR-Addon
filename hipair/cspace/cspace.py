# -*- coding: utf-8 -*-
# hipair/cspace/cspace.py — exact c-space computation for the live document.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# Drives the vendored exact arrangement core (cspace_core, a copy of the
# validated py_v2 port of the original C++ system.C) from the FreeCAD
# document: canonical hipair text comes from the exporter (so the c-space
# matches exactly what hipair would compute for the exported file — its c0
# is derived from the live part Placements), the exact contact curves are
# computed, the free/blocked Regions are built by the planar sweep (arrange)
# with NO grid sampling, and the current configuration is plotted as a point
# classified by an exact containment test against the free regions.
#
# This is the C++ / js_v2 / py_v2 way: contact curves -> arrangement ->
# Regions.  It is NOT a grid-sampled approximation.
#
# Two entry points:
#   compute_document(doc)  — full recompute (background + point).  Used by the
#                            Show C-Space command and the Refresh button.
#   live_point(doc, cache) — cheap point-only recompute from live Placements,
#                            reusing the cached System/regions.  Used by the
#                            document observer for live updates while dragging.

import math
import re

from ..shared import cspace_core as _core
from ..shared.cspace_core import system as _core_system

_PI = math.pi


class CSpaceError(Exception):
    """The document's c-space could not be computed (export/validation failed,
    the document has no hipair root, a part failed to build, ...)."""


_COMMENT = re.compile(r"#[^\n]*")


def _strip_comments(text):
    """Strip hipair '#' comments before tokenizing — the Reader splits on
    whitespace only and the exporter emits many comment lines."""
    return _COMMENT.sub("", text)


def _region_is_free(pair, u, v):
    """Exact freeness of config (u, v): the same closed-form overlap predicate
    form_regions seeds its face classification with (Part.overlap on the
    pair's MOVED parts — ra/tb, the frames the arrangement was built in),
    applied in full.  Free means: for every z-overlapping slice pair, SOME
    boundary pairing (outer-vs-outer, outer-vs-hole, hole-vs-outer) reports no
    overlap — outers disjoint, or one part inside the other's cavity.  (The
    per-pairing free sets partition the free space, which is why form_regions
    can append per-pairing faces into one region list.)"""
    pa = pair.ra if pair.ra else pair.a
    pb = pair.tb if pair.tb else pair.b
    for sa in pa.slices:
        for sb in pb.slices:
            if not (sa.lb < sb.ub and sa.ub > sb.lb):
                continue
            ba_l, bb_l = sa.boundaries, sb.boundaries
            free_here = False
            for i in range(len(ba_l)):
                for j in range(len(bb_l)):
                    if i != 0 and j != 0:
                        continue
                    if not ba_l[i] or not bb_l[j]:
                        continue
                    if not pa.overlap(pb, u, v, ba_l[i], i == 0,
                                      bb_l[j], j == 0):
                        free_here = True
                        break
                if free_here:
                    break
            if not free_here:
                return False
    return True


def _seg_dist(p, a, b):
    """Distance from Point p to the segment a-b."""
    dx, dy = b.x - a.x, b.y - a.y
    l2 = dx * dx + dy * dy
    if l2 < 1e-24:
        return math.hypot(p.x - a.x, p.y - a.y)
    t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / l2
    t = max(0.0, min(1.0, t))
    return math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy)


def _feature_dist(p, f):
    """Exact distance from Point p to a (moved) boundary Feature — line
    segment, circular arc, or full circle.  The arc's angular span follows
    the discretize() convention: CCW from the tail normal's angle to the head
    normal's (each flipped by pi when the material side is out)."""
    if not f.circle or f.r == 0.0:
        return _seg_dist(p, f.t, f.h)
    dx, dy = p.x - f.o.x, p.y - f.o.y
    dr = math.hypot(dx, dy)
    tx, ty = f.t.x - f.h.x, f.t.y - f.h.y
    if tx * tx + ty * ty < 1e-24:                       # full circle (hub)
        return abs(dr - f.r)
    at = f.nt.angle() if f.in_ else f.nt.angle() + _PI
    ah = f.nh.angle() if f.in_ else f.nh.angle() + _PI
    span = (ah - at) % (2.0 * _PI)
    rel = (math.atan2(dy, dx) - at) % (2.0 * _PI)
    if rel <= span:
        return abs(dr - f.r)
    return min(math.hypot(p.x - f.t.x, p.y - f.t.y),
               math.hypot(p.x - f.h.x, p.y - f.h.y))


def _inside_material(bounds, p):
    """Is p inside the part material bounded by the moved boundary list —
    inside the outer loop (bounds[0]) and outside every hole loop?"""
    if not bounds or not bounds[0]:
        return False
    if not _core_system.contains(bounds[0], p):
        return False
    for hole in bounds[1:]:
        if hole and _core_system.contains(hole, p):
            return False
    return True


def _pair_penetration(pair, u, v, acc=0.02, stop=None):
    """Approximate part-space penetration depth at config (u, v): move both
    parts' boundaries there (the same frames Part.overlap uses), sample each
    boundary with the core's own Feature.discretize, and return the deepest
    any sample of one part sits inside the other's material (exact contains;
    exact point-to-feature distance).  ~0 when the parts merely touch;
    O(feature size) when one part is buried in the other.

    `stop`: early-exit threshold (#47) — return the first depth found above
    it instead of scanning for the maximum.  A buried config exits within
    the first few samples; only a touching config pays the full scan.  The
    freeze Brad hit came from max-scanning every sample of feature-heavy
    parts for dozens of sliver faces."""
    pa = pair.ra if pair.ra else pair.a
    pb = pair.tb if pair.tb else pair.b
    th = _core.Angle(u) if pa.rot else _core.Angle(0.0)
    thb = _core.Angle(v) if pb.rot else _core.Angle(0.0)
    d = _core.Point(0.0, 0.0) if pa.rot else _core.Point(u, 0.0)
    if pb.rot:
        db = pb.o - pa.o
    else:
        db = _core.Point(v, 0.0) if pa.rot else _core.Point(0.0, v)
    depth = 0.0
    for sa in pa.slices:
        for sb in pb.slices:
            if not (sa.lb < sb.ub and sa.ub > sb.lb):
                continue
            mba = [_core_system.move_boundary(b, th, d) if b else []
                   for b in sa.boundaries]
            mbb = [_core_system.move_boundary(b, thb, db) if b else []
                   for b in sb.boundaries]
            for one, other in ((mba, mbb), (mbb, mba)):
                feats = [f for b in other for f in b]
                if not feats:
                    continue
                for b in one:
                    pts = []
                    for f in b:
                        f.discretize(acc, pts)
                    for p in pts:
                        if _inside_material(other, p):
                            depth = max(depth,
                                        min(_feature_dist(p, f2)
                                            for f2 in feats))
                            if stop is not None and depth > stop:
                                return depth
    return depth


def _drop_phantom_regions(s):
    """Drop arrangement faces misclassified as free regions.

    The planar sweep classifies faces by seeding ONE face with the exact
    overlap predicate and propagating crossing-number parity to the rest.  On
    degenerate inputs — tangent/coincident contact curves, which CAD profile
    edits readily produce (the #38 walk-through's follower pocket) — the
    parity flips and BLOCKED slivers come out labeled free.  The original
    C++ does the same (check_harness on the walk-through's edited 3arc:
    9 regions, two with area ~1e-6 whose interiors truly overlap), so this is
    inherited algorithm behavior, not a port bug — see addon #43.

    This is NOT rare: the SHIPPED corpus carries buried faces too — hairline
    (area ~1e-7) circuits of buried contact curves that the parity calls
    free.  FreeCAD-boolean ground truth confirms their configs deeply
    interpenetrate (doublerack: 28 of 33 faces, solid common volume 2.76 at
    a "free" boundary vertex; bider3finger: 10 of 13, volume 19.3;
    doublesector: 70 of 95; camera, reciprocating, tra: a few each).  They
    were invisible historically — zero fill area, boundaries lost in the
    contact-curve web — but they polluted snap targets and simulate walls.

    Guard (#47-tuned for GUI responsiveness): a face is dropped iff
    _pair_penetration with early exit measures real interpenetration
    (> ~1e-6 of the part scale) at its interior point — buried faces exit
    within the first few samples; genuine zero-measure TOUCH channels (their
    configs touch without overlap; doublesector has exactly one) pay a full
    scan and stay.  The exact boolean predicate (_region_is_free) is kept as
    a utility but is no longer in this pipeline: its all-pairs feature
    intersection on feature-heavy files was the force-quit Brad hit.
    The area prefilter is gone (#72).  It examined only slivers (area <=
    1e-6 x the bbox area) and so passed any larger buried face unexamined;
    that was observed on an involute gear pair sampled finely
    (test/gear8_tau0.01.export.hip: 8 buried faces of area 1.4e-4 above the
    3.95e-5 threshold).  Probing every face costs 1.27 s over the 25-file
    corpus against 0.62 s with the prefilter (FreeCAD 1.1.1's CPython 3.11)
    and changes no corpus file's kept regions; tools/prefilter_gap_check.py
    is the regression check.
    Regions + glregions stay index-aligned.  A region whose verification
    itself throws is KEPT — losing genuine free space (which the point
    classifier and the simulator walk) is worse than showing a phantom
    sliver.  Returns the number dropped."""
    dropped = 0
    for pair in s.pairs:
        if not pair.regions:
            continue
        keep_r = []
        keep_gl = []
        scale = max(pair.a.rot_radius(), pair.b.rot_radius(), 1.0)
        tol = 1e-6 * scale
        for reg, gl in zip(pair.regions, pair.glregions):
            try:
                # Every face is probed (#72): an area prefilter (only faces
                # <= athresh) let larger buried faces through unexamined.
                # The probe exits early on a buried face; a genuine one pays
                # a full scan, ~10 ms on the corpus's feature-heavy pairs.
                p = reg.interior_point()
                ok = _pair_penetration(pair, p.x, p.y, stop=tol) <= tol
            except Exception:
                ok = True
            if ok:
                keep_r.append(reg)
                keep_gl.append(gl)
        if len(keep_r) != len(pair.regions):
            dropped += len(pair.regions) - len(keep_r)
            pair.regions[:] = keep_r
            pair.glregions[:] = keep_gl
    if dropped:
        try:
            import FreeCAD
            FreeCAD.Console.PrintWarning(
                "HIPAIR c-space: dropped %d misclassified free region(s) — "
                "tiny false 'free' sliver(s) whose configurations actually "
                "overlap.  This is expected on some geometries (a known "
                "limitation of the arrangement algorithm's face "
                "classification) and the model is fine; the plot shows only "
                "verified free space.  Details: HIPAIR Help.\n" % dropped)
        except Exception:
            pass
    return dropped


def _parse(text):
    """Parse canonical hipair text (with comments) into (System, c0, motions).

    System.read consumes the header + parts + pairs (form_pair computes each
    pair's exact free Regions eagerly; misclassified phantom faces are then
    dropped — _drop_phantom_regions, the count kept on
    s.phantom_regions_dropped).  read_motions consumes the optional
    motion/c0/bbox tail; c0 is the live configuration derived from Placements
    by the exporter.  Files that end after the pairs leave c0 at zero, which
    the reader tolerates (EOF returns 0)."""
    rd = _core.Reader(_strip_comments(text))
    s = _core.System()
    s.read(rd)
    s.phantom_regions_dropped = _drop_phantom_regions(s)
    c0 = [0.0] * len(s.parts)
    motions = []
    pb = [0.0, 0.0, 0.0, 0.0]
    s.read_motions(rd, motions, c0, pb)
    return s, c0, motions


def _pair_drawables(pair):
    """Exact free-region drawables for one pair: a list of regions, each a dict
    {triangles, loops} in c-space coordinates.  triangles is a flat list of
    ((ax,ay),(bx,by),(cx,cy)) for the filled free space; loops is the boundary
    polylines — these ARE the discretized contact curves (the arrangement
    edges), which is exactly what hipair plots."""
    regions = []
    for gr in pair.glregions:
        tris = [((t.a.x, t.a.y), (t.b.x, t.b.y), (t.c.x, t.c.y))
                for t in gr.triangles]
        loops = [[(p.x, p.y) for p in loop] for loop in gr.boundary]
        regions.append({"triangles": tris, "loops": loops})
    return regions


def contact_chains(pr):
    """The portions of the free-region boundary loops that are genuine CONTACT
    CURVES, for snapping/branch-riding (#29).

    The drawable loops are the free regions' boundaries CLIPPED to the
    workspace bbox, so they contain both true contact-curve portions AND
    segments that run along the bbox frame — where the parts are NOT in
    contact (the frame is the DOF range limit).  Snapping/branch-riding those
    frame segments traced a "trajectory" along the edge of the c-space (Brad's
    #29 report; 3arc's outer loop holds the (−π, −22.85) corner and a 2π-long
    frame edge).

    Splits each loop at the frame: a segment BOTH of whose endpoints sit on
    the same bbox edge line is a frame segment and is dropped; maximal runs of
    the remaining segments become open chains.  A loop that never touches the
    frame stays closed.  Returns a list of (points, closed)."""
    x0, x1, y0, y1 = pr["bbox"]
    ex = 1e-7 * max(abs(x1 - x0), 1.0)
    ey = 1e-7 * max(abs(y1 - y0), 1.0)

    def frame_lines(p):
        """Which bbox edge lines the point lies on (a corner lies on two)."""
        lines = set()
        if abs(p[0] - x0) <= ex:
            lines.add("x0")
        if abs(p[0] - x1) <= ex:
            lines.add("x1")
        if abs(p[1] - y0) <= ey:
            lines.add("y0")
        if abs(p[1] - y1) <= ey:
            lines.add("y1")
        return lines

    out = []
    for reg in pr.get("regions", []):
        for loop in reg.get("loops", []):
            n = len(loop)
            if n < 2:
                continue
            # drop an explicit closing duplicate so the cyclic walk is clean
            pts = list(loop)
            if (abs(pts[0][0] - pts[-1][0]) <= ex
                    and abs(pts[0][1] - pts[-1][1]) <= ey and n > 2):
                pts = pts[:-1]
                n -= 1
            fl = [frame_lines(p) for p in pts]
            on_frame = [bool(fl[i] & fl[(i + 1) % n]) for i in range(n)]
            if not any(on_frame):
                out.append((pts, True))               # untouched: closed loop
                continue
            if all(on_frame):
                continue                              # pure frame rectangle
            # collect maximal runs of non-frame segments as open chains;
            # starting just past a frame segment guarantees no run wraps the
            # cyclic seam, so a single pass sees each run whole
            start = next(i for i in range(n) if on_frame[i])
            chain = []
            for k in range(n):
                i = (start + 1 + k) % n
                if on_frame[i]:
                    if len(chain) >= 2:
                        out.append((chain, False))
                    chain = []
                else:
                    if not chain:
                        chain = [pts[i]]
                    chain.append(pts[(i + 1) % n])
            if len(chain) >= 2:
                out.append((chain, False))
    return out


def _config_point(pair):
    """The c-space configuration point (pair.a.x, pair.b.x) and whether it is
    apart (inside a free region) or penetrating (outside all free regions).

    pair.a / pair.b are the possibly-swapped parts form_pair oriented into the
    c-space axes; their .x are the live configs.  Free regions = configurations
    where the parts do NOT overlap, so 'apart' == the point is inside one of
    them (Pair.enclosing_region, an exact ray-cast containment test)."""
    p = _core.Point(pair.a.x, pair.b.x)
    region = pair.enclosing_region(p)
    return (pair.a.x, pair.b.x), region is not None


# The config point counts as "on a branch" (for the branch-highlight + snap
# proximity) within this bbox-normalized distance of it.  A snapped point sits
# exactly on one (~0); free-region interiors measure 0.14-0.24 on 3arc/ratchet,
# so 0.02 separates cleanly.  Ported from the parked #27 branch (colors only).
ON_TRAJ_TOL = 0.02

# A config point is genuinely ON a contact curve (CONTACT — the parts touch)
# within this TIGHTER bbox-normalized distance of a branch.  The trajectory
# rides ALONG the contact curves, so its points measure ~0; a point that is
# merely NEAR a curve but in the blocked region (the parts overlap) measures
# ~0.01 (e.g. 3arc's post-edit jam at (1.466, -1.365) is 0.010 from the
# nearest contact chain but penetrating).  ON_TRAJ_TOL would conflate the two
# and label a penetrating point CONTACT; ON_CURVE_TOL separates them so
# green = touching, red = overlapping.  Free-region interiors are 0.14+ away,
# so 2e-3 is a safe on-curve threshold.
ON_CURVE_TOL = 2e-3


def contact_chains(pr):
    """The portions of the free-region boundary loops that are genuine CONTACT
    CURVES, for snapping/branch-riding and the branch highlight (#29).

    The drawable loops are the free regions' boundaries CLIPPED to the
    workspace bbox, so they contain both true contact-curve portions AND
    segments that run along the bbox frame — where the parts are NOT in
    contact (the frame is the DOF range limit).  Snapping/highlighting those
    frame segments traced a "trajectory" along the edge of the c-space (#29).

    Splits each loop at the frame: a segment BOTH of whose endpoints sit on
    the same bbox edge line is a frame segment and is dropped; maximal runs of
    the remaining segments become open chains.  A loop that never touches the
    frame stays closed.  Returns a list of (points, closed).

    (Duplicated verbatim from the cspace-branch-frame-edges branch, 42614b3 —
    the branch highlight must not paint frame edges green; the branches
    converge on merge.)"""
    x0, x1, y0, y1 = pr["bbox"]
    ex = 1e-7 * max(abs(x1 - x0), 1.0)
    ey = 1e-7 * max(abs(y1 - y0), 1.0)

    def frame_lines(p):
        """Which bbox edge lines the point lies on (a corner lies on two)."""
        lines = set()
        if abs(p[0] - x0) <= ex:
            lines.add("x0")
        if abs(p[0] - x1) <= ex:
            lines.add("x1")
        if abs(p[1] - y0) <= ey:
            lines.add("y0")
        if abs(p[1] - y1) <= ey:
            lines.add("y1")
        return lines

    out = []
    for reg in pr.get("regions", []):
        for loop in reg.get("loops", []):
            n = len(loop)
            if n < 2:
                continue
            # drop an explicit closing duplicate so the cyclic walk is clean
            pts = list(loop)
            if (abs(pts[0][0] - pts[-1][0]) <= ex
                    and abs(pts[0][1] - pts[-1][1]) <= ey and n > 2):
                pts = pts[:-1]
                n -= 1
            fl = [frame_lines(p) for p in pts]
            on_frame = [bool(fl[i] & fl[(i + 1) % n]) for i in range(n)]
            if not any(on_frame):
                out.append((pts, True))               # untouched: closed loop
                continue
            if all(on_frame):
                continue                              # pure frame rectangle
            # collect maximal runs of non-frame segments as open chains;
            # starting just past a frame segment guarantees no run wraps the
            # cyclic seam, so a single pass sees each run whole
            start = next(i for i in range(n) if on_frame[i])
            chain = []
            for k in range(n):
                i = (start + 1 + k) % n
                if on_frame[i]:
                    if len(chain) >= 2:
                        out.append((chain, False))
                    chain = []
                else:
                    if not chain:
                        chain = [pts[i]]
                    chain.append(pts[(i + 1) % n])
            if len(chain) >= 2:
                out.append((chain, False))
    return out


def snap_branches(pr):
    """The motion branches of a pair result — what the drag snaps to, what the
    config point is colored against, and what the view HIGHLIGHTS when the
    point rides one (Brad: whatever branch you snap to must turn green whole,
    not just the re-simulated path out of the current point):

      * branch 0 (when present): the simulated TRAJECTORY, its ±π-wrap-split
        segments grouped as ONE branch so the whole motion highlights together;
      * then one branch per CONTACT CHAIN (frame segments dropped, #29).

    Each branch is {"segments": [[(x, y), ...], ...], "closed": bool}."""
    out = []
    segs = [s for s in (pr.get("trajectory") or []) if len(s) >= 2]
    if segs:
        out.append({"segments": segs, "closed": False})
    for pts, closed in contact_chains(pr):
        if len(pts) >= 2:
            out.append({"segments": [pts], "closed": closed})
    return out


def nearest_branch(pr, cfg):
    """(index into snap_branches, bbox-normalized distance) of the branch
    nearest the config point cfg=(x, y).  Normalizing each axis by the pair's
    bbox extent keeps the threshold uniform across differently-scaled axes (a
    rotation axis ~2π vs a long translation axis).  Proximity, not region
    containment, because a mechanism's motion rides ALONG contact curves,
    where enclosing_region returns None.  Returns (-1, None) when the pair has
    no branches.  Callers wanting the branch to ride/highlight should use
    active_branch (trajectory preferred on coincident stretches)."""
    brs = snap_branches(pr)
    if not brs:
        return -1, None
    x0, x1, y0, y1 = pr["bbox"]
    wx = (x1 - x0) or 1.0
    wy = (y1 - y0) or 1.0
    px, py = (cfg[0] - x0) / wx, (cfg[1] - y0) / wy
    best_i, best_d2 = -1, None
    for bi, br in enumerate(brs):
        closed = br["closed"]
        for seg in br["segments"]:
            m = len(seg)
            idxs = range(m) if closed else range(m - 1)
            for i in idxs:
                a, b = seg[i], seg[(i + 1) % m]
                ax = (a[0] - x0) / wx
                ay = (a[1] - y0) / wy
                dx = (b[0] - x0) / wx - ax
                dy = (b[1] - y0) / wy - ay
                L2 = dx * dx + dy * dy
                if L2 < 1e-18:
                    d2 = (px - ax) ** 2 + (py - ay) ** 2
                else:
                    u = max(0.0, min(1.0,
                                     ((px - ax) * dx + (py - ay) * dy) / L2))
                    d2 = (px - ax - u * dx) ** 2 + (py - ay - u * dy) ** 2
                if best_d2 is None or d2 < best_d2:
                    best_d2 = d2
                    best_i = bi
    return best_i, (math.sqrt(best_d2) if best_d2 is not None else None)


def active_branch(pr, cfg):
    """The branch to treat as ridden — highlighted, reported in the status,
    and scrubbed by the whole-mechanism trajectory drag: the TRAJECTORY
    whenever the point is within ON_TRAJ_TOL of it, else the nearest branch.

    The preference matters because the trajectory rides ALONG contact curves:
    on those stretches it coincides with a contact chain, and the plain
    nearest tie can fall to the chain by float noise (~1e-17) — which would
    flicker the status to "ON CONTACT BRANCH" and, worse, silently disengage
    the whole-mechanism scrub mid-drag.  Returns (index, distance)."""
    if pr.get("trajectory"):
        tonly = {"trajectory": pr.get("trajectory"), "regions": [],
                 "bbox": pr["bbox"]}
        _bi, td = nearest_branch(tonly, cfg)
        if td is not None and td <= ON_TRAJ_TOL:
            return 0, td                     # branch 0 IS the trajectory
    return nearest_branch(pr, cfg)


def _trajectory_segments(traj, nparts, ia, ib, ra, rb):
    """Project the flat event-simulation trajectory (t, x0..x_{n-1} per step)
    into one pair's (ia, ib) c-space, split into polyline segments at ±π wraps
    on rotating axes.  Port of js_v2 viewer.js trajectory_segments (#23)."""
    n = nparts + 1
    if not traj or n == 0:
        return []
    steps = len(traj) // n
    segments = []
    cur = []
    ox = oy = 0.0
    for j in range(steps):
        x = traj[j * n + ia + 1]
        y = traj[j * n + ib + 1]
        # a rotating (periodic) axis jumping by more than 1.5π between adjacent
        # steps is the ±π seam wrap — split there so the polyline wraps around
        # the torus instead of drawing a line straight across the plot.  js_v2
        # viewer.js requires an endpoint exactly on the ±π seam AND a >2π jump;
        # that misses wraps the simulator doesn't sample exactly on the seam.
        # A bare >π is too loose (a legitimate >π inter-sample advance on a
        # fast axis would false-split); >1.5π sits safely between a real wrap
        # (~2π) and any plausible continuous advance (<π under sane sampling).
        wrap = (j > 0 and ((ra and abs(x - ox) > 1.5 * _PI)
                           or (rb and abs(y - oy) > 1.5 * _PI)))
        if wrap and cur:
            segments.append(cur)
            cur = []
        cur.append((x, y))
        ox, oy = x, y
    if cur:
        segments.append(cur)
    return segments


def _near_curves(x, y, curves, tol):
    """True if (x, y) is within `tol` of any contact-curve polyline segment
    (i.e. the point sits ON a contact curve).  `curves` is the per-pair list of
    boundary loops (the discretized arrangement edges), each a list of (x, y)."""
    t2 = tol * tol
    for loop in curves:
        n = len(loop)
        if n == 0:
            continue
        for i in range(n):
            ax, ay = loop[i]
            bx, by = loop[(i + 1) % n] if n > 1 else (ax, ay)
            dx, dy = bx - ax, by - ay
            if dx == 0.0 and dy == 0.0:
                d2 = (x - ax) ** 2 + (y - ay) ** 2
            else:
                t = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)
                if t < 0.0:
                    t = 0.0
                elif t > 1.0:
                    t = 1.0
                px, py = ax + t * dx, ay + t * dy
                d2 = (x - px) ** 2 + (y - py) ** 2
            if d2 <= t2:
                return True
    return False


def _config_real(pair, curves, bbox, x, y):
    """True when (x, y) is a REAL configuration for the pair — on a contact
    curve or inside a free region — as opposed to strictly penetrating."""
    x0, x1, y0, y1 = bbox
    diag = math.hypot(x1 - x0, y1 - y0) or 1.0
    return (pair.enclosing_region(_core.Point(x, y)) is not None
            or _near_curves(x, y, curves, 1e-3 * diag))


def _trim_leading_penetration(segments, pair, curves, bbox):
    """Drop the leading trajectory points that lie strictly inside a PENETRATION
    zone (#34).  A real mechanism moves FROM contact curves (and through free/
    apart zones); it cannot originate inside a penetration region.  But the
    event simulator starts at the LIVE config `c0`, so when `c0` is penetrating
    the first steps trace a spurious connector from that point out to the
    nearest contact curve.  Trim that leading connector so the drawn trajectory
    begins on a contact curve / in a free region, not in the penetration
    interior.  Points on a contact curve (`enclosing_region` is None but the
    point is on a boundary) are kept — they are legitimate trajectory points.

    Returns (segments, ntrimmed).  `ntrimmed` counts the dropped points — each
    projected point corresponds 1:1 to a raw sim row, so callers must carry
    the count (``pr["traj_trim"]``) for trajectory_row_interp to keep its
    point↔row mapping aligned (a #34 latent offset bug otherwise: the trim
    was a no-op on the pristine corpus, so nothing caught it)."""
    if not segments:
        return segments, 0

    def real(x, y):
        return _config_real(pair, curves, bbox, x, y)

    out = []
    ntrimmed = 0
    consumed = False
    for seg in segments:
        if consumed:
            out.append(seg)
            continue
        idx = None
        for k, (x, y) in enumerate(seg):
            if real(x, y):
                idx = k
                break
        if idx is None:
            ntrimmed += len(seg)
            continue                       # whole segment is the connector — drop
        ntrimmed += idx
        out.append(seg[idx:])
        consumed = True
    return out, ntrimmed


def compute_document(doc, validate=True):
    """Compute the exact c-space of every part pair in `doc`.

    Returns a dict:
      parts   — list of part names (file/container order)
      c0      — live config per part (from Placements via the exporter)
      pairs   — list of per-pair result dicts:
                  index, ia, ib, name_a, name_b, bbox, rot_a, rot_b,
                  regions (free-region drawables), curves (boundary polylines),
                  config ((x,y)), apart (bool)
      cache   — a LiveCache for the live-point path (system, part index map,
                  container/solid refs, signature)

    Raises CSpaceError if the document cannot be exported/validated or has no
    hipair root."""
    try:
        from ..exporter import exporter
    except Exception:                                   # dev fallback
        import exporter
    try:
        text = exporter.export_text(doc, validate=validate)
    except exporter.ExportError as e:
        raise CSpaceError(str(e))

    s, c0, _motions = _parse(text)

    root = exporter._find_root(doc)
    part_names = list(root.HipairParts)
    containers = []
    for n in part_names:
        obj = doc.getObject(n)
        if obj is None:
            raise CSpaceError("part container '%s' is missing" % n)
        try:
            containers.append((obj, exporter._find_solid(obj)))
        except exporter.ExportError as e:
            raise CSpaceError(str(e))

    # The config point is the LIVE configuration, read directly off the
    # containers via exporter._config_of (the same source live_point uses and
    # the exporter writes).  Do NOT rely on the c0 tail the exporter emits only
    # when a bbox block is present — a bbox-less document would otherwise plot
    # the point at the origin.
    c0 = []
    for i, (container, solid) in enumerate(containers):
        if i >= len(s.parts):
            break
        c = exporter._config_of(container, solid)
        c0.append(c)
        s.parts[i].x = c

    pairs = []
    for pi, pair in enumerate(s.pairs):
        ia = s.parts.index(pair.a)
        ib = s.parts.index(pair.b)
        regions = _pair_drawables(pair)
        curves = [loop for r in regions for loop in r["loops"]]
        cfg, apart = _config_point(pair)
        pairs.append({
            "index": pi, "ia": ia, "ib": ib,
            "name_a": pair.a.name, "name_b": pair.b.name,
            "rot_a": pair.a.rot, "rot_b": pair.b.rot,
            "bbox": list(pair.bbox),
            "regions": regions, "curves": curves,
            "config": cfg, "apart": apart,
        })

    # trajectory: event-simulate the motion from the live config and project it
    # into each pair's c-space (#23).  simulate() mutates the System's transient
    # sim state — parts.x/v/traversed and pairs.free/traversed/region/edge — but
    # NOT the cached arrangement geometry (regions/glregions, what enclosing_region
    # and the drawables read).  Restore the cached System to its pre-simulate
    # state after EVERY pass so no live path (now or later) sees stale sim flags.
    def _run_sim(mots):
        rows = []
        saved_x = [p.x for p in s.parts]
        try:
            s.simulate(list(c0), mots, rows)
        except Exception:                              # never fail the compute
            rows = []
        for p, xv in zip(s.parts, saved_x):
            p.x = xv
            p.v = 0.0
            p.traversed = False
        for spair in s.pairs:
            spair.free = False
            spair.traversed = False
            spair.region = None
            spair.edge = [0, 0]
        return rows

    traj = _run_sim(_motions)
    traj_forward = traj                  # the pure forward pass from c0 — what
    # the original C++ viewer ANIMATES (kept unstitched for playback, #27: the
    # backward pass below is a DIFFERENT physical path for non-reversible
    # mechanisms — reversing camera's ratchet swings the pawl through free
    # space on branches the forward motion never takes).
    # The core simulates FORWARD only — each Motion's velocities in their file
    # direction — so a motion that blocks (an edited profile that jams) or a
    # live config sitting mid-motion leaves the whole BACKWARD reach of the
    # motion unexplored, and the drawn trajectory (and the snapped-branch
    # highlight) covers only half the feasible motion (#41).  Simulate the
    # reverse motion too (phases in reverse order, every velocity negated) and
    # stitch reversed(backward) + forward into one trajectory through c0.
    # Skipped when any pair's live config is penetrating: the stitched
    # junction would bury the #34 spurious connector mid-trajectory, out of
    # reach of _trim_leading_penetration's leading-points trim.
    n1 = len(s.parts) + 1
    back = []
    if (_motions and len(traj) >= n1
            and all(_config_real(s.pairs[pr["index"]], pr["curves"],
                                 pr["bbox"], *pr["config"]) for pr in pairs)):
        back_motions = []
        for m in _motions[::-1]:
            bm = _core.system.Motion(m.time)
            for e in m.elts:
                bm.elts.append(_core.system.MotionElt(e.part, -e.v))
            back_motions.append(bm)
        back = _run_sim(back_motions)
        if len(back) > n1:                   # it moved beyond the initial row
            rows = [back[i:i + n1] for i in range(0, len(back) - n1 + 1, n1)]
            rows.reverse()                   # back-jam … c0
            stitched = []
            for row in rows[:-1]:            # drop the duplicated c0 row
                stitched.extend([-row[0]] + row[1:])   # time relative to now
            traj = stitched + traj
    nparts = len(s.parts)
    for pr in pairs:
        pair = s.pairs[pr["index"]]
        # THE trajectory — drawn solid, snapped, scrubbed, played — is the
        # FORWARD pass only: the file's motion program, exactly what the
        # original C++ viewer draws.  The #41 BACKWARD pass (the reversed
        # program) is kept as a visually-distinct overlay (dashed/faint, not
        # snappable): for a non-reversible mechanism it is a DIFFERENT
        # physical path — reversing camera's ratchet swings the pawl through
        # free space on branches the forward motion never takes (Brad).
        fsegs = _trajectory_segments(
            traj_forward, nparts, pr["ia"], pr["ib"], pr["rot_a"], pr["rot_b"])
        # drop the leading connector from a penetrating live config to the
        # nearest contact curve (#34) — a real trajectory starts on a curve /
        # in a free region, never inside a penetration zone.  traj_trim keeps
        # trajectory_row_interp's point↔row mapping aligned past the trim.
        pr["trajectory"], pr["traj_trim"] = _trim_leading_penetration(
            fsegs, pair, pr["curves"], pr["bbox"])
        if len(back) > n1:
            bsegs = _trajectory_segments(
                back, nparts, pr["ia"], pr["ib"], pr["rot_a"], pr["rot_b"])
            pr["trajectory_back"], _bt = _trim_leading_penetration(
                bsegs, pair, pr["curves"], pr["bbox"])
        else:
            pr["trajectory_back"] = []

    cache = LiveCache(system=s, part_names=part_names,
                      containers=containers, signature=_signature(doc, root))
    # `traj` kept raw: flat rows of (t, x0..x_{nparts-1}) — EVERY part's config
    # per sim step.  Dragging a pair's point along the trajectory scrubs the
    # whole mechanism through these rows (trajectory_row_interp /
    # set_all_configs): the other parts' positions are determined by the same
    # simulation the trajectory was projected from (Brad).
    # "traj_forward": the unstitched forward rows — the C++ viewer's animation
    # (playback); "traj": the #41 jam-to-jam stitch (scrub + display).
    return {"parts": [p.name for p in s.parts], "c0": list(c0),
            "pairs": pairs, "cache": cache, "traj": traj,
            "traj_forward": traj_forward}


# ── live (point-only) recompute ───────────────────────────────────────────────

class LiveCache:
    """Holds the parsed System + free regions so a Placement-only change can
    move the config point WITHOUT re-exporting, re-arranging, or re-triangulating.

    The c-space background (regions, bbox, curves) depends only on the parts'
    shapes + DOFs, which are static while a part is dragged — only its
    Placement changes.  live_point() re-derives c0 from the live Placements
    via exporter._config_of and re-runs the exact containment test."""
    __slots__ = ("system", "part_names", "containers", "signature")

    def __init__(self, system, part_names, containers, signature):
        self.system = system
        self.part_names = part_names
        self.containers = containers          # list[(container, solid)] in order
        self.signature = signature


def _signature(doc, root):
    """A hash of the geometry/DOF data the c-space background depends on.
    Placement changes do NOT affect it (so dragging a part is a point-only
    update); sketch/DOF/structure changes do (so the background is rebuilt)."""
    import hashlib
    h = hashlib.sha256()
    h.update(repr(list(root.HipairPairs)).encode())
    for n in root.HipairParts:
        obj = doc.getObject(n)
        if obj is None:
            continue
        try:
            from ..exporter import exporter
            solid = exporter._find_solid(obj)
        except Exception:
            continue
        h.update(b"|P|")
        h.update(repr(solid.HipairMotion).encode())
        h.update(repr(list(solid.HipairOrigin)).encode())
        h.update(repr(list(solid.HipairAxis)).encode())
        h.update(repr(list(solid.HipairSlices)).encode())
        if "HipairSkippedSlices" in solid.PropertiesList:
            h.update(repr(solid.HipairSkippedSlices).encode())
        for sn in solid.HipairSlices:
            ext = doc.getObject(sn)
            if ext is None:
                continue
            sk = ext.Base
            h.update(b"|S|")
            h.update(repr(list(sk.HipairLoopSizes)).encode())
            h.update(repr(list(sk.HipairEdgeIdx)).encode())
            h.update(repr(list(sk.HipairEdgeIn)).encode())
            # slice z-extents are load-bearing for the c-space background:
            # cspace() only pairs slices whose z-intervals overlap, so a change
            # to the extrusion length, Reversed flag, or sketch z-Placement
            # changes which slice-pairs produce contact Regions.  Hash the
            # exact values the exporter uses for lb/ub (exporter.py:322-325).
            try:
                length = ext.LengthFwd.Value if hasattr(ext.LengthFwd, "Value") \
                    else float(ext.LengthFwd)
                h.update(repr((length, ext.Reversed)).encode())
                h.update(repr(sk.Placement.Base.z).encode())
            except Exception:
                pass
            for g in sk.Geometry:
                try:
                    h.update(repr(g.TypeId).encode())
                    if g.TypeId == "Part::GeomLineSegment":
                        h.update(repr((g.StartPoint.x, g.StartPoint.y,
                                       g.EndPoint.x, g.EndPoint.y)).encode())
                    else:
                        # hash the circle data FIRST: a full Part::GeomCircle
                        # has no StartPoint, and reading it raised before the
                        # center/radius were hashed — so editing a full circle
                        # never changed the signature and the Live observer
                        # kept serving a silently stale c-space (#28).
                        c = g.Circle if hasattr(g, "Circle") else g
                        h.update(repr((c.Center.x, c.Center.y,
                                       c.Radius)).encode())
                        h.update(repr((g.StartPoint.x, g.StartPoint.y,
                                       g.EndPoint.x, g.EndPoint.y)).encode())
                except Exception:
                    pass
    return h.hexdigest()


def signature(doc):
    """Current document signature (for cache-invalidation checks)."""
    try:
        from ..exporter import exporter
    except Exception:
        import exporter
    root = exporter._find_root(doc)
    return _signature(doc, root)


def live_point(doc, cache, check_signature=True):
    """Recompute only the config point + apart flag per pair from the live
    Placements, reusing the cached System and free regions.  Returns a list of
    (config (x,y), apart) per pair (same order as cache.system.pairs), or None
    if the document's geometry signature changed (caller should fall back to a
    full compute_document).

    Does NOT re-export, re-arrange, or re-triangulate — c0 is read directly off
    the containers via exporter._config_of, mirroring the exporter's
    signed-angle / DOF-axis logic exactly.

    ``check_signature`` re-hashes the document geometry/DOF to validate the
    cache (the observer path).  Pass ``False`` on the interactive drag path: a
    drag writes Placements only, and ``_signature`` deliberately excludes
    Placements, so the signature cannot change mid-drag — re-hashing every
    mousemove is O(total geometry) for nothing.  The drag began from a
    cache the observer had already kept fresh, and ``_drag_end`` re-runs a
    full ``live_refresh`` (signature checked) so a stale cache is still caught
    on release."""
    if cache is None or cache.system is None:
        return None
    try:
        from ..exporter import exporter
    except Exception:
        import exporter
    try:
        root = exporter._find_root(doc)
    except Exception:
        return None
    if check_signature and _signature(doc, root) != cache.signature:
        return None                            # geometry/DOF changed -> rebuild
    s = cache.system
    try:
        for i, (container, solid) in enumerate(cache.containers):
            if i >= len(s.parts):
                break
            s.parts[i].x = exporter._config_of(container, solid)
    except Exception:
        return None
    out = []
    for pair in s.pairs:
        out.append(_config_point(pair))
    return out


def set_pair_config(cache, pair_result, cx, cy):
    """Drive the two parts of `pair_result` to the c-space config (cx, cy) by
    writing their FreeCAD Placements (the inverse of _config_of, via
    exporter.set_config), then classify the point against the cached arrangement.
    Returns ((cx, cy), apart).  Used by the interactive c-space drag (#21): the
    caller wraps the writes in a document transaction and lets the 3D view
    refresh from the Placement changes.  Scope: the single-DOF parts the current
    hipair format supports (cache.containers[ia|ib] are the pair's two parts)."""
    try:
        from ..exporter import exporter
    except Exception:                                   # dev fallback
        import exporter
    ca = cache.containers[pair_result["ia"]]
    cb = cache.containers[pair_result["ib"]]
    exporter.set_config(ca[0], ca[1], cx)
    exporter.set_config(cb[0], cb[1], cy)
    pair = cache.system.pairs[pair_result["index"]]
    apart = pair.enclosing_region(_core.Point(cx, cy)) is not None
    return (cx, cy), apart


def set_all_configs(cache, xs):
    """Write EVERY part's DOF config from `xs` (one value per part, in the sim
    row / container order) via exporter.set_config — the whole-mechanism writer
    for trajectory scrubbing (a drag riding the trajectory must move all parts,
    not just the dragged pair's two: the other parts' positions follow from the
    same simulated part-to-part interactions).  The caller wraps the writes in
    a document transaction."""
    try:
        from ..exporter import exporter
    except Exception:                                   # dev fallback
        import exporter
    for i, (container, solid) in enumerate(cache.containers):
        if i < len(xs):
            exporter.set_config(container, solid, xs[i])


def trajectory_row_interp(results, cache, pr, cx, cy):
    """Every part's config at the trajectory position nearest (cx, cy) in pair
    `pr`'s c-space — the whole-mechanism state at that point of the simulated
    motion.

    The pair's projected trajectory points map 1:1, in order, onto the raw
    FORWARD sim rows (``results["traj_forward"]`` — pr["trajectory"] is the
    forward pass only; _trajectory_segments walks the rows in order and only
    SPLITS at ±π wraps), so the nearest projected segment (k, k+1) plus
    its parameter u give a wrap-aware interpolation of EVERY part's config
    between rows k and k+1.  Interpolation never spans a wrap split (segments
    end there); a rotating part's own inter-row delta is wrapped to (−π, π].
    Returns a list of configs (one per part) or None when there is no
    trajectory / no rows."""
    traj = ((results or {}).get("traj_forward")
            or (results or {}).get("traj") or [])
    segs = pr.get("trajectory") or []
    nparts = len(results["parts"]) if results else 0
    n = nparts + 1
    steps = len(traj) // n if n > 1 else 0
    if not segs or steps < 1:
        return None
    x0, x1, y0, y1 = pr["bbox"]
    wx = (x1 - x0) or 1.0
    wy = (y1 - y0) or 1.0
    px, py = (cx - x0) / wx, (cy - y0) / wy
    best = None                                   # (d2, row k, u)
    k0 = 0
    for seg in segs:
        m = len(seg)
        if m == 1:
            ax, ay = (seg[0][0] - x0) / wx, (seg[0][1] - y0) / wy
            d2 = (px - ax) ** 2 + (py - ay) ** 2
            if best is None or d2 < best[0]:
                best = (d2, k0, 0.0)
        for i in range(m - 1):
            a, b = seg[i], seg[i + 1]
            ax, ay = (a[0] - x0) / wx, (a[1] - y0) / wy
            dx = (b[0] - x0) / wx - ax
            dy = (b[1] - y0) / wy - ay
            L2 = dx * dx + dy * dy
            u = 0.0 if L2 < 1e-18 else max(
                0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
            d2 = (px - ax - u * dx) ** 2 + (py - ay - u * dy) ** 2
            if best is None or d2 < best[0]:
                best = (d2, k0 + i, u)
        k0 += m
    if best is None:
        return None
    _d2, k, u = best
    # the #34 leading-penetration trim dropped `traj_trim` projected points
    # (== raw rows) off the front — shift back into raw-row coordinates
    k += int(pr.get("traj_trim", 0) or 0)
    if k >= steps:
        return None                               # projection/rows mismatch
    k2 = min(k + 1, steps - 1)
    out = []
    for i in range(nparts):
        a = traj[k * n + 1 + i]
        b = traj[k2 * n + 1 + i]
        d = b - a
        try:
            rot = bool(cache.system.parts[i].rot)
        except Exception:
            rot = False
        if rot:                                   # never interpolate across ±π
            while d > _PI:
                d -= 2.0 * _PI
            while d < -_PI:
                d += 2.0 * _PI
        out.append(a + u * d)
    return out