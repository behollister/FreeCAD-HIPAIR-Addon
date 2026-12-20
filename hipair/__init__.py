# -*- coding: utf-8 -*-
# FreeCAD -> hipair importer addon.
# (c) 2025 Brad Eric Hollister.  LGPL-2.1-or-later.
#
# Package for the HIPAIR Addon (FreeCAD): import a hipair file, build the
# mechanism assembly, round-trip export, validate, and show the c-space.
# Co-authored with Claude.

import os

__version__ = "0.0.1"

# Stable FreeCAD command names (registered in commands.py / InitGui.py).
COMMAND_IMPORT = "HipairAddon_Import"
COMMAND_VALIDATE = "HipairAddon_ExportValidate"
COMMAND_CSPACE = "HipairAddon_ShowCSpace"
COMMAND_HELP = "HipairAddon_Help"
COMMAND_NEW_ASSEMBLY = "HipairAddon_NewAssembly"
COMMAND_ADD_PART = "HipairAddon_AddPart"
COMMAND_ADD_PAIR = "HipairAddon_AddPair"
COMMAND_SET_BBOX = "HipairAddon_SetBBox"
COMMAND_SET_MOTION = "HipairAddon_SetMotion"
COMMAND_SET_SAMPLING = "HipairAddon_SetSampling"
COMMAND_ADD_SLICE = "HipairAddon_AddSlice"
COMMAND_WALKTHRU = "HipairAddon_Walkthru"

# File-type description used for File -> Import registration (see ../Init.py).
IMPORT_TYPE = "HIPAIR mechanism (*.hipair *.hip *.txt)"

# Paths. IMPORTANT: FreeCAD execs InitGui.py/Init.py WITHOUT defining __file__,
# so those files must NOT use __file__. This package module is *imported*, so its
# __file__ is defined normally -- compute the addon dir + icon path here and let
# InitGui.py/commands.py import them.
ADDON_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON = os.path.join(ADDON_DIR, "Resources", "icons", "HipairAddon.svg")
ICON_VALIDATE = os.path.join(ADDON_DIR, "Resources", "icons",
                             "HipairExportValidate.svg")
ICON_CSPACE = os.path.join(ADDON_DIR, "Resources", "icons", "HipairCSpace.svg")
ICON_HELP = os.path.join(ADDON_DIR, "Resources", "icons", "HipairHelp.svg")
ICON_NEW_ASSEMBLY = os.path.join(ADDON_DIR, "Resources", "icons",
                                 "HipairNewAssembly.svg")
ICON_ADD_PART = os.path.join(ADDON_DIR, "Resources", "icons", "HipairAddPart.svg")
ICON_ADD_PAIR = os.path.join(ADDON_DIR, "Resources", "icons", "HipairAddPair.svg")
ICON_SET_BBOX = os.path.join(ADDON_DIR, "Resources", "icons", "HipairBBox.svg")
ICON_SET_MOTION = os.path.join(ADDON_DIR, "Resources", "icons", "HipairMotion.svg")
ICON_SET_SAMPLING = os.path.join(ADDON_DIR, "Resources", "icons",
                                 "HipairSampling.svg")
ICON_ADD_SLICE = os.path.join(ADDON_DIR, "Resources", "icons", "HipairAddSlice.svg")
ICON_WALKTHRU = os.path.join(ADDON_DIR, "Resources", "icons", "HipairWalkthru.svg")
