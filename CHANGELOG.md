# Changelog

All notable changes to the HIPAIR add-on for FreeCAD are recorded here. The
format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions follow [Semantic Versioning](https://semver.org/). Releases are tagged
in git from the first public release on.

## [Unreleased]

## [0.1.0] - 2026-12-20

The first public release. Before it the add-on was developed privately;
this version collects the changes since the 0.0.1 trial build.

### Added

- Credits for HIPAIR: the headers of `hipair/shared/cspace_core/` and of the
  baked-in examples, a new README section and the test files' README name
  Elisha Sacks and Leo Joskowicz as the authors of HIPAIR's original
  algorithm and C++ implementation, and record Elisha Sacks's permission to
  release the port and the examples under the LGPL.
- `CONTRIBUTING.md`: how to get help, report a bug, set up for development,
  run the tests and propose a change; how AI-assisted contributions are
  handled; governance and licensing.
- This changelog.
- `CONTRIBUTING.md`: how to add a test.
- Continuous integration on GitHub Actions (`.github/workflows/tests.yml`):
  the buried-face check under plain Python 3.11 and 3.14, and the round-trip,
  validation and c-space checks under FreeCAD 1.1.1, headless. Two guards
  keep text encodings explicit: the plain-Python check treats a file opened
  without an encoding as an error, and the round trip and validation also
  run under the C locale.
- `tools/ci_run.py`: runs a harness under `freecadcmd` and exits non-zero when
  the harness raises, because `freecadcmd` itself exits 0 in that case.

### Changed

- The README, the package description and the add-on's project URL describe
  the add-on on its own and link only to public pages.
- Comments, docstrings and messages no longer cite issue numbers from the
  add-on's private development or the author's unpublished viewer and port
  by their internal names. The header written into exported `.hip` files,
  the box + circle tour and the in-app help are reworded to match, and the
  round-trip exports in `test/` are regenerated with the current exporter.

### Removed

- The trial-build packaging (`distribution/`, `tools/build_trial.py`,
  `tools/trial_test_env.py`) and the README's packaged-install section. It
  handed out builds while the repository was private; releases are published
  on GitHub from 0.1.0 on.

### Fixed

- A part whose name holds a space, such as `Driver Gear 3` (a renamed part,
  or a name typed into *Add HIPAIR Part*), is exported as `Driver_Gear_3`.
  A hipair part name is a single word, so the export could not be read back
  and *Show C-Space…* failed on that document. Each run of spaces or `#` in
  the name becomes one `_`, and *Export Validate…* warns that the name
  changed. A line break in an object's name no longer breaks the comments
  in an export either.
- Text files are read and written as UTF-8 on every platform. Exports, the
  built-in examples and `.hip` files were opened in the system's default
  encoding. On Windows that is usually a legacy code page such as cp1252,
  which cannot encode characters every export contains (the box-drawing
  lines in its comments), so exporting there most likely failed. A `.hip`
  file saved in another encoding still imports: bytes that are not UTF-8 can
  only be in comments, and they are replaced.
- Buried faces of any size are dropped from the configuration space. Before,
  only small slivers were checked, so a pair of eight-tooth involute gears
  showed 8 buried faces as free space. The gear pair is now a regression test
  (`test/gear8_tau0.01.export.hip`).
- The validation test's moved-endpoint case runs on FreeCAD 1.1.1, which
  removed `SketchObject.movePoint`; it uses `moveGeometry` when that is the
  method available. Test only: the validator itself is unchanged.

## 0.0.1 - 2026-07-29

The first packaged trial build, handed out privately; rebuilt on 2026-07-31
with a safer installer.

### Added

- Import of HIPAIR mechanism files (`.hip`), from the workbench or *File →
  Open/Import*, with a statistics preview, and 25 example mechanisms built
  into the add-on.
- Parametric assembly construction: each part is built from editable
  Sketcher sketches (lines and arcs), extruded per slice and fused, with the
  mechanism data stored on the FreeCAD objects.
- Export of the live document back to a `.hip` file, with round-trip parity
  on all 25 examples.
- *Export Validate…*: reports every edit that cannot be written back to a
  `.hip` file.
- *Show C-Space…*: the exact configuration space of each part pair (free
  regions bounded by the closed-form contact curves, no grid sampling), the
  current configuration marked as contact, apart or penetrating, live updates
  while parts are dragged, and trajectory playback.
- Building a mechanism from scratch: *New HIPAIR Assembly…*, *Add HIPAIR
  Part…*, slices, part pairs, the bounding box and *Set Motion Program…*.
- *Curve Sampling…*: Bézier, B-spline and involute gear flanks are sampled
  to line segments within a set tolerance at export.
- Guided walk-throughs and paged in-app help.
- A single-file installer macro that asks before writing anything, verifies
  its embedded archive's SHA-256 checksum, and refuses to replace a
  development checkout.

[Unreleased]: https://github.com/behollister/FreeCAD-HIPAIR-Addon/compare/v0.1.0...main
[0.1.0]: https://github.com/behollister/FreeCAD-HIPAIR-Addon/releases/tag/v0.1.0
