# HIPAIR add-on for FreeCAD

Exact configuration spaces of planar part pairs (cams, gears, ratchets,
Geneva drives) in FreeCAD. The add-on **imports a HIPAIR mechanism file** and
builds its **assembly**, **exports** the live document back to a HIPAIR file
after checking that every edit can be expressed, and shows each part pair's
**exact configuration space** (c-space), with the mechanism's motion played
along it.

The add-on accompanies the paper *Exact Configuration-Space Import, Export, and
Visualization of Planar Part Pairs in FreeCAD* (Computer-Aided Design &
Applications, accepted 2026). Its geometry core is a Python port of HIPAIR by
Elisha Sacks and Leo Joskowicz; see [Credits and license](#credits-and-license).

HIPAIR works with planar **higher kinematic pairs**: parts that are not joined
by a fixed joint but interact through contact, such as a cam and its follower,
a ratchet and its pawl, or a Geneva wheel and its driver. Where such parts can
touch, jam or pass is exactly what the mechanism's motion depends on, and the
configuration space shows it. The computation is closed-form on **line
segments and circular arcs**, with no grid sampling; other sketch curves
(Bézier, B-spline, involute gear flanks) are sampled to line segments first.

## What it does

| | |
|---|---|
| **Import** | Pick a `.hip` file, or one of the 25 built-in HIPAIR examples, preview its statistics, and build a parametric assembly: Sketcher sketches, extrusions and one `App::Part` per part. [Importing a mechanism](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Importing-a-Mechanism) |
| **Build from scratch** | Create an assembly, its parts, slices and contact pairs inside FreeCAD, without a file. [Building a mechanism from scratch](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Building-a-Mechanism-from-Scratch) |
| **Validate and export** | Report every edit that a HIPAIR file cannot express, then write a commented `.hip` file from the live document. Round trips reproduce all 25 examples. [Export and validation](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Export-and-Validation) |
| **Show the configuration space** | Plot each pair's exact c-space: free regions, contact curves, the current configuration and the motion's trajectory, live as parts move. Drag the point to move the parts; play the motion. [Configuration space](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Configuration-Space) |
| **Motions** | Edit the motion program (timed spans of part velocities) and watch the mechanism follow it. [Motions and the trajectory](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Motions-and-the-Trajectory) |
| **Curves and gears** | Sample Bézier, B-spline and involute curves to line segments within a set tolerance; compare involute gear teeth with simpler shapes. [Curve sampling and gears](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Curve-Sampling-and-Gears) |
| **Guided walk-throughs** | Tours that build a mechanism step by step, including the kinematic design loop of Sacks and Joskowicz. [Guided walk-throughs](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Guided-Walk-throughs) |

## Requirements

- FreeCAD 1.1 (developed and tested on 1.1.1). No other dependency.
- Optional: the community Gear Workbench (`freecad.gears`, from the Addon
  Manager), used only by the involute-gear walk-through and examples.

## Install

The add-on is not yet listed in FreeCAD's Addon Manager. To install it by
hand, put this repository in FreeCAD's `Mod` folder as a folder named
`FreeCAD-HIPAIR-Addon`, then restart FreeCAD:

```
git clone https://github.com/behollister/FreeCAD-HIPAIR-Addon.git
```

(or download the repository as a zip and unpack it). The `Mod` folder is the
`Mod` subfolder of the path that `FreeCAD.getUserAppDataDir()` prints in
FreeCAD's Python console. FreeCAD 1.1 keeps it in a versioned folder, for
example `~/.local/share/FreeCAD/v1-1/Mod` on Linux. To uninstall, delete the
folder.

## Quick start

1. Switch to the **HIPAIR** workbench.
2. **HIPAIR → Import HIPAIR File…**, choose `geneva` under *Or pick a sample*,
   and press **OK**. The two parts are built in a new document.
3. **HIPAIR → Show C-Space…** opens the configuration-space panel. Press
   **Play** to run the mechanism's motion, or drag a part in the 3-D view with
   **Live** on and watch the configuration point follow.
4. Edit a part's sketch and press **Refresh** to see the c-space change.
   **Export Validate…** writes the edited mechanism back to a `.hip` file.

For a guided first look, run **HIPAIR → Walk-through: intro demo / recreate a
sample Mechanism…** and pick the first entry. **HIPAIR → HIPAIR Help…** opens an in-app guide that works offline.

## Documentation

The [wiki](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki) has the user guide and the developer pages:
[Getting started](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Getting-Started) (every command),
[Document data model](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Document-Data-Model) (where the mechanism data lives
in a FreeCAD document), [Architecture](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Architecture),
[Testing](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Testing), [Phantom free regions](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Phantom-Free-Regions) (a
known degeneracy of the original algorithm and how the add-on handles it) and
the [Roadmap](https://github.com/behollister/FreeCAD-HIPAIR-Addon/wiki/Roadmap).

## Contributing

[`CONTRIBUTING.md`](CONTRIBUTING.md) explains how to ask a question, report a
bug, set up for development, run the tests and propose a change, and gives the
repository layout. [`CHANGELOG.md`](CHANGELOG.md) records what changed in each
version.

## Credits and license

The exact configuration-space computation in `hipair/shared/cspace_core/` is a
Python port of HIPAIR. The original algorithm and its C++ implementation are by
Elisha Sacks and Leo Joskowicz
([HIPAIR](https://www.cs.purdue.edu/archives/2008/eps/hipair.html)); the method
is described in their book *The Configuration Space Method for Kinematic Design
of Mechanisms* (MIT Press, 2010). The 25 example mechanisms baked into
`hipair/shared/examples.py` come from the HIPAIR distribution. Elisha Sacks gave
permission on 2026-12-15 to release the port and the examples under the LGPL.

The add-on was supported by a FreeCAD Project Association grant (Q2 2025,
[proposal 39](https://github.com/FreeCAD/FPA-grant-proposals/issues/39)).

The add-on is licensed under the GNU Lesser General Public License, version 2.1
or later ([`LICENSE`](LICENSE)).

---

_Repository initialized and the basic UI co-authored with Claude (Opus 4.8);
assembly construction, round-trip export, and validation co-authored with
Claude (Opus 4.8 / Fable 5); the exact c-space visualization co-authored with
GLM-5.2; the Help command first written with IBM Bob (IBM watsonx); the tests,
CI and release preparation co-authored with Claude (Opus 5.5)._
