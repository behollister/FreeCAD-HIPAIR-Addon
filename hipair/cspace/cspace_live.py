# -*- coding: utf-8 -*-
# hipair/cspace/cspace_live.py — live c-space updates via a FreeCAD document
# observer.  (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# The c-space BACKGROUND (free regions, contact curves, bbox) depends only on
# the parts' shapes + DOFs, which are static while a part is dragged — only its
# Placement changes.  So a Placement-only change is served cheaply by
# cspace.live_point() (re-derive c0 off the live Placements, re-run the exact
# containment test, no re-arrange / re-triangulate).
#
# IMPORTANT — the observer NEVER triggers a full compute_document() itself.
# A full compute is expensive (camera.hip's 6-pair c-space is ~3.8s; a burst of
# them freezes FreeCAD).  So the observer only does the cheap point-only update;
# if the geometry/DOF signature changed (sketch edit, extrusion length, …) it
# marks the panel STALE for a manual Refresh instead of auto-recomputing.
#
# Lifecycle — exactly ONE observer per panel, for the document the panel is
# currently showing.  show_cspace_dock() tears the previous observer down before
# attaching a new one (no accumulation across documents), and slotDeletedDocument
# tears it down when the watched document closes (no stale refs / leaked
# observers).  The observer is scoped to its document by IDENTITY (not name — a
# name match would make a leaked observer fire on a reopened same-name document,
# e.g. importing camera.hip twice).  It is attached regardless of the Live
# checkbox: besides the point-refresh (which self-guards on panel.live), it
# drives the dock's show/hide on document activation (#42).

import FreeCAD

try:
    from PySide import QtCore, QtGui
except Exception:                                    # pragma: no cover - headless
    QtCore = QtGui = None


class LiveObserver(QtCore.QObject if QtCore else object):
    """Watches ONE document for changes that should refresh a c-space panel.

    Installed with FreeCAD.addDocumentObserver(self).  Fires the panel's cheap
    point-only live_refresh() (debounced) on any change to the watched
    document.  Does NOT auto-recompute the background."""

    def __init__(self, doc, panel, parent=None):
        if QtCore is None:
            return
        super().__init__(parent)
        self.doc = doc
        self.panel = panel
        self._timer = QtCore.QTimer(self)
        self._timer.setSingleShot(True)
        try:
            self._timer.setInterval(80)             # ms debounce
        except Exception:
            pass
        self._timer.timeout.connect(self._fire)
        self._armed = False
        self._installed = False

    # -- scope guard: only react to THIS document, by identity (not name) ------
    # A global observer fires for every open document; ignore edits elsewhere.
    # Identity (not Name) so a leaked observer for a closed document can never
    # match a newly-created document that reused the name.
    def _mine(self, doc):
        return doc is not None and doc is self.doc

    def _mine_obj(self, obj):
        return obj is not None and self._mine(getattr(obj, "Document", None))

    # -- observer slots (FreeCAD calls these by name) ------------------------
    def slotChangedObject(self, obj, prop):
        if self._mine_obj(obj):
            self._kick()

    def slotChangedDocument(self, doc):
        if self._mine(doc):
            self._kick()

    def slotCreatedObject(self, obj):
        if self._mine_obj(obj):
            self._kick()

    def slotDeletedObject(self, obj):
        if self._mine_obj(obj):
            self._kick()

    def slotUndoDocument(self, doc):
        if self._mine(doc):
            self._kick()

    def slotRedoDocument(self, doc):
        if self._mine(doc):
            self._kick()

    def slotDeletedDocument(self, doc):
        # the watched document closed -> tear the observer down so we don't keep
        # refreshing a stale doc (and don't leak the observer on the global
        # observer list, which would fire forever).
        if self._mine(doc):
            self.uninstall()
            try:
                if self.panel is not None and getattr(self.panel, "_observer", None) is self:
                    self.panel._on_doc_closed()
            except Exception:
                pass

    def slotRelabelObject(self, obj):
        # a label rename does not change geometry or config; ignore
        pass

    # -- document activation: dock visibility (#42) ----------------------------
    def _same_doc(self, doc):
        """Is `doc` (as passed to slotActivateDocument) the watched document?
        GUI activations can hand a Gui.Document or a fresh wrapper, so plain
        identity fails BOTH ways there (the dock then hides on every switch
        and never restores — Brad's live test).  Fall back to the wrapped App
        document and finally the Name: unique among OPEN documents, and this
        observer tears down when its document closes, so a name match between
        two live documents cannot be stale."""
        if doc is None or self.doc is None:
            return False
        if doc is self.doc:
            return True
        app_doc = getattr(doc, "Document", doc)      # Gui.Document -> App doc
        if app_doc is self.doc:
            return True
        try:
            return app_doc.Name == self.doc.Name
        except Exception:
            return False

    def slotActivateDocument(self, doc):
        """With several assembly documents open, the c-space dock only makes
        sense for the document it plots: hide it while another document is
        active, show it again when its document comes back (#42).  The
        observer is attached regardless of the Live checkbox for this."""
        if self.panel is None or not self._installed or QtGui is None:
            return
        try:
            import FreeCADGui
            from . import cspace_panel
            mw = (FreeCADGui.getMainWindow()
                  if hasattr(FreeCADGui, "getMainWindow") else None)
            if mw is None:
                return
            dock = mw.findChild(QtGui.QDockWidget, cspace_panel._DOCK_NAME)
            if dock is None:
                return
            if self._same_doc(doc):
                dock.show()
                dock.raise_()
            else:
                dock.hide()
        except Exception:                    # never let an observer kill FreeCAD
            pass

    # -- debounce -------------------------------------------------------------
    def _kick(self):
        if QtCore is None or self.panel is None:
            return
        # Don't fire before the panel has a computed c-space (e.g. during an
        # import build, before Show C-Space is ever invoked), and don't re-enter
        # while a compute/refresh is already running (blocks the storm that
        # froze FreeCAD on camera.hip).
        if not getattr(self.panel, "live", False):
            return
        if getattr(self.panel, "results", None) is None:
            return
        if getattr(self.panel, "busy", False):
            return
        try:
            self._timer.start()
            self._armed = True
        except Exception:
            pass

    def _fire(self):
        self._armed = False
        if self.panel is None or not self._installed:
            return
        if getattr(self.panel, "busy", False):
            return
        try:
            self.panel.live_refresh()
        except Exception as e:                       # never let an observer kill FreeCAD
            FreeCAD.Console.PrintLog("HIPAIR c-space live refresh failed: %s\n" % e)

    # -- install / teardown ---------------------------------------------------
    def install(self):
        try:
            FreeCAD.addDocumentObserver(self)
            self._installed = True
        except Exception as e:
            FreeCAD.Console.PrintLog("HIPAIR c-space: observer install failed: %s\n" % e)

    def uninstall(self):
        if not self._installed:
            return
        try:
            FreeCAD.removeDocumentObserver(self)
        except Exception:
            pass
        self._installed = False
        try:
            if self._armed:
                self._timer.stop()
        except Exception:
            pass


def attach(doc, panel):
    """Create + install a LiveObserver for `doc`/`panel`; return it."""
    if QtCore is None:
        return None
    obs = LiveObserver(doc, panel)
    obs.install()
    return obs