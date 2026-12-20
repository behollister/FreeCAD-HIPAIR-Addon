# -*- coding: utf-8 -*-
# hipair/guide/tour_panel.py — an in-addon guided walk-through dock (#33).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class) and Claude Fable 5.
#
# A non-modal dock that steps through a scripted sequence of actions, narrating
# each — the addon counterpart of the js_v2 guided tour.  A Tour is a list of
# TourStep(title, narration, action); the dock shows a numbered outline of ALL
# the steps (✓ done, ▶ current, auto-scrolled) above the current step's
# narration, and "Next ▶" runs the action and advances.  "Auto-play" runs the
# steps on a timer.  Found by objectName (reload-safe, like the other docks).

import FreeCAD

try:
    from PySide import QtGui, QtCore
except Exception:                                     # pragma: no cover - headless
    QtGui = QtCore = None

_DOCK_NAME = "HipairTourDock"

#: one-bullet Report View disclaimer, shown at the OUTSET of every
#: walk-through (the intro demo AND the recreate tours) so the c-space
#: compute's expected warnings don't read as something going wrong (Brad,
#: 2026-07-07).  Keep it simplified and self-contained (no issue-tracker
#: references in user-facing text — the in-addon reference is HIPAIR Help).
#: HIGHLIGHTED in warning amber (Brad, 2026-07-08): a colored chip behind
#: the whole bullet so it stands out from the surrounding narration in both
#: light and dark themes (the background carries the contrast; Qt rich text
#: honors span color/background-color inline styles).
CSPACE_WARNINGS_NOTE = (
    '<li><span style="background-color:#fff3cd; color:#7a4a00;">'
    "⚠ <b>About Report View warnings:</b> while a c-space computes you "
    "may see <i>“HIPAIR c-space: dropped N misclassified free "
    "region(s)”</i>.  That is expected and your model is fine: the "
    "exact arrangement can emit tiny false “free” slivers where "
    "the parts actually overlap (a known degeneracy inherited from the "
    "original algorithm), and the addon detects and removes them so the "
    "plot shows only genuine free space.</span></li>")

#: one-line restatement of the above, shown AT the c-space computation steps
#: (#51) — the point where the "dropped N misclassified free region(s)"
#: message can actually appear in the Report View, by which time the user
#: may have forgotten the outset note.  The full explanation lives once at
#: the walk-through outset; the compute steps carry this pointer.  Same
#: amber chip so the eye links the two.
CSPACE_WARNINGS_REMINDER = (
    '<li><span style="background-color:#fff3cd; color:#7a4a00;">'
    "⚠ <b>Reminder:</b> a <i>“HIPAIR c-space: dropped N misclassified "
    "free region(s)”</i> message in the Report View here is expected and "
    "your model is fine — see the note at the start of this walk-through, "
    "or HIPAIR Help.</span></li>")


def _enum(cls, enum_name, member):
    holder = getattr(cls, enum_name, None) or cls
    return getattr(holder, member)


def _fit_view(doc):
    """Zoom the 3D view to fit all geometry so newly-created geometry isn't
    shown in an extreme closeup.  No-op headlessly."""
    if not FreeCAD.GuiUp:
        return
    try:
        import FreeCADGui
        mdi = (FreeCADGui.activeDocument()
               if hasattr(FreeCADGui, "activeDocument") else None)
        if mdi is not None:
            view = mdi.activeView() if hasattr(mdi, "activeView") else None
            if view is not None and hasattr(view, "fitAll"):
                view.fitAll()
    except Exception:
        pass


class TourStep:
    """One walk-through step: a title, a narration (what we're about to do),
    and an optional action run when the user clicks Next (mutates the doc).

    `back_stop`: ◀ Back may not cross this step (set on steps whose undo is
    unsafe — e.g. a one-shot whole-assembly build).  `on_back`: called after
    Back lands on this step (the document restored to this step's state) —
    e.g. re-show the c-space so the user SEES the backed-out change (#53).
    `fit_view=False`: skip the after-action fit-all — for steps whose action
    frames its own 3-D view (e.g. zooming to the edited geometry), which a
    fit-all would immediately override."""

    def __init__(self, title, narration, action=None, back_stop=False,
                 on_back=None, fit_view=True):
        self.title = title
        self.narration = narration
        self.action = action
        self.back_stop = back_stop
        self.on_back = on_back
        self.fit_view = fit_view


if QtGui is not None:
    class ArtTextBrowser(QtGui.QTextBrowser):
        """QTextBrowser that rasterizes .svg image resources itself —
        2x-supersampled, smooth-downscaled to the widget's devicePixelRatio,
        and DPR-tagged (#53).  Stock Qt rich text rasterizes an SVG once at
        logical size and lets paint-time scaling blur it, especially on
        scaled (HiDPI) displays; this override renders at device resolution
        so the vector panels stay crisp."""

        def loadResource(self, rtype, url):
            try:
                path = url.toLocalFile()
            except Exception:
                path = ""
            if path and path.lower().endswith(".svg"):
                img = self._render_svg(path)
                if img is not None:
                    return img
            return QtGui.QTextBrowser.loadResource(self, rtype, url)

        def _render_svg(self, path):
            try:
                from PySide import QtSvg
                r = QtSvg.QSvgRenderer(path)
                if not r.isValid():
                    return None
                sz = r.defaultSize()
                if not sz.isValid() or sz.width() <= 0 or sz.height() <= 0:
                    return None
                try:
                    dpr = max(1.0, float(self.devicePixelRatioF()))
                except Exception:
                    try:
                        dpr = max(1.0, float(self.devicePixelRatio()))
                    except Exception:
                        dpr = 1.0
                ss = 2                    # supersample, then smooth-downscale
                w = int(round(sz.width() * dpr))
                h = int(round(sz.height() * dpr))
                img = QtGui.QImage(w * ss, h * ss,
                                   QtGui.QImage.Format_ARGB32_Premultiplied)
                img.fill(0)
                p = QtGui.QPainter(img)
                p.setRenderHint(QtGui.QPainter.Antialiasing, True)
                p.setRenderHint(QtGui.QPainter.TextAntialiasing, True)
                p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, True)
                r.render(p)
                p.end()
                img = img.scaled(
                    w, h,
                    _enum(QtGui.Qt, "AspectRatioMode", "IgnoreAspectRatio"),
                    _enum(QtGui.Qt, "TransformationMode",
                          "SmoothTransformation"))
                try:
                    img.setDevicePixelRatio(dpr)
                except Exception:
                    pass
                return img
            except Exception:
                return None
else:                                                 # pragma: no cover
    ArtTextBrowser = None


def _close_cspace_dock():
    """Tear the c-space panel down and close its dock if it is up.  A Back
    step undoes document objects the panel's computed results (and its live
    observer) still reference — left up, the panel would validate/recompute
    against the undone geometry (#38 live test).  Reopening Show C-Space…
    rebuilds it cleanly."""
    if not FreeCAD.GuiUp or QtGui is None:
        return
    try:
        import FreeCADGui
        from ..cspace import cspace_panel
        mw = FreeCADGui.getMainWindow()
        if mw is None:
            return
        dock = mw.findChild(QtGui.QDockWidget, cspace_panel._DOCK_NAME)
        if dock is None:
            return
        panel = dock.findChild(cspace_panel.CSpacePanel, "HipairCSpacePanel")
        if panel is not None:
            panel.teardown()
        dock.close()
    except Exception:
        pass


class _TourDocObserver:
    """Closes a walk-through panel when ITS document is closed (#60): the tour
    dock drives one document's steps, and if that document is closed out from
    under it the dock must go too.  Scoped to one document BY IDENTITY (not
    Name) so a leaked observer for a closed document can never match a
    newly-created document that reused the name — mirrors
    cspace_live.LiveObserver."""

    def __init__(self, doc, panel):
        self.doc = doc
        self.panel = panel

    def slotDeletedDocument(self, doc):
        if doc is self.doc and self.panel is not None:
            try:
                self.panel._on_doc_closed()
            except Exception:
                pass


class TourPanel(QtGui.QWidget):
    """The walk-through dock body: narration + Next / Auto-play / Close.
    `allow_back=False` disables ◀ Back for tours whose steps cannot be safely
    undone one at a time (the intro demo: undoing the build under an open
    c-space panel leaves the panel pointing at removed geometry).

    `doc` is the document the steps operate on; the panel installs a document
    observer that closes the dock when that document is closed (#60)."""

    def __init__(self, steps, allow_back=True, parent=None, doc=None):
        super().__init__(parent)
        self.steps = steps
        self.allow_back = allow_back
        self.doc = doc if doc is not None else FreeCAD.ActiveDocument
        self._doc_observer = None
        self.i = 0
        self._made_undo = []   # per performed step: did it create an undo entry?
        v = QtGui.QVBoxLayout(self)
        self.title_lbl = QtGui.QLabel()
        self.title_lbl.setStyleSheet("font-weight: bold; font-size: 14px;"
                                     " padding: 4px;")
        v.addWidget(self.title_lbl)
        # Numbered outline of the whole walk-through, one row per step —
        # ✓ done / ▶ current (bold) / pending — kept scrolled to the current
        # step.  Read-only: steps must run in order (Next/Back), so clicking
        # can't jump.
        self.outline = QtGui.QListWidget()
        try:
            self.outline.setWordWrap(True)
            self.outline.setSelectionMode(
                _enum(QtGui.QAbstractItemView, "SelectionMode", "NoSelection"))
            self.outline.setFocusPolicy(
                _enum(QtGui.Qt, "FocusPolicy", "NoFocus"))
        except Exception:
            pass
        for n, s in enumerate(self.steps, 1):
            QtGui.QListWidgetItem("%d. %s" % (n, s.title), self.outline)
        v.addWidget(self.outline, 1)
        self.text = ArtTextBrowser()
        self.text.setOpenExternalLinks(False)
        v.addWidget(self.text, 1)
        bar = QtGui.QHBoxLayout()
        self.back_btn = QtGui.QPushButton("◀ Back")
        if not self.allow_back:
            self.back_btn.setEnabled(False)
            try:
                self.back_btn.setToolTip(
                    "Back is disabled in this demo — run it again from the "
                    "walk-through picker to start over.")
            except Exception:
                pass
        self.next_btn = QtGui.QPushButton("Next ▶")
        self.auto_chk = QtGui.QCheckBox("Auto-play")
        self.close_btn = QtGui.QPushButton("Close")
        self.back_btn.clicked.connect(self._back)
        self.next_btn.clicked.connect(self._next)
        self.auto_chk.toggled.connect(self._on_auto)
        self.close_btn.clicked.connect(self._close)
        bar.addWidget(self.back_btn)
        bar.addWidget(self.next_btn)
        bar.addWidget(self.auto_chk)
        bar.addStretch(1)
        bar.addWidget(self.close_btn)
        v.addLayout(bar)
        self.timer = QtCore.QTimer(self)
        try:
            self.timer.setSingleShot(True)
        except Exception:
            pass
        self.timer.timeout.connect(self._next)
        self._install_doc_observer()
        self._render()

    def _install_doc_observer(self):
        """Watch the tour's document so closing it closes this dock (#60)."""
        if self.doc is None:
            return
        try:
            self._doc_observer = _TourDocObserver(self.doc, self)
            FreeCAD.addDocumentObserver(self._doc_observer)
        except Exception:
            self._doc_observer = None

    def _teardown_observer(self):
        """Remove the document observer (idempotent) — on normal close, on
        doc-close, and when the singleton dock is reused for a new tour, so it
        never leaks or fires for a document it no longer owns."""
        obs = getattr(self, "_doc_observer", None)
        if obs is not None:
            try:
                FreeCAD.removeDocumentObserver(obs)
            except Exception:
                pass
            self._doc_observer = None

    def _on_doc_closed(self):
        """The tour's document was closed — stop, drop the observer, and close
        the dock (guarded against re-entrancy / double close)."""
        if getattr(self, "_closing", False):
            return
        self._closing = True
        try:
            self.timer.stop()
        except Exception:
            pass
        self._teardown_observer()
        wd = self.parent()
        if wd is not None:
            try:
                wd.close()
            except Exception:
                pass

    def closeEvent(self, event):
        # dock/widget torn down (Close button, WA_DeleteOnClose, app exit) —
        # make sure the observer never outlives the panel
        self._teardown_observer()
        try:
            super().closeEvent(event)
        except Exception:
            pass

    def _render(self):
        self._mark_outline()
        if self.i >= len(self.steps):
            self.title_lbl.setText("Walk-through complete")
            self.text.setHtml("<p>All steps done — the mechanism is built. "
                              "Try <b>Show C-Space…</b> or <b>Export Validate…</b>."
                              "</p>")
            self.next_btn.setEnabled(False)
            self.auto_chk.setChecked(False)
            self.auto_chk.setEnabled(False)
            return
        s = self.steps[self.i]
        self.title_lbl.setText("Step %d of %d — %s"
                               % (self.i + 1, len(self.steps), s.title))
        self.text.setHtml(s.narration)
        self.next_btn.setEnabled(True)
        self.next_btn.setText("Next ▶" if self.i < len(self.steps) - 1
                              else "Finish ▶")
        self._update_back()

    def _update_back(self):
        """Enable ◀ Back unless disabled for the tour, at the start, or the
        step behind us is a back_stop barrier (its undo is unsafe)."""
        blocked = (self.allow_back and self.i > 0
                   and self.steps[self.i - 1].back_stop)
        self.back_btn.setEnabled(self.allow_back and self.i > 0
                                 and not blocked)
        try:
            if blocked:
                self.back_btn.setToolTip(
                    "Back cannot cross the build step — run the walk-through "
                    "again from the picker to start over.")
            elif self.allow_back:
                self.back_btn.setToolTip("")
        except Exception:
            pass

    def _mark_outline(self):
        """Refresh the outline rows: ✓ done / ▶ current (bold) / pending, and
        keep the current step scrolled into view."""
        try:
            for n in range(self.outline.count()):
                it = self.outline.item(n)
                f = it.font()
                f.setBold(n == self.i)
                it.setFont(f)
                base = "%d. %s" % (n + 1, self.steps[n].title)
                if n < self.i:
                    it.setText("✓ " + base)
                elif n == self.i:
                    it.setText("▶ " + base)
                else:
                    it.setText(base)
            if self.i < self.outline.count():
                self.outline.scrollToItem(
                    self.outline.item(self.i),
                    _enum(QtGui.QAbstractItemView, "ScrollHint",
                          "PositionAtCenter"))
            else:
                self.outline.scrollToBottom()
        except Exception:
            pass

    def _next(self):
        # actions may service the event loop (close-up dwells, #53) — block
        # reentrant clicks / auto-play ticks while one runs
        if getattr(self, "_running", False):
            return
        if self.i < len(self.steps):
            s = self.steps[self.i]
            self._running = True
            try:
                self.timer.stop()
            except Exception:
                pass
            self.next_btn.setEnabled(False)
            self.back_btn.setEnabled(False)
            made_undo = False
            if s.action is not None:
                doc = FreeCAD.ActiveDocument
                opened = False
                uc0 = 0
                if doc is not None and FreeCAD.GuiUp:
                    try:
                        uc0 = int(getattr(doc, "UndoCount", 0))
                        doc.openTransaction("HIPAIR walk-through step")
                        opened = True
                    except Exception:
                        opened = False
                try:
                    s.action()
                except Exception as e:
                    if opened:
                        try:
                            doc.abortTransaction()
                        except Exception:
                            pass
                    FreeCAD.Console.PrintError(
                        "HIPAIR walk-through step %d failed: %s\n"
                        % (self.i + 1, e))
                    self.text.setHtml(
                        "<p><b>Step %d failed:</b> %s</p>" % (self.i + 1, e))
                    self.next_btn.setEnabled(False)
                    self.auto_chk.setChecked(False)
                    self._update_back()
                    self._running = False
                    return
                if opened:
                    try:
                        doc.commitTransaction()
                        # FreeCAD drops empty transactions — only count a
                        # real undo entry, so Back never undoes an OLDER
                        # transaction by mistake (e.g. backing over a pure
                        # Show C-Space step must not undo the build).
                        made_undo = int(getattr(doc, "UndoCount", 0)) > uc0
                    except Exception:
                        made_undo = True      # conservative: assume undoable
                if doc is not None and s.fit_view:
                    _fit_view(doc)
            self._made_undo.append(made_undo)
            self.i += 1
            self._render()
            self._running = False
        if self.auto_chk.isChecked() and self.i < len(self.steps):
            try:
                self.timer.start(1500)
            except Exception:
                pass

    def _back(self):
        """Undo the last performed step (FreeCAD undo, only if that step
        actually created an undo entry) and step back one.  The c-space dock
        is torn down first — undoing document objects under an open panel
        would leave it (and its live observer) referencing the removed
        geometry; the landing step's on_back hook (if any) rebuilds it from
        the restored document so the user sees the backed-out change."""
        if getattr(self, "_running", False):
            return
        if not self.allow_back or self.i <= 0:
            return
        if self.steps[self.i - 1].back_stop:
            return
        try:
            self.timer.stop()
        except Exception:
            pass
        _close_cspace_dock()
        made_undo = self._made_undo.pop() if self._made_undo else False
        doc = FreeCAD.ActiveDocument
        if doc is not None:
            if made_undo:
                try:
                    doc.undo()
                    # a raw Document.undo() restores data but leaves touched
                    # features un-recomputed (the GUI's own undo recomputes)
                    # — without this the 3-D solids keep their pre-undo
                    # shapes, so the backed-out change would be invisible
                    doc.recompute()
                except Exception:
                    pass
            _fit_view(doc)
        self.i -= 1
        self.auto_chk.setChecked(False)
        self._render()
        hook = self.steps[self.i].on_back
        if hook is not None:
            try:
                hook()
            except Exception as e:
                FreeCAD.Console.PrintWarning(
                    "HIPAIR walk-through: Back view refresh failed: %s\n" % e)

    def _on_auto(self, on):
        if on and self.i < len(self.steps):
            try:
                self.timer.start(1500)
            except Exception:
                pass
        else:
            try:
                self.timer.stop()
            except Exception:
                pass

    def _close(self):
        try:
            self.timer.stop()
        except Exception:
            pass
        self._teardown_observer()
        wd = self.parent()
        if wd is not None:
            wd.close()


def show_tour_dock(steps, title="HIPAIR Walk-through", allow_back=True, doc=None):
    """Find or create the singleton tour dock, load `steps`, and raise it.
    `doc` is the document the steps operate on (defaults to the active document)
    — the panel closes the dock if that document is closed (#60).
    Safe to call headlessly (returns when Qt is unavailable)."""
    if QtGui is None or not FreeCAD.GuiUp:
        # headless: run all steps immediately so a headless walk-through still
        # builds the mechanism (used by the harness)
        for s in steps:
            if s.action is not None:
                s.action()
        return
    if doc is None:
        doc = FreeCAD.ActiveDocument
    import FreeCADGui
    mw = FreeCADGui.getMainWindow() if hasattr(FreeCADGui, "getMainWindow") else None
    if mw is None:
        return
    dock = mw.findChild(QtGui.QDockWidget, _DOCK_NAME)
    if dock is None:
        dock = QtGui.QDockWidget(title, mw)
        dock.setObjectName(_DOCK_NAME)
        dock.setAttribute(_enum(QtGui.Qt, "WidgetAttribute", "WA_DeleteOnClose"),
                           True)
        try:
            feats = (_enum(QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetMovable")
                     | _enum(QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetFloatable")
                     | _enum(QtGui.QDockWidget, "DockWidgetFeature", "DockWidgetClosable"))
            dock.setFeatures(feats)
        except Exception:
            pass
        try:
            # Bottom, not right: the c-space / Help / Pairs docks share the
            # right area, and a Show C-Space step would displace a right-docked
            # tour — the walk-through must keep its position (#38 live test).
            bottom = _enum(QtGui.Qt, "DockWidgetArea", "BottomDockWidgetArea")
            mw.addDockWidget(bottom, dock)
        except Exception:
            pass
    # reusing the singleton dock for a new tour: drop the previous panel's
    # document observer first so it can't leak or fire for the old document (#60)
    old = dock.widget()
    if old is not None and hasattr(old, "_teardown_observer"):
        try:
            old._teardown_observer()
        except Exception:
            pass
    panel = TourPanel(steps, allow_back=allow_back, doc=doc)
    try:
        panel.setMinimumSize(280, 240)
        from PySide import QtGui as _Q
        sp = _Q.QSizePolicy(_enum(_Q.QSizePolicy, "Policy", "Expanding"),
                            _enum(_Q.QSizePolicy, "Policy", "Expanding"))
        panel.setSizePolicy(sp)
    except Exception:
        pass
    dock.setWidget(panel)
    dock.setWindowTitle(title)
    dock.show()
    dock.raise_()