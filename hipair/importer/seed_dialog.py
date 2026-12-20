# -*- coding: utf-8 -*-
# hipair/importer/seed_dialog.py — the "Add HIPAIR Part" dialog (#33 Phase 1).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# A small modal QDialog collecting the inputs assembly.add_part needs: part
# name, DOF (rotate/translate), origin (x,y), axis (x,y — translate only), and
# the extrusion height.  Headless-safe (show_add_part_dialog returns None when
# Qt is unavailable or the user cancels).

import FreeCAD

try:
    from PySide import QtGui, QtCore
except Exception:                                     # pragma: no cover - headless
    QtGui = QtCore = None


def _enum(cls, enum_name, member):
    """Resolve a Qt enum across PySide2 (flat) and PySide6 (nested)."""
    holder = getattr(cls, enum_name, None) or cls
    return getattr(holder, member)


class AddPartDialog(QtGui.QDialog):
    """Collect Add HIPAIR Part parameters.  Call get_params() after exec_()."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add HIPAIR Part")
        form = QtGui.QFormLayout()

        self.name = QtGui.QLineEdit("part0")
        form.addRow("Part name:", self.name)

        self.motion = QtGui.QComboBox()
        self.motion.addItem("rotate (about origin)")
        self.motion.addItem("translate (along axis)")
        self.motion.currentIndexChanged.connect(self._on_motion)
        form.addRow("DOF:", self.motion)

        self.ox = _spin(0.0)
        self.oy = _spin(0.0)
        form.addRow("Origin x:", self.ox)
        form.addRow("Origin y:", self.oy)

        self.ax = _spin(1.0)
        self.ay = _spin(0.0)
        form.addRow("Axis x:", self.ax)
        form.addRow("Axis y:", self.ay)

        self.height = _spin(1.0, minimum=0.001, single=0.1)
        form.addRow("Extrusion height:", self.height)

        buttons = QtGui.QDialogButtonBox(
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Ok") |
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        v = QtGui.QVBoxLayout()
        v.addLayout(form)
        v.addWidget(buttons)
        self.setLayout(v)
        self._on_motion(0)          # set the initial axis-enabled state

    def _on_motion(self, idx):
        # The axis only matters for translate (rotation is about +z); grey it
        # out for rotate so the user isn't tempted to set a meaningless value.
        rotate = (idx == 0)
        self.ax.setEnabled(not rotate)
        self.ay.setEnabled(not rotate)

    def get_params(self):
        motion = "rotate" if self.motion.currentIndex() == 0 else "translate"
        return {
            "name": self.name.text().strip(),
            "motion": motion,
            "origin": (self.ox.value(), self.oy.value()),
            "axis": (self.ax.value(), self.ay.value()),
            "height": self.height.value(),
        }


def _spin(value, minimum=-1e6, maximum=1e6, single=1.0, decimals=4):
    """A QDoubleSpinBox with a wide range and a sensible step."""
    w = QtGui.QDoubleSpinBox()
    w.setRange(minimum, maximum)
    w.setSingleStep(single)
    w.setDecimals(decimals)
    w.setValue(value)
    return w


def show_add_part_dialog():
    """Run the Add HIPAIR Part dialog modally.  Returns the params dict, or
    None if the user canceled or Qt is unavailable (headless)."""
    if QtGui is None or not FreeCAD.GuiUp:
        return None
    import FreeCADGui
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    dlg = AddPartDialog(mw)
    accepted = _enum(QtGui.QDialog, "DialogCode", "Accepted")
    if dlg.exec_() != accepted:
        return None
    return dlg.get_params()


class BBoxDialog(QtGui.QDialog):
    """Edit the workspace bbox (xmin xmax ymin ymax)."""

    def __init__(self, current=(-50.0, 50.0, -50.0, 50.0), parent=None):
        super().__init__(parent)
        self.setWindowTitle("Set Workspace BBox")
        form = QtGui.QFormLayout()
        self.xmin = _spin(current[0])
        self.xmax = _spin(current[1])
        self.ymin = _spin(current[2])
        self.ymax = _spin(current[3])
        form.addRow("xmin:", self.xmin)
        form.addRow("xmax:", self.xmax)
        form.addRow("ymin:", self.ymin)
        form.addRow("ymax:", self.ymax)
        buttons = QtGui.QDialogButtonBox(
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Ok") |
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v = QtGui.QVBoxLayout()
        v.addLayout(form)
        v.addWidget(buttons)
        self.setLayout(v)

    def get_bbox(self):
        return (self.xmin.value(), self.xmax.value(),
                self.ymin.value(), self.ymax.value())


class SamplingDialog(QtGui.QDialog):
    """Edit the curve-sampling controls on the HipairModel root: the
    chordal-deflection tolerance that bounds the sampling error, and a safety
    cap on segments per curve.  Sampling of non-native profile curves
    (Bezier/BSpline/gear flanks) is ALWAYS on — there is no way to feed such a
    curve to the exact c-space otherwise — so it has no on/off control."""

    def __init__(self, current, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Curve sampling")
        v = QtGui.QVBoxLayout()

        blurb = QtGui.QLabel(
            "The exact c-space works in line segments and circular arcs.  "
            "Other profile curves — Bezier, B-spline, involute gear flanks — "
            "are always sampled to a line-segment polyline at export.  The "
            "tolerance is the greatest distance the polyline may deviate from "
            "the true curve (model units): smaller traces the curve more "
            "tightly, at the cost of more segments and a longer c-space "
            "computation.")
        blurb.setWordWrap(True)
        v.addWidget(blurb)

        form = QtGui.QFormLayout()
        self.tol = _spin(float(current.get("tolerance", 0.05)),
                         minimum=1e-4, maximum=1e6, single=0.01, decimals=4)
        form.addRow("Tolerance (chordal deflection):", self.tol)

        self.cap = QtGui.QSpinBox()
        self.cap.setRange(8, 1000000)
        self.cap.setSingleStep(64)
        self.cap.setValue(int(current.get("max_segments", 4096)))
        form.addRow("Max segments per curve:", self.cap)
        v.addLayout(form)

        buttons = QtGui.QDialogButtonBox(
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Ok") |
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v.addWidget(buttons)
        self.setLayout(v)

    def get_settings(self):
        # sampling is always on — the dialog only sets the tolerance + cap
        return {"enabled": True,
                "tolerance": float(self.tol.value()),
                "max_segments": int(self.cap.value())}


def show_sampling_dialog(current=None):
    """Run the Curve sampling dialog modally.  `current` is a dict with keys
    enabled/tolerance/max_segments.  Returns the edited dict, or None if the
    user canceled or Qt is unavailable (headless)."""
    if QtGui is None or not FreeCAD.GuiUp:
        return None
    current = current or {}
    import FreeCADGui
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    dlg = SamplingDialog(current, mw)
    if dlg.exec_() != _enum(QtGui.QDialog, "DialogCode", "Accepted"):
        return None
    return dlg.get_settings()


def show_bbox_dialog(current=None):
    """Run the Set Workspace BBox dialog modally.  Returns the 4-tuple, or None
    if the user canceled or Qt is unavailable (headless).  `current` defaults
    to a 100x100 workspace around the origin."""
    if QtGui is None or not FreeCAD.GuiUp:
        return None
    if not current or len(current) != 4:
        current = (-50.0, 50.0, -50.0, 50.0)
    import FreeCADGui
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    dlg = BBoxDialog(current, mw)
    accepted = _enum(QtGui.QDialog, "DialogCode", "Accepted")
    if dlg.exec_() != accepted:
        return None
    return dlg.get_bbox()


class AddSliceDialog(QtGui.QDialog):
    """Pick a part + a z-range (lb, ub) for a new slice (a sketch at z=lb
    extruded lb->ub).  Used by Add HIPAIR Slice… to give a part multiple
    extrusions (#33)."""

    def __init__(self, parts, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add HIPAIR Slice")
        form = QtGui.QFormLayout()
        self.part = QtGui.QComboBox()
        for i, c in parts:
            self.part.addItem("%d: %s" % (i, c.Label), c)
        form.addRow("Part:", self.part)
        self.lb = _spin(0.0)
        self.ub = _spin(1.0, minimum=-1e6, single=0.1)
        form.addRow("Slice lb (z):", self.lb)
        form.addRow("Slice ub (z):", self.ub)
        buttons = QtGui.QDialogButtonBox(
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Ok") |
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v = QtGui.QVBoxLayout()
        v.addLayout(form)
        v.addWidget(buttons)
        self.setLayout(v)

    def container(self):
        return self.part.currentData()

    def lb_val(self):
        return self.lb.value()

    def ub_val(self):
        return self.ub.value()


def show_add_slice_dialog(parts):
    """Run the Add HIPAIR Slice dialog modally.  Returns (container, lb, ub), or
    None if the user canceled / Qt is unavailable (headless)."""
    if QtGui is None or not FreeCAD.GuiUp:
        return None
    import FreeCADGui
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    dlg = AddSliceDialog(parts, mw)
    accepted = _enum(QtGui.QDialog, "DialogCode", "Accepted")
    if dlg.exec_() != accepted:
        return None
    return dlg.container(), dlg.lb_val(), dlg.ub_val()


# ── motion program (minimal single-span editor) ──────────────────────────────
# The motion program drives System.simulate: you set velocities on the DRIVEN
# parts and contact propagates them through the pairs, producing the c-space
# trajectory (and revealing jams).  Freeform c-space inspection is already the
# draggable config point's job, so this editor stays minimal — one span: which
# parts are driven, their velocities, and how long.  c0 (the start) is set
# graphically by the parts' Placements, not here.

def build_spans(span_rows, eps=1e-12):
    """Assemble a motion program from span rows `[(duration, [(index,
    velocity), ...]), ...]`.  Within each span, parts with (near-)zero velocity
    are dropped — they are not driven; a span with nothing driven or a
    non-positive duration is skipped.  Spans play in SEQUENCE, so a program
    that alternates velocities (an escapement's pallet, a reciprocating drive)
    rocks the mechanism back and forth — dropping later spans would lose that
    looping motion.  Returns `[{"time": t, "elts": [[i, v], ...]}, ...]`
    (possibly []).  Pure (no Qt) so it is unit-testable headless."""
    out = []
    for duration, part_velocities in span_rows:
        elts = [[int(i), float(v)] for i, v in part_velocities
                if abs(float(v)) > eps]
        if elts and float(duration) > 0.0:
            out.append({"time": float(duration), "elts": elts})
    return out


def build_single_span(duration, part_velocities, eps=1e-12):
    """One-span convenience over build_spans (kept for callers/tests)."""
    return build_spans([(duration, part_velocities)], eps)


def _unit_of(motion):
    """The DOF's velocity unit label for a part's motion type."""
    return "rad/s" if str(motion) == "rotate" else "len/s"


class MotionDialog(QtGui.QDialog):
    """Edit the motion program: ONE TABLE ROW PER SPAN (duration + a velocity
    per part), so multi-span programs — an escapement's alternating pallet, a
    reciprocating drive — survive the round trip intact instead of collapsing
    to their first span.  `parts_info` is a list of (index, label, motion)
    tuples; `current_motions` pre-fills every span of an existing program."""

    def __init__(self, parts_info, current_motions=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Set Motion Program")
        self.parts_info = list(parts_info)
        v = QtGui.QVBoxLayout()

        blurb = QtGui.QLabel(
            "Drive the mechanism: each row is one motion span — how long it "
            "runs and each part's velocity during it.  Spans play in "
            "sequence, so alternating rows rock the mechanism back and "
            "forth.  Contact carries the motion through the pairs, tracing "
            "the c-space trajectory (and revealing where it jams).  Leave a "
            "part at 0 to leave it undriven in that span.  The start point "
            "comes from the parts' current placements, not this dialog.")
        blurb.setWordWrap(True)
        v.addWidget(blurb)

        spans = list(current_motions or [])
        self.table = QtGui.QTableWidget(max(1, len(spans)),
                                        1 + len(self.parts_info))
        self.table.setHorizontalHeaderLabels(
            ["Duration (s)"]
            + ["%d: %s (%s, %s)" % (idx, label, motion, _unit_of(motion))
               for idx, label, motion in self.parts_info])
        for r in range(self.table.rowCount()):
            self._fill_row(r, spans[r] if r < len(spans) else None)
        self.table.resizeColumnsToContents()
        v.addWidget(self.table)

        srow = QtGui.QHBoxLayout()
        add_btn = QtGui.QPushButton("Add span")
        add_btn.setToolTip("Append another motion span (played after the "
                           "rows above).")
        add_btn.clicked.connect(self._add_span)
        srow.addWidget(add_btn)
        del_btn = QtGui.QPushButton("Remove span")
        del_btn.setToolTip("Remove the selected span row.")
        del_btn.clicked.connect(self._remove_span)
        srow.addWidget(del_btn)
        srow.addStretch(1)
        v.addLayout(srow)

        buttons = QtGui.QDialogButtonBox(
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Ok") |
            _enum(QtGui.QDialogButtonBox, "StandardButton", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v.addWidget(buttons)
        self.setLayout(v)
        self.resize(max(420, 130 * (1 + len(self.parts_info))), 320)

    def _fill_row(self, r, span):
        vel = {int(e[0]): float(e[1]) for e in (span or {}).get("elts", [])}
        self.table.setItem(r, 0, QtGui.QTableWidgetItem(
            "%g" % float((span or {}).get("time", 1.0))))
        for c, (idx, _label, _motion) in enumerate(self.parts_info, start=1):
            self.table.setItem(r, c, QtGui.QTableWidgetItem(
                "%g" % vel.get(idx, 0.0)))

    def _add_span(self):
        r = self.table.rowCount()
        self.table.insertRow(r)
        self._fill_row(r, None)

    def _remove_span(self):
        if self.table.rowCount() <= 1:
            return                        # keep at least one editable row
        r = self.table.currentRow()
        self.table.removeRow(r if r >= 0 else self.table.rowCount() - 1)

    def _cell_float(self, r, c):
        it = self.table.item(r, c)
        try:
            return float(it.text()) if it is not None else 0.0
        except Exception:
            return 0.0

    def get_motions(self):
        rows = []
        for r in range(self.table.rowCount()):
            rows.append((self._cell_float(r, 0),
                         [(idx, self._cell_float(r, c))
                          for c, (idx, _l, _m)
                          in enumerate(self.parts_info, start=1)]))
        return build_spans(rows)


def show_motion_dialog(parts_info, current_motions=None):
    """Run the Set Motion Program dialog modally.  `parts_info` is a list of
    (index, label, motion) tuples; `current_motions` pre-fills the editor.
    Returns the motion list (possibly empty), or None if the user canceled or
    Qt is unavailable (headless)."""
    if QtGui is None or not FreeCAD.GuiUp:
        return None
    import FreeCADGui
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    dlg = MotionDialog(parts_info, current_motions, mw)
    if dlg.exec_() != _enum(QtGui.QDialog, "DialogCode", "Accepted"):
        return None
    return dlg.get_motions()