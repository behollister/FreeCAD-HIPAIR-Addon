# -*- coding: utf-8 -*-
# Two involute gears -> sampled profiles -> exact c-space (curve-sampling demo).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
#
#   freecadcmd tools/gear_cspace_example.py
#     HIPAIR_GEAR_TEETH=8,10  HIPAIR_GEAR_MODULE=3  HIPAIR_GEAR_OUT=/tmp/gears.hip
#
# Builds two meshing involute gears with the FreeCAD Gear Workbench
# (freecad.gears), turns each gear's 2D tooth outline (involute flanks are
# BSplines) into a HipairModel part, then sweeps the sampling TOLERANCE and
# computes the exact contact-curve c-space of the gear pair at each density —
# showing the tolerance -> segment-count -> c-space refinement of this fork.
#
# The gears are a classic HIGHER kinematic pair: two parts NOT jointed together
# that interact through tooth contact. Requires freecad.gears (Gear Workbench);
# cleanly SKIPs when it is not installed.
#
# AI-attribution: Anthropic Claude, model Opus 4.8, effort high.

import os
import sys
import time

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import FreeCAD          # noqa: E402


def log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def _teeth():
    v = os.environ.get("HIPAIR_GEAR_TEETH", "6,6").split(",")
    return int(v[0]), int(v[-1])


def _module():
    return float(os.environ.get("HIPAIR_GEAR_MODULE", "4"))


def main():
    # gear-building lives in the guide module (single source of truth, shared
    # with the GUI tour); the tour is asserted by tools/gear_walkthru_check.py.
    from hipair.guide import gears
    if not gears.gears_available():
        log("SKIP: freecad.gears (Gear Workbench) is not installed — install it "
            "via the Addon Manager to run this example.")
        return 0

    from hipair.exporter import exporter
    from hipair.cspace import cspace
    from hipair.shared import reader
    from hipair.importer import seed

    tA, tB = _teeth()
    module = _module()
    rA, rB = tA * module / 2.0, tB * module / 2.0
    cd = rA + rB
    log("== two involute gears: %dT + %dT, module %g -> pitch r %.1f/%.1f, "
        "center distance %.1f ==" % (tA, tB, module, rA, rB, cd))

    doc = FreeCAD.newDocument("gear_cspace")
    seed.new_assembly(doc)
    gears.build_gear_part(doc, tA, module, (0.0, 0.0), "gearA")
    gears.build_gear_part(doc, tB, module, (cd, 0.0), "gearB")
    seed.add_pair(doc, 0, 1, 0.05)
    doc.recompute()
    root = [o for o in doc.Objects if "HipairPairs" in o.PropertiesList][0]

    log("\n  sampling tolerance -> segments -> exact c-space:")
    log("  %-10s %-10s %-9s %-8s %-8s" % ("tol", "segments", "export", "cspace", "regions"))
    fails, prev_segs = [], None
    rows = []
    for tol in (2.0, 1.0, 0.5, 0.25):
        root.HipairSampleTolerance = tol
        t0 = time.time()
        text = exporter.export_text(doc, validate=False)
        te = time.time() - t0
        m = reader.parse_model(text)
        segs = sum(len(lp) for p in m["parts"] for s in p["slices"] for lp in s["loops"])
        t1 = time.time()
        res = cspace.compute_document(doc, validate=False)
        tc = time.time() - t1
        pr = res["pairs"][0]
        nreg = len(pr.get("regions", []))
        log("  %-10g %-10d %-9.2f %-8.2f %-8d" % (tol, segs, te, tc, nreg))
        rows.append((tol, segs, nreg, text))
        if nreg < 1 or len(res["pairs"]) != 1:
            fails.append("tol=%g produced no c-space" % tol)
        if prev_segs is not None and segs < prev_segs:
            fails.append("tol=%g did not refine (segments decreased)" % tol)
        prev_segs = segs

    out = os.environ.get("HIPAIR_GEAR_OUT")
    if out and rows:
        with open(out, "w", encoding="utf-8") as f:
            f.write(rows[-1][3])
        log("\n  wrote finest-tolerance .hip -> %s" % out)

    log("\n  The gear pair is a HIGHER kinematic pair (meshing teeth, no joint); "
        "its c-space contact curves ARE the mesh-contact locus. Finer tolerance "
        "samples the involute flanks more densely -> a finer exact c-space.")
    if fails:
        for f in fails:
            log("  FAIL: " + f)
        return 1
    log("\n  OK — gear-pair c-space computed at every tolerance.")
    return 0


sys.exit(main())
