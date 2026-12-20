# Contributing to the HIPAIR add-on for FreeCAD

Thank you for your interest. This add-on brings exact configuration spaces of
planar part pairs (the HIPAIR method of Sacks and Joskowicz) into FreeCAD. Bug
reports, questions, ideas and pull requests are all welcome.

## Getting help and reporting problems

Everything goes through [GitHub issues](https://github.com/behollister/FreeCAD-HIPAIR-Addon/issues):

- **Questions** ("how do I…", "is this expected?"): open an issue with the
  `question` label.
- **Bugs**: open an issue with the `bug` label and include:
  - the FreeCAD version (*Help → About FreeCAD → Copy to clipboard*) and your
    operating system;
  - the add-on version (`package.xml`) or the commit you are running;
  - what you did, what you expected, and what happened instead;
  - any error text from FreeCAD's *Report view*;
  - if you can, the `.hip` file or the FreeCAD document (`.FCStd`) that shows
    the problem. A small case is more useful than a large one.
- **Feature ideas**: open an issue with the `enhancement` label and describe
  the use case before you write code, so we can agree on the approach.

The add-on was developed privately before version 0.1.0. The vendored geometry
core in `hipair/shared/cspace_core/` is kept byte-for-byte identical to the
author's research copy of the port, so the two issue numbers in its comments
refer to that project, not to this repository.

## Setting up for development

1. Install FreeCAD 1.1 (the add-on is developed and tested on 1.1.1).
2. Clone this repository and link it into FreeCAD's `Mod` folder. On Linux,
   with FreeCAD 1.1:

   ```
   git clone https://github.com/behollister/FreeCAD-HIPAIR-Addon.git
   ln -s "$PWD/FreeCAD-HIPAIR-Addon" ~/.local/share/FreeCAD/v1-1/Mod/FreeCAD-HIPAIR-Addon
   ```

   *Help → About FreeCAD* shows the user data directory on other systems.
3. Restart FreeCAD and pick the **HIPAIR** workbench.

The optional Gear Workbench (`freecad.gears`) is needed only for the
involute-gear examples.

## Running the tests

Run these from the repository root. Without file arguments, each harness uses
the 25 example mechanisms built into the add-on.

| Command | What it checks | Needs |
|---|---|---|
| `python3 tools/prefilter_gap_check.py` | buried faces are dropped from the c-space and every example keeps its region count | Python 3.11 or later |
| `freecadcmd tools/roundtrip_check.py` | import → build → export reproduces each file | FreeCAD |
| `freecadcmd tools/validate_check.py` | export validation catches each kind of unsupported edit | FreeCAD |
| `freecadcmd tools/cspace_check.py` | the c-space display, its drift check and live updates | FreeCAD |

On a machine without a display, set `QT_QPA_PLATFORM=offscreen` for the
`freecadcmd` runs.

`freecadcmd` exits with status 0 even when a script raises an exception, so
read the output, or use the wrapper that continuous integration uses. It
returns 1 when the harness raises:

```
HIPAIR_CI_HARNESS=tools/roundtrip_check.py freecadcmd tools/ci_run.py
```

Every push and pull request runs the same checks on GitHub Actions
([`.github/workflows/tests.yml`](.github/workflows/tests.yml)): the first
under plain Python, the other three under FreeCAD 1.1.1's AppImage, headless.

### Adding a test

There is no test framework: each test is a standalone script in `tools/`.

- **A new case for an existing check** goes into that script. For example, a
  new kind of unsupported edit is one more entry in `tools/validate_check.py`'s
  list of deliberate breakages.
- **A new check** is a new `tools/<name>_check.py`. Copy the pattern of a small
  one such as `tools/concentric_arc_check.py`: a `check(ok, what)` helper that
  prints PASS or FAIL and counts failures, and an exit status of 1 when any
  check failed. Add it to the layout below and to the wiki's Testing page.
- **To run it in CI**, add a step to `.github/workflows/tests.yml` that runs it
  through `tools/ci_run.py`, like the existing steps.

## Repository layout

Keep this tree up to date when files are added, moved or removed.

```
├── README.md                   overview, install, quick start
├── CHANGELOG.md                what changed in each version
├── CONTRIBUTING.md             this file
├── .github/workflows/tests.yml CI: the tests on every push to main and every pull request
├── package.xml                 addon metadata (FreeCAD Addon Manager)
├── Init.py                     headless init: registers the import file type
├── InitGui.py                  GUI init: workbench + commands + icons
├── LICENSE                     LGPL-2.1-or-later
├── Resources/icons/
│   ├── HipairAddon.svg         gear + green inbound arrow (import)
│   ├── HipairNewAssembly.svg   gear + blue "+" (new empty assembly)
│   ├── HipairAddPart.svg       gear + part square + "+" (add a part)
│   ├── HipairAddSlice.svg      two stacked slices + "+" (add a slice)
│   ├── HipairAddPair.svg       two linked part squares + "+" (declare a pair)
│   ├── HipairBBox.svg          dashed workspace frame + corner ticks (set bbox)
│   ├── HipairMotion.svg        a trajectory curve rising from a start dot (set motion)
│   ├── HipairSampling.svg      curve + line-segment secant polyline (curve sampling)
│   ├── HipairWalkthru.svg      guided walk-through icon
│   ├── HipairExportValidate.svg  gear + blue outbound arrow (export validate)
│   ├── HipairCSpace.svg        a c-space plot (free regions + config point)
│   └── HipairHelp.svg          circle + blue question mark (help panel)
├── hipair/                     the Python package
│   ├── __init__.py             version + stable command names / import type
│   ├── commands.py             Import / New Assembly / Add Part / Add Slice / Add Pair / Set BBox / Set Motion / Curve Sampling / Walk-through / Export Validate / Show C-Space / Help
│   ├── shared/                shared modules
│   │   ├── reader.py           hipair-format parser: statistics + geometry model
│   │   ├── examples.py         the 25 built-in example mechanisms (generated)
│   │   └── cspace_core/        vendored exact c-space core (do not edit here)
│   │       ├── point.py        geometric primitives (Point / Angle)
│   │       ├── arrange.py      planar sweep -> arrangement of contact curves
│   │       ├── region.py       free-space regions of the arrangement
│   │       ├── cs.py           closed-form contact curves (rotate/translate x arc/line)
│   │       ├── mtriangulate.py region triangulation for filled drawing
│   │       └── system.py       parse + model: pair -> arrange -> regions
│   ├── importer/               import a .hip file -> build the assembly
│   │   ├── assembly.py         build the FreeCAD assembly (+ embed hipair data)
│   │   ├── io.py               File->Open/Import handlers (build + stats)
│   │   ├── import_dialog.py    the task-panel dialog + report dock
│   │   ├── seed.py             seed an empty assembly from scratch
│   │   ├── seed_dialog.py      the Add HIPAIR Part / Slice / Set BBox / Set Motion dialogs
│   │   └── pair_panel.py       the HIPAIR Pairs dock (declare/delete pairs)
│   ├── exporter/               export a .hip file from the live document
│   │   ├── exporter.py         write a hipair file from the live document
│   │   ├── sampling.py         sample non-native curves (Bezier/B-spline/gear flanks) to line segments
│   │   ├── loops.py            re-chain loops from live Sketcher geometry
│   │   ├── validate.py         pre-export checks (per-object errors/warnings)
│   │   └── roundtrip.py        import->export->compare parity logic
│   ├── cspace/                 the exact c-space visualization
│   │   ├── cspace.py           exact c-space compute (arrangement, no sampling)
│   │   ├── cspace_panel.py     the c-space dock panel (QWidget / QPainter)
│   │   ├── cspace_live.py      document observer for live config-point updates
│   │   └── cspace_check.py     headless parity + live check logic
│   └── guide/                  user-guidance docks: the walk-throughs + Help
│       ├── walkthru.py         recreate a built-in sample from scratch, step by step
│       ├── design_cycle.py     the kinematic-design-loop tour (Sacks and Joskowicz 2010, §7.1)
│       ├── box_circle.py       the box + circle starter tour
│       ├── gears.py            two-involute-gear walk-through + gear-building helpers (needs the Gear Workbench)
│       ├── art/                the design-loop tour's four SVG panels (tools/gen_guide_art.py)
│       ├── variation.py        the intro demo: three profile edits, the c-space recomputes
│       ├── tour_panel.py       the guided walk-through dock panel
│       └── help_panel.py       the in-app Help dock panel
├── test/                       25 round-trip exports of the examples + a gear fixture (see test/README.md)
└── tools/
    ├── ci_run.py               run one harness under freecadcmd with its real exit status (CI)
    ├── prefilter_gap_check.py  buried faces dropped, region counts kept (plain Python)
    ├── roundtrip_check.py      headless parity harness (freecadcmd)
    ├── validate_check.py       headless validation + mutation battery
    ├── cspace_check.py         headless c-space parity + live check
    ├── curve_sampling_check.py headless curve-sampling proof: tolerance→accuracy + strict
    ├── sampling_dialog_check.py  headless Curve Sampling apply-path
    ├── motion_dialog_check.py    headless Set Motion apply-path + motion→trajectory
    ├── play_motion_check.py      headless c-space playback: time replay, branch stickiness, chain direction
    ├── gear_cspace_example.py  two gears (Gear Workbench) + tolerance sweep → c-space
    ├── gear_involute_direct_example.py  analytic-direct involute sampling + fidelity comparison
    ├── gear_walkthru_check.py  headless two-gear walk-through harness
    ├── gear_tooth_geometry_example.py   involute vs simple (triangle/pegged) teeth → play & jamming
    ├── gear_tooth_walkthru_check.py  headless tooth-geometry walk-through harness
    ├── seed_check.py           headless from-scratch seed + round-trip harness
    ├── variation_check.py      headless intro-demo harness: arc edit → 3 regions → 5
    ├── design_cycle_check.py   headless design-loop-tour harness: numbers + art
    ├── box_circle_check.py     headless box+circle-tour harness: seed + c-space numbers
    ├── gen_examples.py         regenerate hipair/shared/examples.py
    ├── gen_guide_art.py        regenerate hipair/guide/art/ from the filter sample
    ├── pair_check.py           headless two-part + pair + c-space harness
    ├── seed_known_check.py     headless from-scratch round trip of all 25 examples
    ├── slice_check.py          headless add-slice (multi-extrusion) round-trip harness
    ├── walkthru_check.py       headless walk-through harness (6 mechanisms)
    ├── arc_inversion_check.py  a circle drawn as two half-arcs survives the round trip
    ├── concentric_arc_check.py a rotating part with an arc concentric to its axis computes
    ├── help_pages_check.py     headless check of the paged Help panel
    └── tour_doc_close_check.py closing a walk-through's document closes its tour dock
```

The [wiki](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki) explains
how the pieces fit together ([Architecture](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Architecture),
[Document data model](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Document-Data-Model),
[Testing](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Testing)).

## Proposing a change

1. Open an issue first unless the change is small (a typo, a one-line fix).
2. Branch from `main` and keep one topic per pull request.
3. Run the tests above; a pull request should leave them all passing.
4. Update the documentation that the change affects (`README.md`, the wiki,
   the in-app help, and the layout above) and add a line under **Unreleased** in [`CHANGELOG.md`](CHANGELOG.md).
5. Open the pull request against `main` and describe what changed and how you
   tested it.

### Things to know about the code

- **Supported FreeCAD and Python.** FreeCAD 1.1 bundles Python 3.11, so the
  add-on's code must run on Python 3.11.
- **The configuration-space core is vendored.** `hipair/shared/cspace_core/`
  is a copy of the exact Python port that the maintainer keeps with the hipair
  research code, and it must stay byte-identical to that source. Do not edit it
  here: if you think the core is wrong, open an issue, and the fix is made at
  the source and copied in.
- **Spelling.** Documentation and user-interface text use American English.
- **User-facing text** (dialogs, the in-app help, tooltips) does not mention
  GitHub issue numbers.

## AI-assisted contributions

The maintainer develops this add-on with AI coding assistants and records that
in each commit message (`AI-attribution:` and `Co-Authored-By:` lines).
Contributions written with AI tools are welcome on the same terms:

- say in the pull request which tools you used and for what;
- you are responsible for every line: read it, understand it and test it
  before you submit;
- the pull request description is yours to write. Do not paste generated
  text you have not checked.

## Governance

The add-on has one maintainer, Brad Eric Hollister (California State
University, Dominguez Hills), who reviews every pull request and decides what
is merged and when releases are made. Issues and pull requests are answered on
a best-effort basis. If the project gains regular contributors, this section
will describe how they share review and release duties.

## License

The add-on is licensed under the GNU Lesser General Public License, version 2.1
or later ([`LICENSE`](LICENSE)). By submitting a contribution you agree that it
is licensed under the same terms. There is no contributor license agreement.
