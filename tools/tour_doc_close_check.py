# -*- coding: utf-8 -*-
# Headless check for #60: closing a walk-through's document must close its tour
# dock.  The dock is GUI-only, so this exercises the piece the fix adds — the
# _TourDocObserver that watches the tour's document and calls the panel's
# _on_doc_closed() when it is deleted.  FreeCAD document observers fire under
# freecadcmd, so the observer -> panel-close path is fully testable here.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort xhigh).
#
#   freecadcmd tools/tour_doc_close_check.py

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.guide import tour_panel

FAILS = 0


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def check(ok, what):
    global FAILS
    _log("%s   %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS += 1


class _StubPanel:
    """Stands in for the TourPanel (a QWidget, GUI-only): records the close and
    tears the observer down exactly as TourPanel._on_doc_closed does."""

    def __init__(self):
        self.closed = 0
        self._doc_observer = None

    def _on_doc_closed(self):
        self.closed += 1
        obs = self._doc_observer
        if obs is not None:
            try:
                FreeCAD.removeDocumentObserver(obs)
            except Exception:
                pass
            self._doc_observer = None


def _attach(doc):
    panel = _StubPanel()
    obs = tour_panel._TourDocObserver(doc, panel)
    panel._doc_observer = obs
    FreeCAD.addDocumentObserver(obs)
    return panel


def main():
    # 1) closing the tour's OWN document closes the panel
    doc = FreeCAD.newDocument("TourDocClose")
    panel = _attach(doc)
    check(panel.closed == 0, "panel open before the document is closed")
    FreeCAD.closeDocument(doc.Name)
    check(panel.closed == 1, "panel closed when its document is closed")

    # 2) scope: closing a DIFFERENT document must NOT close the panel
    doc2 = FreeCAD.newDocument("TourDocKeep")
    panel2 = _attach(doc2)
    other = FreeCAD.newDocument("Unrelated")
    FreeCAD.closeDocument(other.Name)
    check(panel2.closed == 0,
          "panel stays open when an unrelated document is closed")
    FreeCAD.closeDocument(doc2.Name)
    check(panel2.closed == 1, "panel closes only for its own document")

    # 3) no leak: after its document closed, the observer is gone, so closing
    #    a later document with the reused name must not re-fire it
    panel3 = _StubPanel()
    d = FreeCAD.newDocument("Reuse")
    obs3 = tour_panel._TourDocObserver(d, panel3)
    panel3._doc_observer = obs3
    FreeCAD.addDocumentObserver(obs3)
    FreeCAD.closeDocument(d.Name)                     # closes panel3, removes obs3
    again = FreeCAD.newDocument("Reuse")              # same Name, different doc
    before = panel3.closed
    FreeCAD.closeDocument(again.Name)
    check(panel3.closed == before,
          "observer for a closed doc does not fire for a name-reusing new doc")

    _log("\n%s — %d failure(s)" % ("OK" if FAILS == 0 else "FAILURES", FAILS))
    return 1 if FAILS else 0


sys.exit(main())
