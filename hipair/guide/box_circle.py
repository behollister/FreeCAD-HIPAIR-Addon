# -*- coding: utf-8 -*-
# hipair/guide/box_circle.py — the guided box + circle walk-through (#56).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude Fable 5.
#
# The automated version of HIPAIR Help's "Walk-through — the box + circle
# starter" section, kept CONSISTENT with the hipair project's starter
# example (js_v2's "Custom" editor template, shared/starter.js — a box and
# a circle; Brad, 2026-07-10): a 2x2 box translating along +x and a circle
# of radius 1 translating along +y, workspace -6 ... 6, one contact pair,
# and the starter's motion program (both parts +1/s for 4.4 s — the
# diagonal trajectory that slides around the central blocked island).
# Built live through the #33 seeding commands, ending at the pair's exact
# c-space.  Offered as the THIRD starred entry in the walk-through picker.
#
# The circle is drawn as a SINGLE full-circle arc (the t == h seam form):
# the starter file's two half-arcs, seamed on the x-axis, trip an exporter
# angle-inversion bug on re-export (#57) — geometrically identical, and the
# full-circle form is the proven round-trip path.
#
# tools/box_circle_check.py asserts the narrated numbers headlessly:
# 1 free region / 2 contact chains, the plot auto-windowed to +-2.4 (the
# blocked island half-width 2 + margin), the config dot apart at
# (-2.2, -2.2), a live trajectory, a clean validate, and a .hip round-trip
# carrying the motions + c0.

import json

import FreeCAD

try:
    from ..importer import seed
except Exception:                                     # pragma: no cover
    seed = None

try:
    from . import tour_panel
except Exception:                                     # pragma: no cover
    tour_panel = None


#: display name (the picker has no sample file for this tour)
NAME = "box + circle"

#: the geometry, matching the starter example — a 2x2 box about the origin
#: and a circle of radius 1 (edge dicts in the reader's loop shape; the
#: circle is one full-circle arc, p0 == p1 — see #57 above)
BOX_LOOP = [
    {"kind": "line", "p0": (-1.0, -1.0), "p1": (1.0, -1.0), "idx": 0, "in_": True},
    {"kind": "line", "p0": (1.0, -1.0), "p1": (1.0, 1.0), "idx": 1, "in_": True},
    {"kind": "line", "p0": (1.0, 1.0), "p1": (-1.0, 1.0), "idx": 2, "in_": True},
    {"kind": "line", "p0": (-1.0, 1.0), "p1": (-1.0, -1.0), "idx": 3, "in_": True},
]
CIRCLE_LOOP = [
    {"kind": "arc", "p0": (1.0, 0.0), "p1": (1.0, 0.0),
     "center": (0.0, 0.0), "radius": 1.0, "idx": 0, "in_": True},
]

#: the starter's colors (box orange, circle blue)
BOX_RGBA = (255, 140, 0, 0)
CIRCLE_RGBA = (0, 120, 255, 0)

BBOX = (-6.0, 6.0, -6.0, 6.0)
ACCURACY = 0.01

#: the starter's initial configuration — both parts at -2.2, the config
#: dot just outside the blocked island's corner
START_CONFIG = -2.2

#: the starter's motion program: both parts +1/second for 4.4 seconds —
#: the config point travels diagonally and slides around the blocked island
MOTIONS = [{"time": 4.4, "elts": [[0, 1.0], [1, 1.0]]}]

#: what this example computes (asserted by tools/box_circle_check.py): the
#: box and circle overlap wherever |box x| and |circle y| are both within
#: about 2 (box half-width 1 + circle radius 1), so the c-space is ONE
#: free region wrapping a central blocked island — a rounded square of
#: half-width 2 — and the plot auto-windows to the island + a margin.
REGIONS = 1
CURVES = 2
ISLAND_HALF = 2.0
WINDOW = 2.4


class BoxCircleError(RuntimeError):
    pass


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
            "HIPAIR box+circle tour: could not open the c-space dock: "
            "%s\n" % e)


def _set_motions(doc):
    from ..exporter import exporter
    root = exporter._find_root(doc)
    if root is None:
        raise BoxCircleError("no HipairModel root — run the earlier steps")
    root.HipairMotions = json.dumps(MOTIONS)


def build_box_circle_walkthru(doc):
    """Return the guided box + circle TourSteps — the automated version of
    HIPAIR Help's starter walk-through, consistent with the hipair
    project's starter example: New HIPAIR Assembly -> Add Part (box,
    drawn) -> Add Part (circle, drawn) -> Set Workspace BBox -> Add Pair
    -> the motion program -> Show C-Space -> wrap-up."""
    if seed is None or tour_panel is None:
        raise BoxCircleError("the hipair seed/tour modules are unavailable")
    steps = []

    steps.append(tour_panel.TourStep(
        "A first mechanism: box + circle",
        "<p>This guided tour performs HIPAIR Help's <i>box + circle "
        "starter</i> walk-through for you — the same steps, one click at "
        "a time.  It builds the hipair project's <b>starter example</b>: "
        "the mechanism the js_v2 viewer's <i>Custom</i> template opens "
        "with.</p>"
        "<ul>"
        "<li>The mechanism: a <b>2×2 box</b> sliding along <b>x</b> and a "
        "<b>circle of radius 1</b> sliding along <b>y</b> — two "
        "translating parts, the smallest assembly with a two-dimensional "
        "configuration space.</li>"
        "<li>Every step names the GUI command it performs — afterward you "
        "can repeat the whole build by hand from the Help section, or "
        "edit the sketches and recompute.</li>"
        + tour_panel.CSPACE_WARNINGS_NOTE
        + "</ul>",
        None))

    steps.append(tour_panel.TourStep(
        "New HIPAIR Assembly",
        _gui("New HIPAIR Assembly…")
        + "<ul>"
          "<li>Create the empty <code>HipairModel</code> root in a fresh "
          "document — the container every later step fills in (parts, "
          "pairs, workspace bbox, motions).</li>"
          "</ul>"
        + _table([("HipairParts, HipairPairs", "[], [] — filled below"),
                  ("workspace bbox", "default, set explicitly in a later "
                   "step")]),
        lambda: seed.new_assembly(doc), back_stop=True))

    def _add_box():
        seed.add_part(doc, "box", motion="translate", origin=(0.0, 0.0),
                      axis=(1.0, 0.0), config_val=START_CONFIG,
                      rgba=BOX_RGBA,
                      slices=[{"lb": 0.0, "ub": 1.0,
                               "loops": [list(BOX_LOOP)]}])
        seed.fit_view(doc)

    steps.append(tour_panel.TourStep(
        "Add the sliding box",
        _gui("Add HIPAIR Part…", "then draw the boundary in its sketch — "
             "the tour draws it for you")
        + "<ul>"
          "<li>A part named <b>box</b>: DOF <b>translate</b> along axis "
          "<b>(1, 0)</b> — it slides along x.</li>"
          "<li>Its boundary: a <b>2×2 square</b> from (−1, −1) to (1, 1) "
          "— four line edges, closed, centered on its origin.</li>"
          "<li>Seeded at slide <b>%.2g</b> (the starter's initial "
          "configuration) with the starter's orange color.</li>"
          "</ul>" % START_CONFIG
        + _table([("HipairMotion", "translate along (1, 0)"),
                  ("boundary", "4 line edges (2×2 square)"),
                  ("seeded config", "%.2g" % START_CONFIG)]),
        _add_box))

    def _add_circle():
        seed.add_part(doc, "circle", motion="translate", origin=(0.0, 0.0),
                      axis=(0.0, 1.0), config_val=START_CONFIG,
                      rgba=CIRCLE_RGBA,
                      slices=[{"lb": 0.0, "ub": 1.0,
                               "loops": [list(CIRCLE_LOOP)]}])
        seed.fit_view(doc)

    steps.append(tour_panel.TourStep(
        "Add the sliding circle",
        _gui("Add HIPAIR Part…", "then draw the boundary in its sketch — "
             "the tour draws it for you")
        + "<ul>"
          "<li>A part named <b>circle</b>: DOF <b>translate</b> along "
          "axis <b>(0, 1)</b> — it slides along y, crossing the box's "
          "path.</li>"
          "<li>Its boundary: a single <b>full circle of radius 1</b> "
          "centered on its origin (one Sketcher circle).</li>"
          "<li>Seeded at slide <b>%.2g</b>, the starter's blue.</li>"
          "</ul>" % START_CONFIG
        + _table([("HipairMotion", "translate along (0, 1)"),
                  ("boundary", "1 full circle, r = 1"),
                  ("seeded config", "%.2g" % START_CONFIG)]),
        _add_circle))

    steps.append(tour_panel.TourStep(
        "Set the workspace bbox",
        _gui("Set Workspace BBox…")
        + "<ul>"
          "<li>The workspace bounding box <b>(−6, 6, −6, 6)</b> — the "
          "region the c-space is computed over, matching the starter's "
          "view box.</li>"
          "<li>For a <b>translating</b> part the slide range derives from "
          "this box: how far its origin can travel along its axis — here "
          "<b>−6 … 6</b> for both parts.</li>"
          "</ul>"
        + _table([("HipairBBox", "[−6, 6, −6, 6]"),
                  ("box / circle slide ranges", "−6 … 6 (derived)")]),
        lambda: seed.set_bbox(doc, BBOX)))

    steps.append(tour_panel.TourStep(
        "Declare the contact pair",
        _gui("Add HIPAIR Pair…")
        + "<ul>"
          "<li>Declare that <b>box ↔ circle</b> interact through contact "
          "(accuracy %.3g) — the record the c-space computes per "
          "pair.</li>"
          "</ul>" % ACCURACY
        + _table([("root.HipairPairs[0]", "[0, 1, %.3g]" % ACCURACY)]),
        lambda: seed.add_pair(doc, 0, 1, acc=ACCURACY)))

    steps.append(tour_panel.TourStep(
        "Add the motion program",
        "<p><i>Data: <b>HipairModel.HipairMotions</b> — no toolbar "
        "command; editable in the property panel</i></p>"
        "<ul>"
        "<li>The starter animates <b>both parts at +1/second for 4.4 "
        "seconds</b>: the configuration point travels diagonally and "
        "<b>slides around the blocked island</b> in the middle of the "
        "c-space.</li>"
        "<li>The tour writes the record for you; by hand you would "
        "select the <code>HipairModel</code> root and set "
        "<code>HipairMotions</code> in the property panel.</li>"
        "</ul>"
        + _table([("HipairMotions",
                   "[{&quot;time&quot;: 4.4, &quot;elts&quot;: "
                   "[[0, 1.0], [1, 1.0]]}]")]),
        lambda: _set_motions(doc)))

    steps.append(tour_panel.TourStep(
        "Show the c-space",
        _gui("Show C-Space…")
        + "<ul>"
          "<li>The plot's axes: the box's <b>x slide</b> and the "
          "circle's <b>y slide</b>.  <b>White</b> = apart, <b>grey</b> = "
          "blocked (overlap), <b>black curves</b> = exact contact.</li>"
          "<li>Read it: <b>one free region wrapping a central blocked "
          "island</b> — a rounded square of half-width %.3g (box "
          "half-width 1 + circle radius 1; the corners are arcs, the "
          "circle rolling around the box's corners).  The parts collide "
          "exactly when <i>both</i> slides are small at once.</li>"
          "<li>The plot <b>windows itself around the island</b> "
          "(±%.3g — the contact zone plus a margin); the config dot "
          "starts <b>apart</b> at (%.2g, %.2g), just outside the "
          "island's corner.</li>"
          "<li>The <b>trajectory</b> is the starter's motion program: "
          "both parts advance together, so the path runs diagonally and "
          "<b>slides around the island</b>.  <b>Drag the config dot</b> "
          "— blue = apart, green = contact, red = penetrating; turn on "
          "<b>Snap</b> to ride the trajectory or the contact branch.  "
          "The 3-D parts follow.</li>"
          % (ISLAND_HALF, WINDOW, START_CONFIG, START_CONFIG)
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>",
        lambda: _show_cspace(doc), on_back=lambda: _show_cspace(doc)))

    steps.append(tour_panel.TourStep(
        "Make it yours",
        "<ul>"
        "<li><b>Edit a sketch</b> — stretch the box, shrink the circle, "
        "or replace edges (lines and circular arcs only, kept closed) — "
        "press <b>Refresh</b> on the c-space dock and watch the island "
        "change shape.</li>"
        "<li><b>Export Validate…</b> writes this assembly back out as a "
        "<code>.hip</code> file — the same mechanism the js_v2 viewer's "
        "<i>Custom</i> template carries.</li>"
        "<li>The Help section <i>Walk-through — the box + circle "
        "starter</i> lists these exact steps to repeat by hand; the "
        "other picker entries go further — the design loop, the "
        "profile-edit demo, and full recreations of every built-in "
        "sample.</li>"
        "</ul>",
        None))

    return steps
