# -*- coding: utf-8 -*-
# hipair/guide/walkthru.py — build a guided walk-through that recreates an
# ex/ mechanism from scratch via the seed API (#33).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class) and Claude Fable 5.
#
# build_walkthru(doc, model, name) returns a list of TourStep (see
# hipair/guide/tour_panel.py) that, when advanced, recreate `model` in `doc`
# step by step: New Assembly, then per part its constituent substeps — create
# the empty App::Part container, and per slice create the sketch, draw each
# boundary loop, and extrude it (fused into a Part::MultiFuse once a part
# holds more than one slice) — then Add Pair per contact pair, then Show
# C-Space.  Each step names the equivalent GUI command, describes what it
# does as bullet points, and shows the doc-model data (the Hipair* properties
# and their actual values) it writes.

import json
import math

import FreeCAD

try:
    from ..importer import seed
except Exception:                                     # pragma: no cover
    seed = None

try:
    from ..importer import seed_dialog
except Exception:                                     # pragma: no cover
    seed_dialog = None

try:
    from . import tour_panel
except Exception:                                     # pragma: no cover
    tour_panel = None

try:
    from PySide import QtGui
except Exception:                                     # pragma: no cover - headless
    QtGui = None


def _enum(cls, enum_name, member):
    holder = getattr(cls, enum_name, None) or cls
    return getattr(holder, member)


def show_walkthru_dialog(files):
    """Modal dialog picking a walk-through.  The FIRST entry is the
    kinematic-design-cycle tour (#53) — the Start-here introduction, after
    Sacks & Joskowicz section 7.1 — then the intro demo — edit a profile,
    watch the c-space recompute (#38) — followed by one from-scratch
    recreation entry per ex/ mechanism.  Returns (kind, path, name) with
    kind "design", "variation" or "recreate", or None if canceled /
    headless."""
    if QtGui is None or not FreeCAD.GuiUp:
        return None
    import os
    import FreeCADGui
    from . import box_circle, design_cycle, variation, gears
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    dlg = QtGui.QDialog(mw)
    dlg.setWindowTitle("HIPAIR walk-throughs")
    v = QtGui.QVBoxLayout(dlg)
    v.addWidget(QtGui.QLabel(
        "New here?  Start with the kinematic design loop — how c-space "
        "analysis fits the design process — then the intro demo: edit a part "
        "profile and watch the exact c-space recompute.\n"
        "Or pick a built-in mechanism to recreate step-by-step from scratch "
        "(New Assembly → per part: container, then per slice sketch → draw "
        "loops → extrude → Add Pair → Show C-Space):"))
    combo = QtGui.QComboBox()
    cycle_path = next((p for p in files
                       if os.path.basename(p) == design_cycle.EXAMPLE), None)
    if cycle_path is not None:
        combo.addItem("★ Start here: the kinematic design loop (%s)"
                      % design_cycle.EXAMPLE,
                      ("design", cycle_path))
    demo_path = next((p for p in files
                      if os.path.basename(p) == variation.EXAMPLE), None)
    if demo_path is not None:
        combo.addItem("★ Intro: why c-space? — edit a profile, see it "
                      "recompute (%s)" % variation.EXAMPLE,
                      ("variation", demo_path))
    combo.addItem("★ Guided: the box + circle starter (from "
                  "HIPAIR Help)", ("simple", None))
    # always listed so the entry is discoverable; when the (third-party) Gear
    # Workbench isn't installed the row is shown but GREYED OUT (not selectable),
    # with a label saying why
    if gears.gears_available():
        combo.addItem("★ Guided: two involute gears (requires Gear Workbench)",
                      ("gears", None))
        combo.addItem("★ Guided: gear tooth geometry — involute vs simple teeth "
                      "(requires Gear Workbench)", ("tooth", None))
    else:
        combo.addItem("★ Guided: two involute gears (requires Gear Workbench "
                      "— install via Addon Manager)", ("gears", None))
        combo.addItem("★ Guided: gear tooth geometry — involute vs simple teeth "
                      "(requires Gear Workbench — install via Addon Manager)",
                      ("tooth", None))
        try:                                          # grey out both rows
            for k in (1, 2):
                item = combo.model().item(combo.count() - k)
                if item is not None:
                    item.setEnabled(False)
        except Exception:
            pass
    for p in files:
        combo.addItem("Recreate from scratch: %s" % os.path.basename(p),
                      ("recreate", p))
    v.addWidget(combo)
    buttons = QtGui.QDialogButtonBox(
        _enum(QtGui.QDialogButtonBox, "StandardButton", "Ok") |
        _enum(QtGui.QDialogButtonBox, "StandardButton", "Cancel"))
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    v.addWidget(buttons)
    if dlg.exec_() != _enum(QtGui.QDialog, "DialogCode", "Accepted"):
        return None
    data = combo.currentData()
    if not data:
        return None
    kind, path = data
    if path is None:                       # built programmatically, no file
        name = {"gears": gears.NAME,
                "tooth": "gear tooth geometry"}.get(kind, box_circle.NAME)
        return (kind, None, name)
    return (kind, path, os.path.basename(path))


def _edge_kind(e):
    """The display kind of an edge: an arc whose endpoints coincide is a full
    circle (the t==h seam form the .hip files use)."""
    if e.get("kind") == "arc":
        p0, p1 = e["p0"], e["p1"]
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 1e-7:
            return "circle"
    return e.get("kind")


def _describe_edges(loop):
    """Plain-text per-loop edge summary (e.g. '6 edge(s) (4 lines, 2 arcs)')."""
    parts = []
    for k in ("line", "arc", "circle"):
        c = sum(1 for e in loop if _edge_kind(e) == k)
        if c:
            parts.append("%d %s%s" % (c, k, "s" if c != 1 else ""))
    return "%d edge(s) (%s)" % (len(loop), ", ".join(parts) if parts else "empty")


# ── narration data blocks: each step shows the doc-model data it writes ─────


def _esc(s):
    """Minimal HTML escape for text interpolated into narrations."""
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def _fmt(v):
    """Compact value formatting for narration data (%.6g for floats)."""
    if isinstance(v, float):
        return "%.6g" % v
    return _esc(v)


def _pt(p):
    return "(%s, %s)" % (_fmt(float(p[0])), _fmt(float(p[1])))


def _floats(vals):
    return "[%s]" % ", ".join(_fmt(float(v)) for v in vals)


def _table(rows):
    """A compact property = value table — the step's doc-model data block."""
    return ("<table cellpadding='1' cellspacing='0'>"
            + "".join("<tr><td><code>%s</code>&nbsp;</td><td>= %s</td></tr>"
                      % (k, v) for k, v in rows)
            + "</table>")


def _gui(cmd, note=None):
    """The equivalent GUI command / UI action line for a step."""
    return ("<p><i>GUI: <b>%s</b>%s</i></p>"
            % (cmd, " — %s" % note if note else ""))


def _edge_pre(loop, limit=10):
    """A monospace per-edge data listing (kind, endpoints, center/radius, the
    hipair idx + in flag), capped at `limit` rows."""
    out = []
    for n, e in enumerate(loop[:limit]):
        p0, p1 = e["p0"], e["p1"]
        flags = "idx %d%s" % (int(e.get("idx", 0)),
                              " in" if e.get("in_") else "")
        kind = _edge_kind(e)
        if kind == "line":
            geo = "line   %s → %s" % (_pt(p0), _pt(p1))
        elif kind == "circle":
            geo = "circle c=%s r=%s seam %s" % (_pt(e["center"]),
                                                _fmt(float(e["radius"])),
                                                _pt(p0))
        else:
            geo = "arc    %s → %s c=%s r=%s" % (_pt(p0), _pt(p1),
                                                _pt(e["center"]),
                                                _fmt(float(e["radius"])))
        out.append("%2d  %s  [%s]" % (n, geo, flags))
    if len(loop) > limit:
        out.append(" …  +%d more edge(s)" % (len(loop) - limit))
    return "<pre>" + "\n".join(out) + "</pre>"


def _show_cspace(doc):
    try:
        from ..cspace import cspace_panel
        cspace_panel.show_cspace_dock(doc)
    except Exception as e:
        FreeCAD.Console.PrintWarning(
            "HIPAIR walk-through: could not open the c-space dock: %s\n" % e)


def build_walkthru(doc, model, name="mechanism"):
    """Return a list of TourStep that recreate `model` in `doc` from scratch.

    Uses the finer-grained seed primitives so the walk-through plays out each
    constituent step of a part: create the empty App::Part container, then for
    each slice create an empty Sketcher sketch, draw the boundary loop(s), then
    extrude the sketch into the part's solid (fusing via Part::MultiFuse once a
    part holds more than one slice).  Finally declare the contact pair(s) and
    show the c-space.
    """
    if seed is None or tour_panel is None:
        raise RuntimeError("the hipair seed/tour modules are unavailable")
    nparts = len(model["parts"])
    npairs = len(model["pairs"])
    bbox = model.get("bbox") or list(seed.DEFAULT_BBOX)
    c0 = model.get("c0") or []
    steps = []
    state = {}  # i -> container ; (i, j) -> sketch (shared across step closures)

    def _new_assembly_with_meta():
        seed.new_assembly(doc, bbox=bbox)
        # carry the model's trailing metadata so the export's bbox block is
        # complete (the reader needs a non-empty float2 line to parse it) and
        # the recreated mechanism matches the original.
        root = seed.assembly.find_hipair_root(doc)
        if root is not None:
            if "type" in model:
                root.HipairType = int(model["type"])
            if "version" in model:
                root.HipairVersion = int(model["version"])
            if "nlinkages" in model:
                root.HipairNLinkages = int(model["nlinkages"])
            # The motion program is NOT populated here — it is authored later,
            # through the Set Motion Program dialog, in its own step (so the
            # re-creation drives the mechanism the same way a from-scratch user
            # would, rather than silently inheriting the example file's motion).
            if "float2" in model and len(model["float2"]) == 2:
                root.HipairFloat2 = [float(v) for v in model["float2"]]
            elif "float2" not in root.PropertiesList or not list(root.HipairFloat2):
                root.HipairFloat2 = [0.0, 0.0]   # ensure the bbox block parses
            if "tail" in model:
                root.HipairTail = [float(v) for v in model["tail"]]

    meta_rows = [("HipairBBox", _floats(bbox)),
                 ("HipairType", _fmt(int(model.get("type", 1)))),
                 ("HipairVersion", _fmt(int(model.get("version", 1)))),
                 ("HipairNLinkages", _fmt(int(model.get("nlinkages", 0))))]
    if model.get("float2"):
        meta_rows.append(("HipairFloat2", _floats(model["float2"])))
    if model.get("tail"):
        meta_rows.append(("HipairTail", _floats(model["tail"])))
    meta_rows.append(("HipairParts, HipairPairs",
                      "[], [] — filled by the steps below"))

    steps.append(tour_panel.TourStep(
        "New HIPAIR Assembly",
        _gui("New HIPAIR Assembly…")
        + ("<ul>"
           "<li>Recreating <b>%s</b> — %d part(s), %d pair(s).</li>"
           "<li>Create the empty <code>HipairModel</code> root every later "
           "step fills in.</li>" % (_esc(name), nparts, npairs))
        + tour_panel.CSPACE_WARNINGS_NOTE
        + "<li>It carries the file header + the workspace bbox:</li></ul>"
        + _table(meta_rows),
        _new_assembly_with_meta))

    for i, part in enumerate(model["parts"]):
        cv = float(c0[i]) if i < len(c0) else 0.0

        def _create_part(i=i, p=part, cv=cv):
            state[i] = seed.create_part(
                doc, p["name"], motion=p["motion"], origin=p["origin"],
                axis=p.get("axis", (1.0, 0.0)), config_val=cv,
                pars=p.get("pars"), rgba=p.get("rgba"))

        rows = [("HipairName", _esc(part["name"])),
                ("HipairMotion", _esc(part["motion"])),
                ("HipairOrigin", _pt(part["origin"])),
                ("HipairAxis", _pt(part.get("axis", (1.0, 0.0))))]
        if part.get("pars") is not None:
            rows.append(("HipairPars", _floats(part["pars"])))
        if part.get("rgba") is not None:
            rows.append(("HipairColor",
                         "[%s]" % ", ".join(str(int(v)) for v in part["rgba"])))
        rows.append(("config c0[%d]" % i, "%s → rest Placement" % _fmt(cv)))

        steps.append(tour_panel.TourStep(
            "Create part container %d — %s" % (i, part["name"]),
            _gui("Add HIPAIR Part…", "does the container + first sketch + "
                 "extrusion in one go; the walk-through plays out each")
            + "<ul>"
              "<li>Create the empty <code>App::Part</code> container for "
              "part %d and register it in <code>root.HipairParts</code> "
              "(file order).</li>"
              "<li>Its single degree of freedom (the data below) lives on "
              "the container until the first slice's extrusion exists — "
              "extruding moves it onto the solid.</li>"
              "</ul>" % i
            + _table(rows),
            _create_part))

        for j, sl in enumerate(part["slices"]):

            def _create_sketch(i=i, j=j, sl=sl):
                state[(i, j)] = seed.create_sketch(doc, state[i], sl["lb"])

            steps.append(tour_panel.TourStep(
                "Create sketch for slice %d (z=%g)" % (j, sl["lb"]),
                _gui("Add HIPAIR Part… / Add HIPAIR Slice…",
                     "each slice gets its own sketch")
                + "<ul>"
                  "<li>Create an empty <code>Sketcher::SketchObject</code> "
                  "for slice %d of part %d, inside the container.</li>"
                  "<li>Placed at the slice's lower face — the boundary is "
                  "drawn into it next.</li>"
                  "</ul>" % (j, i)
                + _table([("Sketch Placement",
                           "z = %s" % _fmt(float(sl["lb"]))),
                          ("HipairLoopSizes/EdgeIdx/EdgeIn",
                           "start empty — extended per drawn loop")]),
                _create_sketch))

            for k, loop in enumerate(sl["loops"]):

                def _draw_loop(i=i, j=j, k=k, loop=loop):
                    seed.draw_loop(state[(i, j)], loop)

                steps.append(tour_panel.TourStep(
                    "Draw loop %d of slice %d (%d edge(s))" % (k, j, len(loop)),
                    _gui("Sketcher", "open the slice sketch and draw the "
                         "boundary — lines + arcs, kept closed")
                    + "<ul>"
                      "<li>Draw boundary loop %d: <b>%s</b>.</li>"
                      "<li>Sketch geometry order is the flattened loops.</li>"
                      "<li>The loop bookkeeping (sizes / idx / in flags + "
                      "circle seams) is stamped as drawn; the automatic "
                      "loop-bookkeeping rebuild re-derives it whenever the "
                      "sketch is edited.</li>"
                      "</ul>" % (k, _describe_edges(loop))
                    + _edge_pre(loop),
                    _draw_loop))

            def _extrude(i=i, j=j, sl=sl):
                seed.extrude_slice(doc, state[i], state[(i, j)],
                                   sl["lb"], sl["ub"])

            if j == 0:
                solid_val = ("this <code>Part::Extrusion</code> — the DOF "
                             "props move container → solid")
            elif j == 1:
                solid_val = ("a new <code>Part::MultiFuse</code> (slices 0–1 "
                             "fused; the props move onto it)")
            else:
                solid_val = ("the <code>Part::MultiFuse</code>, slice %d "
                             "appended" % j)
            steps.append(tour_panel.TourStep(
                "Extrude slice %d (lb=%g → ub=%g)" % (j, sl["lb"], sl["ub"]),
                _gui("Add HIPAIR Part… / Add HIPAIR Slice…",
                     "the extrusion half")
                + "<ul>"
                  "<li>Extrude the sketch <b>lb=%s → ub=%s</b> (solid, "
                  "+z).</li>"
                  "<li><code>HipairSlices</code> records the slice extrusions "
                  "in file order.</li>"
                  "<li>The 3D view re-fits — and goes isometric first when it "
                  "was looking straight down z (a top view can't show an "
                  "extrusion grow).</li>"
                  "</ul>" % (_fmt(float(sl["lb"])), _fmt(float(sl["ub"])))
                + _table([("Extrusion", "LengthFwd = %s, Solid, along +z"
                           % _fmt(float(sl["ub"]) - float(sl["lb"]))),
                          ("part solid", solid_val)]),
                _extrude))

    for pi, pair in enumerate(model["pairs"]):
        ia, ib, acc = int(pair[0]), int(pair[1]), float(pair[2])
        parts = model["parts"]
        na = parts[ia]["name"] if ia < len(parts) else ia
        nb = parts[ib]["name"] if ib < len(parts) else ib

        def _add_pair(ia=ia, ib=ib, acc=acc):
            seed.add_pair(doc, ia, ib, acc=acc)

        steps.append(tour_panel.TourStep(
            "Add pair %d — %s ↔ %s" % (pi, na, nb),
            _gui("Add HIPAIR Pair…")
            + "<ul>"
              "<li>Declare a contact pair: <b>%s</b> ↔ <b>%s</b> (accuracy "
              "%s).</li>"
              "<li>The c-space is computed per declared pair.</li>"
              "</ul>" % (_esc(na), _esc(nb), _fmt(acc))
            + _table([("root.HipairPairs[%d]" % pi,
                       "[%d, %d, %s]" % (ia, ib, _fmt(acc))),
                      ("HipairNFPairs", "%d" % (pi + 1))]),
            _add_pair))

    if model.get("motions"):
        _mtext = json.dumps(model["motions"])

        def _set_motion():
            parts_info = seed.part_dofs(doc)
            pre = model.get("motions") or []
            chosen = None
            if seed_dialog is not None:
                # opens the Set Motion Program dialog pre-filled with this
                # mechanism's motion; the user reviews it and clicks OK
                chosen = seed_dialog.show_motion_dialog(parts_info, pre)
            if chosen is None:      # headless / canceled -> keep the example's motion
                chosen = pre
            seed.set_motions(doc, chosen)

        steps.append(tour_panel.TourStep(
            "Set the motion program",
            _gui("Set Motion Program…")
            + "<ul>"
              "<li>Drive the mechanism: the <b>Set Motion Program</b> dialog "
              "opens <b>pre-filled with the original file's complete motion "
              "program</b> — one table row per span (duration + each part's "
              "velocity).  Spans play in sequence: an alternating program "
              "(an escapement's pallet, a reciprocating drive) rocks the "
              "mechanism back and forth.  Review it and click <b>OK</b> to "
              "apply.</li>"
              "<li>Contact carries the motion through the pairs, tracing the "
              "c-space <b>trajectory</b> (and revealing where it jams).  The "
              "start point comes from the parts' placements.</li>"
              "</ul>"
            + _table([("HipairMotions",
                       _esc(_mtext if len(_mtext) <= 60
                            else _mtext[:57] + "…"))]),
            _set_motion))

    nslices = sum(len(p["slices"]) for p in model["parts"])
    nloops = sum(len(sl["loops"]) for p in model["parts"]
                 for sl in p["slices"])
    nedges = sum(len(lp) for p in model["parts"] for sl in p["slices"]
                 for lp in sl["loops"])
    steps.append(tour_panel.TourStep(
        "Show C-Space",
        _gui("Show C-Space…")
        + "<ul>"
          "<li>All built!  Plot each pair's exact configuration space — the "
          "same c-space the imported mechanism would produce.</li>"
          "<li>Drag the config dot, snap to the trajectory/branch, and watch "
          "the 3-D parts follow.</li>"
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>"
        + _table([("parts / pairs", "%d / %d" % (nparts, npairs)),
                  ("slices / loops / edges",
                   "%d / %d / %d" % (nslices, nloops, nedges))]),
        lambda: _show_cspace(doc)))

    return steps