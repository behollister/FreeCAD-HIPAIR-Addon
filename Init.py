# -*- coding: utf-8 -*-
# HIPAIR Addon: headless init (runs with or without the GUI).
# (c) 2025 Brad Eric Hollister.  LGPL-2.1-or-later.
#
# Registers the hipair import file type so File -> Open / File -> Import handle
# hipair files (handlers in hipair/importer/io.py).  Co-authored with Claude.

import FreeCAD

# NOTE: FreeCAD execs this file WITHOUT defining __file__ -- do not use it here.
# FreeCAD already puts the addon dir on sys.path, so `hipair` imports.
# Init.py runs at FreeCAD startup; the workbench's Initialize() also calls this
# (guarded) so switching to the workbench registers the type without a restart.
try:
    from hipair.importer import io
    io.register_import_type()
except Exception as e:
    FreeCAD.Console.PrintWarning(
        "HIPAIR addon: could not register import type (%s). "
        "Import/Open will not list hipair files.\n" % e)
