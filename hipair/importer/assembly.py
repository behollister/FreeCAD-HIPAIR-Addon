# -*- coding: utf-8 -*-
# FreeCAD -> hipair importer: build the FreeCAD assembly from a parsed model.
# (c) 2025 Brad Eric Hollister.  LGPL-2.1-or-later.
#
# Turns reader.parse_model() output into FreeCAD geometry (issue #2):
#   * per slice: a parametric Sketcher sketch (lines + arcs) at z = lb, extruded
#     lb -> ub via Part::Extrusion (Solid);
#   * per part: the slice extrusions boolean-fused (Part::MultiFuse) into one
#     solid, grouped under an App::Part container with the part's color + its
#     motion DOF (rotation/translation, origin, axis) stored as properties.
#
# Sketches stay editable (parametric): editing a sketch updates its extrusion and
# the fusion. Co-authored with Claude (Opus 4.8; #3 round-trip data: Fable 5).

import json
import math

import FreeCAD
import Part

try:
    from ..shared import reader
except Exception:                                # pragma: no cover - dev fallback
    from hipair.shared import reader

_EPS = 1e-7


def _v(p, z=0.0):
    return FreeCAD.Vector(p[0], p[1], z)


def _rest_placement(part, config_val):
    """The part's assembled (rest) placement, matching viewer.place_part():
    world = Rot(c2) * local + (c0, c1) where config(mp) is
      rotate:    [o.x, o.y, mp]                 (rotate mp about origin, then +o)
      translate: [t.c*mp + o.x, t.s*mp + o.y, 0]
    with mp = the part's initial config value (c0[i])."""
    ox, oy = part["origin"]
    if part["motion"] == "rotate":
        base = FreeCAD.Vector(ox, oy, 0.0)
        rot = FreeCAD.Rotation(FreeCAD.Vector(0, 0, 1), math.degrees(config_val))
    else:
        ax, ay = part["axis"]
        base = FreeCAD.Vector(ox + config_val * ax, oy + config_val * ay, 0.0)
        rot = FreeCAD.Rotation()
    return FreeCAD.Placement(base, rot)


def _weld_loop(loop, tol):
    """Snap near-coincident endpoints in one loop to a shared exact point."""
    reps = []

    def rep(p):
        for q in reps:
            if abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol:
                return q
        reps.append(p)
        return p

    for e in loop:
        e["p0"] = rep(e["p0"])
        e["p1"] = rep(e["p1"])


def _weld_loops(loops, tol=1e-4):
    """Make coincident edge endpoints EXACTLY equal so the Sketcher wires close.

    FreeCAD's confusion tolerance is ~1e-7, but the file's shared endpoints can
    differ by up to ~1e-6 (e.g. camera.hip camstack slice0), leaving a gap that
    yields "Wire is not closed". Weld per loop (not across loops, so an outer
    boundary and a hole are never merged)."""
    for loop in loops:
        _weld_loop(loop, tol)


def _add_edge_geometry(sketch, edge):
    """Append one line/arc/circle to a Sketcher sketch (2D, z=0 in sketch plane)."""
    if edge["kind"] == "line":
        sketch.addGeometry(Part.LineSegment(_v(edge["p0"]), _v(edge["p1"])), False)
        return
    c = edge["center"]
    r = edge["radius"]
    p0, p1 = edge["p0"], edge["p1"]
    if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < _EPS:
        # t == h -> a full circle (e.g. a circular pin/boss boundary)
        sketch.addGeometry(Part.Circle(_v(c), FreeCAD.Vector(0, 0, 1), r), False)
        return
    # Arc: the CCW arc from p0 to p1 about center. Build it as a THREE-POINT arc
    # through the EXACT p0/p1 (not center+radius) — the file's t/h sit at |t-o|,
    # which differs from the stored radius by float noise, and an ArcOfCircle built
    # at radius r would leave a ~1e-6 radial gap at line/arc junctions ("Wire is
    # not closed"). A midpoint on the CCW arc selects which arc (minor/major).
    #
    # The midpoint must lie EXACTLY on the circle through p0/p1: fitting a circle
    # through three points that are only NEARLY cocircular (the file's center
    # carries float noise) is ill-conditioned for small sweeps — doublerack's
    # rack-tooth arcs came out with the radius off by ~4e-3 (#3 round-trip).
    # So project the file's center onto the chord's perpendicular bisector (the
    # locus of points equidistant from p0 and p1) and recompute the radius; the
    # midpoint then sits on the one exact circle through all three points.
    mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dl = math.hypot(dx, dy)
    nx, ny = -dy / dl, dx / dl                   # bisector direction
    tb = (c[0] - mx) * nx + (c[1] - my) * ny
    c = (mx + tb * nx, my + tb * ny)
    r = math.hypot(p0[0] - c[0], p0[1] - c[1])
    a0 = math.atan2(p0[1] - c[1], p0[0] - c[0])
    a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
    sweep = (a1 - a0) % (2.0 * math.pi)          # CCW sweep from p0 to p1, in (0, 2pi)
    amid = a0 + (sweep if sweep > _EPS else 2.0 * math.pi) / 2.0
    pmid = (c[0] + r * math.cos(amid), c[1] + r * math.sin(amid))
    sketch.addGeometry(Part.Arc(_v(p0), _v(pmid), _v(p1)), False)


def _slice_extrusion(doc, part_name, si, sl):
    """Build a Sketcher sketch (all loops) at z=lb and a solid Part::Extrusion
    lb->ub. Returns the extrusion object (or None if the slice is degenerate)."""
    lb, ub = sl["lb"], sl["ub"]
    length = ub - lb
    if abs(length) < _EPS:
        return None
    sketch = doc.addObject("Sketcher::SketchObject", "%s_slice%d_sketch" % (part_name, si))
    sketch.Placement = FreeCAD.Placement(FreeCAD.Vector(0, 0, lb), FreeCAD.Rotation())
    _weld_loops(sl["loops"])                        # close ~1e-6 endpoint gaps (FreeCAD needs ~1e-7)
    for loop in sl["loops"]:
        for edge in loop:
            _add_edge_geometry(sketch, edge)

    # Round-trip data (#3): the loop structure and per-feature attributes the
    # sketch geometry alone cannot express. Geometry was added loop by loop, so
    # sketch.Geometry order == the flattened loops — HipairLoopSizes recovers the
    # loop boundaries, HipairEdgeIdx/HipairEdgeIn the file's idx / in flags, and
    # HipairCircleSeams the t(==h) seam point of full circles (a Part.Circle has
    # no endpoints to read back).
    flat = [e for loop in sl["loops"] for e in loop]
    try:
        sketch.addProperty("App::PropertyIntegerList", "HipairLoopSizes", "hipair",
                           "edges per boundary loop, in sketch geometry order"
                           ).HipairLoopSizes = [len(loop) for loop in sl["loops"]]
        sketch.addProperty("App::PropertyIntegerList", "HipairEdgeIdx", "hipair",
                           "hipair feature idx per edge").HipairEdgeIdx = \
            [int(e.get("idx", 0)) for e in flat]
        sketch.addProperty("App::PropertyIntegerList", "HipairEdgeIn", "hipair",
                           "hipair feature in flag per edge").HipairEdgeIn = \
            [1 if e.get("in_") else 0 for e in flat]
        seams = {str(i): [list(e["p0"]), list(e["p1"])]
                 for i, e in enumerate(flat)
                 if e["kind"] == "arc"
                 and math.hypot(e["p1"][0] - e["p0"][0], e["p1"][1] - e["p0"][1]) < _EPS}
        if seams:
            sketch.addProperty("App::PropertyString", "HipairCircleSeams", "hipair",
                               "t/h seam point of full-circle edges (JSON, keyed "
                               "by edge index)").HipairCircleSeams = json.dumps(seams)
        # Raw arc circles: several ex/ files declare arcs whose endpoints do NOT
        # sit on the stored circle (up to ~1e-2 off — inversegeneva, doublerack,
        # tra). A real arc can't represent that, so the sketch holds the
        # bisector-projected circle (below) and the file's raw center/radius are
        # kept here for the exporter (which uses them only while the live arc is
        # still exactly the imported one).
        arcs = {str(i): [list(e["center"]), e["radius"]]
                for i, e in enumerate(flat)
                if e["kind"] == "arc" and str(i) not in seams}
        if arcs:
            sketch.addProperty("App::PropertyString", "HipairArcCircles", "hipair",
                               "raw center/radius per arc edge from the hipair "
                               "file (JSON, keyed by edge index)"
                               ).HipairArcCircles = json.dumps(arcs)
    except Exception as e:
        FreeCAD.Console.PrintLog("hipair import: could not store sketch data: %s\n" % e)

    ext = doc.addObject("Part::Extrusion", "%s_slice%d" % (part_name, si))
    ext.Base = sketch
    ext.DirMode = "Normal"                         # extrude along the sketch normal (+z)
    ext.LengthFwd = length if length > 0 else -length
    ext.Reversed = length < 0
    ext.Solid = True
    ext.TaperAngle = 0.0
    sketch.Visibility = False
    return ext


def _store_dof(obj, part):
    """Record the part's single degree of freedom as properties (for later
    animation / joint creation)."""
    try:
        obj.addProperty("App::PropertyString", "HipairName", "hipair",
                        "the part's name in the hipair file (Labels get "
                        "uniquified by FreeCAD)").HipairName = part["name"] or ""
        obj.addProperty("App::PropertyString", "HipairMotion", "hipair",
                        "hipair DOF: rotate or translate").HipairMotion = part["motion"]
        obj.addProperty("App::PropertyVector", "HipairOrigin", "hipair",
                        "DOF origin (part-local)").HipairOrigin = _v(part["origin"])
        obj.addProperty("App::PropertyVector", "HipairAxis", "hipair",
                        "DOF axis: rotation about +z at origin, or translation dir"
                        ).HipairAxis = FreeCAD.Vector(part["axis"][0], part["axis"][1], 0.0)
        # Round-trip data (#3): the raw file values geometry cannot express —
        # the exact motion code (1/2/3/4/5), the 7 raw part parameters (config
        # bounds etc.; origin/axis are exported from the live properties above,
        # the raw values are kept for the untouched slots), and the RGBA color
        # ints (the alpha and exact ints don't survive ViewObject float colors,
        # and view properties don't exist headless at all).
        if "pars" in part:
            obj.addProperty("App::PropertyFloat", "HipairMotionCode", "hipair",
                            "raw motion code p0 (3 rotate; 1/5 x; 2 y; 4 angled)"
                            ).HipairMotionCode = float(part["pars"][0])
            obj.addProperty("App::PropertyFloatList", "HipairPars", "hipair",
                            "the 7 raw part parameters from the hipair file"
                            ).HipairPars = [float(v) for v in part["pars"]]
        if "rgba" in part:
            obj.addProperty("App::PropertyIntegerList", "HipairColor", "hipair",
                            "raw r g b a color ints from the hipair file"
                            ).HipairColor = [int(v) for v in part["rgba"]]
    except Exception as e:
        FreeCAD.Console.PrintLog("hipair import: could not store DOF props: %s\n" % e)


def _build_part(doc, part, index, config_val=0.0):
    """Build one part: slice sketches + extrusions fused into a solid, wrapped in
    an App::Part container placed at its rest configuration. Returns (container,
    ok)."""
    name = part["name"] or ("part%d" % index)
    safe = "".join(c if (c.isalnum() or c in "_-") else "_" for c in name)

    exts, skipped = [], []
    for si, sl in enumerate(part["slices"]):
        ext = _slice_extrusion(doc, safe, si, sl)
        if ext is not None:
            exts.append(ext)
        else:
            skipped.append({"si": si, "lb": sl["lb"], "ub": sl["ub"],
                            "loops": sl["loops"]})
    if not exts:
        FreeCAD.Console.PrintWarning("hipair import: part '%s' produced no geometry\n" % name)
        return None, False

    if len(exts) == 1:
        solid = exts[0]
    else:
        solid = doc.addObject("Part::MultiFuse", "%s_solid" % safe)
        solid.Shapes = exts

    _store_dof(solid, part)
    # Round-trip data (#3): the slice extrusions in file order, so the exporter
    # walks the live geometry in the original slice order; degenerate slices
    # (lb == ub) produce no 3D geometry, so their raw loops are kept verbatim.
    try:
        solid.addProperty("App::PropertyStringList", "HipairSlices", "hipair",
                          "slice extrusion object names, in file order"
                          ).HipairSlices = [e.Name for e in exts]
        if skipped:
            solid.addProperty("App::PropertyString", "HipairSkippedSlices", "hipair",
                              "degenerate (zero-height) slices, kept verbatim (JSON)"
                              ).HipairSkippedSlices = json.dumps(skipped)
    except Exception as e:
        FreeCAD.Console.PrintLog("hipair import: could not store slice list: %s\n" % e)

    container = doc.addObject("App::Part", safe)
    # label the container BEFORE the solid: FreeCAD uniquifies duplicate labels
    # (name -> name001), and the container is the visible tree node — it should
    # keep the clean part name (the original is on HipairName either way, #3)
    container.Label = name
    solid.Label = name
    container.addObject(solid)                     # pulls the whole feature tree in
    container.Placement = _rest_placement(part, config_val)   # assemble into the mechanism
    return container, solid, True


def _store_model_meta(doc, model, container_names):
    """Persist the model data that has no geometric representation in the
    document (issue #3) on a root `HipairModel` object, so the round-trip
    exporter can reconstruct the full file: pair records, header fields, the
    motions block, and the trailing floats/bbox. The parts' own data (DOF,
    color, loop structure) lives on the part objects; c0 is NOT needed here —
    the exporter derives each part's config from its live Placement."""
    try:
        root = doc.addObject("App::DocumentObjectGroup", "HipairModel")
        root.Label = "HipairModel"

        def prop(ptype, name, doc_str, value):
            root.addProperty(ptype, name, "hipair", doc_str)
            setattr(root, name, value)

        prop("App::PropertyInteger", "HipairType", "hipair header: type",
             int(model.get("type", 1)))
        prop("App::PropertyInteger", "HipairVersion", "hipair header: version",
             int(model.get("version", 1)))
        prop("App::PropertyInteger", "HipairNLinkages", "hipair header: nlinkages",
             int(model.get("nlinkages", 0)))
        prop("App::PropertyInteger", "HipairNFPairs", "hipair header: nfpairs",
             int(model.get("nfpairs", 0)))
        prop("App::PropertyString", "HipairPairs",
             "contact pair records [ia, ib, acc] (JSON)",
             json.dumps(model.get("pairs", [])))
        prop("App::PropertyString", "HipairMotions",
             "motion/animation records (JSON)",
             json.dumps(model.get("motions", [])))
        prop("App::PropertyFloatList", "HipairFloat2",
             "the two floats between c0 and the bbox",
             [float(v) for v in model.get("float2", [])])
        prop("App::PropertyFloatList", "HipairBBox",
             "workspace bbox: xmin xmax ymin ymax",
             [float(v) for v in model.get("bbox", [])])
        prop("App::PropertyFloatList", "HipairTail",
             "trailing tokens after the bbox",
             [float(v) for v in model.get("tail", [])])
        prop("App::PropertyStringList", "HipairParts",
             "part container object names, in file order ('' = failed build)",
             container_names)
        try:                                        # curve-sampling controls (#39)
            from hipair.exporter import sampling as _sampling
            _sampling.ensure_properties(root)
        except Exception as e:
            FreeCAD.Console.PrintLog("hipair: sample props skipped: %s\n" % e)
        return root
    except Exception as e:
        FreeCAD.Console.PrintError("hipair import: could not store model meta: %s\n" % e)
        return None


def build_assembly(model, doc=None, doc_name="HipairAssembly"):
    """Build the whole assembly from a parse_model() result.

    Returns a dict summary: {document, parts_built, parts_failed, names}.
    Each part is built defensively — a failure is reported and skipped so the rest
    of the assembly (and the stats) still come through.
    """
    if doc is None:
        doc = FreeCAD.ActiveDocument or FreeCAD.newDocument(doc_name)

    c0 = model.get("c0") or []
    built, failed, names = 0, 0, []
    container_names = []                             # in file order; '' = failed
    colored = []                                     # (solid, rgb) — applied AFTER recompute
    for i, part in enumerate(model.get("parts", [])):
        config_val = c0[i] if i < len(c0) else 0.0
        try:
            container, solid, ok = _build_part(doc, part, i, config_val)
            if ok:
                built += 1
                names.append(part.get("name") or ("part%d" % i))
                container_names.append(container.Name)
                colored.append((solid, tuple(part["color"])))
            else:
                failed += 1
                container_names.append("")
        except Exception as e:
            failed += 1
            container_names.append("")
            FreeCAD.Console.PrintError(
                "hipair import: failed to build part '%s': %s\n" % (part.get("name"), e))

    _store_model_meta(doc, model, container_names)
    doc.recompute()
    # Colors are set AFTER recompute: computing a Part::Extrusion/MultiFuse's
    # shape resets its ViewObject to the default material, so an earlier
    # ShapeColor would be overwritten.
    if FreeCAD.GuiUp:
        for solid, rgb in colored:
            vo = getattr(solid, "ViewObject", None)
            if vo is None:
                continue
            try:
                vo.DiffuseColor = [rgb]                    # per-face (renders across versions)
            except Exception:
                pass
            try:
                vo.ShapeColor = rgb                        # set LAST so the property panel
                # shows the color too (not just the render); a preceding DiffuseColor set
                # can otherwise leave ShapeColor at the default white.
            except Exception as e:
                FreeCAD.Console.PrintLog("hipair import: color skipped: %s\n" % e)
        try:
            import FreeCADGui
            FreeCADGui.SendMsgToActiveView("ViewFit")
            FreeCADGui.activeDocument().activeView().viewIsometric()
        except Exception:
            pass
    FreeCAD.Console.PrintMessage(
        "hipair import: built %d part(s), %d failed\n" % (built, failed))
    return {"document": doc, "parts_built": built, "parts_failed": failed, "names": names}


def build_assembly_from_file(path, doc=None):
    return build_assembly(reader.model_for_file(path), doc=doc)


def find_hipair_root(doc):
    """The document's `HipairModel` root if it holds a hipair assembly, else
    None.  Mirrors exporter._find_root (an object with `HipairPairs`)."""
    for o in doc.Objects:
        if "HipairPairs" in o.PropertiesList:
            return o
    return None


def remove_assembly(doc):
    """Remove every object of the document's existing hipair assembly — the
    `HipairModel` root, all part containers, their solids, sketches, extrusions,
    and any skipped-slice placeholders — so a new model can be loaded into the
    same document without stacking on top of the old one.  Non-hipair objects
    are left alone.  Returns True if an assembly was removed, else False."""
    root = find_hipair_root(doc)
    if root is None:
        return False
    doom = set()
    # part containers (file order) + their solids + each solid's slice
    # extrusions + the extrusions' base sketches
    for name in list(getattr(root, "HipairParts", []) or []):
        c = doc.getObject(name)
        if c is None:
            continue
        doom.add(c.Name)
        for solid in list(c.Group):
            if solid is None:
                continue
            doom.add(solid.Name)
            if "HipairSlices" in solid.PropertiesList:
                for sn in list(solid.HipairSlices):
                    doom.add(sn)                       # the Part::Extrusion
                    ext = doc.getObject(sn)
                    base = getattr(ext, "Base", None) if ext is not None else None
                    if base is not None:
                        doom.add(base.Name)            # the Sketcher sketch
    # any object carrying a hipair property (root, solids, sketches, raw
    # skipped-slice placeholders) — a safety net that also tidies orphans
    for o in list(doc.Objects):
        if any(p.startswith("Hipair") for p in o.PropertiesList):
            doom.add(o.Name)
    doom.add(root.Name)
    for name in doom:
        try:
            doc.removeObject(name)
        except Exception:
            pass
    try:
        doc.recompute()
    except Exception:
        pass
    return True
