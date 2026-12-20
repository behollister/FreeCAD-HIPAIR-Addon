# -*- coding: utf-8 -*-
# hipair/guide/variation.py — the "why c-space?" intro walk-through (#38).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude Fable 5.
#
# A short guided demo for new users, offered as the FIRST option in the
# walk-through picker: build an ex/ mechanism in one step, show its exact
# c-space, then perform three scripted profile edits — change the radius of
# one arc segment of the 3-arc cam (keeping its endpoints), flatten that
# lobe's tip to a line chord, and notch a rectangular pocket into the
# follower's cavity — recomputing after each, so the user watches the
# configuration space change with the geometry.  The payoff is the point of
# hipair: the c-space is the exact, closed-form consequence of the part
# boundaries, recomputed in milliseconds — no grid sampling.
#
# The demo is a FIXED scripted scenario (3arc.hip) so the narration can state
# exactly what the user will see: the cam's three identical arcs give the
# c-space its three-lobed structure; deepening one arc's bulge fattens that
# cam lobe and splits the free space (3 → 5 free regions); flattening that
# lobe's tip adds a line edge and opens two more pockets (5 → 7); notching the
# follower's cavity adds four line edges and RESHAPES the boundary at constant
# count (7 → 7; the raw arrangement emits two phantom slivers there, dropped
# by the #43 validation).  Each edit adds line edges to the boundaries — only
# line segments and circular arcs are supported.  tools/variation_check.py
# asserts those numbers headlessly against the shipped 3arc.hip.

import math

import FreeCAD
import Part

try:
    from ..importer import assembly, seed
except Exception:                                     # pragma: no cover
    assembly = seed = None

try:
    from . import tour_panel
except Exception:                                     # pragma: no cover
    tour_panel = None


#: the sample input the demo is scripted around (must be in the picker's files)
EXAMPLE = "3arc.hip"

#: radius of the cam's three identical boundary arcs in 3arc.hip
OLD_RADIUS = 8.660254037844387

#: the scripted edit: the arc keeps its endpoints, its radius becomes this
#: (a deeper bulge — the smallest legal radius is the half-chord, ~4.33)
NEW_RADIUS = 5.0

#: second scripted edit: the radius-edited lobe's tip is flattened to a line
#: chord.  CAM_FLAT_FRAC in (0,1) is how far from the tip toward the arc's
#: endpoints the chord sits (0 = at the tip = no-op, 1 = the whole lobe
#: flattened to the p0-p1 chord).  0.8 leaves short arcs near the endpoints
#: and a wide flat — a new line edge on the cam.
CAM_FLAT_FRAC = 0.8

#: third scripted edit: a rectangular pocket cut OUTWARD into the follower's
#: frame material from the inner cavity's top wall (a recess the cam can
#: swing into).  Four new line edges on the follower.
FOLLOWER_POCKET_X0 = -2.0
FOLLOWER_POCKET_X1 = 2.0
FOLLOWER_POCKET_DEPTH = 0.6

#: what the shipped 3arc.hip produces after each scripted edit (asserted by
#: tools/variation_check.py so the narration below can't go stale silently):
#: 3 free regions built -> 5 after the radius edit -> 7 after the cam flat
#: -> still 7 after the follower pocket (the pocket RESHAPES the free-space
#: boundary without changing the region count — the raw arrangement emits 9,
#: but two are phantom slivers from degenerate contact curves, dropped by the
#: exact-predicate validation in cspace._drop_phantom_regions; addon #43).
REGIONS_BEFORE = 3
REGIONS_AFTER = 5                 # after the radius edit (kept for callers)
REGIONS_AFTER_CAM = 7             # after the cam-flat step
REGIONS_AFTER_FOLLOWER = 7        # after the follower-pocket step (reshaped)


class VariationError(RuntimeError):
    pass


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def _gui(cmd, note=None):
    return ("<p><i>GUI: <b>%s</b>%s</i></p>"
            % (cmd, " — %s" % note if note else ""))


def _table(rows):
    return ("<table cellpadding='1' cellspacing='0'>"
            + "".join("<tr><td><code>%s</code>&nbsp;</td><td>= %s</td></tr>"
                      % (k, v) for k, v in rows)
            + "</table>")


def _show_cspace(doc):
    try:
        from ..cspace import cspace_panel
        cspace_panel.show_cspace_dock(doc)
    except Exception as e:
        FreeCAD.Console.PrintWarning(
            "HIPAIR intro demo: could not open the c-space dock: %s\n" % e)


def _cam_sketch(doc):
    """The sketch of the demo mechanism's first part (the 3-arc cam)."""
    from ..exporter import exporter
    root = exporter._find_root(doc)
    if not list(root.HipairParts):
        raise VariationError("the assembly has no parts — run the build step")
    container = doc.getObject(root.HipairParts[0])
    solid = exporter._find_solid(container)
    sketch = getattr(solid, "Base", None)
    if sketch is None or sketch.TypeId != "Sketcher::SketchObject":
        raise VariationError("could not locate the cam's boundary sketch")
    return sketch


def find_arc(sketch, radius=OLD_RADIUS, tol=1e-6):
    """Geometry index of the first arc segment with the given radius.
    Radius-keyed (not index-keyed) so the step still finds its arc when it
    re-runs after a Back/undo, whatever the geometry order is by then."""
    for gi, geo in enumerate(sketch.Geometry):
        if (geo.TypeId == "Part::GeomArcOfCircle"
                and abs(geo.Radius - radius) < tol):
            return gi
    raise VariationError(
        "no arc of radius %.6g in sketch '%s' — was the profile already "
        "edited?" % (radius, sketch.Name))


def change_arc_radius(sketch, gi, new_r):
    """Replace arc `gi` with an arc through the SAME endpoints whose radius
    is `new_r`, bulging to the same side — the loop stays closed, only the
    arc's curvature changes.  The replacement is delete + re-add (FreeCAD's
    SketchObject has no in-place geometry setter); the #28 bookkeeping
    rebuild re-chains the loop by endpoint proximity on the next validate /
    export / c-space compute, so the changed geometry order is fine.
    Returns the old radius."""
    geo = sketch.Geometry[gi]
    if geo.TypeId != "Part::GeomArcOfCircle":
        raise VariationError("geometry %d is not an arc segment" % gi)
    p0, p1 = geo.StartPoint, geo.EndPoint
    old_r = geo.Radius
    m = (p0 + p1) * 0.5
    h = (p1 - p0).Length / 2.0
    if new_r < h * (1.0 + 1e-9):
        raise VariationError(
            "radius %.6g is smaller than the half-chord %.6g — no arc "
            "through the endpoints exists" % (new_r, h))
    # unit direction from the chord midpoint toward the arc's bulge
    mid = geo.value((geo.FirstParameter + geo.LastParameter) / 2.0)
    b = mid - m
    b = b * (1.0 / b.Length)
    # minor arc (center behind the chord): sagitta r - sqrt(r^2 - h^2);
    # major arc (bulge wraps past the center): r + sqrt(r^2 - h^2)
    lam0 = (geo.Center - m).dot(b)
    s2 = new_r - math.sqrt(new_r * new_r - h * h)
    if lam0 > 0:
        s2 = new_r + math.sqrt(new_r * new_r - h * h)
    m2 = m + b * s2
    sketch.delGeometries([gi])
    sketch.addGeometry(Part.Arc(p0, m2, p1), False)
    return old_r


def _follower_sketch(doc):
    """The sketch of the demo mechanism's second part (the sliding follower
    frame)."""
    from ..exporter import exporter
    root = exporter._find_root(doc)
    if len(root.HipairParts) < 2:
        raise VariationError("the assembly has no follower — run the build step")
    container = doc.getObject(root.HipairParts[1])
    solid = exporter._find_solid(container)
    sketch = getattr(solid, "Base", None)
    if sketch is None or sketch.TypeId != "Sketcher::SketchObject":
        raise VariationError("could not locate the follower's boundary sketch")
    return sketch


def find_edited_lobe(sketch, radius=NEW_RADIUS, tol=1e-6):
    """Geometry index of the first arc segment with the given radius — by
    default the lobe just deepened (NEW_RADIUS).  Radius-keyed (not
    index-keyed) so the step still finds its arc after a Back/undo, whatever
    the geometry order is by then."""
    for gi, geo in enumerate(sketch.Geometry):
        if (geo.TypeId == "Part::GeomArcOfCircle"
                and abs(geo.Radius - radius) < tol):
            return gi
    raise VariationError(
        "no arc of radius %.6g in sketch '%s' — was the profile already "
        "edited?" % (radius, sketch.Name))


def truncate_lobe_tip(sketch, gi, cut_frac=CAM_FLAT_FRAC):
    """Replace arc `gi` with [arc, line chord, arc] — flatten the lobe's tip
    into a flat.  `cut_frac` in (0,1): how far from the tip toward the arc's
    endpoints the chord sits (0 = at the tip = no-op, 1 = the whole lobe
    flattened to the p0-p1 chord).  Adds one line edge to the cam boundary;
    the loop stays closed (the #28 bookkeeping re-chains by endpoint
    proximity on the next validate / c-space compute).  Geometric angles are
    derived with atan2 — FreeCAD's arc FirstParameter/LastParameter carry an
    offset, not the raw angle, so the raw params can't be used directly."""
    geo = sketch.Geometry[gi]
    if geo.TypeId != "Part::GeomArcOfCircle":
        raise VariationError("geometry %d is not an arc segment" % gi)
    C, r = geo.Center, geo.Radius
    p0, p1 = geo.StartPoint, geo.EndPoint
    mid_tip = geo.value((geo.FirstParameter + geo.LastParameter) / 2.0)

    def ang(P):
        return math.atan2(P.y - C.y, P.x - C.x)

    def unwrap(a, ref):
        while a - ref < -math.pi:
            a += 2 * math.pi
        while a - ref > math.pi:
            a -= 2 * math.pi
        return a

    a0 = ang(p0)
    a1 = unwrap(ang(p1), a0)
    atip = unwrap(ang(mid_tip), a0)
    half = (a1 - a0) / 2.0
    a_left = atip - half * cut_frac
    a_right = atip + half * cut_frac

    def pt(a):
        return FreeCAD.Vector(C.x + r * math.cos(a), C.y + r * math.sin(a), 0)

    p_left, p_right = pt(a_left), pt(a_right)
    p_mid1 = pt((a0 + a_left) / 2.0)   # on the arc between p0 and p_left
    p_mid2 = pt((a_right + a1) / 2.0)  # on the arc between p_right and p1
    sketch.delGeometries([gi])
    sketch.addGeometry(Part.Arc(p0, p_mid1, p_left), False)
    sketch.addGeometry(Part.LineSegment(p_left, p_right), False)
    sketch.addGeometry(Part.Arc(p_right, p_mid2, p1), False)


def find_cavity_wall(sketch, side="top"):
    """Geometry index of the inner cavity wall on the given side ('top' /
    'bottom' / 'left' / 'right').  The inner cavity is the smaller of the
    follower's two rectangular loops (|coord| ~ 4.38 vs the outer ~ 5.38)."""
    horiz = side in ("top", "bottom")
    want_max = side in ("top", "right")
    best = None
    for gi, geo in enumerate(sketch.Geometry):
        if geo.TypeId != "Part::GeomLineSegment":
            continue
        p0, p1 = geo.StartPoint, geo.EndPoint
        if horiz:
            if abs(p0.y - p1.y) > 1e-9:
                continue
            coord = p0.y
        else:
            if abs(p0.x - p1.x) > 1e-9:
                continue
            coord = p0.x
        if not (4.0 < abs(coord) < 5.0):       # inner cavity, not the outer
            continue
        good = coord if want_max else -coord
        if best is None or good > best[1]:
            best = (gi, good)
    if best is None:
        raise VariationError("no %s cavity wall in sketch '%s'"
                             % (side, sketch.Name))
    return best[0]


def add_cavity_pocket(sketch, edge_gi, x0, x1, depth=FOLLOWER_POCKET_DEPTH):
    """Replace the cavity wall `edge_gi` (horizontal or vertical) with a
    5-segment rectangular pocket protruding OUTWARD (into the frame material)
    by `depth`, spanning x (or y) in [min(x0,x1), max(x0,x1)].  Adds four line
    edges to the follower boundary; the loop stays closed (the #28 bookkeeping
    re-chains by endpoint proximity on the next validate / c-space compute)."""
    geo = sketch.Geometry[edge_gi]
    if geo.TypeId != "Part::GeomLineSegment":
        raise VariationError("geometry %d is not a line segment" % edge_gi)
    p0, p1 = geo.StartPoint, geo.EndPoint
    dx, dy = p1.x - p0.x, p1.y - p0.y
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L            # a perpendicular to the edge
    mx, my = (p0.x + p1.x) / 2.0, (p0.y + p1.y) / 2.0
    if nx * mx + ny * my < 0:           # flip to point away from the cavity center
        nx, ny = -nx, -ny
    horiz = abs(dx) >= abs(dy)
    t0 = (x0 - p0.x) / dx if horiz else (x0 - p0.y) / dy
    t1 = (x1 - p0.x) / dx if horiz else (x1 - p0.y) / dy
    ta, tb = min(t0, t1), max(t0, t1)   # order the cut points along the edge

    def at(t):
        return FreeCAD.Vector(p0.x + dx * t, p0.y + dy * t, 0)

    a, b = at(ta), at(tb)
    a_out = FreeCAD.Vector(a.x + nx * depth, a.y + ny * depth, 0)
    b_out = FreeCAD.Vector(b.x + nx * depth, b.y + ny * depth, 0)
    sketch.delGeometries([edge_gi])
    sketch.addGeometry(Part.LineSegment(p0, a), False)
    sketch.addGeometry(Part.LineSegment(a, a_out), False)
    sketch.addGeometry(Part.LineSegment(a_out, b_out), False)
    sketch.addGeometry(Part.LineSegment(b_out, b), False)
    sketch.addGeometry(Part.LineSegment(b, p1), False)


def build_variation_walkthru(doc, model, name=EXAMPLE):
    """Return the intro-demo TourSteps: build `model` (the 3-arc cam) in one
    step, show its c-space, then three scripted profile edits that each add
    line edges and recompute the c-space — change one cam arc's radius (3 → 5
    free regions), flatten that lobe's tip to a line chord (5 → 7), and notch a
    pocket into the follower's cavity (7 → 7: the boundary reshapes, the count
    holds) — and wrap up."""
    if assembly is None or tour_panel is None:
        raise VariationError("the hipair importer/tour modules are unavailable")
    nparts = len(model["parts"])
    npairs = len(model["pairs"])
    pnames = [p["name"] for p in model["parts"]]
    steps = []

    def _build():
        assembly.build_assembly(model, doc=doc)
        doc.recompute()
        if seed is not None:
            seed.ensure_oblique_view(doc)

    steps.append(tour_panel.TourStep(
        "Build the mechanism",
        _gui("Import HIPAIR File…", "the demo builds it in one go; the other "
             "walk-through entries replay it step by step")
        + ("<ul>"
           "<li><b>%s</b> — a cam of <b>three identical arc segments</b> "
           "(radius ≈ 8.66) that rotates, inside a rectangular follower frame "
           "that slides.</li>"
           "<li>This step builds the whole assembly at once, exactly as "
           "importing the file would.</li>"
           "<li>hipair boundaries are <b>line segments and circular arcs "
           "only</b> — that is what makes the exact, closed-form c-space "
           "possible.  The edits below add line edges to both parts to make "
           "the c-space change obvious.</li>" % _esc(name))
        + tour_panel.CSPACE_WARNINGS_NOTE
        + "</ul>"
        + _table([("parts", "%d (%s)" % (nparts, _esc(", ".join(pnames)))),
                  ("pairs", "%d" % npairs),
                  ("cam boundary", "3 arc segments, r ≈ 8.66 + a hub circle")]),
        _build))

    steps.append(tour_panel.TourStep(
        "Show the c-space — before",
        _gui("Show C-Space…")
        + "<ul>"
          "<li>The plot's axes are the two degrees of freedom: the cam's "
          "rotation angle (−π…π) and the follower's slide position.</li>"
          "<li><b>White</b> = the parts are apart (free); <b>grey</b> = they "
          "overlap (blocked); <b>black curves</b> = exact contact.</li>"
          "<li>The <b>config point</b> is <b>blue = APART</b> (free, inside a "
          "region), <b>green = CONTACT</b> (the parts touch — on a contact "
          "curve, which the motion path rides), or <b>red = PENETRATING</b> "
          "(overlap, blocked — a point near a curve but overlapping is red).  "
          "Drag it to feel the difference between contact and penetration.</li>"
          "<li>Count the structure: <b>%d free regions</b>, bounded by "
          "<b>%d contact-curve chains</b> — the three-lobed pattern comes "
          "straight from the cam's three identical arcs.</li>"
          "<li>Remember this picture: the next step changes one of those "
          "arcs.</li>" % (REGIONS_BEFORE, REGIONS_BEFORE)
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>",
        lambda: _show_cspace(doc)))

    def _edit():
        sketch = _cam_sketch(doc)
        gi = find_arc(sketch)
        change_arc_radius(sketch, gi, NEW_RADIUS)
        doc.recompute()

    steps.append(tour_panel.TourStep(
        "Edit the profile — change one arc's radius",
        _gui("Sketcher", "double-click the cam's sketch and replace an arc — "
             "the demo scripts exactly that edit")
        + "<ul>"
          "<li>One of the cam's three arcs is replaced by an arc through the "
          "<b>same endpoints</b> with a <b>smaller radius</b> — a deeper "
          "bulge, so that cam lobe gets fatter.  The boundary stays "
          "closed.</li>"
          "<li>Watch the c-space dock: it flags itself <b>stale</b> — a "
          "geometry edit never silently recomputes the plot.</li>"
          "</ul>"
        + _table([("arc radius", "%.6g → %.6g (endpoints kept)"
                   % (OLD_RADIUS, NEW_RADIUS)),
                  ("smallest legal radius", "the half-chord, ≈ 4.33"),
                  ("loop bookkeeping", "rebuilt automatically on the next "
                   "validate / c-space compute")]),
        _edit))

    steps.append(tour_panel.TourStep(
        "Recompute the c-space — after the radius edit",
        _gui("Show C-Space…", "or press Refresh on the stale panel")
        + "<ul>"
          "<li>The same mechanism, one arc changed — and the configuration "
          "space reorganizes: <b>%d free regions → %d</b>, bounded by "
          "<b>%d contact-curve chains</b>.  The fatter lobe splits the free "
          "space into new pockets.</li>"
          "<li>Every curve was recomputed <b>exactly, in closed form</b> — "
          "no grid sampling, no re-meshing, milliseconds.</li>"
          "<li>That is the point of hipair: the c-space is a live, exact "
          "consequence of the part geometry you edit.  The next two steps "
          "add <b>line edges to both parts</b> to make the change even more "
          "obvious.</li>" % (REGIONS_BEFORE, REGIONS_AFTER, REGIONS_AFTER)
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>",
        lambda: _show_cspace(doc)))

    def _add_cam_flat():
        sketch = _cam_sketch(doc)
        gi = find_edited_lobe(sketch)
        truncate_lobe_tip(sketch, gi)
        doc.recompute()
        _show_cspace(doc)

    steps.append(tour_panel.TourStep(
        "Add a flat to the cam lobe",
        _gui("Sketcher", "replace the deepened lobe's tip with a line chord")
        + "<ul>"
          "<li>The lobe just deepened now gets its <b>tip flattened</b>: the "
          "arc is replaced by two short arcs and a <b>line chord</b> across the "
          "tip — a new <b>line edge</b> on the cam.  The boundary stays "
          "closed; only the tip's curvature changes.</li>"
          "<li>The c-space recomputes (the panel went stale on the edit, then "
          "Refresh): <b>%d regions → %d</b>.  The flattened lobe changes which "
          "configs stay free — two new pockets appear.</li>"
          % (REGIONS_AFTER, REGIONS_AFTER_CAM)
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>",
        _add_cam_flat))

    def _add_follower_pocket():
        sketch = _follower_sketch(doc)
        edge = find_cavity_wall(sketch, "top")
        add_cavity_pocket(sketch, edge, FOLLOWER_POCKET_X0,
                          FOLLOWER_POCKET_X1)
        doc.recompute()
        _show_cspace(doc)

    steps.append(tour_panel.TourStep(
        "Add a pocket to the follower cavity",
        _gui("Sketcher", "notch the follower's inner cavity outward")
        + "<ul>"
          "<li>The follower's inner cavity gets a <b>rectangular pocket</b> "
          "cut outward into the frame (four new <b>line edges</b>) — a recess "
          "toward which the cam lobes swing.</li>"
          "<li>Recompute: the count <b>stays at %d regions</b> — but compare "
          "the plots: the contact curves near the jam band <b>reshape</b>, "
          "and the jam configurations shift.  Not every edit changes the "
          "c-space's <i>structure</i>; this one bends its <i>shape</i>.</li>"
          "<li>Both parts have gained line edges, and every c-space curve "
          "stayed <b>exact and closed-form</b> — recomputed in milliseconds.  "
          "That is hipair: <b>%d → %d → %d</b> regions, then a reshape at "
          "constant count — one edit at a time.</li>"
          % (REGIONS_AFTER_FOLLOWER,
             REGIONS_BEFORE, REGIONS_AFTER, REGIONS_AFTER_CAM)
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>",
        _add_follower_pocket))

    steps.append(tour_panel.TourStep(
        "Where to go next",
        "<ul>"
        "<li><b>Drag the config dot</b> in the c-space plot — the 3-D parts "
        "follow; toggle <b>Snap</b> to ride a motion branch.</li>"
        "<li>Edit the sketch yourself (lines and arcs, kept closed) and press "
        "<b>Refresh</b> — any profile change works the same way.</li>"
        "<li>Run the walk-through again and pick a mechanism to <b>recreate "
        "from scratch</b>, substep by substep.</li>"
        "<li><b>HIPAIR Help…</b> documents every command, the c-space dock's "
        "controls, and this demo.</li>"
        "</ul>",
        None))

    return steps
