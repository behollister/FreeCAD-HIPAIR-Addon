# -*- coding: utf-8 -*-
# hipair/guide/gears.py — the guided two-involute-gear walk-through.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort high).
#
# A worked example of the curve-sampling pipeline: build two meshing
# involute gears with the FreeCAD Gear Workbench (freecad.gears), turn each
# gear's 2-D tooth outline into a HIPAIR part, and compute the pair's exact
# contact-curve c-space.  A gear pair is a textbook HIGHER kinematic pair —
# two parts NOT jointed together that interact only through tooth contact —
# so its c-space contact curves ARE the mesh-contact locus.
#
# Involute flanks are BSplines, which the exact c-space core (line + arc
# only) cannot take directly.  The addon SAMPLES every non-native profile
# curve into a line-segment polyline at export, bounded by the
# HipairSampleTolerance chordal deflection; a finer tolerance samples the
# flanks more densely -> a finer exact c-space.  This is what lets the exact
# planar-arrangement method handle real CAD profiles.
#
# The gear-building helpers here are the SINGLE source of truth shared with
# tools/gear_cspace_example.py (the headless tolerance-sweep example) and
# asserted by tools/gear_walkthru_check.py.

import math

import FreeCAD

try:
    import Part
except Exception:                                     # pragma: no cover
    Part = None

try:
    from ..importer import seed
except Exception:                                     # pragma: no cover
    seed = None

try:
    from . import tour_panel
except Exception:                                     # pragma: no cover
    tour_panel = None


#: display name (the picker has no sample file for this tour)
NAME = "involute gears"

#: the demo gear pair — two equal 8-tooth gears, module 3, meshing at the
#: standard center distance (pitch radius rA + rB).  Equal teeth give a
#: symmetric mesh and a small, fast c-space.
TEETH = (8, 8)
MODULE = 3.0
HEIGHT = 2.0

#: the sampling tolerance the tour offers as the DEFAULT (world units of
#: chordal deflection).  Fine enough that the sampled polyline hugs the true
#: involute closely — on a c-space contact curve the sampled flanks touch, and
#: the true (finer) 3-D flanks then overlap by only ~this tolerance.
TOLERANCE = 0.1

#: steel-grey driver, blue driven
GEAR_A_RGBA = (150, 150, 160, 0)
GEAR_B_RGBA = (0, 120, 255, 0)

ACCURACY = 0.05


class GearError(RuntimeError):
    pass


def gears_available():
    """True when the FreeCAD Gear Workbench (freecad.gears) is importable."""
    try:
        import freecad.gears  # noqa: F401
        return True
    except Exception:
        return False


def pitch_radius(teeth, module):
    return teeth * module / 2.0


def center_distance(teeth=TEETH, module=MODULE):
    return pitch_radius(teeth[0], module) + pitch_radius(teeth[1], module)


def derived_bbox(teeth=TEETH, module=MODULE, margin=None):
    """A SQUARE workspace bbox containing both gear discs (centers at (0,0) and
    (cd,0), outer radius ~ pitch radius + module addendum).  Square on purpose:
    the JavaScript HIPAIR viewer stretches the workspace bbox to fill its canvas without
    correcting aspect, so a non-square box would squash the round gears."""
    if margin is None:
        margin = module
    cd = center_distance(teeth, module)
    oa = pitch_radius(teeth[0], module) + module + margin
    ob = pitch_radius(teeth[1], module) + module + margin
    x0, x1 = -oa, cd + ob
    ymax = max(oa, ob)
    cx = 0.5 * (x0 + x1)
    half = 0.5 * max(x1 - x0, 2.0 * ymax)              # square side / 2
    return (cx - half, cx + half, -half, half)


def gear_outline(doc, teeth, module, name):
    """The 2-D tooth outline (closed wire of line + BSpline-flank edges) of an
    involute gear, centered at the origin.  Requires freecad.gears."""
    from freecad.gears.involutegear import InvoluteGear
    o = doc.addObject("Part::FeaturePython", name)
    InvoluteGear(o)
    o.num_teeth = int(teeth)
    o.module = "%g mm" % module
    o.height = "%g mm" % HEIGHT
    doc.recompute()
    planar = [f for f in o.Shape.Faces if abs(f.normalAt(0, 0).z) > 0.9]
    if not planar:
        doc.removeObject(o.Name)
        raise GearError("gear %r produced no planar face" % name)
    bottom = min(planar, key=lambda f: f.CenterOfMass.z)
    wire = bottom.OuterWire
    doc.removeObject(o.Name)
    return wire


def build_gear_part(doc, teeth, module, origin, name, rgba=None,
                    config_val=0.0):
    """One HIPAIR rotate part built from an involute-gear outline placed at
    `origin`, rotated to `config_val` (radians).  The involute flanks come in
    as BSplines; the loop rebuild derives the loop bookkeeping and the
    exporter samples them to line segments."""
    if seed is None or Part is None:
        raise GearError("the hipair seed / Part modules are unavailable")
    wire = gear_outline(doc, teeth, module, name + "_raw")
    c = seed.create_part(doc, name, motion="rotate", origin=origin,
                         config_val=config_val, rgba=rgba)
    sk = seed.create_sketch(doc, c, 0.0)
    for e in wire.OrderedEdges:
        cc = e.Curve
        if cc.TypeId == "Part::GeomLine":
            sk.addGeometry(Part.LineSegment(e.Vertexes[0].Point,
                                            e.Vertexes[-1].Point), False)
        else:
            sk.addGeometry(cc, False)                 # BSpline involute flank
    for p in ("HipairLoopSizes", "HipairEdgeIdx", "HipairEdgeIn"):
        if p not in sk.PropertiesList:                # empty -> loop rebuild
            sk.addProperty("App::PropertyIntegerList", p, "hipair", "")
    doc.recompute()
    seed.extrude_slice(doc, c, sk, 0.0, HEIGHT)
    return c


#: pressure angle for the analytic involute (degrees) — the Gear Workbench
#: default; the involute of the base circle r*cos(pressure_angle)
PRESSURE_ANGLE_DEG = 20.0


def analytic_outline_points(teeth, module, num=8, pressure_angle_deg=PRESSURE_ANGLE_DEG):
    """The gear's 2-D tooth outline as a list of (x, y) points sampled from the
    TRUE involute (via pygears' InvoluteTooth), centered at the origin — with
    every vertex lying exactly on the analytic involute/root/tip curves.

    This is the "sample the involute directly" path: one approximation stage
    (analytic curve -> line-segment polyline), controlled by `num` points per
    flank.  Contrast build_gear_part(), which reads the Gear Workbench's
    B-spline outline (the workbench first fits a B-spline through ~20 analytic
    points) and lets the exporter re-sample THAT — two approximation stages.
    Requires freecad.gears (which ships pygears)."""
    import math
    from pygears.involute_tooth import InvoluteTooth
    from pygears._functions import rotation
    g = InvoluteTooth()
    g.m_n = float(module)
    g.pressure_angle = float(pressure_angle_deg) * math.pi / 180.0
    g.undercut = False
    # match the FreeCAD Gear Workbench InvoluteGear defaults so the analytic
    # gear is the SAME size as build_gear_part's (pygears defaults shift=0.5,
    # which would profile-shift the teeth and spoil the mesh at cd = rA+rB)
    g.shift = 0.0
    g.clearance = 0.25
    g.backlash = 0.0
    g.head = 0.0
    g.num_teeth = int(teeth)
    g._update()
    tooth = g.points(num=int(num))                    # one tooth's point-arrays
    pts = []
    for k in range(int(teeth)):
        rk = rotation(g.phipart * k)                  # transforms an array of pts
        for seg in tooth:
            for p in rk(seg):
                pts.append((float(p[0]), float(p[1])))
    out = []                                          # drop consecutive dups
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-7:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0],
                                   out[0][1] - out[-1][1]) < 1e-7:
        out.pop()
    return out


def build_analytic_gear_part(doc, teeth, module, origin, name, rgba=None,
                             config_val=0.0, num=8):
    """One HIPAIR rotate part built from the analytic involute outline as LINE
    SEGMENTS directly (native geometry — the exporter samples nothing).  The
    'sample the involute directly' counterpart to build_gear_part()."""
    if seed is None or Part is None:
        raise GearError("the hipair seed / Part modules are unavailable")
    pts = analytic_outline_points(teeth, module, num=num)
    if len(pts) < 3:
        raise GearError("analytic outline for %r degenerated" % name)
    c = seed.create_part(doc, name, motion="rotate", origin=origin,
                         config_val=config_val, rgba=rgba)
    sk = seed.create_sketch(doc, c, 0.0)
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        sk.addGeometry(Part.LineSegment(FreeCAD.Vector(a[0], a[1], 0.0),
                                        FreeCAD.Vector(b[0], b[1], 0.0)), False)
    for p in ("HipairLoopSizes", "HipairEdgeIdx", "HipairEdgeIn"):
        if p not in sk.PropertiesList:
            sk.addProperty("App::PropertyIntegerList", p, "hipair", "")
    doc.recompute()
    seed.extrude_slice(doc, c, sk, 0.0, HEIGHT)
    return c


# ── simple (non-involute) tooth geometries — the tooth-geometry comparison ───────────────
# Involute flanks give conjugate action (a constant velocity ratio, a smooth
# continuous mesh).  Simple tooth shapes do not, and the c-space shows the
# defects: PLAY (wide free slack) and JAMMING (the free channel pinches to
# zero).  Both shapes below are native line segments — no Gear Workbench, no
# curve sampling — which also isolates the tooth-GEOMETRY effect from the
# involute route's sampling approximation.

#: triangle tooth addendum/dedendum (× module)
_TRIANGLE_HT = 1.0
#: pegged (square peg) tooth width as a fraction of the half-pitch
#: (1.0 = tooth as wide as the gap); the flat faces bind quickly
_PEGGED_WIDTH = 0.7
#: pegged teeth mesh AT the pitch-tangent centre distance — the point is that
#: they jam there (flat faces only wiggle a little before binding)
PEGGED_CD_FACTOR = 1.0


def triangle_outline_points(teeth, module):
    """`teeth` sharp triangular teeth as a star polygon of (x, y) points
    (native line segments), centered at the origin."""
    rp = pitch_radius(teeth, module)
    r_tip = rp + _TRIANGLE_HT * module
    r_root = rp - _TRIANGLE_HT * module
    pts = []
    for k in range(int(teeth)):
        a = 2.0 * math.pi * k / teeth
        pts.append((r_root * math.cos(a), r_root * math.sin(a)))    # valley
        b = a + math.pi / teeth
        pts.append((r_tip * math.cos(b), r_tip * math.sin(b)))      # tip
    return pts


def pegged_outline_points(teeth, module):
    """`teeth` square PEGS (rectangular teeth, radial sides + flat tops) around
    the pitch circle, as a line-segment polygon of (x, y) points (native).
    Flat tooth faces cannot roll, so a meshed pair only turns a little before
    the faces bind — the c-space shows contact + jamming with tiny free
    windows.  (Cylindrical pins were tried first but engage all-or-nothing —
    jam or free-wheel — and a pin gear's hub circle is concentric with the
    rotation centre, which is degenerate for the rotate-arc contact core.)"""
    rp = pitch_radius(teeth, module)
    r_tip = rp + module
    r_root = rp - module
    beta = _PEGGED_WIDTH * math.pi / (2.0 * teeth)     # tooth half-angle
    pts = []
    for k in range(int(teeth)):
        t = 2.0 * math.pi * k / teeth
        for ang, r in ((t - beta, r_root), (t - beta, r_tip),
                       (t + beta, r_tip), (t + beta, r_root)):
            pts.append((r * math.cos(ang), r * math.sin(ang)))
    return pts


def simple_outline_points(kind, teeth, module):
    if kind == "triangle":
        return triangle_outline_points(teeth, module)
    if kind == "pegged":
        return pegged_outline_points(teeth, module)
    raise GearError("unknown simple-tooth kind %r" % kind)


def build_simple_gear_part(doc, kind, teeth, module, origin, name, rgba=None,
                           config_val=0.0):
    """One HIPAIR rotate part with SIMPLE (non-involute) teeth — `kind` is
    'triangle' or 'pegged' — as native line segments (no Gear Workbench)."""
    if seed is None or Part is None:
        raise GearError("the hipair seed / Part modules are unavailable")
    pts = simple_outline_points(kind, teeth, module)
    if len(pts) < 3:
        raise GearError("outline for %r degenerated" % name)
    c = seed.create_part(doc, name, motion="rotate", origin=origin,
                         config_val=config_val, rgba=rgba)
    sk = seed.create_sketch(doc, c, 0.0)
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        sk.addGeometry(Part.LineSegment(FreeCAD.Vector(a[0], a[1], 0.0),
                                        FreeCAD.Vector(b[0], b[1], 0.0)), False)
    for p in ("HipairLoopSizes", "HipairEdgeIdx", "HipairEdgeIn"):
        if p not in sk.PropertiesList:
            sk.addProperty("App::PropertyIntegerList", p, "hipair", "")
    doc.recompute()
    seed.extrude_slice(doc, c, sk, 0.0, HEIGHT)
    return c


def _root(doc):
    from ..exporter import exporter, sampling
    root = exporter._find_root(doc)
    if root is None:
        raise GearError("no HipairModel root — run the earlier steps")
    sampling.ensure_properties(root)
    return root


def _set_tolerance(doc, tol):
    root = _root(doc)
    root.HipairSampleCurves = True
    root.HipairSampleTolerance = float(tol)


def _choose_sampling(doc):
    """Pop the Curve Sampling dialog (modal), pre-filled with the tour's
    default tolerance, and apply the user's choice.  If they cancel — or when
    running headless — the default is applied so the tour still computes."""
    from ..importer import seed_dialog
    root = _root(doc)
    current = {"enabled": True, "tolerance": TOLERANCE,
               "max_segments": int(root.HipairSampleMaxSegments)}
    res = seed_dialog.show_sampling_dialog(current=current)
    if res is None:                                   # canceled / headless
        res = current
    root.HipairSampleCurves = True                    # always on (gear flanks)
    root.HipairSampleTolerance = float(res["tolerance"])
    root.HipairSampleMaxSegments = int(res["max_segments"])


def _show_cspace(doc):
    try:
        from ..cspace import cspace_panel
        cspace_panel.show_cspace_dock(doc)
    except Exception as e:                            # pragma: no cover
        FreeCAD.Console.PrintWarning(
            "HIPAIR gear tour: could not open the c-space dock: %s\n" % e)


def _gui(cmd, note=None):
    return ("<p><i>GUI: <b>%s</b>%s</i></p>"
            % (cmd, " — %s" % note if note else ""))


def _table(rows):
    return ("<table cellpadding='1' cellspacing='0'>"
            + "".join("<tr><td><code>%s</code>&nbsp;</td><td>= %s</td></tr>"
                      % (k, v) for k, v in rows)
            + "</table>")


def build_gear_walkthru(doc):
    """Return the guided two-gear TourSteps: New Assembly -> set the sampling
    tolerance -> build the driver gear -> build the meshing driven gear -> set
    the workspace bbox -> add the contact pair -> Show C-Space -> wrap-up."""
    if seed is None or tour_panel is None:
        raise GearError("the hipair seed / tour modules are unavailable")
    if not gears_available():
        raise GearError("the FreeCAD Gear Workbench (freecad.gears) is not "
                        "installed — add it from the Addon Manager")

    tA, tB = TEETH
    rA, rB = pitch_radius(tA, MODULE), pitch_radius(tB, MODULE)
    cd = center_distance()
    bbox = derived_bbox()
    #: mesh phase: offset the driven gear by half a tooth so a tooth of B
    #: sits in a gap of A (a clean interleaved mesh, not tooth-on-tooth)
    phase = math.pi / tB

    steps = []

    steps.append(tour_panel.TourStep(
        "Two involute gears: sampling a real CAD profile",
        "<p>This tour builds a meshing pair of <b>involute spur gears</b> "
        "with the FreeCAD <i>Gear Workbench</i> and computes their exact "
        "<b>configuration-space contact curves</b>.</p>"
        "<ul>"
        "<li>A gear pair is a textbook <b>higher kinematic pair</b>: two "
        "parts <i>not jointed together</i> that interact only through "
        "<b>tooth contact</b> — exactly what HIPAIR models.  The c-space "
        "contact curves <i>are</i> the mesh-contact locus.</li>"
        "<li>Involute tooth flanks are <b>B-spline</b> curves.  The exact "
        "c-space works in <b>line segments and circular arcs</b>, so the "
        "addon <b>samples</b> every other profile curve into a "
        "line-segment polyline at export — bounded by a <b>tolerance</b> "
        "you set.  Finer tolerance &rarr; denser samples &rarr; a finer "
        "exact c-space.</li>"
        "<li>The demo pair: two <b>%d-tooth</b> gears, module <b>%g</b>, "
        "meshing at the standard center distance.</li>"
        % (tA, MODULE)
        + tour_panel.CSPACE_WARNINGS_NOTE
        + "</ul>",
        None))

    steps.append(tour_panel.TourStep(
        "New HIPAIR Assembly",
        _gui("New HIPAIR Assembly…")
        + "<ul>"
          "<li>Create the empty <code>HipairModel</code> root — the "
          "container the later steps fill in (gears, pair, workspace "
          "bbox).</li>"
          "</ul>"
        + _table([("HipairParts, HipairPairs", "[], [] — filled below")]),
        lambda: seed.new_assembly(doc), back_stop=True))

    steps.append(tour_panel.TourStep(
        "Choose the sampling tolerance",
        _gui("Curve Sampling…", "a dialog opens — pick a tolerance, or keep "
             "the default")
        + "<ul>"
        "<li>This step opens the <b>Curve Sampling</b> dialog.  The involute "
        "flanks are sampled to line segments whose greatest deviation from "
        "the true curve is at most this <b>tolerance</b> (chordal deflection, "
        "in model units).</li>"
        "<li>The default is <b>%g</b> — a good balance for this pitch.  "
        "Smaller values trace the flank more tightly (more segments, so a "
        "longer c-space computation).</li>"
        "<li>The tolerance also sets how closely the c-space matches the real "
        "gears: on a contact curve the <i>sampled</i> flanks just touch, so "
        "the true 3-D flanks overlap by only about this much — a finer "
        "tolerance shrinks that.</li>"
        "</ul>" % TOLERANCE
        + _table([("HipairSampleCurves", "True (default)"),
                  ("HipairSampleTolerance", "%g (default)" % TOLERANCE)]),
        lambda: _choose_sampling(doc)))

    def _add_driver():
        build_gear_part(doc, tA, MODULE, (0.0, 0.0), "gearA",
                        rgba=GEAR_A_RGBA, config_val=0.0)
        seed.fit_view(doc)

    steps.append(tour_panel.TourStep(
        "Build the driver gear",
        _gui("Add HIPAIR Part…", "the tour builds the gear outline for you")
        + "<ul>"
          "<li>A rotating part <b>gearA</b> at the origin: DOF "
          "<b>rotate</b> about its center.</li>"
          "<li>Its boundary is the gear's <b>2-D tooth outline</b> — the "
          "root/tip lines plus the B-spline involute flanks — extracted "
          "from the Gear Workbench solid.</li>"
          "</ul>"
        + _table([("HipairMotion", "rotate about (0, 0)"),
                  ("teeth / module", "%d / %g" % (tA, MODULE)),
                  ("pitch radius", "%g" % rA)]),
        _add_driver))

    def _add_driven():
        build_gear_part(doc, tB, MODULE, (cd, 0.0), "gearB",
                        rgba=GEAR_B_RGBA, config_val=phase)
        seed.fit_view(doc)

    steps.append(tour_panel.TourStep(
        "Build the driven gear (meshed)",
        _gui("Add HIPAIR Part…", "the tour builds the gear outline for you")
        + "<ul>"
          "<li>A second rotating part <b>gearB</b>, placed at the "
          "<b>center distance %g</b> along x (pitch radius <b>%g</b> + "
          "<b>%g</b>) so the pitch circles touch.</li>"
          "<li>Rotated by <b>half a tooth</b> so a tooth of B seats in a "
          "gap of A — a clean interleaved mesh rather than tooth-on-tooth."
          "</li>"
          "</ul>" % (cd, rA, rB)
        + _table([("HipairMotion", "rotate about (%g, 0)" % cd),
                  ("teeth / module", "%d / %g" % (tB, MODULE)),
                  ("mesh phase", "half tooth (%.3g rad)" % phase)]),
        _add_driven))

    steps.append(tour_panel.TourStep(
        "Set the workspace bbox",
        _gui("Set Workspace BBox…")
        + "<ul>"
          "<li>The workspace bounding box <b>(%.4g, %.4g, %.4g, %.4g)</b> — "
          "the region the c-space is computed over, sized to contain both "
          "gear discs.</li>"
          "</ul>" % bbox
        + _table([("HipairBBox", "[%.4g, %.4g, %.4g, %.4g]" % bbox)]),
        lambda: seed.set_bbox(doc, bbox)))

    steps.append(tour_panel.TourStep(
        "Declare the contact pair",
        _gui("Add HIPAIR Pair…")
        + "<ul>"
          "<li>Declare that <b>gearA ↔ gearB</b> interact through contact "
          "(accuracy %.3g) — the record the c-space computes per pair.</li>"
          "</ul>" % ACCURACY
        + _table([("root.HipairPairs[0]", "[0, 1, %.3g]" % ACCURACY)]),
        lambda: seed.add_pair(doc, 0, 1, acc=ACCURACY)))

    steps.append(tour_panel.TourStep(
        "Show the c-space",
        _gui("Show C-Space…")
        + "<ul>"
          "<li>The plot's axes are the two gears' <b>rotation angles</b>.  "
          "<b>White</b> = the gears turn freely, <b>grey</b> = teeth "
          "overlap, <b>black curves</b> = exact tooth contact — sampled "
          "flank against sampled flank.</li>"
          "<li>Read it: a <b>repeating band of free cells</b>, one per "
          "meshing phase, separated by the contact curves where a tooth "
          "of one gear meets a flank of the other.  Turning the driver by "
          "one tooth pitch advances the pattern by one cell — the "
          "geometry of the mesh, read straight off the c-space.</li>"
          "<li><b>Drag the config dot</b>: blue = apart, green = contact, "
          "red = penetrating; the 3-D gears follow.</li>"
          "<li>On a <b>contact</b> (green) config the <i>sampled</i> flanks "
          "just touch; the true 3-D flanks are a hair finer, so they may "
          "<b>overlap slightly</b> — about the sampling tolerance you chose.  "
          "Choose a finer tolerance for a tighter fit.</li>"
          "</ul>"
        + tour_panel.CSPACE_WARNINGS_REMINDER,
        lambda: _show_cspace(doc), on_back=lambda: _show_cspace(doc)))

    steps.append(tour_panel.TourStep(
        "Make it yours",
        "<ul>"
        "<li><b>Change the tolerance</b> — set "
        "<code>HipairSampleTolerance</code> smaller and press "
        "<b>Refresh</b> on the c-space dock: the flanks sample more "
        "densely and the contact curves sharpen.</li>"
        "<li><b>Change the gears</b> — different tooth counts or module "
        "give a different mesh and c-space; rebuild the outline the same "
        "way (Gear Workbench solid &rarr; bottom-face outer wire).</li>"
        "<li><b>Export Validate…</b> writes this assembly out as a "
        "<code>.hip</code> file, the gear flanks already sampled to line "
        "segments.</li>"
        "</ul>",
        None))

    return steps


# ── tooth-geometry comparison walk-through ──────────────────────────────
# Build three meshing pairs in one assembly — involute, triangle, pegged — and
# read the difference off the c-space grid: involute gives conjugate action (a
# clean regular partition, a smooth mesh); simple teeth show PLAY (free slack)
# and JAMMING (a fragmented / pinched partition).  Needs the Gear Workbench for
# the involute reference.

#: the three demo pairs stack vertically; N teeth / module for all of them
TOOTH_N = 8
#: coarse sampling tolerance for the involute reference here — this demo only
#: needs the mesh TOPOLOGY, not flank fidelity, so sample the flanks loosely to
#: keep the three-pair c-space fast (a fine tolerance made FreeCAD hang)
TOOTH_DEMO_TOL = 0.4
_TOOTH_COLORS = {"involute": (150, 150, 160, 0),
                 "triangle": (255, 140, 0, 0),
                 "pegged": (0, 120, 255, 0)}


def _tooth_layout():
    """(rp, cd, pcd, dy) for the demo: pitch radius, meshing center distance,
    the looser pegged center distance, and the vertical spacing between pairs."""
    rp = pitch_radius(TOOTH_N, MODULE)
    cd = 2.0 * rp
    pcd = PEGGED_CD_FACTOR * cd
    dy = 2.6 * (rp + MODULE)
    return rp, cd, pcd, dy


def tooth_demo_bbox():
    """A SQUARE workspace bbox covering all three stacked pairs (square so the
    JavaScript viewer doesn't squash the round gears)."""
    rp, cd, pcd, dy = _tooth_layout()
    m = rp + 2.0 * MODULE
    x0, x1 = -m, pcd + m
    y0, y1 = -m, 2.0 * dy + m
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    half = 0.5 * max(x1 - x0, y1 - y0)
    return (cx - half, cx + half, cy - half, cy + half)


def _build_involute_pair(doc, y):
    rp, cd, pcd, dy = _tooth_layout()
    c = _TOOTH_COLORS["involute"]
    build_gear_part(doc, TOOTH_N, MODULE, (0.0, y), "involuteA", rgba=c)
    build_gear_part(doc, TOOTH_N, MODULE, (cd, y), "involuteB", rgba=c,
                    config_val=math.pi / TOOTH_N)
    seed.fit_view(doc)


def _build_simple_pair(doc, kind, y, cd):
    c = _TOOTH_COLORS[kind]
    build_simple_gear_part(doc, kind, TOOTH_N, MODULE, (0.0, y),
                           kind + "A", rgba=c)
    build_simple_gear_part(doc, kind, TOOTH_N, MODULE, (cd, y),
                           kind + "B", rgba=c, config_val=math.pi / TOOTH_N)
    seed.fit_view(doc)


def build_tooth_geometry_walkthru(doc):
    """Return the guided tooth-geometry TourSteps: three meshing pairs
    (involute / triangle / pegged), then Show C-Space to compare their exact
    configuration spaces side by side."""
    if seed is None or tour_panel is None:
        raise GearError("the hipair seed / tour modules are unavailable")
    if not gears_available():
        raise GearError("the FreeCAD Gear Workbench (freecad.gears) is not "
                        "installed — add it from the Addon Manager")
    rp, cd, pcd, dy = _tooth_layout()
    bbox = tooth_demo_bbox()
    steps = []

    steps.append(tour_panel.TourStep(
        "Why involute? Tooth geometry in the c-space",
        "<p>Gear teeth are <b>involute</b> for a reason.  This tour builds "
        "three meshing <b>%d-tooth</b> pairs — involute, straight "
        "<b>triangle</b> teeth, and square <b>pegged</b> teeth — "
        "and reads the difference straight off their exact "
        "configuration spaces.</p>"
        "<ul>"
        "<li>Involute flanks give <b>conjugate action</b>: a constant velocity "
        "ratio, a smooth continuous mesh &rarr; a <b>clean, regular</b> "
        "c-space partition.</li>"
        "<li>Simple teeth do not, and the c-space shows the defects: "
        "<b>play</b> (wide free slack — the gear wiggles without driving) and "
        "<b>jamming</b> (the free channel fragments or pinches to zero — dead "
        "spots).</li>"
        "<li>The triangle and pegged gears are plain line/arc primitives (no "
        "Gear Workbench, no curve sampling) — so this isolates the tooth "
        "<i>geometry</i> from everything else.</li>"
        % TOOTH_N
        + tour_panel.CSPACE_WARNINGS_NOTE
        + "</ul>",
        None))

    steps.append(tour_panel.TourStep(
        "New HIPAIR Assembly",
        _gui("New HIPAIR Assembly…")
        + "<ul><li>Create the empty <code>HipairModel</code> root that the "
          "three pairs fill in.  The involute flanks are sampled loosely "
          "(tolerance %g) — this demo only needs the mesh pattern, not flank "
          "fidelity, so the three-pair c-space stays fast.</li></ul>"
          % TOOTH_DEMO_TOL,
        lambda: (seed.new_assembly(doc), _set_tolerance(doc, TOOTH_DEMO_TOL)),
        back_stop=True))

    steps.append(tour_panel.TourStep(
        "The involute reference pair",
        _gui("Add HIPAIR Part…", "the tour builds both gears")
        + "<ul>"
          "<li>A meshing <b>involute</b> pair at the bottom of the workspace "
          "(center distance %g).  This is the reference: proper conjugate "
          "action.</li>"
          "<li>The flanks are B-splines, sampled to line segments at export "
          "(see the two-gear tour); the point here is the tooth "
          "<i>shape</i>.</li>"
          "</ul>" % cd,
        lambda: _build_involute_pair(doc, 0.0)))

    steps.append(tour_panel.TourStep(
        "The triangle-tooth pair",
        _gui("Add HIPAIR Part…", "the tour builds both gears")
        + "<ul>"
          "<li>A pair with sharp <b>triangular</b> teeth (straight flanks to a "
          "point) at the same center distance — plain line segments.</li>"
          "<li>Straight flanks are <b>not</b> conjugate: the velocity ratio "
          "swings and the tips interfere.</li>"
          "</ul>",
        lambda: _build_simple_pair(doc, "triangle", dy, cd)))

    steps.append(tour_panel.TourStep(
        "The pegged (square-peg) pair",
        _gui("Add HIPAIR Part…", "the tour builds both gears")
        + "<ul>"
          "<li>A pair with square <b>pegs</b> — rectangular teeth, flat faces "
          "— at the same center distance.</li>"
          "<li>Flat faces cannot roll like an involute flank, so the meshed "
          "teeth <b>bind</b> almost at once: the pair barely rotates before "
          "the faces jam.</li>"
          "</ul>",
        lambda: _build_simple_pair(doc, "pegged", 2.0 * dy, pcd)))

    steps.append(tour_panel.TourStep(
        "Set the workspace bbox",
        _gui("Set Workspace BBox…")
        + "<ul><li>A square workspace box <b>(%.4g, %.4g, %.4g, %.4g)</b> "
          "covering all three pairs.</li></ul>" % bbox,
        lambda: seed.set_bbox(doc, bbox)))

    steps.append(tour_panel.TourStep(
        "Declare the three contact pairs",
        _gui("Add HIPAIR Pair…")
        + "<ul><li>Declare <b>involuteA↔involuteB</b>, "
          "<b>triangleA↔triangleB</b>, and <b>peggedA↔peggedB</b> — one "
          "c-space cell each.</li></ul>",
        lambda: [seed.add_pair(doc, 0, 1, acc=ACCURACY),
                 seed.add_pair(doc, 2, 3, acc=ACCURACY),
                 seed.add_pair(doc, 4, 5, acc=ACCURACY)]))

    steps.append(tour_panel.TourStep(
        "Compare the c-spaces",
        _gui("Show C-Space…")
        + "<ul>"
          "<li>The dock shows a <b>grid of three cells</b>, one per pair — the "
          "two gears' rotation angles on the axes; <b>white</b> = apart, "
          "<b>grey</b> = teeth overlap, <b>black</b> = exact contact.</li>"
          "<li><b>Involute</b>: a clean, <b>regular</b> partition — one free "
          "cell per meshing phase, in a repeating band.  Conjugate action: the "
          "driver turns continuously with a consistent mesh.</li>"
          "<li><b>Triangle</b>: the partition <b>fragments</b> into many small "
          "free pockets separated by blocked slivers — <b>play</b> (slack) and "
          "<b>jamming</b> (pinches) all along the mesh, no smooth handoff.</li>"
          "<li><b>Pegged</b>: mostly <b>blocked</b>, cut by contact curves into "
          "a row of <b>tiny free slivers</b> — the flat faces touch and jam "
          "almost immediately, so the pair can only wiggle a little between "
          "contacts.  Contact everywhere, rotation nowhere.</li>"
          "<li><b>Drag a config dot</b> in each cell to feel the difference: "
          "the involute path is a tight channel; the simple teeth give a "
          "sloppy, broken one.</li>"
          "</ul>"
        + tour_panel.CSPACE_WARNINGS_REMINDER,
        lambda: _show_cspace(doc), on_back=lambda: _show_cspace(doc)))

    steps.append(tour_panel.TourStep(
        "Takeaway",
        "<ul>"
        "<li>The involute profile is the tooth shape whose contact geometry "
        "gives a clean, repeating c-space — a smooth, backlash-controlled "
        "mesh.</li>"
        "<li>Simple tooth shapes are cheaper to draw but their c-space is "
        "fragmented (play + jamming) or degenerate — the exact configuration "
        "space makes the trade-off visible.</li>"
        "<li><code>tools/gear_tooth_geometry_example.py</code> computes the "
        "same comparison headlessly with numbers (free-region counts and "
        "free-space fractions).</li>"
        "</ul>",
        None))

    return steps
