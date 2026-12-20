# -*- coding: utf-8 -*-
# Headless regression for #57: a circle drawn as two half-arcs seamed on the
# x-axis must survive import -> export -> re-parse and still form its c-space.
# The exact arrangement needs bit-identical shared loop vertices; live-geometry
# float noise (~1e-16) at the seam left the loop open on re-export, so the pair
# formed NO regions.  The exporter now welds near-coincident loop vertices.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort xhigh).
#
#   freecadcmd tools/arc_inversion_check.py

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.shared import reader
from hipair.importer import assembly
from hipair.exporter import exporter
from hipair.cspace import cspace

# a box + a circle-as-two-half-arcs (seam on the x-axis), one contact pair
_HIP = """1 1 2 1 0 0
box 1
255 140 0 0
1 0.0 0.0 0.0 -6.0 6.0 0.0
1 0.0 1.0
1 4
1 0 -1.0 -1.0  1.0 -1.0  1
2 0  1.0 -1.0  1.0  1.0  1
3 0  1.0  1.0 -1.0  1.0  1
4 0 -1.0  1.0 -1.0 -1.0  1
1 0.0
circle 1
0 120 255 0
2 0.0 0.0 0.0 -6.0 6.0 0.0
1 0.0 1.0
1 2
10 1 -1.0 0.0  1.0 0.0  1  0.0 0.0 1.0 -3.14159 0.0
11 1  1.0 0.0 -1.0 0.0  1  0.0 0.0 1.0  0.0 3.14159
1 0.0
0 1 0.01
"""

FAILS = 0


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def check(ok, what):
    global FAILS
    _log("%s   %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        FAILS += 1


def _regions(text):
    s, _c0, _m = cspace._parse(text)
    return s.pairs[0].regions


def main():
    # the ORIGINAL text (exact seam coordinates) forms its c-space
    r0 = _regions(_HIP)
    check(r0 is not None and len(r0) >= 1,
          "original two-half-arc text forms regions (%s)"
          % (None if r0 is None else len(r0)))

    # import -> build assembly -> export -> re-parse: the #57 path
    doc = assembly.build_assembly(reader.parse_model(_HIP),
                                  doc_name="ArcInversion57")["document"]
    try:
        doc.recompute()
        exp = exporter.export_text(doc, validate=False)
        r1 = _regions(exp)
        check(r1 is not None and len(r1) >= 1,
              "re-exported two-half-arc circle still forms regions (%s) — "
              "the #57 seam weld holds" % (None if r1 is None else len(r1)))
        check(r0 is not None and r1 is not None and len(r0) == len(r1),
              "region count matches original (%s == %s)"
              % (len(r0) if r0 else None, len(r1) if r1 else None))
    finally:
        FreeCAD.closeDocument(doc.Name)

    _log("\n%s — %d failure(s)" % ("OK" if FAILS == 0 else "FAILURES", FAILS))
    return 1 if FAILS else 0


sys.exit(main())
