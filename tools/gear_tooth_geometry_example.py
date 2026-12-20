# -*- coding: utf-8 -*-
# Gear tooth geometry vs the c-space (#59): involute vs simple (triangle /
# pegged) teeth.  (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
#
#   freecadcmd tools/gear_tooth_geometry_example.py
#
# Involute flanks give CONJUGATE ACTION — a constant velocity ratio and a
# smooth, continuous mesh — which the c-space shows as a clean, regular
# repeating partition.  Simple tooth shapes do not, and the same c-space shows
# the defects directly:
#   PLAY     — wide free "slack" regions (the gear wiggles without driving);
#   JAMMING  — the free channel fragments / pinches toward zero (dead spots).
#
# This builds a meshing pair for each tooth type and reports, per type, the
# number of free regions (fragmentation), the free-space fraction of the
# configuration window (play), and whether the rest pose is apart.  The
# involute reference needs the FreeCAD Gear Workbench; triangle and pegged are
# native line segments and always run.
#
# AI-attribution: Anthropic Claude, model Opus 4.8, effort high.

import math
import os
import sys
import time

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import FreeCAD          # noqa: E402


def log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


TEETH = 8
MODULE = 3.0


def _shoelace(loop):
    s = 0.0
    n = len(loop)
    for i in range(n):
        p, q = loop[i], loop[(i + 1) % n]
        s += p[0] * q[1] - q[0] * p[1]
    return 0.5 * s


def free_metrics(pr):
    """(regions, contact chains, free fraction of the config window)."""
    area = 0.0
    for r in pr["regions"]:
        area += abs(sum(_shoelace(loop) for loop in r["loops"]))
    x0, x1, y0, y1 = pr["bbox"]
    win = abs((x1 - x0) * (y1 - y0)) or 1.0
    return len(pr["regions"]), len(pr["curves"]), area / win


def _pair(doc_name, build_a, build_b, tol=None):
    from hipair.importer import seed
    from hipair.exporter import exporter, sampling
    from hipair.cspace import cspace
    doc = FreeCAD.newDocument(doc_name)
    seed.new_assembly(doc)
    if tol is not None:                                # coarse flank sampling
        root = exporter._find_root(doc)
        sampling.ensure_properties(root)
        root.HipairSampleTolerance = float(tol)
    build_a(doc)
    build_b(doc)
    seed.add_pair(doc, 0, 1, 0.05)
    doc.recompute()
    t = time.time()
    res = cspace.compute_document(doc, validate=False)
    dt = time.time() - t
    pr = res["pairs"][0]
    reg, cur, frac = free_metrics(pr)
    FreeCAD.closeDocument(doc.Name)
    return {"regions": reg, "curves": cur, "free_frac": frac,
            "apart": pr.get("apart"), "secs": dt}


def main():
    from hipair.guide import gears
    from hipair.importer import seed

    rp = gears.pitch_radius(TEETH, MODULE)
    cd = 2.0 * rp
    phase = math.pi / TEETH
    rows = []

    # involute reference (needs the Gear Workbench); sample the flanks loosely
    # (this demo only needs the mesh topology) so the c-space stays fast
    if gears.gears_available():
        rows.append(("involute", _pair(
            "involute",
            lambda d: gears.build_gear_part(d, TEETH, MODULE, (0.0, 0.0), "gearA"),
            lambda d: gears.build_gear_part(d, TEETH, MODULE, (cd, 0.0), "gearB",
                                            config_val=phase),
            tol=gears.TOOTH_DEMO_TOL)))
    else:
        log("  (skipping the involute reference — the FreeCAD Gear Workbench "
            "is not installed)")

    # triangle teeth — native lines, pitch-tangent center distance
    rows.append(("triangle", _pair(
        "triangle",
        lambda d: gears.build_simple_gear_part(d, "triangle", TEETH, MODULE,
                                               (0.0, 0.0), "gearA"),
        lambda d: gears.build_simple_gear_part(d, "triangle", TEETH, MODULE,
                                               (cd, 0.0), "gearB",
                                               config_val=phase))))

    # pegged (square-peg) teeth — flat faces bind at the meshing center distance
    rows.append(("pegged", _pair(
        "pegged",
        lambda d: gears.build_simple_gear_part(d, "pegged", TEETH, MODULE,
                                               (0.0, 0.0), "gearA"),
        lambda d: gears.build_simple_gear_part(d, "pegged", TEETH, MODULE,
                                               (cd, 0.0), "gearB",
                                               config_val=phase))))

    log("\n== gear tooth geometry vs the c-space (%dT, module %g) ==" % (TEETH, MODULE))
    log("  %-9s %-8s %-8s %-9s %-7s %s" %
        ("teeth", "regions", "chains", "free%", "apart", "cspace"))
    for name, m in rows:
        log("  %-9s %-8d %-8d %-9.2f %-7s %.1fs" %
            (name, m["regions"], m["curves"], 100.0 * m["free_frac"],
             m["apart"], m["secs"]))

    # read the story off the numbers
    d = dict(rows)
    log("\n  Reading it:")
    if "involute" in d:
        log("  - involute: %d clean, regular free cells — conjugate action, a "
            "smooth continuous mesh." % d["involute"]["regions"])
    log("  - triangle: %d free regions — the partition FRAGMENTS: many tiny "
        "slip pockets between jams (play + jamming, no smooth mesh)."
        % d["triangle"]["regions"])
    log("  - pegged: square pegs bind at the meshing center distance — the "
        "c-space is mostly blocked, cut by %d contact curves into %d tiny free "
        "slivers (free %.2f%%): contact everywhere, only a little rotation "
        "before the flat faces jam."
        % (d["pegged"]["curves"], d["pegged"]["regions"],
           100.0 * d["pegged"]["free_frac"]))

    fails = []
    if "involute" in d and not (d["triangle"]["regions"] > d["involute"]["regions"]):
        fails.append("triangle did not fragment more than involute")
    if d["pegged"]["curves"] < 1 or d["pegged"]["regions"] < 1:
        fails.append("pegged should show contact curves + free slivers")
    if d["pegged"]["free_frac"] >= d["triangle"]["free_frac"]:
        fails.append("pegged (jammed) should have less free space than triangle")
    for f in fails:
        log("  FAIL: " + f)
    log("\n  %s" % ("OK — tooth-geometry c-space comparison computed."
                    if not fails else "FAILURES"))
    return 1 if fails else 0


sys.exit(main())
