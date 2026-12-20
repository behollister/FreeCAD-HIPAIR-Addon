# -*- coding: utf-8 -*-
# hipair/guide/design_cycle.py — the "kinematic design cycle" walk-through (#53).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude Fable 5.
#
# The Start-here introduction, offered as the FIRST option in the walk-through
# picker: a tour summarizing section 7.1 "Kinematic Design Cycle" of Sacks &
# Joskowicz, The Configuration Space Method for Kinematic Design of
# Mechanisms (MIT Press, 2010), whose design scenario runs on an optical
# filter mechanism — THE mechanism shipped here as the built-in `filter`
# sample (it is the running example of the original HIPAIR paper: Joskowicz
# & Sacks, "Configuration space computation for mechanism design", Proc.
# IEEE ICRA 1994).  The scenario is recreated pictorially
# (hipair/guide/art/*.svg — vector panels, regenerated from the addon's own computation by
# tools/gen_guide_art.py — our own drawings, never reproductions; the tour's
# user-facing text cites the sources but never names the book's figures) and
# verbally; the tour builds the sample live, computes the real partition,
# then performs the scenario's punchline as two scripted design changes on
# the driver (like the #38 intro demo's profile edits): grow the pin past
# the slot's half-width — the driving transition pinches out of free space
# and the mechanism BLOCKS (the trajectory collapses to the play) — then
# revise it back under, restoring the function: one full synthesis turn.
#
# tools/design_cycle_check.py asserts the narrated numbers headlessly
# against the shipped filter.hip: 5 parts, 3 pairs, per-pair free regions
# (5, 4, 5) nominal / (6, 4, 5) blocked, the follower's trajectory swing,
# and the shipped art.

import math
import os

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


#: the sample the tour is scripted around (must be in the picker's files)
EXAMPLE = "filter.hip"

#: what the shipped filter.hip produces (asserted by
#: tools/design_cycle_check.py so the narration below can't go stale): the
#: driver's three layers each drive one follower, so there are three pairs;
#: each pair's partition shows two horizontal locking channels (the follower
#: held in one of its two stations) joined by one diagonal driving
#: transition, plus small free play pockets.
NPARTS = 5
NPAIRS = 3
PAIR_REGIONS = (5, 4, 5)
PAIR0_REGIONS = PAIR_REGIONS[0]
PAIR0_CURVES = 5
STATIONS = 2

#: the scripted design change (the scenario's blocking story, live): the
#: first layer's drive pin (a full circle at PIN_CENTER in the driver's
#: sketch) rides a follower slot of half-width ~1.025.  Growing the pin
#: radius past the half-width BLOCKS the drive — the diagonal transition
#: leaves free space, the first pair's partition splits (5 -> 6 regions)
#: and the simulated trajectory collapses from the full station-to-station
#: swing (~1.35 rad) to the locking play (~0.07 rad).  Revising the radius
#: back under the half-width restores the function with tightened play.
PIN_CENTER = (-10.0, 0.0)
PIN_NOMINAL = 0.95
PIN_BLOCKED = 1.2
PIN_FIXED = 1.0
SLOT_HALF_WIDTH = 1.025
PAIR_REGIONS_BLOCKED = (6, 4, 5)
PAIR0_CURVES_BLOCKED = 6
#: trajectory-swing thresholds the check asserts (radians of follower angle)
SWING_DRIVEN_MIN = 1.0
SWING_BLOCKED_MAX = 0.3

#: the sources this tour summarizes — cited in the narration and in HIPAIR
#: Help (Brad, 2026-07-09: always cite them in the addon; user-facing text
#: names the sources, not their figures).
CITATION_BOOK = (
    "Elisha Sacks and Leo Joskowicz, <i>The Configuration Space Method for "
    "Kinematic Design of Mechanisms</i>, MIT Press, 2010 (section 7.1).")
CITATION_PAPER = (
    "Leo Joskowicz and Elisha Sacks, “Configuration space computation "
    "for mechanism design”, Proc. IEEE International Conference on "
    "Robotics and Automation (ICRA), 1994 — the original HIPAIR paper; the "
    "optical filter is its running example.")

#: the five stages, table-form (stage → what it answers) — module-level so
#: the Help panel and the headless check share one canonical list.
CYCLE_STAGES = [
    ("conceptual design", "which concept can realize the intended function?"),
    ("parametric design", "what part shapes and configurations encode it?"),
    ("analysis", "what function does that geometry actually produce?"),
    ("synthesis", "how must the design change to meet the spec?"),
    ("tolerancing", "does it still work under manufacturing variation?"),
]


class DesignCycleError(RuntimeError):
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


def art_url(name):
    """file:// URL of a shipped guide image (hipair/guide/art/) — QTextBrowser
    resolves it regardless of the document's base URL."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "art", name)
    try:
        import urllib.request
        return "file:" + urllib.request.pathname2url(path)
    except Exception:                                 # pragma: no cover
        return "file://" + path.replace(os.sep, "/")


def _img(name, width=360, caption=None):
    h = ('<p style="margin:4px 0;"><img src="%s" width="%d"></p>'
         % (art_url(name), width))
    if caption:
        h += '<p style="margin:0 0 6px 0;"><i>%s</i></p>' % caption
    return h


def _show_cspace(doc):
    try:
        from ..cspace import cspace_panel
        cspace_panel.show_cspace_dock(doc)
    except Exception as e:
        FreeCAD.Console.PrintWarning(
            "HIPAIR design-loop tour: could not open the c-space dock: %s\n"
            % e)


def _zoom_pin(doc, out=2):
    """Frame the drive-pin region in the 3-D view so the geometry change is
    clearly visible (#53, Brad): fit the view to the pin's sketch (keeping
    the user's orientation), then back off `out` zoom steps — 2 keeps the
    follower's slot in frame for context, 1 is the CLOSE-UP used while the
    pin visibly changes.  GUI-only no-op headlessly."""
    if not FreeCAD.GuiUp:
        return
    try:
        import FreeCADGui
        sk, _gi = find_pin(doc)
        FreeCADGui.Selection.clearSelection()
        FreeCADGui.Selection.addSelection(doc.Name, sk.Name)
        FreeCADGui.SendMsgToActiveView("ViewSelection")
        FreeCADGui.Selection.clearSelection()
        view = (FreeCADGui.activeDocument().activeView()
                if FreeCADGui.activeDocument() else None)
        if view is not None and hasattr(view, "zoomOut"):
            for _ in range(max(0, int(out))):
                view.zoomOut()
    except Exception as e:
        FreeCAD.Console.PrintWarning(
            "HIPAIR design-loop tour: pin zoom failed: %s\n" % e)


def _driver_container(doc):
    """The App::Part container of the driver (the part the design changes
    alter) — HipairParts[1] of the root, per the shipped filter model."""
    from ..exporter import exporter
    root = exporter._find_root(doc)
    return doc.getObject(root.HipairParts[1])


def _select_part(doc):
    """Select (highlight) the altered part in the assembly — 3-D view and
    model tree — so the user sees WHICH part the design change touches;
    the pin's radius-labeled sketch is selected too, revealing its row
    (and the current radius) in the assembly panel.  The selection is
    left standing on purpose.  GUI-only no-op."""
    if not FreeCAD.GuiUp:
        return
    try:
        import FreeCADGui
        container = _driver_container(doc)
        FreeCADGui.Selection.clearSelection()
        FreeCADGui.Selection.addSelection(doc.Name, container.Name)
        try:
            sk, _gi = find_pin(doc)
            FreeCADGui.Selection.addSelection(doc.Name, sk.Name)
        except Exception:
            pass
    except Exception as e:
        FreeCAD.Console.PrintWarning(
            "HIPAIR design-loop tour: part highlight failed: %s\n" % e)


def _center_selection():
    """Center the 3-D camera on the current selection (keeps orientation)."""
    if not FreeCAD.GuiUp:
        return
    try:
        import FreeCADGui
        FreeCADGui.SendMsgToActiveView("ViewSelection")
    except Exception:
        pass


def _fit_mechanism(doc):
    """Center the 3-D view on the entire mechanism."""
    if not FreeCAD.GuiUp:
        return
    try:
        from . import tour_panel
        tour_panel._fit_view(doc)
    except Exception:
        pass


def _gui_dwell(seconds):
    """Let the 3-D view paint and hold the frame briefly so the user can
    register a state (the before/after of a geometry change) before the
    step moves on to the c-space recompute.  Services the event loop
    instead of hard-sleeping; headless no-op."""
    if not FreeCAD.GuiUp:
        return
    try:
        import time
        import FreeCADGui
        from PySide import QtGui as _Q
        try:
            FreeCADGui.updateGui()      # flush viewport redraws first
        except Exception:
            pass
        end = time.time() + float(seconds)
        while time.time() < end:
            _Q.QApplication.processEvents()
            time.sleep(0.02)
    except Exception:
        pass


def find_pin(doc, center=PIN_CENTER, tol=1e-4):
    """(sketch, geometry index) of the first layer's drive pin: the full
    circle at `center` in the driver's sketches.  CENTER-keyed, not
    radius-keyed, so the blocking and revision steps find the pin at
    whatever radius a previous run left it (same re-run robustness idea as
    the intro demo's radius-keyed find_arc)."""
    for obj in doc.Objects:
        if obj.TypeId != "Sketcher::SketchObject":
            continue
        for gi, geo in enumerate(obj.Geometry):
            if (geo.TypeId == "Part::GeomCircle"
                    and abs(geo.Center.x - center[0]) < tol
                    and abs(geo.Center.y - center[1]) < tol):
                return obj, gi
    raise DesignCycleError(
        "no drive pin (full circle at %s) found — was the mechanism built?"
        % (center,))


def _label_pin(sketch, r):
    """Keep the pin sketch's tree label showing the current radius, so the
    assembly panel displays the value update live (Brad; sketch labels are
    not exported, so the round-trip is unaffected)."""
    try:
        sketch.Label = "drive pin (r = %.3g)" % r
    except Exception:
        pass


def set_pin_radius(sketch, gi, r):
    """Replace the pin circle with one of radius `r` about the same center
    (delete + re-add — FreeCAD's SketchObject has no in-place setter; the
    loop bookkeeping rebuilds on the next c-space compute) and relabel the
    sketch with the new radius.  Returns the old radius."""
    geo = sketch.Geometry[gi]
    if geo.TypeId != "Part::GeomCircle":
        raise DesignCycleError("geometry %d is not a circle" % gi)
    old_r = geo.Radius
    c = geo.Center
    sketch.delGeometries([gi])
    sketch.addGeometry(Part.Circle(c, FreeCAD.Vector(0, 0, 1), r), False)
    _label_pin(sketch, r)
    return old_r


def build_design_cycle_walkthru(doc, model, name=EXAMPLE):
    """Return the Start-here TourSteps: frame the five-stage kinematic design
    cycle (Sacks & Joskowicz 2010, section 7.1) and retrace its design
    scenario on the shipped optical filter sample — requirements, intended
    function, and concept (recreated pictorially from the addon's own
    computation), the parametric model built live, analysis as the exact
    c-space partition — then perform the scenario's punchline as two live
    design changes: a pin radius that BLOCKS the mechanism, and the revision
    that fixes it — one full turn of the cycle."""
    if assembly is None or tour_panel is None:
        raise DesignCycleError("the hipair importer/tour modules are "
                               "unavailable")
    nparts = len(model["parts"])
    npairs = len(model["pairs"])
    pnames = [p["name"] for p in model["parts"]]
    steps = []

    steps.append(tour_panel.TourStep(
        "Kinematic design is a loop",
        "<p>Designing a mechanism is an iterative <b>loop</b> of five "
        "stages:</p>"
        + _table(CYCLE_STAGES)
        + "<ul>"
          "<li>This walk-through retraces the design scenario of Sacks &amp; "
          "Joskowicz (2010; see the sources below), recreated from this "
          "addon's live computation: an "
          "<b>optical filter mechanism</b>, shipped here as the built-in "
          "<b>filter</b> sample — and ends by <b>jamming it and fixing "
          "it</b>, one full turn of the loop.</li>"
          "<li>The other walk-throughs go deeper afterward: the "
          "<i>why c-space?</i> demo explores how profile edits reshape a "
          "c-space, and the recreate tours build any sample from "
          "scratch.</li>"
        + tour_panel.CSPACE_WARNINGS_NOTE
        + "</ul>"
        + "<p><b>Sources:</b></p><ul><li>%s</li><li>%s</li></ul>"
          % (CITATION_BOOK, CITATION_PAPER),
        None))

    steps.append(tour_panel.TourStep(
        "The design requirements",
        "<p>The loop starts from a <b>specification of function</b>, "
        "not from geometry.  The scenario's requirements:</p>"
        + _img("design_cycle_schematic.svg",
               caption="The requirements, as a sketch — positions taken "
                       "from the shipped sample's geometry.")
        + "<ul>"
          "<li>An optical instrument must <b>cover and uncover a lens</b> "
          "with a filter: the filter rides a swinging <b>follower</b>; the "
          "<b>lens</b> is fixed (in the model it is a reference part with "
          "no contact pair).</li>"
          "<li>Between moves the follower must <b>hold its position</b> — "
          "locked in a station, not drifting — while the <b>driver</b> "
          "keeps turning.</li>"
          "<li>The production mechanism stacks <b>three followers on one "
          "pivot</b>, one per driver layer (three filters selectable over "
          "the same lens).  Each driver-layer ↔ follower pair is the "
          "driver-follower pair of the Sacks &amp; Joskowicz "
          "scenario.</li>"
          "</ul>",
        None))

    steps.append(tour_panel.TourStep(
        "Concept + intended function",
        "<p><b>Conceptual design</b> picks a mechanism concept that can "
        "realize the spec: a <b>Geneva-type higher pair</b> — the parts are "
        "not jointed, they interact purely through <b>contact</b>: a "
        "<b>pin</b> on the driver engages a <b>slot</b> in the follower to "
        "swing it (driving phase); between engagements a <b>locking "
        "surface</b> on the driver mates a matching seat on the follower "
        "so it cannot drift (locking phase).</p>"
        + _img("design_cycle_function.svg",
               caption="The intended kinematic function — follower angle "
                       "vs driver angle, computed by simulating the "
                       "shipped sample.")
        + "<ul>"
          "<li>Read the spec off the graph: <b>flat runs</b> = the follower "
          "held in a station (filter over the lens, or clear of it); the "
          "<b>S-shaped transition</b> = the pin swinging it to the other "
          "station.  Turning the driver back reverses the sequence.</li>"
          "<li>This graph is what the geometry <b>must produce</b>; the "
          "next two steps build that geometry and check what it "
          "<i>actually</i> produces.</li>"
          "</ul>",
        None))

    def _build():
        assembly.build_assembly(model, doc=doc)
        doc.recompute()
        if seed is not None:
            seed.ensure_oblique_view(doc)

    steps.append(tour_panel.TourStep(
        "Parametric design — model the parts",
        _gui("Import HIPAIR File…", "the tour builds it in one go; the "
             "recreate walk-throughs replay this step by step")
        + ("<ul>"
           "<li><b>Parametric design</b> turns the concept into explicit "
           "geometry: part boundaries, rotation axes, and the declared "
           "contact pairs.  This step builds the <b>%s</b> sample exactly "
           "as importing the file would.</li>"
           "<li>Every dimension — pin radius, slot width, locking radii, "
           "axis spacing — is a <b>parameter</b> the designer owns; the "
           "values built here are the <i>nominal design</i> the next step "
           "analyzes.  Two of them matter shortly:</li>"
           "</ul>" % _esc(name))
        + _img("design_cycle_parts.svg",
               caption="The nominal design — the parts' actual boundaries, "
                       "drawn from the shipped sample.")
        + _table([("parts", "%d (%s)" % (nparts, _esc(", ".join(pnames)))),
                  ("pairs", "%d — one per driver layer ↔ its follower"
                   % npairs),
                  ("drive pin radius", "%.3g" % PIN_NOMINAL),
                  ("slot half-width", "≈ %.4g — the pin rides in it with "
                   "play %.3g per side"
                   % (SLOT_HALF_WIDTH, SLOT_HALF_WIDTH - PIN_NOMINAL)),
                  ("lens", "reference part — no contact pair")]),
        _build, back_stop=True))

    steps.append(tour_panel.TourStep(
        "Analysis — compute the configuration space",
        _gui("Show C-Space…", "then pick a single pair — e.g. "
             "<code>triple-cam ↔ folllower1</code> — in the dock's pair "
             "selector")
        + "<ul>"
          "<li><b>Analysis</b> answers: what function does this geometry "
          "<i>actually</i> produce?  hipair computes it <b>exactly</b> — "
          "no grid sampling: <b>white</b> = the parts are apart, "
          "<b>grey</b> = blocked (overlap), <b>black curves</b> = exact "
          "contact.</li>"
          "</ul>"
        + _img("design_cycle_cspace.svg",
               caption="The first pair's exact partition — this is what "
                       "the dock should show.")
        + "<ul>"
          "<li>The plot IS the kinematic function: <b>two horizontal "
          "channels</b> — the follower locked in one of its <b>%d "
          "stations</b> while the driver turns — joined by the "
          "<b>diagonal driving transition</b> where the pin swings it "
          "across.  Compare the S-shape with the intended-function graph "
          "of the previous step.</li>"
          "<li>The first pair partitions into <b>%d free regions</b> "
          "bounded by <b>%d contact-curve chains</b> (the three pairs "
          "differ — %s — because each driver layer is phased "
          "differently).  The small isolated pockets are the pair's "
          "<b>play</b>: clearance the design tolerates.</li>"
          % (STATIONS, PAIR0_REGIONS, PAIR0_CURVES,
             ", ".join(str(r) for r in PAIR_REGIONS))
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>",
        lambda: _show_cspace(doc), on_back=lambda: _show_cspace(doc)))

    def _show_pin_state():
        """The Back-landing view for the design-change steps: recomputed
        c-space + a 3-D zoom onto the pin (context framing) with the
        altered part highlighted, so the backed-out change is visible."""
        _show_cspace(doc)
        _zoom_pin(doc)
        _select_part(doc)

    def _arm_pin_view():
        """The pre-change beat, a step BEFORE the change (Brad): select
        (highlight) the part that is about to be altered, center the
        camera on it, then move in close on its pin — so the user reads
        the change step already looking at the highlighted, centered
        part in its BEFORE state."""
        sk, gi = find_pin(doc)
        _label_pin(sk, sk.Geometry[gi].Radius)   # show the BEFORE radius
        _select_part(doc)              # highlight the part that will change
        _center_selection()            # center the camera on that part
        _gui_dwell(0.8)
        _zoom_pin(doc, out=1)          # close-up on its pin
        _select_part(doc)              # (restore the part highlight)

    def _change_pin_closeup(r_new, prestage):
        """The design-change choreography: with the altered part selected
        and centered BEFORE the edit (either armed by the previous step —
        prestage=False — or staged here first), the pin visibly changes
        up close; then the c-space recomputes and, as the closing substep,
        the 3-D view centers on the entire mechanism (the altered part
        stays highlighted)."""
        sk, gi = find_pin(doc)
        if prestage:
            _arm_pin_view()            # select+center+close-up first
            _gui_dwell(0.9)            # hold on the BEFORE
        else:
            _zoom_pin(doc, out=1)      # re-frame (already armed last step)
            _select_part(doc)
            _gui_dwell(0.5)
        set_pin_radius(sk, gi, r_new)
        doc.recompute()                # the pin visibly changes, up close
        _gui_dwell(1.3)                # register the AFTER…
        _show_cspace(doc)              # …then the c-space recalc
        _fit_mechanism(doc)            # closing substep: whole mechanism

    steps.append(tour_panel.TourStep(
        "What analysis catches — flaws before hardware",
        "<ul>"
        "<li>The nominal function above is <b>correct</b> — yet the design "
        "scenario (Sacks &amp; Joskowicz, 2010) warns that it may still "
        "fail: zooming into the "
        "contact zone reveals possible <b>blocking</b> — under parameter "
        "changes the channel's boundaries can come to overlap, and the "
        "mechanism <b>jams</b>.</li>"
        "<li>The c-space makes such flaws <b>visible before any hardware "
        "exists</b>: a channel <b>narrowing</b> is tight play, a channel "
        "<b>pinching shut</b> is a jam, an unexpected white pocket is an "
        "unintended free motion.</li>"
        "<li>Feel it live: <b>drag the config point</b> along a locking "
        "channel and through the transition — <b>blue</b> = apart, "
        "<b>green</b> = contact, <b>red</b> = penetrating (blocked).  Turn "
        "on <b>Snap</b> to ride the pair's motion path through the whole "
        "lock–drive–lock sequence.</li>"
        "<li>The next two steps make the warning concrete — one design "
        "change that <b>blocks</b> this mechanism, then the revision that "
        "<b>fixes</b> it.  <b>Next ▶</b> first <b>highlights the part "
        "that will change</b> — the driver — <b>centers the camera on "
        "it</b>, and moves in close on its pin.  Keep your eye on "
        "it.</li>"
        "</ul>",
        _arm_pin_view, on_back=_show_pin_state, fit_view=False))

    def _block():
        # armed by the previous step: the part is already selected,
        # centered, and framed in its BEFORE state
        _change_pin_closeup(PIN_BLOCKED, prestage=False)

    steps.append(tour_panel.TourStep(
        "A design change that blocks",
        _gui("Sketcher", "pressing Next edits the driver's sketch for you")
        + "<ul>"
          "<li>You are looking at the <b>highlighted driver</b>, camera "
          "on its <b>drive pin</b> — radius <b>%.3g</b>, riding a slot of "
          "half-width ≈ %.4g with play %.3g per side.  The plot beside "
          "it is still the <b>nominal partition</b> (%d free "
          "regions).</li>"
          "<li><b>Next ▶</b> applies a plausible revision — a sturdier "
          "pin, radius <b>%.3g</b>: <i>past</i> the slot's half-width, so "
          "it <b>no longer fits the slot</b>.  The pin <b>grows before "
          "your eyes</b> in the close-up, the plot recomputes, and the "
          "view pulls back to the <b>whole mechanism</b>: the <b>diagonal "
          "driving transition vanishes</b> — the "
          "locking channels disconnect (<b>%d free regions → %d</b>), the "
          "motion path collapses to the play, and the follower never "
          "reaches its other station.  The filter can no longer cover the "
          "lens: <b>the mechanism will be blocked</b>.</li>"
          "<li>Only the edited layer's pair will change (%s) — the other "
          "two followers still work.</li>"
          % (PIN_NOMINAL, SLOT_HALF_WIDTH,
             SLOT_HALF_WIDTH - PIN_NOMINAL, PAIR0_REGIONS,
             PIN_BLOCKED, PAIR0_REGIONS, PAIR_REGIONS_BLOCKED[0],
             ", ".join(str(r) for r in PAIR_REGIONS_BLOCKED))
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>",
        _block, on_back=_show_pin_state, fit_view=False))

    def _fix():
        # the view closed on the whole mechanism after the block step, so
        # stage the select+center+close-up here, ahead of the edit
        _change_pin_closeup(PIN_FIXED, prestage=True)

    steps.append(tour_panel.TourStep(
        "The revision that fixes it — synthesis",
        _gui("Sketcher", "pressing Next revises the same pin to %.3g"
             % PIN_FIXED)
        + "<ul>"
          "<li>What you see now <b>is the blocked variant</b>: the zoomed "
          "pin has outgrown its slot, the transition is gone from free "
          "space (%s), the follower is stranded in one station.  Try to "
          "<b>drag the config point</b> from one channel to the other: "
          "every path is walled by grey.  That wall is the jam.</li>"
          "<li><b>◀ Back</b> backs the change out — watch the pin shrink "
          "to %.3g and the transition return to the plot — then <b>Next "
          "▶</b> re-applies it.  Compare as often as you like.</li>"
          "<li><b>Synthesis</b> is the inverse of analysis: change the "
          "design so the analyzed function meets the spec.  <b>Next ▶</b> "
          "keeps the sturdier-pin idea but revises the radius to "
          "<b>%.3g</b> — back under the slot's half-width, play tightened "
          "from %.3g to %.3g per side.  The driver is <b>highlighted and "
          "centered first</b>, the camera holds a close-up on the blocked "
          "pin, then it <b>shrinks back into its slot</b>, the plot "
          "recomputes, and the view returns to the whole mechanism.</li>"
          % (", ".join(str(r) for r in PAIR_REGIONS_BLOCKED), PIN_NOMINAL,
             PIN_FIXED, SLOT_HALF_WIDTH - PIN_NOMINAL,
             SLOT_HALF_WIDTH - PIN_FIXED)
        + tour_panel.CSPACE_WARNINGS_REMINDER
        + "</ul>",
        _fix, on_back=_show_pin_state, fit_view=False))

    steps.append(tour_panel.TourStep(
        "Close the loop",
        "<ul>"
        "<li>The <b>driving transition is back</b>, the partition whole "
        "again (%s), and the motion path spans the full "
        "station-to-station swing — the function is <b>restored</b>, with "
        "a deliberate, analyzed amount of play.  That was one full "
        "<b>turn of the loop</b>: analyze → spot the flaw → revise → "
        "re-analyze.  (<b>◀ Back</b> steps through the variants "
        "again.)</li>"
        "<li><b>Tolerancing</b> asks the last question: manufactured parts "
        "vary, and every variation shifts the contact curves — the "
        "blocking you just watched is exactly what a pin at the wrong end "
        "of its tolerance band would do.  The configuration-space method "
        "extends to that analysis; this addon computes the nominal "
        "geometry's c-space.</li>"
        "<li><b>Keep going:</b> run the walk-through again and pick "
        "<i>★ Intro: why c-space?</i> — it edits part <i>profiles</i> "
        "(not just a dimension) and watches the free space reorganize.  "
        "Or pick any sample to <b>recreate from scratch</b>.</li>"
        "<li><b>HIPAIR Help…</b> documents every command, the c-space "
        "dock's controls, and the sources this tour summarizes.</li>"
        "</ul>" % (", ".join(str(r) for r in PAIR_REGIONS)),
        None))

    return steps
