# -*- coding: utf-8 -*-
# Headless check for the Curve Sampling dialog + command apply-path: the dialog
# helper is GUI-safe headless (returns None), and applying a settings dict to
# the HipairModel root changes what the exporter emits (tolerance in the header,
# sampled segment count, and strict-mode refusal).  The QDialog widget itself
# needs a running GUI, so this exercises the property contract the command uses.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort xhigh).
#
#   freecadcmd tools/sampling_dialog_check.py

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD
import Part

from hipair.importer import seed, seed_dialog
from hipair.exporter import exporter, sampling

FAILS = 0


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def check(ok, what):
    global FAILS
    _log("%s   %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS += 1


def _spline_part(doc):
    c = seed.create_part(doc, "spline", motion="translate", origin=(0.0, 0.0),
                         axis=(1.0, 0.0))
    sk = seed.create_sketch(doc, c, 0.0)
    pts = [FreeCAD.Vector(-4, -3, 0), FreeCAD.Vector(0, 4, 0),
           FreeCAD.Vector(4, -3, 0), FreeCAD.Vector(0, -6, 0)]
    bs = Part.BSplineCurve(); bs.interpolate(pts, PeriodicFlag=True)
    sk.addGeometry(bs, False)
    for p in ("HipairLoopSizes", "HipairEdgeIdx", "HipairEdgeIn"):
        if p not in sk.PropertiesList:
            sk.addProperty("App::PropertyIntegerList", p, "hipair", "")
    doc.recompute()
    seed.extrude_slice(doc, c, sk, 0.0, 1.0)
    return c


def _segs(doc):
    from hipair.shared import reader
    m = reader.parse_model(exporter.export_text(doc, validate=False))
    return sum(len(lp) for p in m["parts"] for s in p["slices"] for lp in s["loops"])


def apply(root, res):
    """Mirror SetSamplingCommand's write path."""
    root.HipairSampleCurves = bool(res["enabled"])
    root.HipairSampleTolerance = float(res["tolerance"])
    root.HipairSampleMaxSegments = int(res["max_segments"])


def main():
    # headless-safe helper
    check(seed_dialog.show_sampling_dialog(current={"tolerance": 0.05}) is None,
          "show_sampling_dialog() returns None headless (no crash)")

    doc = FreeCAD.newDocument("SamplingDlgCheck")
    try:
        seed.new_assembly(doc)
        _spline_part(doc)
        seed.add_pair(doc, 0, 0, 0.05) if False else None   # no pair needed
        root = seed.assembly.find_hipair_root(doc)
        sampling.ensure_properties(root)

        apply(root, {"enabled": True, "tolerance": 0.5, "max_segments": 4096})
        coarse = _segs(doc)
        apply(root, {"enabled": True, "tolerance": 0.05, "max_segments": 4096})
        fine = _segs(doc)
        check(fine > coarse,
              "finer tolerance -> more segments (%d @0.5 -> %d @0.05)"
              % (coarse, fine))

        txt = exporter.export_text(doc, validate=False)
        check("tol=0.05" in txt or "0.05" in txt,
              "export header notes the tolerance")

        # strict mode: sampling off -> a sampleable curve is a hard error
        apply(root, {"enabled": False, "tolerance": 0.05, "max_segments": 4096})
        strict_err = None
        try:
            exporter.export_text(doc, validate=False)
        except Exception as e:
            strict_err = str(e)
        check(strict_err is not None,
              "strict mode (sampling off) refuses the spline (%s)"
              % (strict_err or "no error")[:60])
    finally:
        FreeCAD.closeDocument(doc.Name)

    _log("\n%s — %d failure(s)" % ("OK" if FAILS == 0 else "FAILURES", FAILS))
    return 1 if FAILS else 0


sys.exit(main())
