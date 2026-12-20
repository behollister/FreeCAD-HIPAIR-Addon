# -*- coding: utf-8 -*-
# FreeCAD -> hipair importer: File -> Open/Import handlers.
# (c) 2025 Brad Eric Hollister.  LGPL-2.1-or-later.
#
# Entry points for the import file type registered in ../Init.py via
# FreeCAD.addImportType.  FreeCAD calls open(filename) for File -> Open and
# insert(filename, docname) for File -> Import.
#
# BASIC-UI STUB (hipair #31): these currently only parse the file and print its
# statistics to the Report view -- geometry is NOT built yet (a later issue).
# Co-authored with Claude (Opus 4.8).

import os

import FreeCAD

from ..shared import reader
from .. import IMPORT_TYPE

# Registered once per session (from Init.py at startup AND the workbench's
# Initialize(), so activating the workbench also registers it without a restart).
_import_type_registered = False


def register_import_type():
    """Register the hipair File->Open/Import type (idempotent within a session)."""
    global _import_type_registered
    if _import_type_registered:
        return
    try:
        FreeCAD.addImportType(IMPORT_TYPE, "hipair.importer.io")
        _import_type_registered = True
        FreeCAD.Console.PrintMessage(
            "HIPAIR addon: registered import type '%s'\n" % IMPORT_TYPE)
    except Exception as e:
        FreeCAD.Console.PrintWarning(
            "HIPAIR addon: import-type registration failed (%s); "
            "File > Import/Open will not list hipair files.\n" % e)


def _do_import(filename, docname=None):
    """Report statistics AND build the FreeCAD assembly (#2).  If the target
    document already holds a hipair assembly, prompt before replacing it
    (File -> Import into an existing doc); File -> Open makes a fresh doc."""
    stats = reader.stats_for_file(filename)
    FreeCAD.Console.PrintMessage(
        "\nHIPAIR import — %s\n%s\n" % (os.path.basename(filename),
                                       reader.format_stats(stats)))
    from . import assembly, import_dialog
    model = reader.model_for_file(filename)
    base = os.path.splitext(os.path.basename(filename))[0] or "HipairAssembly"
    preferred = None
    if docname:                                  # File -> Import into a named doc
        try:
            preferred = FreeCAD.getDocument(docname)
        except Exception:
            preferred = None
    doc = import_dialog.prepare_load_doc(
        filename, preferred_doc=preferred, base_name=base)
    if doc is None:
        return None                              # user declined the replace
    result = assembly.build_assembly(model, doc=doc)
    import_dialog.refresh_panes(doc, os.path.basename(filename),
                                reader.format_stats(stats))
    return result


def open(filename):
    """File -> Open handler: build the assembly in a new document."""
    _do_import(filename)


def insert(filename, docname=None):
    """File -> Import handler: build the assembly into the named document."""
    _do_import(filename, docname)
