# -*- coding: utf-8 -*-
# FreeCAD -> hipair importer: GUI command(s).
# (c) 2025 Brad Eric Hollister.  LGPL-2.1-or-later.
#
# The "Import HIPAIR File..." command opens the basic import dialog (select file
# + show statistics). Registered under a stable command name so menus/toolbars
# and macros can refer to it. Co-authored with Claude (Opus 4.8).

import FreeCAD
import FreeCADGui

from . import COMMAND_IMPORT, ICON as _ICON

try:
    from . import COMMAND_VALIDATE
except ImportError:
    # A live session's cached hipair package predates this name (the
    # Activated() reload cascade re-execs THIS module's new source against the
    # stale parent __init__) — fall back so reload-without-restart still works.
    COMMAND_VALIDATE = "HipairAddon_ExportValidate"
try:
    from . import ICON_VALIDATE as _ICON_VALIDATE
except ImportError:                                    # same stale-parent fallback
    import os
    _ICON_VALIDATE = os.path.join(os.path.dirname(_ICON), "HipairExportValidate.svg")
try:
    from . import COMMAND_CSPACE
except ImportError:                                    # same stale-parent fallback
    COMMAND_CSPACE = "HipairAddon_ShowCSpace"
try:
    from . import ICON_CSPACE as _ICON_CSPACE
except ImportError:
    import os
    _ICON_CSPACE = os.path.join(os.path.dirname(_ICON), "HipairCSpace.svg")
try:
    from . import COMMAND_HELP
except ImportError:
    COMMAND_HELP = "HipairAddon_Help"
try:
    from . import ICON_HELP as _ICON_HELP
except ImportError:
    import os
    _ICON_HELP = os.path.join(os.path.dirname(_ICON), "HipairHelp.svg")
try:
    from . import COMMAND_NEW_ASSEMBLY
except ImportError:
    COMMAND_NEW_ASSEMBLY = "HipairAddon_NewAssembly"
try:
    from . import ICON_NEW_ASSEMBLY as _ICON_NEW_ASSEMBLY
except ImportError:
    import os
    _ICON_NEW_ASSEMBLY = os.path.join(os.path.dirname(_ICON),
                                      "HipairNewAssembly.svg")
try:
    from . import COMMAND_ADD_PART
except ImportError:
    COMMAND_ADD_PART = "HipairAddon_AddPart"
try:
    from . import ICON_ADD_PART as _ICON_ADD_PART
except ImportError:
    import os
    _ICON_ADD_PART = os.path.join(os.path.dirname(_ICON), "HipairAddPart.svg")
try:
    from . import COMMAND_ADD_PAIR
except ImportError:
    COMMAND_ADD_PAIR = "HipairAddon_AddPair"
try:
    from . import ICON_ADD_PAIR as _ICON_ADD_PAIR
except ImportError:
    import os
    _ICON_ADD_PAIR = os.path.join(os.path.dirname(_ICON), "HipairAddPair.svg")
try:
    from . import COMMAND_SET_BBOX
except ImportError:
    COMMAND_SET_BBOX = "HipairAddon_SetBBox"
try:
    from . import ICON_SET_BBOX as _ICON_SET_BBOX
except ImportError:
    import os
    _ICON_SET_BBOX = os.path.join(os.path.dirname(_ICON), "HipairBBox.svg")
try:
    from . import COMMAND_SET_MOTION
except ImportError:
    COMMAND_SET_MOTION = "HipairAddon_SetMotion"
try:
    from . import ICON_SET_MOTION as _ICON_SET_MOTION
except ImportError:
    import os
    _ICON_SET_MOTION = os.path.join(os.path.dirname(_ICON), "HipairMotion.svg")
try:
    from . import COMMAND_ADD_SLICE
except ImportError:
    COMMAND_ADD_SLICE = "HipairAddon_AddSlice"
try:
    from . import ICON_ADD_SLICE as _ICON_ADD_SLICE
except ImportError:
    import os
    _ICON_ADD_SLICE = os.path.join(os.path.dirname(_ICON), "HipairAddSlice.svg")
try:
    from . import COMMAND_SET_SAMPLING
except ImportError:
    COMMAND_SET_SAMPLING = "HipairAddon_SetSampling"
try:
    from . import ICON_SET_SAMPLING as _ICON_SET_SAMPLING
except ImportError:
    import os
    _ICON_SET_SAMPLING = os.path.join(os.path.dirname(_ICON),
                                      "HipairSampling.svg")
try:
    from . import COMMAND_WALKTHRU
except ImportError:
    COMMAND_WALKTHRU = "HipairAddon_Walkthru"
try:
    from . import ICON_WALKTHRU as _ICON_WALKTHRU
except ImportError:
    import os
    _ICON_WALKTHRU = os.path.join(os.path.dirname(_ICON), "HipairWalkthru.svg")


class ImportHipairCommand:
    """Open the basic import dialog: pick a hipair file and show its stats."""

    def GetResources(self):
        return {
            "Pixmap": _ICON,
            "MenuText": "Import HIPAIR File…",
            "ToolTip": "Select a hipair file and show its statistics "
                       "(parts, contact pairs, animation).",
        }

    def IsActive(self):
        return True

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR import command activated\n")
        try:
            from .importer import import_dialog
            try:
                from importlib import reload
                reload(import_dialog)
            except Exception:
                pass
            panel = import_dialog.HipairImportPanel()
            FreeCADGui.Control.showDialog(panel)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR import dialog failed: %s\n" % e)


class ExportValidateCommand:
    """Validate the active document for hipair export (issue #4 / hipair #37):
    report, per object, every change that will not translate to a hipair file
    (unsupported sketch geometry, stale loop bookkeeping, open boundaries,
    moved slice planes, tapered extrusions, DOF-inconsistent placements, …).
    If the document PASSES (no errors), offer to export a hipair file."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_VALIDATE,
            "MenuText": "Export Validate…",
            "ToolTip": "Check the document's geometry for hipair export and "
                       "report anything that won't translate; if it passes, "
                       "offer to export a hipair file.",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR export-validate command activated\n")
        try:
            from .exporter import validate, exporter
            from .importer import import_dialog
            try:
                from importlib import reload
                reload(validate)
                reload(import_dialog)
                reload(exporter)
            except Exception:
                pass
            findings, text = validate.validate_active_document()
            FreeCAD.Console.PrintMessage(text + "\n")
            import_dialog.show_stats_dock("hipair export validation", text)
            if findings is None:                       # no active document
                return
            if any(f["severity"] == "error" for f in findings):
                return                                 # report shows what blocks
            self._offer_export(import_dialog, exporter, len(findings))
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR export validation failed: %s\n" % e)

    def _offer_export(self, import_dialog, exporter, nwarnings):
        """Validation passed: ask, then save a hipair file of the document."""
        import os
        from PySide import QtGui
        _enum = import_dialog._enum
        doc = FreeCAD.ActiveDocument
        yes = _enum(QtGui.QMessageBox, "StandardButton", "Yes")
        no = _enum(QtGui.QMessageBox, "StandardButton", "No")
        msg = ("Validation passed%s.\n\nExport document '%s' to a hipair file "
               "now?" % (" with %d warning(s) — see the report" % nwarnings
                         if nwarnings else "", (doc.Label or doc.Name)))
        if QtGui.QMessageBox.question(None, "hipair export validation", msg,
                                      yes | no, yes) != yes:
            return
        start = os.path.join(os.path.expanduser("~"),
                             (doc.Label or doc.Name) + ".hip")
        fname, _flt = QtGui.QFileDialog.getSaveFileName(
            None, "Export hipair file", start,
            "hipair files (*.hip);;All files (*)")
        if not fname:
            return
        if not os.path.splitext(fname)[1]:
            fname += ".hip"
        try:
            exporter.export_file(doc, fname)           # prints "wrote <path>"
            QtGui.QMessageBox.information(
                None, "hipair export", "Exported:\n%s" % fname)
        except exporter.ExportError as e:
            # the document changed between validate and export, or an edge case
            # validation missed — show the exporter's own report
            FreeCAD.Console.PrintError("hipair export failed: %s\n" % e)
            QtGui.QMessageBox.critical(
                None, "hipair export", "Export failed:\n%s" % e)


class ShowCSpaceCommand:
    """Show the configuration space of the active document's part pairs (hipair
    issue #38 / importer #5).  Opens a dock panel plotting, per pair, the EXACT
    c-space as hipair itself displays it: the free (apart) Regions filled and
    bounded by the contact curves (the planar arrangement of the contact
    polylines — no grid sampling), with the current modeled configuration as a
    point (green = apart, red = penetrating).  A pair selector switches pairs;
    Refresh recomputes from the live document; Live update moves the point in
    real time as parts are dragged."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_CSPACE,
            "MenuText": "Show C-Space…",
            "ToolTip": "Plot the exact configuration space of each part pair "
                       "(contact curves + free/apart regions + the live "
                       "configuration point), as hipair itself displays it.",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR show c-space command activated\n")
        try:
            from .cspace import cspace, cspace_panel
            try:
                from importlib import reload
                reload(cspace)
                reload(cspace_panel)
            except Exception:
                pass
            doc = FreeCAD.ActiveDocument
            # Pop the c-space dock up IMMEDIATELY showing "Loading…", then let
            # the panel compute — the compute blocks the GUI thread for seconds
            # on many-pair mechanisms (camera.hip ~3.8s), so showing the dock
            # first gives an instant response instead of a frozen UI (#20).  A
            # compute error surfaces in the panel's status line + the console.
            cspace_panel.show_cspace_dock(doc)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR c-space command failed: %s\n" % e)


class HelpCommand:
    """Open the in-addon help panel (issue #30): orientation for new users,
    covering all three commands, the Sketcher-edit workflow, c-space controls,
    and a quick-reference table."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_HELP,
            "MenuText": "HIPAIR Help…",
            "ToolTip": "Open the HIPAIR Addon help panel — commands, "
                       "c-space controls, and Sketcher-edit workflow.",
        }

    def IsActive(self):
        return True

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR help command activated\n")
        try:
            from .guide import help_panel
            try:
                from importlib import reload
                reload(help_panel)
            except Exception:
                pass
            help_panel.show_help_dock()
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR help panel failed: %s\n" % e)


class NewAssemblyCommand:
    """Seed an empty HIPAIR assembly in the active document (#33 Phase 1):
    create the HipairModel root with default header + bbox + empty parts/pairs,
    ready to build up with Add HIPAIR Part."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_NEW_ASSEMBLY,
            "MenuText": "New HIPAIR Assembly…",
            "ToolTip": "Seed an empty HIPAIR assembly in the active document "
                       "(the HipairModel root + defaults); then use Add "
                       "HIPAIR Part to build it up from sketches.",
        }

    def IsActive(self):
        return True

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR new-assembly command activated\n")
        try:
            from .importer import seed
            try:
                from importlib import reload
                reload(seed)
            except Exception:
                pass
            doc = FreeCAD.ActiveDocument or FreeCAD.newDocument("HipairAssembly")
            seed.new_assembly(doc)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR new assembly: %s\n" % e)


class AddPartCommand:
    """Add a single-slice part to the active HIPAIR assembly (#33 Phase 1):
    a container + an empty Sketcher sketch (the user draws the boundary) +
    an extrusion + the DOF properties, appended to HipairParts."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_ADD_PART,
            "MenuText": "Add HIPAIR Part…",
            "ToolTip": "Add a part to the active HIPAIR assembly — a container "
                       "with an empty sketch (draw lines + arcs, keep it "
                       "closed), an extrusion, and the DOF.  Export Validate "
                       "or Show C-Space rebuilds the loop bookkeeping.",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR add-part command activated\n")
        try:
            from .importer import seed, seed_dialog
            try:
                from importlib import reload
                reload(seed)
                reload(seed_dialog)
            except Exception:
                pass
            params = seed_dialog.show_add_part_dialog()
            if params is None:
                return                            # canceled / headless
            doc = FreeCAD.ActiveDocument
            seed.add_part(doc, **params)
            seed.fit_view(doc)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR add part: %s\n" % e)


class AddPairCommand:
    """Open the HIPAIR Pairs dock to declare / delete contact pairs (#33
    Phase 2).  The dock lists root.HipairPairs and Add/Delete drive
    seed.add_pair / seed.remove_pair (which keep HipairNFPairs in sync)."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_ADD_PAIR,
            "MenuText": "Add HIPAIR Pair…",
            "ToolTip": "Open the HIPAIR Pairs dock — declare which parts "
                       "contact which (the [ia, ib, acc] records c-space and "
                       "export consume), and delete pairs you no longer need.",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR add-pair command activated\n")
        try:
            from .importer import pair_panel
            try:
                from importlib import reload
                reload(pair_panel)
            except Exception:
                pass
            pair_panel.show_pair_dock()
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR pairs dock failed: %s\n" % e)


class SetBBoxCommand:
    """Edit the workspace bbox on the HipairModel root (#33 Phase 2)."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_SET_BBOX,
            "MenuText": "Set Workspace BBox…",
            "ToolTip": "Set the workspace bounding box (xmin xmax ymin ymax) "
                       "the c-space is plotted over.",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR set-bbox command activated\n")
        try:
            from .importer import seed, seed_dialog
            try:
                from importlib import reload
                reload(seed)
                reload(seed_dialog)
            except Exception:
                pass
            doc = FreeCAD.ActiveDocument
            current = None
            try:
                if seed.assembly is not None:
                    root = seed.assembly.find_hipair_root(doc)
                    if root is not None and "HipairBBox" in root.PropertiesList:
                        current = tuple(float(v) for v in root.HipairBBox)
            except Exception:
                current = None
            bbox = seed_dialog.show_bbox_dialog(current=current)
            if bbox is None:
                return                            # canceled / headless
            seed.set_bbox(doc, bbox)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR set bbox: %s\n" % e)


class SetMotionCommand:
    """Edit the motion program on the HipairModel root (#62): the driven parts,
    their velocities, and the span duration that System.simulate drives into the
    c-space trajectory.  Minimal single-span editor; c0 (the start) stays the
    parts' placements."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_SET_MOTION,
            "MenuText": "Set Motion Program…",
            "ToolTip": "Drive the mechanism: set which parts move, how fast, and "
                       "for how long — the motion the c-space trajectory "
                       "simulates.  The start point is the parts' placements.",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR set-motion command activated\n")
        try:
            from .importer import seed, seed_dialog
            try:
                from importlib import reload
                reload(seed)
                reload(seed_dialog)
            except Exception:
                pass
            doc = FreeCAD.ActiveDocument
            if seed.assembly is None or seed.assembly.find_hipair_root(doc) is None:
                FreeCAD.Console.PrintError(
                    "HIPAIR set motion: no HIPAIR assembly in this document — "
                    "run New HIPAIR Assembly or Import first.\n")
                return
            parts_info = seed.part_dofs(doc)
            if not parts_info:
                FreeCAD.Console.PrintError(
                    "HIPAIR set motion: add parts first — there is nothing to "
                    "drive.\n")
                return
            current = None
            try:
                import json
                root = seed.assembly.find_hipair_root(doc)
                current = json.loads(root.HipairMotions)
            except Exception:
                current = None
            motions = seed_dialog.show_motion_dialog(parts_info, current)
            if motions is None:
                return                            # canceled / headless
            seed.set_motions(doc, motions)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR set motion: %s\n" % e)


class SetSamplingCommand:
    """Edit the curve-sampling controls on the HipairModel root — whether
    non-native profile curves (Bezier/B-spline/gear flanks) are sampled to line
    segments at export, and the chordal-deflection tolerance that bounds the
    sampling error."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_SET_SAMPLING,
            "MenuText": "Curve Sampling…",
            "ToolTip": "Set how non-native profile curves (Bezier / B-spline / "
                       "gear flanks) are sampled to line segments for the exact "
                       "c-space, and the tolerance that bounds the error.",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR curve-sampling command activated\n")
        try:
            from .importer import seed, seed_dialog
            from .exporter import sampling
            try:
                from importlib import reload
                reload(seed)
                reload(seed_dialog)
                reload(sampling)
            except Exception:
                pass
            doc = FreeCAD.ActiveDocument
            root = None
            if seed.assembly is not None:
                root = seed.assembly.find_hipair_root(doc)
            if root is None:
                FreeCAD.Console.PrintError(
                    "HIPAIR curve sampling: no HIPAIR assembly in this "
                    "document — run New HIPAIR Assembly or Import first.\n")
                return
            sampling.ensure_properties(root)
            current = {
                "enabled": bool(root.HipairSampleCurves),
                "tolerance": float(root.HipairSampleTolerance),
                "max_segments": int(root.HipairSampleMaxSegments),
            }
            res = seed_dialog.show_sampling_dialog(current=current)
            if res is None:
                return                            # canceled / headless
            root.HipairSampleCurves = True            # always on
            root.HipairSampleTolerance = float(res["tolerance"])
            root.HipairSampleMaxSegments = int(res["max_segments"])
            doc.recompute()
            FreeCAD.Console.PrintMessage(
                "HIPAIR curve sampling: %s, tolerance %g, cap %d — re-run Show "
                "C-Space (or Export) to apply.\n"
                % ("on" if res["enabled"] else "OFF (strict line/arc only)",
                   res["tolerance"], res["max_segments"]))
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR curve sampling: %s\n" % e)


class AddSliceCommand:
    """Add a slice (a sketch + extrusion) to an existing part so it can hold
    multiple extrusions (#33).  Fuses via Part::MultiFuse when the part grows
    past one slice, transferring the DOF props + HipairSlices to the fuse."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_ADD_SLICE,
            "MenuText": "Add HIPAIR Slice…",
            "ToolTip": "Add a slice (a sketch at z=lb extruded lb->ub) to a "
                       "part — so a part can hold multiple extrusions (a "
                       "stepped shaft, etc.).  Draw the new slice's boundary "
                       "in its sketch; Export Validate / Show C-Space rebuilds "
                       "the loop bookkeeping.",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR add-slice command activated\n")
        try:
            from .importer import seed, seed_dialog
            try:
                from importlib import reload
                reload(seed)
                reload(seed_dialog)
            except Exception:
                pass
            doc = FreeCAD.ActiveDocument
            parts = seed.list_parts(doc)
            if not parts:
                FreeCAD.Console.PrintError(
                    "HIPAIR add slice: no parts — run Add HIPAIR Part first\n")
                return
            result = seed_dialog.show_add_slice_dialog(parts)
            if result is None:
                return                            # canceled / headless
            container, lb, ub = result
            seed.add_slice(doc, container, lb, ub)
            seed.fit_view(doc)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR add slice: %s\n" % e)


class WalkthruCommand:
    """Open a guided walk-through (#33/#38) — the addon counterpart of the
    js_v2 tour.  The picker's first entry is the intro demo: build 3arc in
    one step, show its c-space, change one cam arc's radius, and recompute —
    the why-c-space payoff for new users.  The remaining entries recreate a
    built-in sample mechanism from scratch: New Assembly, then each part's substeps
    (create container → per slice: create sketch → draw each loop → extrude),
    then Add Pair → Show C-Space, narrating each; the dock shows a numbered
    outline of all the steps."""

    def GetResources(self):
        return {
            "Pixmap": _ICON_WALKTHRU,
            "MenuText": "Walk-through: intro demo / recreate a sample Mechanism…",
            "ToolTip": "Guided tours.  Start with the intro demo — edit a "
                       "part profile (one arc's radius) and watch the exact "
                       "c-space recompute — or pick a built-in mechanism and "
                       "step through recreating it from scratch: per part "
                       "create the container, then per slice sketch → draw "
                       "loops → extrude; then Add Pair and Show C-Space.",
        }

    def IsActive(self):
        return True

    def Activated(self):
        FreeCAD.Console.PrintMessage("HIPAIR walk-through command activated\n")
        try:
            from .guide import walkthru
            from .guide import tour_panel
            from .guide import variation
            from .guide import design_cycle
            from .guide import box_circle
            from .guide import gears
            from .shared import examples, reader
            try:
                from importlib import reload
                reload(walkthru)
                reload(tour_panel)
                reload(variation)
                reload(design_cycle)
                reload(box_circle)
                reload(gears)
            except Exception:
                pass
            files = examples.collect_files([])
            if not files:
                FreeCAD.Console.PrintError(
                    "HIPAIR walk-through: no sample mechanisms found\n")
                return
            result = walkthru.show_walkthru_dialog(files)
            if result is None:
                return                            # canceled / headless
            kind, path, name = result
            if kind == "simple":
                doc = FreeCAD.newDocument("box_circle")
                steps = box_circle.build_box_circle_walkthru(doc)
                title = "Guided: box + circle (the starter example)"
                # Back allowed; the New-Assembly step is a back_stop barrier
                # (the one-shot-seed undo/replay class).
                tour_panel.show_tour_dock(steps, title=title,
                                          allow_back=True, doc=doc)
                return
            if kind == "gears":
                if not gears.gears_available():
                    msg = ("This walk-through builds real gears with the "
                           "FreeCAD Gear Workbench, a separate community "
                           "add-on that is not installed.\n\n"
                           "Install it from Tools → Addon Manager "
                           "(search “Gear”), then restart FreeCAD "
                           "and run this walk-through again.")
                    FreeCAD.Console.PrintWarning(
                        "HIPAIR: the two-gear walk-through needs the FreeCAD "
                        "Gear Workbench (freecad.gears) — install it from the "
                        "Addon Manager.\n")
                    try:
                        from PySide import QtGui
                        import FreeCADGui
                        QtGui.QMessageBox.information(
                            FreeCADGui.getMainWindow(),
                            "Gear Workbench required", msg)
                    except Exception:
                        pass
                    return
                doc = FreeCAD.newDocument("gears")
                steps = gears.build_gear_walkthru(doc)
                title = "Guided: two involute gears (Gear Workbench)"
                # Back allowed; New-Assembly is the back_stop barrier.
                tour_panel.show_tour_dock(steps, title=title,
                                          allow_back=True, doc=doc)
                return
            if kind == "tooth":
                if not gears.gears_available():
                    FreeCAD.Console.PrintWarning(
                        "HIPAIR: the tooth-geometry walk-through needs the "
                        "FreeCAD Gear Workbench (freecad.gears) for the "
                        "involute reference — install it from the Addon "
                        "Manager.\n")
                    try:
                        from PySide import QtGui
                        import FreeCADGui
                        QtGui.QMessageBox.information(
                            FreeCADGui.getMainWindow(),
                            "Gear Workbench required",
                            "This walk-through compares involute gears (built "
                            "with the FreeCAD Gear Workbench, a separate "
                            "community add-on that is not installed) against "
                            "simple teeth.\n\nInstall it from "
                            "Tools → Addon Manager, restart FreeCAD, and "
                            "run this walk-through again.")
                    except Exception:
                        pass
                    return
                doc = FreeCAD.newDocument("gear_tooth_geometry")
                steps = gears.build_tooth_geometry_walkthru(doc)
                title = "Guided: gear tooth geometry — involute vs simple teeth"
                tour_panel.show_tour_dock(steps, title=title,
                                          allow_back=True, doc=doc)
                return
            model = reader.model_for_file(path)
            if kind == "design":
                doc = FreeCAD.newDocument("design_cycle_" + name)
                steps = design_cycle.build_design_cycle_walkthru(doc, model,
                                                                 name=name)
                title = "Start here: the kinematic design loop (%s)" % name
                # Back is allowed so the design changes can be backed out and
                # the c-spaces compared (#53); the one-shot build step is a
                # back_stop barrier — undoing IT under an open c-space panel
                # is the unsafe case the intro demo disables Back for.
                allow_back = True
            elif kind == "variation":
                doc = FreeCAD.newDocument("cspace_demo_" + name)
                steps = variation.build_variation_walkthru(doc, model,
                                                           name=name)
                title = "Intro: why c-space? (%s)" % name
                # No Back in the demo: undoing the build/edit under an open
                # c-space panel leaves the panel referencing removed geometry.
                allow_back = False
            else:
                doc = FreeCAD.newDocument("walkthru_" + name)
                steps = walkthru.build_walkthru(doc, model, name=name)
                title = "Walk-through: recreate %s" % name
                allow_back = True
            tour_panel.show_tour_dock(steps, title=title,
                                      allow_back=allow_back, doc=doc)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR walk-through: %s\n" % e)


def add_commands():
    """Register the addon's GUI commands (idempotent)."""
    if not FreeCAD.GuiUp:
        return
    for name, cmd in ((COMMAND_IMPORT, ImportHipairCommand),
                      (COMMAND_NEW_ASSEMBLY, NewAssemblyCommand),
                      (COMMAND_ADD_PART, AddPartCommand),
                      (COMMAND_ADD_SLICE, AddSliceCommand),
                      (COMMAND_ADD_PAIR, AddPairCommand),
                      (COMMAND_SET_BBOX, SetBBoxCommand),
                      (COMMAND_SET_MOTION, SetMotionCommand),
                      (COMMAND_SET_SAMPLING, SetSamplingCommand),
                      (COMMAND_WALKTHRU, WalkthruCommand),
                      (COMMAND_VALIDATE, ExportValidateCommand),
                      (COMMAND_CSPACE, ShowCSpaceCommand),
                      (COMMAND_HELP, HelpCommand)):
        try:
            FreeCADGui.addCommand(name, cmd())
            FreeCAD.Console.PrintMessage(
                "HIPAIR addon: registered command '%s'\n" % name)
        except Exception as e:
            FreeCAD.Console.PrintError(
                "HIPAIR addon: addCommand %s failed: %s\n" % (name, e))


# Register on import too, so activating the workbench is enough.
add_commands()
