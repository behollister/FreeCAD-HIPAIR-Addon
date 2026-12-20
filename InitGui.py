# -*- coding: utf-8 -*-
# HIPAIR Addon workbench for FreeCAD (GUI init).
# (c) 2025 Brad Eric Hollister.  LGPL-2.1-or-later.
#
# Imports a hipair file and (eventually) builds the mechanism assembly in
# FreeCAD -- the inverse of the HIPAIR Exporter addon.  This "basic UI" cut wires
# the workbench + an import command that reports file statistics; assembly
# geometry is a later issue.  Co-authored with Claude (Opus 4.8).

__title__ = "HIPAIR Addon Workbench for FreeCAD"
__author__ = "Brad Eric Hollister"
__url__ = "https://github.com/behollister/FreeCAD-HIPAIR-Addon"

import FreeCAD
import FreeCADGui

# NOTE on FreeCAD's exec of this file (learned the hard way):
#  * It runs WITHOUT defining __file__  -> never use __file__ here.
#  * It uses SEPARATE globals/locals dicts and injects Workbench/FreeCAD/
#    FreeCADGui into *globals*. Module-level assignments land in *locals*, but the
#    class body and methods resolve free names against *globals* -> they must NOT
#    reference module-level variables (that caused "name '_ICON' is not defined").
# So: bind Icon via a class-body import, and import everything else *inside* the
# methods. FreeCAD already puts the addon dir on sys.path (that is how the
# exporter's flat imports work).


class HipairAddon(Workbench):
    MenuText = "HIPAIR"
    ToolTip = "Import, export, and visualize the configuration space of hipair mechanism assemblies."
    try:
        from hipair import ICON as Icon    # class attribute; no module-level free var
    except Exception:
        Icon = ""

    def GetClassName(self):
        return "Gui::PythonWorkbench"

    def Initialize(self):
        # Register the command + the File>Open/Import type. Guard each so a
        # failure here can never stop the menu/toolbar from being added.
        try:
            from hipair import commands
            commands.add_commands()
        except Exception as e:
            FreeCAD.Console.PrintError(
                "HIPAIR Addon: command registration failed: %s\n" % e)
        try:
            from hipair.importer import io
            io.register_import_type()
        except Exception as e:
            FreeCAD.Console.PrintError(
                "HIPAIR Addon: import-type registration failed: %s\n" % e)

        try:
            from hipair import (COMMAND_IMPORT, COMMAND_VALIDATE, COMMAND_CSPACE,
                                COMMAND_HELP, COMMAND_NEW_ASSEMBLY,
                                COMMAND_ADD_PART, COMMAND_ADD_SLICE,
                                COMMAND_ADD_PAIR, COMMAND_SET_BBOX,
                                COMMAND_SET_MOTION, COMMAND_SET_SAMPLING,
                                COMMAND_WALKTHRU)
        except Exception:
            COMMAND_IMPORT = "HipairAddon_Import"
            COMMAND_VALIDATE = "HipairAddon_ExportValidate"
            COMMAND_CSPACE = "HipairAddon_ShowCSpace"
            COMMAND_HELP = "HipairAddon_Help"
            COMMAND_NEW_ASSEMBLY = "HipairAddon_NewAssembly"
            COMMAND_ADD_PART = "HipairAddon_AddPart"
            COMMAND_ADD_SLICE = "HipairAddon_AddSlice"
            COMMAND_ADD_PAIR = "HipairAddon_AddPair"
            COMMAND_SET_BBOX = "HipairAddon_SetBBox"
            COMMAND_SET_MOTION = "HipairAddon_SetMotion"
            COMMAND_SET_SAMPLING = "HipairAddon_SetSampling"
            COMMAND_WALKTHRU = "HipairAddon_Walkthru"
        self.appendMenu("HIPAIR",
                        [COMMAND_IMPORT, COMMAND_NEW_ASSEMBLY, COMMAND_ADD_PART,
                         COMMAND_ADD_SLICE, COMMAND_ADD_PAIR, COMMAND_SET_BBOX,
                         COMMAND_SET_MOTION, COMMAND_SET_SAMPLING,
                         COMMAND_WALKTHRU,
                         "Separator", COMMAND_VALIDATE, COMMAND_CSPACE,
                         "Separator", COMMAND_HELP])
        self.appendToolbar("HIPAIR",
                           [COMMAND_IMPORT, COMMAND_NEW_ASSEMBLY,
                            COMMAND_ADD_PART, COMMAND_ADD_SLICE,
                            COMMAND_ADD_PAIR, COMMAND_SET_BBOX,
                            COMMAND_SET_MOTION, COMMAND_SET_SAMPLING,
                            COMMAND_WALKTHRU,
                            COMMAND_VALIDATE, COMMAND_CSPACE,
                            COMMAND_HELP])
        FreeCAD.Console.PrintMessage(
            "HIPAIR Addon workbench initialized (menu + toolbar added)\n")

    def Activated(self):
        # Dev convenience (mirrors the exporter): Activated() runs every time the
        # workbench is (re)selected, so reload the package modules here to pick up
        # source edits WITHOUT restarting FreeCAD. NOTE: edits to THIS file
        # (InitGui.py) and Init.py still need a restart — FreeCAD only execs those
        # at startup; they are never reloaded.
        try:
            import importlib
            import hipair
            importlib.reload(hipair)         # the package __init__ FIRST —
            # new module-level names (e.g. COMMAND_VALIDATE) must exist before the
            # submodules' `from . import …` re-execute against it
            from hipair import commands
            from hipair.shared import reader, cspace_core
            from hipair.importer import (assembly, io, import_dialog, seed,
                                         seed_dialog, pair_panel)
            from hipair.exporter import exporter, validate, roundtrip
            from hipair.cspace import (cspace, cspace_panel, cspace_live)
            from hipair.guide import (walkthru, variation, design_cycle,
                                      box_circle, tour_panel, help_panel)
            for _m in (reader, cspace_core, assembly, io, import_dialog,
                       seed, seed_dialog, pair_panel, exporter,
                       validate, roundtrip, commands,
                       cspace, cspace_panel, cspace_live,
                       walkthru, variation, design_cycle, box_circle,
                       tour_panel, help_panel):
                importlib.reload(_m)                 # reloading commands re-runs add_commands()
            FreeCAD.Console.PrintMessage(
                "HIPAIR Addon: reloaded package modules (activation)\n")
        except Exception as e:
            FreeCAD.Console.PrintError(
                "HIPAIR Addon: reload on activation failed: %s\n" % e)
        FreeCAD.Console.PrintMessage("HIPAIR Addon workbench activated\n")


FreeCADGui.addWorkbench(HipairAddon())
