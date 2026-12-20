# -*- coding: utf-8 -*-
# hipair/guide/help_panel.py — in-addon help panel (issue #30).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with IBM Bob (IBM watsonx) and Claude Fable 5.
#
# Opens a non-modal, scrollable dock panel that orients a new user to the
# HIPAIR Addon commands.  All content is inline — no external assets, no internet
# connection required.  Plain QTextBrowser (supports a basic subset of HTML;
# ships with every PySide version that FreeCAD bundles).

import FreeCAD

try:
    from PySide import QtGui, QtCore
except Exception:                                    # pragma: no cover - headless
    QtGui = QtCore = None

# ── content ─────────────────────────────────────────────────────────────────

_HELP_HTML = """
<style>
  body  { font-family: sans-serif; font-size: 13px; margin: 10px; }
  h2    { font-size: 15px; margin-top: 16px; margin-bottom: 4px; border-bottom: 1px solid #ccc; }
  h3    { font-size: 13px; margin-top: 12px; margin-bottom: 2px; }
  p     { margin: 4px 0 6px 0; }
  ul    { margin: 2px 0 6px 16px; padding: 0; }
  li    { margin-bottom: 3px; }
  table { border-collapse: collapse; margin: 6px 0; width: 100%; }
  th    { text-align: left; background: #f0f0f0; padding: 3px 8px; border: 1px solid #ccc; }
  td    { padding: 3px 8px; border: 1px solid #ccc; }
  code  { background: #f5f5f5; padding: 1px 3px; font-family: monospace; }
  .note { color: #555; font-style: italic; }
</style>

<h2>What is the HIPAIR Addon?</h2>
<p>
HIPAIR is a tool for computing the <b>exact configuration space</b> (c-space) of
planar mechanisms — the set of all combinations of part configurations in which
two moving parts are <b>apart</b> (not overlapping), separated from the
<b>blocked</b> region by <b>contact curves</b>.  The computation is closed-form
(contact curves from Sacks &amp; Joskowicz), not grid-sampled.
</p>
<p>
The mechanisms hipair represents are <b>strictly planar</b>: every part moves in
a single plane (the xy plane), and each part has one degree of freedom — it
rotates about the z-axis (the plane's normal) or translates along an axis in
the plane.  A part is a stack of one or more <b>slices</b>, and every slice is a
closed 2-D sketch extruded <b>at right angles to that plane</b> — a straight
prism along +z (no taper, no tilt), so the 3-D part is just the sketch profile
swept normal to the mechanism plane.  The sketch may also have <b>holes</b>
(inner loops), so a part can be a ring, a tube, or a slotted wheel rather than a
solid lump.  That planar, prismatic structure is what lets the 3-D assembly
reduce to the 2-D c-space.
</p>
<p>
hipair models <b>higher kinematic pairs</b> — part pairs that are <b>not
jointed together</b> by a fixed kinematic joint, but interact through
<b>contact</b>: a cam and its follower, a ratchet and its pawl, a geneva wheel
and its driver.  Because the parts are not constrained by a joint, the
configurations where they can <b>touch</b>, <b>jam</b>, or <b>pass</b> are
exactly what a mechanism's motion depends on.  The c-space visualizes those
<b>possible contact positions</b>: each free region is a family of motion the
kinematic chain can actually take, each contact curve a touching configuration,
the blocked zone where the parts overlap.  For kinematic chains built from such
non-jointed (higher-pair) contacts, that picture is how you see how the
mechanism moves, jams, and transmits motion.
</p>
<p>
This addon brings that computation into FreeCAD as a live 3-D assembly: import
a mechanism from a <code>.hip</code> file, inspect or edit its parts in the
Sketcher, validate and export back to <code>.hip</code>, and plot the c-space
of any part pair — all without leaving FreeCAD.  You can also build a
mechanism from scratch right in FreeCAD — the guided walk-throughs do exactly
that — so importing an existing <code>.hip</code> file is informative but not
required.  The c-space computation is closed-form and operates on
<b>line-segment and arc primitives only</b> — that is what makes the exact
contact curves possible.  You can still draw higher-order curves (Bezier,
B-spline, gear flanks) in the Sketcher when authoring a part; they are
<b>sampled to line segments</b> for the c-space (see <i>Curve sampling</i>
below).
</p>

<h2>The kinematic design loop — start here</h2>
<p>
Designing a mechanism is an <b>iterative loop</b> of five stages — and the
c-space this addon computes is the loop's <b>analysis</b> stage.  The
stages (Sacks &amp; Joskowicz 2010, section 7.1):
</p>
<ul>
  <li><b>conceptual design</b> — pick a concept that can realize the
      intended kinematic function;</li>
  <li><b>parametric design</b> — model the part shapes and configurations
      that encode it;</li>
  <li><b>analysis</b> — derive the function the geometry <i>actually</i>
      produces (the exact c-space);</li>
  <li><b>synthesis</b> — the inverse task: revise the design toward the
      spec;</li>
  <li><b>tolerancing</b> — the kinematic effect of manufacturing
      variation.</li>
</ul>
<p>
Sacks &amp; Joskowicz (2010, section 7.1) walk the loop on an <b>optical
filter mechanism</b> — shipped here as the built-in <b>filter</b> sample,
and the running example of the original HIPAIR paper (Joskowicz &amp;
Sacks, 1994).  A filter on a swinging <b>follower</b> must
cover and uncover a fixed <b>lens</b>, holding its position between moves,
while a <b>driver</b> keeps turning — a Geneva-type <b>higher pair</b>:
pin-in-slot to drive, mating locking surfaces to hold.  The panels below
are drawn <b>from this addon's own computation</b> of that sample (our own
renderings — nothing is reproduced from the sources):
</p>
<p><img src="__ART_SCHEMATIC__" width="360"></p>
<p class="note">The design requirements, as a sketch — driver, the follower
arm carrying the filter, the fixed lens; positions taken from the shipped
sample's geometry.</p>
<p><img src="__ART_PARTS__" width="360"></p>
<p class="note">The nominal design — the parts' actual boundaries: driver,
follower with the filter aperture, lens (a reference part with no contact
pair).</p>
<p><img src="__ART_FUNCTION__" width="360"></p>
<p class="note">The intended kinematic function — follower angle vs driver
angle from the event simulation: flat runs = locked stations, the S-shaped
transition = the pin swinging the follower.</p>
<p><img src="__ART_CSPACE__" width="360"></p>
<p class="note">Analysis — the first pair's exact partition: two horizontal
locking channels joined by the diagonal driving transition; the small
isolated pockets are the pair's play.</p>
<p>
Analysis is what catches design flaws <b>before hardware exists</b> — a
channel narrowing is tight play, a channel pinching shut is a jam, an
unexpected free pocket is an unintended motion.  The designer then revises
parameters, tightens tolerances, or changes concept, and goes around the
loop again.  <b>Walk it yourself:</b> open <b>Walk-through…</b> and pick the
first entry, <i>★ Start here: the kinematic design loop</i> — it ends by
<b>jamming this very mechanism and revising it back</b>: the drive pin
grows past the slot's half-width (the driving transition vanishes from the
free space and the follower is stranded in one station), then a revised
radius restores the function with tightened play — one full turn of the
loop, live, and <b>◀ Back</b> walks each change back out so you can compare
the partitions.
</p>
<p class="note">
<b>Sources:</b> Elisha Sacks and Leo Joskowicz, <i>The Configuration Space
Method for Kinematic Design of Mechanisms</i>, MIT Press, 2010 (section
7.1) — and Leo Joskowicz and Elisha Sacks, &ldquo;Configuration space
computation for mechanism design&rdquo;, Proc. IEEE International Conference
on Robotics and Automation (ICRA), 1994, the original HIPAIR paper.
</p>

<h2>Next — run the intro demo</h2>
<p>
The fastest way to see why the c-space matters is to watch it <b>change with
the geometry</b>.  Open <b>Walk-through: intro demo / recreate a sample
Mechanism…</b> and pick <i>★ Intro: why c-space?</i>.  In
seven guided steps it:
</p>
<ol>
  <li>builds the <b>3arc</b> sample — a cam made of three identical arc
      segments rotating inside a sliding follower frame;</li>
  <li>plots the pair's exact c-space: three free regions whose three-lobed
      shape comes straight from the cam's three arcs;</li>
  <li>performs an ordinary Sketcher edit for you — one arc is replaced by an
      arc through the <b>same endpoints with a smaller radius</b> (a deeper
      bulge, so that cam lobe gets fatter);</li>
  <li>recomputes: the free space reorganizes — <b>three free regions become
      five</b> — every contact curve rederived exactly, in closed form, in
      milliseconds;</li>
  <li>adds a <b>line edge to the cam</b> — flattens that lobe's tip to a line
      chord — and recomputes: <b>five regions become seven</b>;</li>
  <li>adds <b>line edges to the follower</b> — notches a rectangular pocket
      into the cavity — and recomputes: <b>the count stays at seven</b> while
      the free-space boundary <b>reshapes</b> (not every edit changes the
      structure; this one bends the shape);</li>
  <li>points you at what to try next (drag the config dot, edit the sketch
      yourself, recreate a mechanism from scratch).</li>
</ol>
<p class="note">
Every c-space curve is the exact, closed-form consequence of the part
boundaries — and hipair boundaries are <b>line segments and circular arcs
only</b> (no b-splines, ellipses, or other curve types), which is what makes
the closed-form contact curves possible.  The configuration space is not a
sampled approximation that must be re-meshed — it is the exact consequence of
the part boundaries, and it follows every profile edit you make.
</p>
<p class="note">
<b>About Report View warnings:</b> while a c-space computes you may see
<i>&ldquo;HIPAIR c-space: dropped N misclassified free region(s)&rdquo;</i>.
That is expected and your model is fine — the exact arrangement can emit tiny
false &ldquo;free&rdquo; slivers where the parts actually overlap (a known
degeneracy inherited from the original algorithm; some built-in samples carry
them too), and the addon detects and removes them so the plot shows only
genuine free space.
</p>

<h2>The HIPAIR commands (menu / toolbar)</h2>

<h3>1 — Import HIPAIR File…</h3>
<p>
Reads a <code>.hip</code> file and builds a FreeCAD Assembly containing one
<b><code>App::Part</code></b> per mechanism part.  Each part holds:
</p>
<ul>
  <li>Sketcher sketches (one per slice) with the boundary line/arc geometry.</li>
  <li>Part Design extrusions (one per slice) that give the part its 3-D shape.</li>
  <li>Embedded hipair properties (<code>HipairDOF</code>, <code>HipairAxis</code>,
      <code>HipairLoopSizes</code>, …) that track the degree of freedom and loop
      bookkeeping needed for export and c-space.</li>
</ul>
<p>
The dialog offers a <b>sample dropdown</b> (the 25 built-in sample
mechanisms — <i>geneva</i>, <i>camera</i>, <i>ratchet</i>, etc.) or a file picker
for your own <code>.hip</code> files.  Loading onto an existing assembly prompts
before replacing it.
</p>

<h3>2 — New HIPAIR Assembly…</h3>
<p>
Seed an <b>empty</b> HIPAIR assembly in the active document — the
<code>HipairModel</code> root with a default header, a 100×100 workspace bbox,
no parts, no pairs.  Use this to design a mechanism from scratch instead of
importing a <code>.hip</code> file.  Refuses if the document already holds a
<code>HipairModel</code> root.
</p>

<h3>3 — Add HIPAIR Part…</h3>
<p>
Opens a dialog (part name, DOF = rotate | translate, origin, axis, extrusion
height) and adds one single-slice part to the active assembly: an
<code>App::Part</code> container + an empty Sketcher sketch + a solid
<code>Part::Extrusion</code> + the DOF properties, appended to
<code>HipairParts</code>.  Then draw the part boundary in the sketch (lines +
arcs, closed) and run Export Validate / Show C-Space — the loop bookkeeping is
rebuilt from your geometry.  The empty extrusion reports
"Cannot extrude empty shape" until you draw; that is expected.
</p>

<h3>4 — Add HIPAIR Slice…</h3>
<p>
Add another slice to an existing part so it can hold <b>multiple extrusions</b>
(a stepped shaft, a part with a boss on top, …).  Pick the part and a z-range
(<code>lb</code>…<code>ub</code>); a new empty sketch is created at
<code>z = lb</code> and extruded <code>lb → ub</code>.  When the part grows past
one slice the single extrusion is fused with a <code>Part::MultiFuse</code> and
the DOF properties + <code>HipairSlices</code> move to the fuse.  Draw the new
slice's boundary in its sketch (lines + arcs, closed), then Export Validate /
Show C-Space rebuilds the loop bookkeeping for it.
</p>

<h3>5 — Add HIPAIR Pair…</h3>
<p>
Opens the non-modal <b>HIPAIR Pairs</b> dock — declare which parts contact
which (the <code>[ia, ib, acc]</code> records c-space and export consume) and
delete pairs you no longer need.  Pick two parts + an accuracy value; the pair
is appended to <code>root.HipairPairs</code> and <code>HipairNFPairs</code> is
bumped.  With at least one pair, <b>Show C-Space…</b> plots each declared
pair's exact configuration space.
</p>

<h3>6 — Set Workspace BBox…</h3>
<p>
Set the workspace bounding box (<code>xmin xmax ymin ymax</code>) the c-space
is plotted over.  A 100×100 default is set by <b>New HIPAIR Assembly…</b>;
resize it here if your mechanism is larger or smaller.
</p>

<h3>7 — Set Motion Program…</h3>
<p>
Author the mechanism's <b>motion program</b> — the animation the c-space
trajectory simulates.  The dialog is a table with <b>one row per motion
span</b>: how long the span runs and each part's velocity during it (in the
part's own DOF unit — rad/s for a rotating part, length units/s for a
translating one).  <b>Add span</b> / <b>Remove span</b> edit the rows; spans
play in <b>sequence</b>, so alternating rows rock the mechanism back and
forth (an escapement's pallet, a reciprocating drive).  Leave a part at 0 to
leave it undriven in that span; parts that are not driven move only when
<b>contact</b> pushes them — that propagation is exactly what the simulated
trajectory shows, including where the mechanism <b>jams</b>.
</p>
<ul>
  <li>The <b>start point</b> (the initial configuration <code>c0</code>) does
      <i>not</i> come from this dialog — position the parts in the 3-D view
      and the exporter reads it off their placements.</li>
  <li>The program is stored as <code>HipairMotions</code> on the
      <code>HipairModel</code> root and round-trips through export/import,
      so the same animation plays in the hipair viewers.</li>
  <li>After setting a motion, open <b>Show C-Space…</b> — the trajectory
      appears, and the dock's <b>▶ Play</b> row animates the mechanism along
      it (see <i>C-Space dock: controls</i> below).</li>
  <li>The <b>recreate-a-mechanism walk-throughs</b> open this dialog
      pre-filled with the original file's complete program at their
      "Set the motion program" step — review it and click OK.</li>
</ul>

<h3>8 — Curve Sampling…</h3>
<p>
Set how <b>non-native profile curves</b> (Bezier, B-spline, involute gear
flanks — anything that is not a line or a circular arc) are turned into line
segments for the exact c-space.  Sampling is <b>always on</b> — it is the only
way to feed such a curve to the exact c-space.  The <b>tolerance</b> is the
greatest distance the line-segment polyline may deviate from the true curve
(chordal deflection, in model units) — smaller traces the curve more tightly at
the cost of more segments and a longer c-space computation; a cap limits
segments per curve.  Edits the <code>HipairSampleTolerance</code> /
<code>HipairSampleMaxSegments</code> properties on the root; re-run <b>Show
C-Space…</b> or <b>Export Validate…</b> to apply.  See <i>Curve sampling</i>
below.
</p>

<h3>9 — Walk-through: intro demo / recreate a sample Mechanism…</h3>
<p>
Guided tours, driven by the same step-by-step dock.  The picker's <b>first
entry is the kinematic-design-loop tour</b> (see <i>start here</i> above):
retrace the design scenario of Sacks &amp; Joskowicz (section 7.1) on the
built-in filter sample — requirements, concept, intended function, then
build it live, read the real function off the computed c-space, and finish
with a design change that <b>jams</b> the mechanism and the revision that
fixes it.  The
<b>second entry is the intro demo</b>: build the 3arc
sample in one step, show its c-space, change one cam arc's radius, and watch
the exact c-space recompute.  The remaining entries are a guided tour of the
from-scratch workflow: pick a built-in mechanism and the dock steps through
recreating it, one <b>substep</b> at a time — create a part's empty
container, then per slice create the sketch, draw each boundary loop, and
extrude it (fused once a part holds several slices); then declare the
contact pairs and Show C-Space.
</p>
<ul>
  <li>Each step names the equivalent <b>GUI command</b>, describes itself in
      bullet points, and lists the <b>doc-model data</b> (the
      <code>Hipair*</code> property values — DOF, pars, color, per-edge
      geometry with idx/in flags, pair records) it writes.</li>
  <li>A <b>numbered outline of every step</b> sits above the narration —
      ✓ done, ▶ current — and stays scrolled to the current step.</li>
  <li><b>Next ▶</b> performs the current step; <b>◀ Back</b> undoes it
      (FreeCAD undo, one whole step at a time — disabled in the intro demo;
      in the design-loop tour Back <b>backs the design changes out</b> and
      recomputes the c-space so you can compare the partitions, but cannot
      cross the one-shot build step; rerun from the picker to start over);
      <b>Auto-play</b> advances every 1.5&nbsp;s.</li>
  <li>The 3D view re-fits after each step, and an extrude step switches the
      view to <b>isometric</b> when it is looking straight down the extrusion
      axis — a top view cannot show an extrusion grow.</li>
</ul>

<h3>10 — Export Validate…</h3>
<p>
Checks the active document for anything that cannot be written to a valid
<code>.hip</code> file, then — if it passes — offers to write one.  Errors shown
in the report dock block the export; warnings are annotated in the file header
but do not block it.
</p>
<p>Things it checks:</p>
<ul>
  <li>Sketch geometry: <b>lines and arcs</b> are exact; other curves (Bezier,
      B-spline, gear flanks) are <b>sampled to line segments</b> (a warning,
      annotated in the header).  Construction elements are ignored.</li>
  <li>Boundary closure: every loop must be closed to within the importer weld
      tolerance (1e-4).  After a Sketcher edit the loop bookkeeping is
      <b>rebuilt automatically</b> — the error shows the actual geometric gap,
      not a stale property.</li>
  <li>Extrusions: straight, normal to z, solid, no taper.</li>
  <li>Part placement: each part must sit on its DOF axis
      (rotate about +z at the origin; translate along the stored axis).</li>
  <li>Required <code>Hipair…</code> properties present.</li>
</ul>
<p class="note">
  Tip: after editing a sketch, run <b>Export Validate…</b> before <b>Show
  C-Space…</b> to make sure the geometry is consistent.  The c-space compute
  runs the same rebuild internally, but seeing the validation report first makes
  any loop/closure error easier to locate.
</p>

<h3>11 — Show C-Space…</h3>
<p>
Opens the c-space dock.  The dock shows a <b>grid of cells</b>, one per part
pair; a <b>pair selector</b> at the top switches to a single full-size cell or
back to the grid.  The dock title names the <b>assembly document</b> it plots;
with several documents open it hides while a different document is active and
returns when you switch back.
</p>

<h3>C-Space dock: what you see</h3>
<ul>
  <li><b>White regions</b> — the parts are <b>apart</b> (free space).</li>
  <li><b>Grey (filled) regions</b> — the parts <b>overlap</b> (penetrating,
      blocked).</li>
  <li><b>Black curves</b> — contact boundaries (the exact contact curves).</li>
  <li><b>Muted green line</b> — the simulated motion trajectory: the
      mechanism's motion program played <b>forward</b> from its starting
      configuration (what the hipair viewer animates).</li>
  <li><b>Faint dashed line</b> — the <i>reverse</i> reach: the same motion
      program run backward.  For a one-way mechanism (a ratchet) this is a
      different path than the forward motion, so it is drawn as a ghost —
      it shows where reversed driving could go, and is never snapped to.</li>
  <li><b>Bright green highlight</b> — the active branch (the trajectory or the
      snapped contact loop); the whole branch lights up.</li>
  <li><b>Config dot</b>: <b>blue = APART</b> (free, inside a region);
      <b>green = CONTACT</b> (the parts touch — genuinely on a contact curve,
      which the motion path rides); <b>red = PENETRATING</b> (the parts
      overlap, blocked — a point <i>near</i> a curve but overlapping is red,
      not green).  Drag the dot to feel the difference between contact and
      penetration.</li>
  <li>Axis labels show the part's DOF range (rotation in multiples of π).</li>
</ul>
<p class="note">
  Every c-space curve is the exact, closed-form consequence of the part
  boundaries, and hipair boundaries are <b>line segments and circular arcs
  only</b> — that is what makes the closed-form contact curves (and millisecond
  recompute) possible.  Other profile curves (Bezier, B-spline, gear flanks)
  are <b>sampled to line segments at export</b> so the c-space stays exact for
  the sampled polyline — see <i>Curve sampling</i> below.
</p>

<h3>C-Space dock: controls</h3>
<table>
  <tr><th>Action</th><th>How</th></tr>
  <tr><td>Move the 3-D parts</td>
      <td><b>Left-drag</b> the config dot; parts follow in real time.
          When riding the trajectory the whole mechanism moves together.</td></tr>
  <tr><td>Zoom a cell</td>
      <td><b>Right-drag</b> a box; release to zoom in.</td></tr>
  <tr><td>Reset zoom</td>
      <td><b>Double-click</b> inside a cell, or press <b>Reset view</b>.</td></tr>
  <tr><td>Snap to trajectory / branch</td>
      <td>Toggle the <b>Snap</b> checkbox — the dot rides the nearest
          motion branch during the drag.</td></tr>
  <tr><td>Play the motion</td>
      <td><b>▶ Play / ⏸ Pause</b> animates the mechanism along its motion
          program in simulated time — the 3-D parts and every pair's dot move
          together, no export needed.  The <b>speed slider</b> sets rate and
          direction (left of centre runs backward), <b>Loop</b> wraps at the
          ends, <b>⏭ Step</b> advances one frame, and <b>■ Stop</b> rewinds
          to the start.  Play follows the branch the dot is on: snap it to a
          contact curve first and Play rides <i>that</i> curve (only that
          pair's two parts move).  Pause and Play resumes right where it
          stopped.</td></tr>
  <tr><td>Live tracking</td>
      <td>Toggle <b>Live</b> — the dot moves as you drag parts in the 3-D
          view.  Geometry or DOF changes mark the panel stale; press
          <b>Refresh</b> to recompute.</td></tr>
  <tr><td>Recompute</td>
      <td>Press <b>Refresh</b> (or reopen Show C-Space…).  A <i>Loading…</i>
          indicator appears while the computation runs (can take a few seconds
          on many-pair mechanisms).</td></tr>
</table>

<h2>Curve sampling — Bezier, B-spline &amp; gear profiles</h2>
<p>
<b>Part geometry is always reduced to circular arcs and line segments to
compute the c-space.</b>  Lines and arcs are used exactly as drawn; every other
profile curve — Bezier and B-spline sketch elements, and the <b>involute
flanks</b> of gears — is <b>sampled</b> into a line-segment polyline at export.
This always happens; it is the only way to feed such a curve to the exact
c-space, so there is no on/off switch.
</p>
<p>
You <b>can increase the line-sample accuracy</b> for those curves in the
<b>Curve Sampling…</b> command: the tolerance is the greatest distance the
polyline may deviate from the true curve, so a <i>smaller</i> tolerance samples
more densely and sharpens the contact curves — <b>at the cost of a longer
c-space computation</b> (more segments).  The c-space is always exact for the
sampled polyline; the tolerance sets how closely that polyline follows the real
curve.
</p>
<p>
Involute gears are a good worked example — a gear pair is a
<b>higher kinematic pair</b> (meshing teeth, no joint), so its c-space contact
curves are the mesh-contact locus.  Two example scripts build a meshing pair
with the FreeCAD Gear Workbench and compute its c-space, by <b>two different
routes</b> — and the difference is worth understanding:
</p>
<ul>
  <li><b>B-spline route</b> (<code>tools/gear_cspace_example.py</code>, and the
      guided <i>two involute gears</i> walk-through): the Gear Workbench fits a
      <b>B-spline</b> through about 20 analytic involute points per flank; the
      part carries that B-spline, and the exporter samples <i>it</i> to line
      segments.  <b>Two approximation stages</b> (involute → B-spline →
      polyline).  This is the <b>general</b> route — it samples <i>any</i>
      non-native curve you draw, not just gears.</li>
  <li><b>Analytic-direct route</b>
      (<code>tools/gear_involute_direct_example.py</code>): sample the
      <b>true involute itself</b> into line segments, so every vertex lies
      exactly on the analytic curve and nothing is re-sampled.  <b>One
      approximation stage.</b>  Its flank error keeps shrinking as you add
      points, whereas the B-spline route is <b>capped</b> by the Workbench's
      fixed-point spline fit — sampling that spline finer resolves the spline,
      not the involute.  This route applies only where the analytic curve is in
      hand (here, the involute).</li>
</ul>
<p class="note">
  Both routes yield an exact c-space for their polyline and the same mesh
  topology; they differ in <i>fidelity to the true involute</i>.  For everyday
  use the general B-spline route is the one to reach for; the analytic-direct
  route is there when you need the tightest possible flank.
</p>
<p class="note">
  The gear walk-through and both example scripts need the community
  <b>Gear Workbench</b> (<code>freecad.gears</code>) — a separate add-on, not
  part of a standard FreeCAD install.  Add it from
  <b>Tools → Addon Manager</b> (search “Gear”) and restart FreeCAD.  Nothing
  else in this addon depends on it; if it is missing the gear walk-through
  simply tells you how to install it.
</p>
<p class="note">
  On a c-space <b>contact</b> config the <i>sampled</i> flanks just touch, so
  the true 3-D flanks (which the sketch keeps at full B-spline fidelity) can
  <b>overlap by about the sampling tolerance</b> — the polyline chords sit a
  hair inside the true curve.  A finer tolerance shrinks the overlap; the
  analytic-direct route removes it entirely (its 3-D solid <i>is</i> the
  sampled polyline).
</p>

<h2>Gear tooth geometry — why involute?</h2>
<p>
Gear teeth are <b>involute</b> because of the <b>fundamental law of gearing</b>
(conjugate action): involute flanks give a constant velocity ratio and a smooth,
continuous mesh.  The c-space shows this directly — and shows what goes wrong
with simpler tooth shapes.  The walk-through <i>gear tooth geometry — involute
vs simple teeth</i> builds three meshing pairs and compares their configuration
spaces side by side:
</p>
<ul>
  <li><b>Involute</b> — a clean, <b>regular</b> partition: one free cell per
      meshing phase, repeating.  The driver turns continuously with a
      controlled, backlash-limited mesh.</li>
  <li><b>Triangle</b> teeth (straight flanks to a point) — the partition
      <b>fragments</b> into many small free pockets separated by blocked
      slivers: <b>play</b> (slack) and <b>jamming</b> (pinches) all along the
      mesh, with no smooth handoff.</li>
  <li><b>Pegged</b> (square-peg) teeth — the flat faces cannot roll, so a
      meshed pair <b>binds almost at once</b>: the c-space is mostly blocked,
      cut by contact curves into a row of tiny free slivers.  Contact
      everywhere, only a little rotation before it jams.</li>
</ul>
<p class="note">
  The triangle and pegged gears are plain line/arc primitives — no Gear
  Workbench, no curve sampling — so the comparison isolates the tooth
  <i>geometry</i> from everything else.  The walk-through needs the Gear
  Workbench only for the involute reference;
  <code>tools/gear_tooth_geometry_example.py</code> computes the same comparison
  headlessly with numbers (free-region counts and free-space fractions).
</p>

<h2>Editing parts — Sketcher workflow</h2>
<p>
You can replace, add, or delete boundary curves in the Sketcher after import:
</p>
<ol>
  <li>Double-click a sketch in the model tree to enter edit mode.</li>
  <li>Make your changes (lines and arcs only; keep the boundary closed).</li>
  <li>Close the Sketcher.  The loop bookkeeping updates automatically on the
      next <b>Export Validate…</b> or <b>Show C-Space…</b>.</li>
  <li>Run <b>Export Validate…</b> to confirm the geometry is valid.</li>
  <li>If it passes, export to a <code>.hip</code> file and/or use
      <b>Show C-Space…</b> to see the updated c-space.</li>
</ol>
<p class="note">
  Note: the Sketcher constraint system references geometry by index — the addon
  never reorders the geometry list.  Emission order for export is tracked in a
  separate <code>HipairLoopOrder</code> property written on each rebuild.
</p>

<h2>Creating an assembly from scratch</h2>
<p>
You can design a mechanism entirely inside FreeCAD — no <code>.hip</code> file
needed — and still use Export Validate, Show C-Space, and export:
</p>
<ol>
  <li><b>New HIPAIR Assembly…</b> — create the empty <code>HipairModel</code>
      root in the active document.</li>
  <li><b>Add HIPAIR Part…</b> — pick a name, DOF (rotate | translate), origin,
      axis, and extrusion height; a part (container + empty sketch + extrusion
      + DOF) is added.  Repeat for each part.</li>
  <li><b>Add HIPAIR Slice…</b> (optional) — to give a part <b>multiple
      extrusions</b> (a stepped shaft, …), add more slices to it; each becomes
      its own sketch + extrusion, fused into the part's solid.</li>
  <li>Draw each part's boundary in its sketch — <b>lines and arcs only, kept
      closed</b> (coincident endpoints).  (A part with several slices has one
      sketch per slice — draw each.)</li>
  <li><b>Add HIPAIR Pair…</b> — declare which parts contact which (two parts +
      an accuracy value); <b>Set Workspace BBox…</b> if the default 100×100
      doesn't fit.</li>
  <li><b>Export Validate…</b> (or <b>Show C-Space…</b>) — the loop bookkeeping
      is rebuilt from your geometry; validation checks closure, extrusion, and
      DOF-axis placement as for an imported assembly.  Show C-Space plots each
      declared pair's exact configuration space.</li>
</ol>
<p class="note">
  Contact pairs are declared manually (matching the file format) —
  auto-discovery from geometry is not supported.  A seeded part leaves three
  non-blocking warnings about the optional raw-file properties
  (<code>HipairMotionCode</code> / <code>HipairPars</code> /
  <code>HipairColor</code>) — the export falls back to defaults for them.
  To see the whole flow performed on a real mechanism, run
  <b>Walk-through: intro demo / recreate a sample Mechanism…</b>.
</p>

<h2>Walk-through — the box + circle starter</h2>
<p>
A minimal two-part mechanism to try first — the hipair project's <b>starter
example</b> (the same mechanism the js_v2 viewer's <i>Custom</i> template
opens with): a <b>2×2 box</b> that slides along <b>x</b> and a <b>circle of
radius 1</b> that slides along <b>y</b>, crossing paths at the origin.  Two
translating parts, a small, readable c-space.
</p>
<p class="note">
<b>Watch it done:</b> the walk-through picker's <i>★ Guided: the box +
circle starter</i> entry performs these exact steps for you, one click at a
time — run it first, then repeat them by hand below.
</p>
<ol>
  <li><b>New HIPAIR Assembly…</b> — create the empty assembly in the active
      document.</li>
  <li><b>Add HIPAIR Part…</b> — name <code>box</code>, DOF <b>translate</b>,
      Origin <b>(0, 0)</b>, Axis <b>(1, 0)</b> (slides along x), height
      <b>1</b>, Config <b>−2.2</b>.  In its sketch, draw a <b>2×2 square</b>
      from <b>(−1, −1)</b> to <b>(1, 1)</b> — four lines, closed, centered
      on the origin.</li>
  <li><b>Add HIPAIR Part…</b> — name <code>circle</code>, DOF
      <b>translate</b>, Origin <b>(0, 0)</b>, Axis <b>(0, 1)</b> (slides
      along y), height <b>1</b>, Config <b>−2.2</b>.  In its sketch, draw a
      single <b>full circle</b> of radius <b>1</b> centered at the origin (a
      Sketcher circle).</li>
  <li><b>Set Workspace BBox…</b> — <b>−6, 6, −6, 6</b> (each part's slide
      range is derived from this along its axis: −6 … 6).</li>
  <li><b>Add HIPAIR Pair…</b> — pick <code>box</code> ↔ <code>circle</code>,
      accuracy <b>0.01</b>.</li>
  <li><i>(Optional)</i> the starter's <b>motion program</b>: use
      <b>Set Motion Program…</b> — give <b>box</b> and <b>circle</b> each a
      velocity of <b>+1</b> and a span duration of <b>4.4</b> s (or set
      <code>HipairMotions</code> on the <code>HipairModel</code> root by
      hand).  Both parts advance at +1/second for 4.4 seconds, so the
      c-space shows the diagonal trajectory sliding around the blocked
      island.  The start point comes from the parts' placements (Config
      −2.2 each).</li>
  <li><b>Show C-Space…</b> — the plot's axes are the box's x slide and the
      circle's y slide.  <b>One free region wraps a central blocked
      island</b> — a rounded square of half-width 2 (box half-width 1 +
      circle radius 1; the corners are arcs, the circle rolling around the
      box's corners): the parts collide exactly when both slides are small
      at once.  The config dot starts apart at (−2.2, −2.2), just outside
      the island's corner.  Drag it, snap to the trajectory/branch, and
      watch the 3-D parts follow.</li>
</ol>
<p class="note">
  Tip: a translating axis's range is the reach of the part's origin along
  its axis within the workspace bbox; a rotating axis is always −π…π.  If
  the c-space looks empty, the parts may never contact in the bbox — move
  them closer or widen the bbox.
</p>

<h2>Sample mechanisms (built-in)</h2>
<p>
The Import dialog's sample dropdown includes 25 built-in mechanisms
inherited from the hipair project.  A few to try:
</p>
<ul>
  <li><b>geneva</b> — Geneva drive (2 parts, intermittent rotation).</li>
  <li><b>camera</b> — camera mechanism (6 pairs; tests the multi-pair grid).</li>
  <li><b>3arc</b> — three-arc follower (disconnected trajectory bands).</li>
  <li><b>ratchet</b> — ratchet (multiple contact branches to snap between).</li>
</ul>
"""

# The design-cycle art (shipped PNGs recreated from the addon's own
# computation; tools/gen_guide_art.py) is referenced by file URL — QTextBrowser
# needs absolute URLs since the HTML has no base.  Token-replaced here (not
# %-formatted: the CSS braces/percents would collide).
try:
    from . import design_cycle as _dc
    _HELP_HTML = (_HELP_HTML
                  .replace("__ART_SCHEMATIC__",
                           _dc.art_url("design_cycle_schematic.svg"))
                  .replace("__ART_PARTS__",
                           _dc.art_url("design_cycle_parts.svg"))
                  .replace("__ART_FUNCTION__",
                           _dc.art_url("design_cycle_function.svg"))
                  .replace("__ART_CSPACE__",
                           _dc.art_url("design_cycle_cspace.svg")))
except Exception:                                     # pragma: no cover
    pass

# ── pages ────────────────────────────────────────────────────────────────────
# The single _HELP_HTML document (kept whole — harnesses assert against it) is
# split into PAGES at <h2> boundaries for display: a Contents page linking every
# section, and per-page navigation (Contents · ← previous · next →).  Links use
# a "page:" scheme routed by the browser's anchorClicked handler (#65).


def help_pages():
    """[(title, html)] — one entry per <h2> section of the help document."""
    parts = _HELP_HTML.split("<h2>")
    pages = []
    for chunk in parts[1:]:
        title = chunk.split("</h2>", 1)[0].strip()
        pages.append((title, "<h2>" + chunk))
    return pages


def _style_block():
    """The document's <style> header — every standalone page needs it."""
    pre = _HELP_HTML.split("<h2>", 1)[0]
    if "<style>" in pre and "</style>" in pre:
        return pre[pre.index("<style>"):pre.index("</style>") + len("</style>")]
    return ""


def _nav_html(index, pages):
    """The navigation bar shown at the top and bottom of every section page."""
    n = len(pages)
    items = ['<a href="page:toc">⌂ Contents</a>']
    if index > 0:
        items.append('<a href="page:%d">← %s</a>' % (index - 1,
                                                     pages[index - 1][0]))
    if index < n - 1:
        items.append('<a href="page:%d">%s →</a>' % (index + 1,
                                                     pages[index + 1][0]))
    return ('<p class="note">' + " &nbsp;·&nbsp; ".join(items)
            + " &nbsp;&nbsp;<i>(%d/%d)</i></p>" % (index + 1, n))


def toc_html():
    """The Contents page: the section list as links."""
    pages = help_pages()
    items = "".join('<li><a href="page:%d">%s</a></li>' % (i, title)
                    for i, (title, _h) in enumerate(pages))
    return (_style_block()
            + "<h2>HIPAIR Help — Contents</h2>"
            + "<p>Pick a section (each page links back here, and to the "
              "previous/next section):</p>"
            + "<ol>" + items + "</ol>")


def page_html(index):
    """One section as a standalone page: style + nav + section + nav."""
    pages = help_pages()
    if not 0 <= index < len(pages):
        return toc_html()
    nav = _nav_html(index, pages)
    return _style_block() + nav + pages[index][1] + "<hr>" + nav


def _navigate(browser, url):
    """anchorClicked handler: route page: links, in-page anchors, and the rest."""
    s = url.toString()
    if s.startswith("page:"):
        target = s[5:]
        if target == "toc":
            browser.setHtml(toc_html())
        else:
            try:
                browser.setHtml(page_html(int(target)))
            except Exception:
                browser.setHtml(toc_html())
    elif s.startswith("#"):
        browser.scrollToAnchor(s[1:])
    else:                                             # pragma: no cover - external
        try:
            QtGui.QDesktopServices.openUrl(url)
        except Exception:
            pass

# ── panel ────────────────────────────────────────────────────────────────────

# The dock is found by objectName on every call (same pattern as cspace_panel's
# show_cspace_dock), NOT held in a module-level singleton.  A module singleton
# is defeated by the `reload(help_panel)` the HelpCommand runs on each click —
# the reload re-executes this module body and would reset the reference to
# None, so the still-visible dock would be forgotten and a duplicate created.
# findChild is reload-safe and self-heals across module reloads.

_DOCK_NAME = "HipairHelpDock"


def show_help_dock():
    """Find or create the singleton help dock and raise it.  Safe to call
    headlessly (returns immediately when Qt is unavailable)."""
    if QtGui is None:
        return

    import FreeCADGui                                 # only available when Gui is up
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    if mw is None:
        return

    dock = mw.findChild(QtGui.QDockWidget, _DOCK_NAME)
    if dock is None:
        # Build the browser widget — the tour's browser subclass rasterizes
        # the design-loop SVG panels at device resolution (#53).
        try:
            from .tour_panel import ArtTextBrowser
            browser = ArtTextBrowser()
        except Exception:                             # pragma: no cover
            browser = QtGui.QTextBrowser()
        browser.setOpenExternalLinks(False)
        # paged navigation (#65): we route "page:" links ourselves —
        # QTextBrowser's default link-following would try to load the custom
        # scheme as a document and blank the panel.
        try:
            browser.setOpenLinks(False)
            browser.anchorClicked.connect(
                lambda url, b=browser: _navigate(b, url))
        except Exception:                             # pragma: no cover
            pass
        browser.setHtml(toc_html())
        # Let the dock resize freely alongside other docks (Pairs / c-space):
        # a low minimum + expanding policy so the splitter / float isn't pinned.
        try:
            from PySide import QtGui as _Q, QtCore as _C
            browser.setMinimumSize(200, 200)
            sp = _Q.QSizePolicy(_enum(_Q.QSizePolicy, "Policy", "Expanding"),
                                _enum(_Q.QSizePolicy, "Policy", "Expanding"))
            browser.setSizePolicy(sp)
        except Exception:
            pass

        # Wrap it in a dock.
        from PySide import QtGui as _QtGui
        dock = _QtGui.QDockWidget("HIPAIR Help", mw)
        dock.setObjectName(_DOCK_NAME)
        dock.setWidget(browser)
        # WA_DeleteOnClose: when the user closes the dock, Qt deletes it, so the
        # next findChild returns None and a fresh one is built — no stale refs.
        dock.setAttribute(_enum(_QtGui.Qt, "WidgetAttribute", "WA_DeleteOnClose"), True)
        # Movable + floatable so the user can drag it aside or float it (double-
        # click the title bar) when other docks share the right area.
        try:
            feats = (_enum(_QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetMovable")
                     | _enum(_QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetFloatable")
                     | _enum(_QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetClosable"))
            dock.setFeatures(feats)
        except Exception:
            pass

        try:
            right = _enum(_QtGui.Qt, "DockWidgetArea", "RightDockWidgetArea")
            mw.addDockWidget(right, dock)
        except Exception:
            pass

    dock.show()
    dock.raise_()


def _enum(cls, enum_name, member):
    """Resolve a Qt enum across PySide2 (flat) and PySide6 (nested)."""
    try:
        holder = getattr(cls, enum_name, None) or cls
        return getattr(holder, member)
    except Exception:
        return None
