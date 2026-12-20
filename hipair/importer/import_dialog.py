# -*- coding: utf-8 -*-
# FreeCAD -> hipair importer: basic UI (file select + hipair-file stats).
# (c) 2025 Brad Eric Hollister.  LGPL-2.1-or-later.
#
# Basic-UI blockout (hipair issue #31): pick a hipair file and report stats
# (line/token counts, parts, contact pairs, animation/motions, bounding box)
# BEFORE any assembly geometry is built (geometry is a later issue).
#
# Co-authored with Claude (Opus 4.8).

import os

import FreeCAD
from PySide import QtGui

try:
    from ..shared import reader, examples
except Exception:                             # pragma: no cover - dev fallback
    import importlib.util as _ilu
    _p = os.path.join(os.path.dirname(__file__), "..", "shared", "reader.py")
    _spec = _ilu.spec_from_file_location("hipair.shared.reader", _p)
    reader = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(reader)
    _pe = os.path.join(os.path.dirname(__file__), "..", "shared", "examples.py")
    _spe = _ilu.spec_from_file_location("hipair.shared.examples", _pe)
    examples = _ilu.module_from_spec(_spe)
    _spe.loader.exec_module(examples)


def _enum(cls, enum_name, member):
    """Resolve a Qt enum member across PySide2 (flat: cls.MEMBER) and PySide6
    (nested: cls.EnumName.MEMBER)."""
    holder = getattr(cls, enum_name, None) or cls
    return getattr(holder, member)


def _mono(widget):
    try:
        widget.setLineWrapMode(_enum(QtGui.QPlainTextEdit, "LineWrapMode", "NoWrap"))
        f = QtGui.QFont("Monospace")
        f.setStyleHint(_enum(QtGui.QFont, "StyleHint", "TypeWriter"))
        widget.setFont(f)
    except Exception:
        pass


def show_stats_dock(title, stats_text):
    """Show/refresh a dockable 'HIPAIR statistics' panel that stays open after the
    import completes (a persistent view of the loaded hipair file's stats)."""
    if not FreeCAD.GuiUp:
        return
    try:
        import FreeCADGui
        from PySide import QtCore
        mw = FreeCADGui.getMainWindow()
        dock = mw.findChild(QtGui.QDockWidget, "HipairStatsDock")
        if dock is None:
            dock = QtGui.QDockWidget("HIPAIR file statistics", mw)
            dock.setObjectName("HipairStatsDock")
            view = QtGui.QPlainTextEdit()
            view.setObjectName("HipairStatsView")
            view.setReadOnly(True)
            _mono(view)
            dock.setWidget(view)
            try:
                area = _enum(QtCore.Qt, "DockWidgetArea", "RightDockWidgetArea")
            except Exception:
                area = 2                             # Qt::RightDockWidgetArea
            mw.addDockWidget(area, dock)
        view = dock.findChild(QtGui.QPlainTextEdit, "HipairStatsView") or dock.widget()
        view.setPlainText(stats_text)
        dock.setWindowTitle("HIPAIR: %s" % title)
        dock.show()
        dock.raise_()
    except Exception as e:
        FreeCAD.Console.PrintLog("HIPAIR import: stats dock failed: %s\n" % e)


def prepare_load_doc(filename, preferred_doc=None, base_name=None):
    """Decide which document to load `filename` into, PROMPTING before any
    destructive replace (issue #5 follow-up: loading a hipair file on top of a
    prior assembly in the same document).

    Returns the document to build into, or None if the user canceled.

    - `preferred_doc is None`  -> a fresh document is created (File -> Open);
      nothing to replace, no prompt.
    - `preferred_doc` holds a prior hipair assembly -> a confirmation dialog
      explains the existing assembly will be removed and the c-space / hipair
      info panes refreshed; on Yes the old assembly is removed (and the doc
      relabeled to the new file) and the doc is returned; on No, None.
    - `preferred_doc` has no hipair assembly -> returned as-is (build into it).
    """
    base = base_name or "HipairAssembly"
    if preferred_doc is None:
        return FreeCAD.newDocument(base)
    doc = preferred_doc
    try:
        from . import assembly
    except Exception:                             # pragma: no cover - dev fallback
        import assembly
    root = assembly.find_hipair_root(doc)
    if root is None:
        return doc                               # empty / non-hipair doc
    # There IS a prior assembly in this document — confirm before replacing it.
    if not FreeCAD.GuiUp:
        assembly.remove_assembly(doc)            # headless: no prompt, just clear
        try:
            doc.Label = base
        except Exception:
            pass
        return doc
    from PySide import QtGui
    old = doc.Label or doc.Name
    new = os.path.basename(filename)
    msg = ("The active document '%s' already contains a hipair assembly.\n\n"
           "Loading '%s' will REMOVE the existing assembly (all its parts, "
           "sketches, extrusions, and hipair data) and refresh the c-space "
           "and hipair info panes with the new model.\n\n"
           "Continue?" % (old, new))
    yes = _enum(QtGui.QMessageBox, "StandardButton", "Yes")
    no = _enum(QtGui.QMessageBox, "StandardButton", "No")
    if QtGui.QMessageBox.question(None, "hipair import — replace assembly?",
                                  msg, yes | no, no) != yes:
        return None                              # user declined
    assembly.remove_assembly(doc)
    try:
        doc.Label = base
    except Exception:
        pass
    return doc


def refresh_panes(doc, filename, stats_text):
    """After a load: refresh the hipair info (stats) dock, and the c-space dock
    if it is open (recompute the new model's c-space + reattach the observer)."""
    show_stats_dock(filename, stats_text)
    if not FreeCAD.GuiUp:
        return
    try:
        import FreeCADGui
        from PySide import QtGui
        mw = FreeCADGui.getMainWindow()
        dock = mw.findChild(QtGui.QDockWidget, "HipairCSpaceDock")
        if dock is not None and dock.isVisible():
            from ..cspace import cspace_panel
            cspace_panel.show_cspace_dock(doc)   # reuse panel, refresh, new observer
    except Exception as e:
        FreeCAD.Console.PrintLog("HIPAIR c-space refresh after load: %s\n" % e)


class HipairImportPanel(object):
    """FreeCAD task-panel dialog: select a hipair file and show its statistics."""

    last_path = ""

    def __init__(self):
        self.form = QtGui.QWidget()
        self.form.setWindowTitle("Import HIPAIR file")

        layout = QtGui.QVBoxLayout(self.form)

        row = QtGui.QHBoxLayout()
        self.select_btn = QtGui.QPushButton("Select hipair file…")
        self.select_btn.clicked.connect(self.on_select)
        row.addWidget(self.select_btn)
        self.path_label = QtGui.QLabel("(no file selected)")
        self.path_label.setWordWrap(True)
        row.addWidget(self.path_label, 1)
        layout.addLayout(row)

        # Sample dropdown: the baked-in hipair example inputs (issue #26) --
        # lets a user pick a sample to import without browsing for a file.
        # The list is the 25 tracked ex/*.hip baked into hipair/shared/examples.py.
        sample_row = QtGui.QHBoxLayout()
        sample_row.addWidget(QtGui.QLabel("Or pick a sample:"))
        self.sample_combo = QtGui.QComboBox()
        self.sample_combo.addItem("".ljust(0))  # blank first entry = no sample
        for name in examples.names():
            self.sample_combo.addItem(name)
        # keep the blank entry readable
        self.sample_combo.setItemText(0, "— none —")
        self.sample_combo.currentIndexChanged.connect(self.on_sample)
        sample_row.addWidget(self.sample_combo, 1)
        layout.addLayout(sample_row)

        layout.addWidget(QtGui.QLabel("File statistics:"))
        self.stats_view = QtGui.QPlainTextEdit()
        self.stats_view.setReadOnly(True)
        try:                                     # cosmetic; enum paths differ PySide2/6
            self.stats_view.setLineWrapMode(
                _enum(QtGui.QPlainTextEdit, "LineWrapMode", "NoWrap"))
            mono = QtGui.QFont("Monospace")
            mono.setStyleHint(_enum(QtGui.QFont, "StyleHint", "TypeWriter"))
            self.stats_view.setFont(mono)
        except Exception as e:
            FreeCAD.Console.PrintLog("HIPAIR import: stats-view styling skipped: %s\n" % e)
        self.stats_view.setPlainText(
            "Select a hipair file to inspect it, then press OK / Import to build "
            "the FreeCAD assembly.\n\n"
            "The statistics (parts, contact pairs, animation/motions, bounding "
            "box) are shown here; importing also constructs the part geometry."
        )
        layout.addWidget(self.stats_view, 1)

        self.stats = None      # last parsed stats dict
        self.path = None       # last selected file path (built on OK/Import)

    # -- actions -------------------------------------------------------------
    def on_select(self):
        try:
            start = HipairImportPanel.last_path or os.path.expanduser("~")
            fname, _flt = QtGui.QFileDialog.getOpenFileName(
                self.form, "Open hipair file", start,
                "hipair files (*.hip *.hipair *.txt);;All files (*)")
            if not fname:
                return
            HipairImportPanel.last_path = fname
            self.path_label.setText(fname)
            # a file browse overrides any selected sample -- reset the dropdown
            self.sample_combo.blockSignals(True)
            self.sample_combo.setCurrentIndex(0)
            self.sample_combo.blockSignals(False)
            self.load(fname)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR import: %s\n" % e)
            self.stats_view.setPlainText("Could not read file:\n%s" % e)

    def on_sample(self, index):
        """Load a baked-in sample from the dropdown (issue #26).  Index 0 is
        the blank '— none —' entry and clears any selection."""
        if index <= 0:
            return                          # blank entry: nothing to do
        try:
            name = self.sample_combo.itemText(index)
            path = examples.path_for(name)
            self.path_label.setText("sample: %s" % name)
            self.load(path)
            FreeCAD.Console.PrintMessage(
                "HIPAIR import: loaded baked-in sample '%s'\n" % name)
        except Exception as e:
            FreeCAD.Console.PrintError("HIPAIR import: sample load failed: %s\n" % e)
            self.stats_view.setPlainText("Could not load sample '%s':\n%s"
                                         % (self.sample_combo.itemText(index), e))

    def load(self, path):
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        self.path = path
        self.stats = reader.parse_stats(text)
        self.stats_view.setPlainText(reader.format_stats(self.stats))
        n = self.stats.get("nparts", "?")
        FreeCAD.Console.PrintMessage(
            "HIPAIR import: loaded %s (%s parts)\n" % (os.path.basename(path), n))

    def build(self):
        """Construct the FreeCAD assembly from the selected file.  If the active
        document already holds a hipair assembly, prompt before replacing it.
        Returns the build summary, or None if the user canceled the replace."""
        from . import assembly, import_dialog
        model = reader.model_for_file(self.path)
        base = os.path.splitext(os.path.basename(self.path))[0] or "HipairAssembly"
        doc = import_dialog.prepare_load_doc(
            self.path, preferred_doc=FreeCAD.ActiveDocument, base_name=base)
        if doc is None:
            return None                          # user declined the replace
        res = assembly.build_assembly(model, doc=doc)
        import_dialog.refresh_panes(
            doc, os.path.basename(self.path),
            reader.format_stats(self.stats) if self.stats is not None else "")
        return res

    # -- FreeCAD task-panel protocol ----------------------------------------
    def getStandardButtons(self):
        try:
            ok = int(_enum(QtGui.QDialogButtonBox, "StandardButton", "Ok"))
            cancel = int(_enum(QtGui.QDialogButtonBox, "StandardButton", "Cancel"))
            return ok | cancel
        except Exception:
            return 0x00000400 | 0x00400000       # Ok | Cancel

    def accept(self):
        # OK / Import -> build the assembly (if a file is loaded), then close.
        if self.path:
            try:
                res = self.build()
                if res is None:
                    return                        # user canceled the replace; keep dialog open
                FreeCAD.Console.PrintMessage(
                    "HIPAIR import: built %d part(s) into '%s'\n"
                    % (res["parts_built"], res["document"].Name))
            except Exception as e:
                FreeCAD.Console.PrintError("HIPAIR import: assembly build failed: %s\n" % e)
        self._close()

    def reject(self):
        self._close()

    @staticmethod
    def _close():
        import FreeCADGui
        FreeCADGui.Control.closeDialog()
