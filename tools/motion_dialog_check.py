# -*- coding: utf-8 -*-
# Headless check for the minimal motion-program editor (#62).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort xhigh).
#
#   freecadcmd tools/motion_dialog_check.py
#
# The dialog itself is GUI-only, so this exercises the pieces the command
# depends on: the pure single-span builder (seed_dialog.build_single_span), the
# part-DOF listing the dialog is built from (seed.part_dofs), and the write +
# validation path (seed.set_motions).  It then confirms the written program
# round-trips through the reader AND actually simulates into a c-space
# trajectory — motion in, trajectory out, the whole point of the feature.

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD
import Part

from hipair.importer import seed, seed_dialog
from hipair.exporter import exporter
from hipair.shared import reader
from hipair.cspace import cspace

FAILS = []


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def check(cond, msg):
    _log(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def _square(sketch, lo, hi):
    x0, y0 = lo
    x1, y1 = hi
    V = lambda x, y: FreeCAD.Vector(x, y, 0.0)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        sketch.addGeometry(
            Part.LineSegment(V(*corners[i]), V(*corners[(i + 1) % 4])), False)


def _raises(fn):
    try:
        fn()
        return False
    except seed.SeedError:
        return True
    except Exception:
        return False


def main():
    # ---- 1) pure single-span builder (no Qt) --------------------------------
    m = seed_dialog.build_single_span(4.4, [(0, 1.0), (1, 1.0)])
    check(m == [{"time": 4.4, "elts": [[0, 1.0], [1, 1.0]]}],
          "build_single_span assembles one span from a duration + velocities")
    check(seed_dialog.build_single_span(4.4, [(0, 1.0), (1, 0.0)])
          == [{"time": 4.4, "elts": [[0, 1.0]]}],
          "build_single_span drops zero-velocity (undriven) parts")
    check(seed_dialog.build_single_span(4.4, [(0, 0.0), (1, 0.0)]) == [],
          "build_single_span returns [] when nothing is driven")
    check(seed_dialog.build_single_span(0.0, [(0, 1.0)]) == [],
          "build_single_span returns [] for a non-positive duration")
    check(seed_dialog._unit_of("rotate") == "rad/s"
          and seed_dialog._unit_of("translate") == "len/s",
          "the velocity unit reflects the part's DOF")

    # multi-span: the FULL program survives (an escapement's alternating
    # pallet — dropping later spans would lose the looping motion)
    esc = [(0.5, [(0, 1.0), (1, -5.0)]), (0.5, [(0, -1.0), (1, -5.0)]),
           (0.5, [(0, 1.0), (1, -5.0)]), (0.5, [(0, -1.0), (1, -5.0)])]
    m4 = seed_dialog.build_spans(esc)
    check(len(m4) == 4 and m4[1]["elts"] == [[0, -1.0], [1, -5.0]]
          and m4[3] == m4[1] and m4[0]["time"] == 0.5,
          "build_spans keeps every span of a 4-span (escapement-style) program")
    check(seed_dialog.build_spans(
        [(2.1, [(1, -10.0)]), (2.1, [(1, 10.0)])])
        == [{"time": 2.1, "elts": [[1, -10.0]]},
            {"time": 2.1, "elts": [[1, 10.0]]}],
        "build_spans keeps a 2-span reciprocating program")
    check(seed_dialog.build_spans(
        [(1.0, [(0, 1.0)]), (1.0, [(0, 0.0)]), (0.0, [(0, 1.0)]),
         (1.0, [(1, 2.0)])])
        == [{"time": 1.0, "elts": [[0, 1.0]]},
            {"time": 1.0, "elts": [[1, 2.0]]}],
        "build_spans skips all-zero and zero-duration spans, keeps the rest")

    # ---- 2) a real two-part assembly (rotate squares, proven c-space) -------
    doc = FreeCAD.newDocument("motion_test")
    seed.new_assembly(doc)
    _, s0 = seed.add_part(doc, "A", motion="rotate", origin=(0.0, 0.0),
                          axis=(1.0, 0.0), height=1.0)
    _square(seed._sketch_of(s0), (-1.0, -1.0), (1.0, 1.0))
    _, s1 = seed.add_part(doc, "B", motion="translate", origin=(2.5, 0.0),
                          axis=(1.0, 0.0), height=1.0)
    _square(seed._sketch_of(s1), (-1.0, -1.0), (1.0, 1.0))
    seed.set_bbox(doc, (-5.0, 5.0, -5.0, 5.0))
    for sk in (seed._sketch_of(s0), seed._sketch_of(s1)):
        sk.recompute()
    doc.recompute()
    seed.add_pair(doc, 0, 1, acc=0.01)

    # ---- 3) part_dofs feeds the dialog --------------------------------------
    dofs = seed.part_dofs(doc)
    check(dofs == [(0, "A", "rotate"), (1, "B", "translate")],
          "part_dofs lists (index, label, motion) in file order")

    # ---- 4) set_motions writes, validates, and round-trips ------------------
    motions = seed_dialog.build_single_span(3.0, [(0, 1.0), (1, 0.5)])
    seed.set_motions(doc, motions)
    import json
    root = seed.assembly.find_hipair_root(doc)
    check(json.loads(root.HipairMotions) == motions,
          "set_motions writes HipairMotions")

    def _norm(ms):
        # the reader represents elts as tuples; compare by value, not container
        return [{"time": float(s["time"]),
                 "elts": [[int(e[0]), float(e[1])] for e in s["elts"]]}
                for s in ms]

    text = exporter.export_text(doc)
    model = reader.parse_model(text)
    check(_norm(model.get("motions")) == _norm(motions),
          "the written motion program survives export -> reader round-trip")

    # a MULTI-span program round-trips whole (the walk-thru discrepancy: the
    # old single-span dialog collapsed escapement-style programs to span 1)
    multi = seed_dialog.build_spans(
        [(0.5, [(0, 1.0), (1, -5.0)]), (0.5, [(0, -1.0), (1, -5.0)])])
    seed.set_motions(doc, multi)
    model2 = reader.parse_model(exporter.export_text(doc))
    check(_norm(model2.get("motions")) == _norm(multi),
          "a multi-span program survives set_motions -> export -> reader whole")

    # motion in -> trajectory out: the program actually simulates
    s, c0, parsed = cspace._parse(text)
    traj = []
    s.simulate(c0, parsed, traj)
    rows = len(traj) // (len(s.parts) + 1)
    check(rows >= 2,
          "the motion simulates into a multi-row c-space trajectory (%d rows)"
          % rows)

    # ---- 5) clearing the motion ---------------------------------------------
    seed.set_motions(doc, [])
    check(json.loads(root.HipairMotions) == [],
          "set_motions([]) clears the program (no trajectory)")

    # ---- 6) validation rejects bad input ------------------------------------
    check(_raises(lambda: seed.set_motions(
        doc, [{"time": 1.0, "elts": [[9, 1.0]]}])),
        "set_motions rejects an out-of-range part index")
    check(_raises(lambda: seed.set_motions(
        doc, [{"time": -1.0, "elts": [[0, 1.0]]}])),
        "set_motions rejects a non-positive duration")
    check(_raises(lambda: seed.set_motions(
        doc, [{"time": 1.0, "elts": [[0, float("nan")]]}])),
        "set_motions rejects a non-finite velocity")
    check(_raises(lambda: seed.set_motions(doc, "not a list")),
        "set_motions rejects a non-list program")

    _log("\n%s — %d failure(s)" % ("OK" if not FAILS else "FAILURES", len(FAILS)))
    return 1 if FAILS else 0


sys.exit(main())
