# -*- coding: utf-8 -*-
# hipair/importer/seed.py — seed an empty HIPAIR assembly from scratch (#33).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class) and Claude Fable 5.
#
# The counterpart to assembly.build_assembly: instead of consuming a parsed
# .hip model, it creates the HipairModel root + parts from user input so a
# mechanism can be designed entirely inside FreeCAD.  Reuses the importer's
# own building blocks (_store_model_meta, _build_part, _slice_extrusion,
# _store_dof, _rest_placement) so a seeded part is structurally identical to
# an imported one — the Sketcher-edit + #28 loop-rebuild + Export Validate +
# Show C-Space + export paths all work on it unmodified.
#
# Phase 1 (#33): New HIPAIR Assembly (the root + defaults) + Add HIPAIR Part
# (one single-slice part with an empty sketch the user draws in).
# Phase 2 (#33): declare contact pairs (Add HIPAIR Pair… dock) + edit the
# workspace bbox (Set Workspace BBox…), so a multi-part from-scratch assembly
# drives Show C-Space and a round-trip export.

import json

import FreeCAD

try:
    from . import assembly
except Exception:                                     # pragma: no cover
    assembly = None


class SeedError(Exception):
    """A from-scratch seeding step could not be completed."""


# Default workspace bbox (xmin xmax ymin ymax) for a fresh assembly — a
# generous 100x100 around the origin; the user edits HipairBBox on the root
# as needed.
DEFAULT_BBOX = (-50.0, 50.0, -50.0, 50.0)

# A visible default part color (red), applied to the solid's ViewObject after
# recompute (matches build_assembly's post-recompute coloring).  Not stored
# as HipairColor — the exporter defaults the raw RGBA when that property is
# absent, and the validator only warns on a missing HipairColor (non-blocking).
DEFAULT_COLOR = (220, 20, 20)


def fit_view(doc=None):
    """Zoom the 3D view to fit all geometry, so newly-added from-scratch
    geometry (a tiny new sketch / extrusion) isn't shown in an extreme
    closeup.  No-op headlessly (and if there's no active view)."""
    if not FreeCAD.GuiUp:
        return
    try:
        import FreeCADGui
        mdi = FreeCADGui.activeDocument() if hasattr(FreeCADGui,
                                                       "activeDocument") else None
        if mdi is not None:
            view = mdi.activeView() if hasattr(mdi, "activeView") else None
            if view is not None and hasattr(view, "fitAll"):
                view.fitAll()
    except Exception:
        pass


def ensure_oblique_view(doc=None):
    """Rotate the 3D view to isometric when it looks straight down the ±z
    (extrusion) axis — in an orthographic top view an extrusion grows along
    the viewing direction and doesn't show at all.  An already-oblique user
    orientation is left alone.  No-op headlessly."""
    if not FreeCAD.GuiUp:
        return
    try:
        import FreeCADGui
        mdi = FreeCADGui.activeDocument() if hasattr(FreeCADGui,
                                                       "activeDocument") else None
        view = mdi.activeView() if (mdi is not None and
                                    hasattr(mdi, "activeView")) else None
        if view is None or not hasattr(view, "getViewDirection") or \
                not hasattr(view, "viewIsometric"):
            return
        d = view.getViewDirection()
        n = _math.sqrt(d.x * d.x + d.y * d.y + d.z * d.z)
        if n > 1e-12 and abs(d.z) / n > 0.99:   # within ~8° of straight down ±z
            view.viewIsometric()
    except Exception:
        pass


# ── DOF ranges (Phase 2 follow-up) ───────────────────────────────────────────
#
# A rotate part's configuration is an angle, so its c-space axis is ALWAYS
# [-pi, +pi] (a full revolution) — never the workspace bbox.  A translate
# part's configuration is a signed distance along its axis, so its axis range
# is the reach of the part's origin within the workspace bbox along that axis.
# These ranges live in HipairPars ([mcode, ox, oy, 0, range_min, range_max,
# axis_angle]); the exporter reads pars[4]/pars[5] for the c-space domain and
# defaults translate parts to [-pi, pi] when HipairPars is absent — wrong for a
# from-scratch part, so seed.py sets HipairPars explicitly.

import math as _math


def _normalize_axis(axis):
    """Unit-length 2D axis; a zero axis defaults to +x."""
    ax, ay = float(axis[0]), float(axis[1])
    n = _math.hypot(ax, ay)
    if n < 1e-12:
        return (1.0, 0.0)
    return (ax / n, ay / n)


def _motion_code(motion, axis):
    """hipair motion code p0: 3 rotate, 1 x-translate, 2 y-translate, 4 angled."""
    if motion == "rotate":
        return 3.0
    ax, ay = axis
    if abs(ax - 1.0) < 1e-9 and abs(ay) < 1e-9:
        return 1.0
    if abs(ay - 1.0) < 1e-9 and abs(ax) < 1e-9:
        return 2.0
    return 4.0


def _translate_range(origin, axis, bbox):
    """The signed-distance range [t_min, t_max] a translate part's origin can
    move along its (unit) axis while staying inside the workspace bbox."""
    ox, oy = origin
    tc, ts = axis
    xmin, xmax, ymin, ymax = bbox
    bounds = []
    for c, lo, hi, o in ((tc, xmin, xmax, ox), (ts, ymin, ymax, oy)):
        if abs(c) < 1e-12:
            continue                              # no constraint along this axis
        lo_t = (lo - o) / c
        hi_t = (hi - o) / c
        if lo_t > hi_t:
            lo_t, hi_t = hi_t, lo_t
        bounds.append((lo_t, hi_t))
    if not bounds:
        return (-1.0, 1.0)                        # degenerate; tiny default
    t_min = max(b[0] for b in bounds)
    t_max = min(b[1] for b in bounds)
    if t_min > t_max:                             # origin outside the bbox
        t_min, t_max = t_max, t_min
    if t_min == t_max:                            # zero-width — pad it
        t_min, t_max = t_min - 1.0, t_max + 1.0
    return (t_min, t_max)


def _part_pars(motion, origin, axis, bbox):
    """HipairPars for a from-scratch part: [mcode, ox, oy, 0, rmin, rmax,
    axis_angle].  Rotate -> [-pi, pi]; translate -> the bbox reach along the
    axis."""
    mcode = _motion_code(motion, axis)
    ox, oy = float(origin[0]), float(origin[1])
    if motion == "rotate":
        rmin, rmax = -_math.pi, _math.pi
        axis_angle = 0.0
    else:
        rmin, rmax = _translate_range(origin, axis, bbox)
        axis_angle = _math.atan2(axis[1], axis[0]) if mcode == 4.0 else 0.0
    return [mcode, ox, oy, 0.0, rmin, rmax, axis_angle]


def new_assembly(doc=None, bbox=DEFAULT_BBOX):
    """Create an empty HipairModel root in `doc` (the active document, or a
    fresh one) with default header fields, no parts, no pairs, and a workspace
    bbox.  Returns the root object.  Raises SeedError if the document already
    holds a HipairModel root (clear it first, or pick another document)."""
    if assembly is None:
        raise SeedError("the hipair importer package is unavailable")
    if doc is None:
        doc = FreeCAD.ActiveDocument or FreeCAD.newDocument("HipairAssembly")
    if assembly.find_hipair_root(doc) is not None:
        raise SeedError(
            "the active document already has a HipairModel root — use the "
            "existing assembly, or remove it first (importing a different "
            ".hip file onto it prompts before replacing it)")
    model = {
        "type": 1, "version": 1, "nlinkages": 0, "nfpairs": 0,
        "pairs": [], "motions": [], "float2": [],
        "bbox": [float(v) for v in bbox],
        "parts": [], "c0": [],
    }
    root = assembly._store_model_meta(doc, model, [])
    if root is None:
        raise SeedError("could not create the HipairModel root")
    doc.recompute()
    FreeCAD.Console.PrintMessage(
        "HIPAIR: seeded an empty assembly in '%s' — use Add HIPAIR Part to "
        "build it up from sketches\n" % (doc.Label or doc.Name))
    return root


# ── finer-grained from-scratch primitives (the walk-through plays these out
# step-by-step: create the empty App::Part container, create an empty Sketcher
# sketch, draw the boundary loop(s), then extrude the sketch into a solid) ──


def create_part(doc, name, motion="rotate", origin=(0.0, 0.0),
                axis=(1.0, 0.0), config_val=0.0, pars=None, rgba=None):
    """Create an empty App::Part container placed at its rest configuration and
    carrying the DOF props (which extrude_slice moves onto the solid once its
    first slice exists).  `pars` defaults like add_part's (derived from the DOF
    + workspace bbox).  Returns the container.  Raises SeedError without a
    HipairModel root (run New HIPAIR Assembly first)."""
    if assembly is None:
        raise SeedError("the hipair importer package is unavailable")
    if doc is None:
        doc = FreeCAD.ActiveDocument
    if doc is None:
        raise SeedError("no active document — run New HIPAIR Assembly first")
    root = _require_root(doc)
    if not name:
        raise SeedError("the part needs a name")
    if motion not in ("rotate", "translate"):
        raise SeedError("motion must be 'rotate' or 'translate', not %r" % motion)
    axis = _normalize_axis(axis)
    bbox = list(root.HipairBBox) if "HipairBBox" in root.PropertiesList \
        else list(DEFAULT_BBOX)
    # The DOF dict in the exact shape _store_dof/_rest_placement consume.
    # _store_dof keys on the PRESENCE of "pars"/"rgba", so only include them
    # with real values — a None would throw inside its try/except and silently
    # drop HipairPars AND HipairColor.
    dof = {"name": name, "motion": motion,
           "origin": (float(origin[0]), float(origin[1])), "axis": axis,
           "pars": list(pars) if pars is not None
           else _part_pars(motion, origin, axis, bbox)}
    if rgba is not None:
        dof["rgba"] = [int(v) for v in rgba]
    safe = "".join(c if (c.isalnum() or c in "_-") else "_" for c in name)
    c = doc.addObject("App::Part", safe)
    c.Label = name
    c.Placement = assembly._rest_placement(dof, float(config_val))
    # store the DOF on the container; extrude_slice moves it onto the solid
    assembly._store_dof(c, dof)
    root.HipairParts = list(root.HipairParts) + [c.Name]
    return c


def create_sketch(doc, container, lb):
    """Create an empty Sketcher sketch at z=lb for the next slice of
    `container`, added to the container right away so it draws in the part's
    assembled frame.  The user (or draw_loop) draws its boundary; the #28
    rebuild derives the loop bookkeeping on the next Export Validate / Show
    C-Space."""
    solid = _solid_of(container)
    n = len(solid.HipairSlices) if solid is not None else 0
    sk = doc.addObject("Sketcher::SketchObject",
                       "%s_slice%d_sketch" % (container.Name, n))
    sk.Placement = FreeCAD.Placement(FreeCAD.Vector(0, 0, float(lb)),
                                     FreeCAD.Rotation())
    container.addObject(sk)
    return sk


def draw_loop(sketch, loop):
    """Append one boundary loop's edges (line/arc/circle) to the sketch and
    extend the sketch's round-trip bookkeeping exactly as the importer stamps
    it: HipairLoopSizes/EdgeIdx/EdgeIn (which the #28 rebuild re-derives from
    live geometry once the user edits the sketch) plus the circle seams and raw
    arc circles, which CANNOT be re-derived from geometry — the exporter needs
    them verbatim for round-trip parity.  Endpoints are welded closed first
    (FreeCAD wires need ~1e-7; the files carry ~1e-6 gaps).  Returns the number
    of edges drawn."""
    if assembly is None:
        raise SeedError("the hipair importer package is unavailable")
    assembly._weld_loops([loop])          # per-loop weld, same tol as import
    base = len(sketch.Geometry)           # flat index of this loop's first edge
    for edge in loop:
        assembly._add_edge_geometry(sketch, edge)
    try:
        if "HipairLoopSizes" not in sketch.PropertiesList:
            sketch.addProperty("App::PropertyIntegerList", "HipairLoopSizes",
                               "hipair",
                               "edges per boundary loop, in sketch geometry order")
            sketch.addProperty("App::PropertyIntegerList", "HipairEdgeIdx",
                               "hipair", "hipair feature idx per edge")
            sketch.addProperty("App::PropertyIntegerList", "HipairEdgeIn",
                               "hipair", "hipair feature in flag per edge")
        sketch.HipairLoopSizes = list(sketch.HipairLoopSizes) + [len(loop)]
        sketch.HipairEdgeIdx = list(sketch.HipairEdgeIdx) + \
            [int(e.get("idx", 0)) for e in loop]
        sketch.HipairEdgeIn = list(sketch.HipairEdgeIn) + \
            [1 if e.get("in_") else 0 for e in loop]
        seams = {str(base + i): [list(e["p0"]), list(e["p1"])]
                 for i, e in enumerate(loop)
                 if e["kind"] == "arc"
                 and _math.hypot(e["p1"][0] - e["p0"][0],
                                 e["p1"][1] - e["p0"][1]) < assembly._EPS}
        if seams:
            if "HipairCircleSeams" not in sketch.PropertiesList:
                sketch.addProperty("App::PropertyString", "HipairCircleSeams",
                                   "hipair", "t/h seam point of full-circle "
                                   "edges (JSON, keyed by edge index)")
            merged = json.loads(sketch.HipairCircleSeams) \
                if sketch.HipairCircleSeams else {}
            merged.update(seams)
            sketch.HipairCircleSeams = json.dumps(merged)
        arcs = {str(base + i): [list(e["center"]), e["radius"]]
                for i, e in enumerate(loop)
                if e["kind"] == "arc" and str(base + i) not in seams}
        if arcs:
            if "HipairArcCircles" not in sketch.PropertiesList:
                sketch.addProperty("App::PropertyString", "HipairArcCircles",
                                   "hipair", "raw center/radius per arc edge "
                                   "from the hipair file (JSON, keyed by edge "
                                   "index)")
            merged = json.loads(sketch.HipairArcCircles) \
                if sketch.HipairArcCircles else {}
            merged.update(arcs)
            sketch.HipairArcCircles = json.dumps(merged)
    except Exception as e:
        FreeCAD.Console.PrintLog(
            "hipair seed: could not store sketch loop data: %s\n" % e)
    try:
        sketch.recompute()
    except Exception:
        pass
    return len(loop)


def extrude_slice(doc, container, sketch, lb, ub):
    """Extrude `sketch` lb->ub (solid, +z) into a Part::Extrusion, fuse it into
    the part's solid (single extrusion OR a Part::MultiFuse of all slice
    extrusions, exactly like add_slice), move the DOF props off the container
    onto the solid once it exists, and update HipairSlices in file order.  The
    solid is added to the App::Part container — exporter._find_solid and
    _solid_of walk container.Group, so a solid left outside it would export
    nothing.  Returns (extrusion, solid).  Raises SeedError on a degenerate
    slice or build failure."""
    if assembly is None:
        raise SeedError("the hipair importer package is unavailable")
    lb, ub = float(lb), float(ub)
    if ub <= lb:
        raise SeedError("slice ub must be greater than lb (got %g..%g)" % (lb, ub))
    old_solid = _solid_of(container)
    si = len(old_solid.HipairSlices) if old_solid is not None else 0
    ext = doc.addObject("Part::Extrusion", "%s_slice%d" % (container.Name, si))
    ext.Base = sketch
    ext.DirMode = "Normal"
    ext.LengthFwd = ub - lb
    ext.Reversed = False
    ext.Solid = True
    ext.TaperAngle = 0.0
    sketch.Visibility = False       # consumed by the extrusion, like the importer
    if old_solid is None:
        # first slice: this extrusion IS the solid — move the DOF props off the
        # container onto it and start its slice list (the container never has
        # HipairSlices, so add it here rather than blanket-adding absent props
        # in _copy_hipair_solid_props: the exporter keys its defaults on
        # property PRESENCE, and an empty HipairColor/HipairSkippedSlices would
        # break it)
        _copy_hipair_solid_props(container, ext)
        _strip_hipair_solid_props(container)
        if "HipairSlices" not in ext.PropertiesList:
            ext.addProperty("App::PropertyStringList", "HipairSlices", "hipair",
                            "slice extrusion object names, in file order")
        container.addObject(ext)
        solid = ext
    elif old_solid.TypeId == "Part::Extrusion":
        # second slice: fuse and move the props.  The WHOLE feature chain
        # stays inside the App::Part (#48): the old extrusion REMAINS a
        # member (the fuse links it — evicting it sent the link across the
        # GeoFeatureGroup boundary, flooding the Report View with "out of
        # the allowed scope" warnings on every recompute) and the new
        # extrusion joins too.  The tree stays clean: members claimed as a
        # fuse's children display under the fuse, not at container level.
        fuse = doc.addObject("Part::MultiFuse", "%s_solid" % container.Name)
        fuse.Shapes = [old_solid, ext]
        _copy_hipair_solid_props(old_solid, fuse)
        _strip_hipair_solid_props(old_solid)
        container.addObject(ext)
        container.addObject(fuse)
        solid = fuse
    elif old_solid.TypeId == "Part::MultiFuse":
        old_solid.Shapes = list(old_solid.Shapes) + [ext]
        container.addObject(ext)                       # keep in scope (#48)
        solid = old_solid
    else:
        raise SeedError("part solid is a %s, not an Extrusion/MultiFuse"
                        % old_solid.TypeId)
    solid.HipairSlices = list(solid.HipairSlices) + [ext.Name]
    doc.recompute()
    # A top-down orthographic view can't show the extrusion (it grows along
    # the viewing direction) — go isometric first when that's the case.
    ensure_oblique_view(doc)
    # Apply the part color to the solid's view object (matches add_part /
    # build_assembly, which color after recompute).  Headless-safe.
    if FreeCAD.GuiUp:
        try:
            vo = solid.ViewObject
            if vo is not None:
                c = list(solid.HipairColor) \
                    if "HipairColor" in solid.PropertiesList and \
                    list(solid.HipairColor) else DEFAULT_COLOR
                vo.ShapeColor = (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)
        except Exception:
            pass
    FreeCAD.Console.PrintMessage(
        "HIPAIR: extruded slice %d of '%s' (lb=%g ub=%g)\n"
        % (si, container.Label, lb, ub))
    return ext, solid


def add_part(doc, name, motion="rotate", origin=(0.0, 0.0), axis=(1.0, 0.0),
             height=1.0, slices=None, config_val=0.0, pars=None, rgba=None):
    """Add a part to the document's HipairModel assembly.

    By default creates one single-slice part: an `App::Part` container + an
    empty `Sketcher::SketchObject` (at z=0) extruded `height` along +z, with
    the DOF (`HipairMotion`/`HipairOrigin`/`HipairAxis`) + `HipairSlices`
    stamped on the solid and the loop-bookkeeping placeholders on the sketch.
    The user then draws the boundary (lines + arcs, closed) in the sketch and
    the #28 rebuild (on the next Export Validate or Show C-Space) derives the
    loop bookkeeping.

    Multi-slice parts (multiple extrusions in one part): pass `slices` — a
    list of `{"lb", "ub", "loops"}` dicts in the exact shape `reader.parse_model`
    produces.  Each slice becomes its own sketch (at z=lb) extruded lb->ub; the
    solid is the single extrusion (one slice) or a `Part::MultiFuse` of them
    (many slices); `HipairSlices` lists them in order.  When `loops` is non-empty
    the geometry is drawn into the sketch up front (this is how the all-ex
    round-trip harness reproduces a known mechanism).

    `pars` overrides the computed `HipairPars` (else it's derived from the DOF
    + workspace bbox — rotate [-pi, pi], translate the bbox reach).  `config_val`
    is the part's rest configuration (drives the container Placement).

    Returns (container, solid).  Raises SeedError if there is no HipairModel
    root or the part could not be built."""
    if assembly is None:
        raise SeedError("the hipair importer package is unavailable")
    if doc is None:
        doc = FreeCAD.ActiveDocument
    if doc is None:
        raise SeedError("no active document — run New HIPAIR Assembly first")
    root = assembly.find_hipair_root(doc)
    if root is None:
        raise SeedError(
            "no HipairModel root in the active document — run New HIPAIR "
            "Assembly first, then Add HIPAIR Part")
    if not name:
        raise SeedError("the part needs a name")
    if motion not in ("rotate", "translate"):
        raise SeedError("motion must be 'rotate' or 'translate', not %r" % motion)
    if slices is None and height <= 0:
        raise SeedError("extrusion height must be positive, not %g" % height)

    # Build a synthetic part dict in the exact shape reader.parse_model +
    # assembly._build_part / _store_dof / _rest_placement consume.  One single
    # slice with empty loops — _slice_extrusion still creates the sketch (with
    # the Hipair loop-bookkeeping properties set to empty) and the extrusion;
    # the user fills the sketch.
    axis = _normalize_axis(axis)
    bbox = list(root.HipairBBox) if "HipairBBox" in root.PropertiesList else list(DEFAULT_BBOX)
    if slices is None:
        # Center the base slice on z=0 (the mechanism plane) so the part isn't
        # floating above the origin — a planar mechanism's parts span a z-range
        # around z=0, not 0..height.
        h = float(height)
        slices = [{"lb": -h / 2.0, "ub": h / 2.0, "loops": []}]
    else:
        # normalize: each slice is {lb, ub, loops}; loops default to empty.
        slices = [{"lb": float(s.get("lb", 0.0)), "ub": float(s.get("ub", 0.0)),
                   "loops": s.get("loops", [])} for s in slices]
    part = {
        "name": name,
        "motion": motion,
        "origin": (float(origin[0]), float(origin[1])),
        "axis": axis,
        "color": DEFAULT_COLOR,
        "pars": list(pars) if pars is not None else _part_pars(motion, origin, axis, bbox),
        "slices": slices,
    }
    if rgba is not None:
        part["rgba"] = tuple(int(v) for v in rgba)    # _store_dof -> HipairColor
    # The next part index = count of already-built parts (non-empty names).
    index = sum(1 for n in root.HipairParts if n)
    container, solid, ok = assembly._build_part(doc, part, index,
                                                config_val=float(config_val))
    if not ok or container is None:
        raise SeedError("could not build part '%s'" % name)

    # Append to the root's part list (in file order).
    root.HipairParts = list(root.HipairParts) + [container.Name]
    doc.recompute()

    # Apply the part color to the solid's view object (matches build_assembly,
    # which colors after recompute).  Headless-safe.  Prefer the provided rgba
    # (so a reproduced mechanism matches its source); fall back to DEFAULT_COLOR.
    if FreeCAD.GuiUp:
        try:
            vo = solid.ViewObject
            if vo is not None:
                c = rgba if rgba is not None else DEFAULT_COLOR
                vo.ShapeColor = (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)
        except Exception:
            pass

    sketch = _sketch_of(solid)
    FreeCAD.Console.PrintMessage(
        "HIPAIR: added part '%s' (%s) — draw its boundary in sketch '%s', "
        "then Export Validate / Show C-Space to rebuild the loop bookkeeping\n"
        % (name, motion, sketch.Name if sketch is not None else "?"))
    return container, solid


# ── add_slice (multi-slice GUI, #33) ─────────────────────────────────────────
#
# The DOF props + HipairSlices live on the part's SOLID — the single
# Part::Extrusion (one slice) or the Part::MultiFuse of all slice extrusions
# (many slices).  Adding a slice to a one-slice part must therefore create a
# MultiFuse, MOVE those props off the old extrusion onto the fuse, and swap the
# fuse into the App::Part container — otherwise exporter._find_solid (which
# walks container.Group for the first object with HipairSlices) would still
# land on the old extrusion and miss the new slice.

_HIPAIR_SOLID_PROPS = (
    ("HipairName", "App::PropertyString"),
    ("HipairMotion", "App::PropertyString"),
    ("HipairOrigin", "App::PropertyVector"),
    ("HipairAxis", "App::PropertyVector"),
    ("HipairMotionCode", "App::PropertyFloat"),
    ("HipairPars", "App::PropertyFloatList"),
    ("HipairColor", "App::PropertyIntegerList"),
    ("HipairSlices", "App::PropertyStringList"),
    ("HipairSkippedSlices", "App::PropertyString"),
)


def _copy_hipair_solid_props(old, new):
    """Copy the DOF + slice-list props from `old` to `new` (addProperty + setattr
    for each).  Used when the solid changes from an Extrusion to a MultiFuse.
    Props absent on `old` stay absent on `new` — the exporter keys its defaults
    (color, pars, skipped slices) on property presence, and an empty
    HipairSkippedSlices/HipairColor would break it."""
    for name, ptype in _HIPAIR_SOLID_PROPS:
        if name not in old.PropertiesList:
            continue
        if name not in new.PropertiesList:
            new.addProperty(ptype, name, "hipair",
                            "transferred from %s" % old.Name)
        try:
            setattr(new, name, getattr(old, name))
        except Exception:
            pass


def _strip_hipair_solid_props(obj):
    """Remove the DOF + slice-list props from `obj` so exporter._find_solid and
    validate._check_part (which walk container.Group for HipairSlices) no longer
    treat it as the part solid."""
    for name, _ in _HIPAIR_SOLID_PROPS:
        if name in obj.PropertiesList:
            try:
                obj.removeProperty(name)
            except Exception:
                pass


def add_slice(doc, container, lb, ub, loops=None):
    """Add a slice (a `Sketcher` sketch at z=lb + a `Part::Extrusion`
    lb->ub, solid, +z) to an existing part, so a part can hold multiple
    extrusions.  When the part grows past one slice the single extrusion is
    replaced by a `Part::MultiFuse` of all slice extrusions, the DOF props +
    `HipairSlices` move to the fuse, and the fuse joins the `App::Part`
    container — with the slice extrusions and sketches kept as members too,
    so no link leaves the GeoFeatureGroup scope (#48).  The new sketch is
    stamped with the (empty) loop-
    bookkeeping placeholders so the #28 rebuild owns them once the user draws
    its boundary.  Returns (sketch, extrusion, solid) — `solid` is the
    (possibly new) fused solid that carries `HipairSlices`.

    Raises SeedError if the part has no solid, the slice is degenerate, or the
    build fails."""
    if assembly is None:
        raise SeedError("the hipair importer package is unavailable")
    if doc is None:
        doc = FreeCAD.ActiveDocument
    if doc is None:
        raise SeedError("no active document")
    if container is None:
        raise SeedError("no part container — pick a HIPAIR part first")
    lb, ub = float(lb), float(ub)
    if ub <= lb:
        raise SeedError("slice ub must be greater than lb (got %g..%g)" % (lb, ub))
    if loops is None:
        loops = []
    solid = _solid_of(container)
    if solid is None:
        raise SeedError("part '%s' has no solid to add a slice to" % container.Label)
    old_slices = list(solid.HipairSlices)
    safe = container.Name
    si = len(old_slices)
    ext = assembly._slice_extrusion(doc, safe, si,
                                    {"lb": lb, "ub": ub, "loops": loops})
    if ext is None:
        raise SeedError("could not build slice (lb=%g ub=%g)" % (lb, ub))

    if solid.TypeId == "Part::Extrusion":
        # one slice so far -> fuse it with the new slice, move the props over.
        # The old extrusion STAYS a container member and the new one joins
        # (#48): every object a member links must share its GeoFeatureGroup,
        # or FreeCAD warns "out of the allowed scope" on each recompute.
        fuse = doc.addObject("Part::MultiFuse", "%s_solid" % safe)
        fuse.Shapes = [solid, ext]
        _copy_hipair_solid_props(solid, fuse)
        _strip_hipair_solid_props(solid)
        container.addObject(ext)
        container.addObject(fuse)
        new_solid = fuse
    elif solid.TypeId == "Part::MultiFuse":
        solid.Shapes = list(solid.Shapes) + [ext]
        container.addObject(ext)                       # keep in scope (#48)
        new_solid = solid
    else:
        raise SeedError("part solid is a %s, not an Extrusion/MultiFuse"
                        % solid.TypeId)

    # the new slice's sketch was built by the import-path helper at document
    # root — it must live in the container too (its extrusion links it, #48)
    try:
        if ext.Base is not None:
            container.addObject(ext.Base)
    except Exception:
        pass

    new_solid.HipairSlices = old_slices + [ext.Name]
    doc.recompute()
    sketch = _sketch_of(ext)
    FreeCAD.Console.PrintMessage(
        "HIPAIR: added slice %d to '%s' (lb=%g ub=%g) — draw its boundary in "
        "sketch '%s', then Export Validate / Show C-Space\n"
        % (si, container.Label, lb, ub, sketch.Name if sketch is not None else "?"))
    return sketch, ext, new_solid


def _sketch_of(solid):
    """The slice sketch backing `solid` — the extrusion's `Base` (the sketch
    the user draws in).  Single-slice: solid IS the extrusion; multi-slice:
    walk the first sub-extrusion."""
    try:
        if solid.TypeId == "Part::Extrusion" and solid.Base is not None:
            return solid.Base
        names = list(solid.HipairSlices)
        if names:
            ext = solid.Document.getObject(names[0])
            if ext is not None and ext.Base is not None:
                return ext.Base
    except Exception:
        pass
    return None


def _solid_of(container):
    """The part's solid (the object carrying HipairSlices) inside `container`."""
    try:
        for o in container.Group:
            if "HipairSlices" in o.PropertiesList:
                return o
    except Exception:
        pass
    return None


# ── parts + pairs + bbox (Phase 2) ───────────────────────────────────────────


def _require_root(doc):
    root = assembly.find_hipair_root(doc) if assembly is not None else None
    if root is None:
        raise SeedError("no HipairModel root in the active document — run "
                        "New HIPAIR Assembly first")
    return root


def list_parts(doc):
    """The built parts in file order: a list of (index, container) tuples
    (skipping any slot whose build failed at import/seed time)."""
    root = assembly.find_hipair_root(doc) if assembly is not None else None
    if root is None:
        return []
    out = []
    for i, n in enumerate(root.HipairParts):
        if not n:
            continue
        c = doc.getObject(n)
        if c is not None:
            out.append((i, c))
    return out


def list_pairs(doc):
    """The declared contact pairs with part labels: a list of
    {ia, ib, acc, name_a, name_b} dicts (in file order)."""
    root = assembly.find_hipair_root(doc) if assembly is not None else None
    if root is None:
        return []
    names = {i: c.Label for i, c in list_parts(doc)}
    try:
        recs = json.loads(root.HipairPairs) if root.HipairPairs else []
    except (ValueError, TypeError):
        return []
    out = []
    for rec in recs:
        ia, ib, acc = int(rec[0]), int(rec[1]), float(rec[2])
        out.append({"ia": ia, "ib": ib, "acc": acc,
                    "name_a": names.get(ia, "part %d" % ia),
                    "name_b": names.get(ib, "part %d" % ib)})
    return out


def add_pair(doc, ia, ib, acc=0.0):
    """Append a contact pair [ia, ib, acc] to root.HipairPairs and bump
    HipairNFPairs.  Raises SeedError if the indices are out of range or the two
    parts are the same."""
    root = _require_root(doc)
    parts = list_parts(doc)
    n = len(parts)
    if not (0 <= ia < n) or not (0 <= ib < n):
        raise SeedError("part indices must be in [0, %d), got %d and %d"
                        % (n, ia, ib))
    if ia == ib:
        raise SeedError("a contact pair needs two different parts")
    recs = json.loads(root.HipairPairs) if root.HipairPairs else []
    recs.append([int(ia), int(ib), float(acc)])
    root.HipairPairs = json.dumps(recs)
    root.HipairNFPairs = len(recs)
    FreeCAD.Console.PrintMessage(
        "HIPAIR: added pair %d <-> %d (acc=%g) — %d pair(s) total\n"
        % (ia, ib, acc, len(recs)))
    return recs


def remove_pair(doc, index):
    """Remove the contact pair at `index` (file order) and decrement
    HipairNFPairs."""
    root = _require_root(doc)
    recs = json.loads(root.HipairPairs) if root.HipairPairs else []
    if not (0 <= index < len(recs)):
        raise SeedError("no pair at index %d (the assembly has %d)"
                        % (index, len(recs)))
    del recs[index]
    root.HipairPairs = json.dumps(recs)
    root.HipairNFPairs = len(recs)
    FreeCAD.Console.PrintMessage(
        "HIPAIR: removed pair %d — %d pair(s) remain\n" % (index, len(recs)))
    return recs


def set_bbox(doc, bbox):
    """Set the workspace bbox (xmin xmax ymin ymax) on the root."""
    root = _require_root(doc)
    bbox = [float(v) for v in bbox]
    if len(bbox) != 4:
        raise SeedError("bbox needs 4 floats (xmin xmax ymin ymax), got %d"
                        % len(bbox))
    if bbox[0] >= bbox[1] or bbox[2] >= bbox[3]:
        raise SeedError("bbox min must be below max (got %s)" % bbox)
    root.HipairBBox = bbox
    # Re-derive every translate part's DOF range from the new bbox (a rotate
    # part's range stays [-pi, pi]).  HipairPars = [mcode, ox, oy, 0, rmin,
    # rmax, axis_angle]; only rmin/rmax (pars[4]/pars[5]) change with the bbox.
    for i, c in list_parts(doc):
        solid = _solid_of(c)
        if solid is None or "HipairPars" not in solid.PropertiesList:
            continue
        if solid.HipairMotion == "rotate":
            continue
        pars = list(solid.HipairPars)
        o = solid.HipairOrigin
        axis = (solid.HipairAxis.x, solid.HipairAxis.y)
        rmin, rmax = _translate_range((o.x, o.y), _normalize_axis(axis), bbox)
        pars[4], pars[5] = rmin, rmax
        solid.HipairPars = pars
    FreeCAD.Console.PrintMessage("HIPAIR: workspace bbox set to %s\n" % bbox)
    return bbox


def part_dofs(doc):
    """The parts' degrees of freedom for the motion editor: a list of
    (index, label, motion) tuples in file order, where `index` is the part's
    position in HipairParts (the same index a motion record's elts use) and
    `motion` is "rotate" or "translate".  Parts whose motion can't be read
    default to "translate"."""
    out = []
    for i, c in list_parts(doc):
        motion = "translate"
        solid = _solid_of(c)
        try:
            if solid is not None and "HipairMotion" in solid.PropertiesList:
                motion = str(solid.HipairMotion)
        except Exception:
            pass
        out.append((i, c.Label, motion))
    return out


def _is_finite(v):
    return v == v and abs(v) < 1e300


def set_motions(doc, motions):
    """Write the motion program to the root's HipairMotions (JSON).

    `motions` is a list of spans, each `{"time": duration, "elts": [[partIdx,
    velocity], ...]}` — the driven parts and their velocities for that span
    (the same shape the reader/exporter round-trip and System.simulate drives).
    An empty list clears the motion (the c-space then shows no trajectory).
    Validates before writing: a span needs a positive duration and in-range,
    finite (partIdx, velocity) entries."""
    root = _require_root(doc)
    if not isinstance(motions, list):
        raise SeedError("motions must be a list of spans, got %r" % type(motions))
    valid = {i for i, _ in list_parts(doc)}
    clean = []
    for s in motions:
        if not isinstance(s, dict) or "time" not in s or "elts" not in s:
            raise SeedError("each motion span needs 'time' and 'elts', got %r" % s)
        t = float(s["time"])
        if not (_is_finite(t) and t > 0.0):
            raise SeedError("motion span duration must be a positive number, got %r"
                            % s["time"])
        elts = []
        for e in s["elts"]:
            if len(e) != 2:
                raise SeedError("each elt must be [partIdx, velocity], got %r" % (e,))
            idx = int(e[0])
            vel = float(e[1])
            if idx not in valid:
                raise SeedError("motion elt part index %d is not a built part" % idx)
            if not _is_finite(vel):
                raise SeedError("motion elt velocity must be finite, got %r" % e[1])
            elts.append([idx, vel])
        clean.append({"time": t, "elts": elts})
    import json
    root.HipairMotions = json.dumps(clean)
    FreeCAD.Console.PrintMessage(
        "HIPAIR: motion program set (%d span%s)\n"
        % (len(clean), "" if len(clean) == 1 else "s"))
    return clean