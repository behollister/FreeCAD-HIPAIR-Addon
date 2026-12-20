# -*- coding: utf-8 -*-
# hipair/importer/pair_panel.py — the HIPAIR Pairs dock (#33 Phase 2).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# A non-modal dock that lists the assembly's declared contact pairs and lets
# the user add / delete them — the counterpart to importing a .hip file's
# pairs block.  Found by objectName (reload-safe, like cspace_panel /
# help_panel — see [[dock-singleton-by-objectname]]).  Headless-safe.

import FreeCAD

try:
    from PySide import QtGui, QtCore
except Exception:                                     # pragma: no cover - headless
    QtGui = QtCore = None

try:
    from . import seed
except Exception:                                     # pragma: no cover
    seed = None

_DOCK_NAME = "HipairPairsDock"


def _enum(cls, enum_name, member):
    """Resolve a Qt enum across PySide2 (flat) and PySide6 (nested)."""
    holder = getattr(cls, enum_name, None) or cls
    return getattr(holder, member)


class AddPairDialog(QtGui.QDialog):
    """Pick two parts + an accuracy value to declare a contact pair."""

    def __init__(self, parts, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add HIPAIR Pair")
        form = QtGui.QFormLayout()
        self.a = QtGui.QComboBox()
        self.b = QtGui.QComboBox()
        for i, c in parts:
            label = "%d: %s" % (i, c.Label)
            self.a.addItem(label, i)
            self.b.addItem(label, i)
        if len(parts) >= 2:
            self.b.setCurrentIndex(1)
        form.addRow("Part A:", self.a)
        form.addRow("Part B:", self.b)
        self.acc_spin = QtGui.QDoubleSpinBox()
        self.acc_spin.setRange(-1e6, 1e6)
        self.acc_spin.setDecimals(4)
        self.acc_spin.setValue(0.0)
        form.addRow("Accuracy:", self.acc_spin)
        buttons = QtGui.QDialogButtonBox(
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Ok") |
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v = QtGui.QVBoxLayout()
        v.addLayout(form)
        v.addWidget(buttons)
        self.setLayout(v)

    def ia(self):
        return self.a.currentData()

    def ib(self):
        return self.b.currentData()

    def acc(self):
        return self.acc_spin.value()


class PairPanel(QtGui.QWidget):
    """The Pairs dock body: a list of pairs + Add / Delete buttons."""

    def __init__(self, parent=None):
        super().__init__(parent)
        v = QtGui.QVBoxLayout(self)
        self.list = QtGui.QListWidget()
        v.addWidget(self.list)
        bar = QtGui.QHBoxLayout()
        self.add_btn = QtGui.QPushButton("Add…")
        self.del_btn = QtGui.QPushButton("Delete")
        self.add_btn.clicked.connect(self._on_add)
        self.del_btn.clicked.connect(self._on_delete)
        bar.addWidget(self.add_btn)
        bar.addWidget(self.del_btn)
        bar.addStretch(1)
        v.addLayout(bar)
        self.refresh()

    def refresh(self):
        self.list.clear()
        doc = FreeCAD.ActiveDocument
        if doc is None or seed is None:
            return
        for p in seed.list_pairs(doc):
            self.list.addItem("%s  <->  %s   (acc=%g)"
                              % (p["name_a"], p["name_b"], p["acc"]))

    def _on_add(self):
        doc = FreeCAD.ActiveDocument
        if doc is None or seed is None:
            return
        parts = seed.list_parts(doc)
        if len(parts) < 2:
            QtGui.QMessageBox.information(
                self, "HIPAIR pairs",
                "Add at least two parts before declaring a pair.")
            return
        dlg = AddPairDialog(parts, self)
        if dlg.exec_() != _enum(QtGui.QDialog, "DialogCode", "Accepted"):
            return
        try:
            seed.add_pair(doc, dlg.ia(), dlg.ib(), dlg.acc())
            self.refresh()
        except Exception as e:
            QtGui.QMessageBox.warning(self, "HIPAIR pairs", str(e))

    def _on_delete(self):
        doc = FreeCAD.ActiveDocument
        if doc is None or seed is None:
            return
        row = self.list.currentRow()
        if row < 0:
            return
        try:
            seed.remove_pair(doc, row)
            self.refresh()
        except Exception as e:
            QtGui.QMessageBox.warning(self, "HIPAIR pairs", str(e))


def show_pair_dock():
    """Find or create the singleton HIPAIR Pairs dock and raise it.  Safe to
    call headlessly (returns immediately when Qt is unavailable)."""
    if QtGui is None or not FreeCAD.GuiUp or seed is None:
        return
    import FreeCADGui
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    if mw is None:
        return
    dock = mw.findChild(QtGui.QDockWidget, _DOCK_NAME)
    if dock is None:
        panel = PairPanel()
        try:
            panel.setMinimumSize(200, 160)
            from PySide import QtGui as _Q
            sp = _Q.QSizePolicy(_enum(_Q.QSizePolicy, "Policy", "Expanding"),
                                _enum(_Q.QSizePolicy, "Policy", "Expanding"))
            panel.setSizePolicy(sp)
        except Exception:
            pass
        dock = QtGui.QDockWidget("HIPAIR Pairs", mw)
        dock.setObjectName(_DOCK_NAME)
        dock.setWidget(panel)
        dock.setAttribute(_enum(QtGui.Qt, "WidgetAttribute", "WA_DeleteOnClose"), True)
        try:
            feats = (_enum(QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetMovable")
                     | _enum(QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetFloatable")
                     | _enum(QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetClosable"))
            dock.setFeatures(feats)
        except Exception:
            pass
        try:
            right = _enum(QtGui.Qt, "DockWidgetArea", "RightDockWidgetArea")
            mw.addDockWidget(right, dock)
        except Exception:
            pass
    else:
        try:
            dock.widget().refresh()
        except Exception:
            pass
    dock.show()
    dock.raise_()