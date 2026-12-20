# -*- coding: utf-8 -*-
# Regression check: buried faces larger than the old area prefilter.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (Opus 5.5, CSUDH profile).
#
#   python3 tools/prefilter_gap_check.py            # needs no FreeCAD
#   HIPAIR_EX=/path/to/hipair/ex python3 tools/prefilter_gap_check.py
#
# _drop_phantom_regions used to probe only sliver faces (area <= 1e-6 x the
# c-space box area).  On an involute gear pair sampled finely the reference
# algorithm emits buried faces LARGER than that, which the addon then showed
# as free space: test/gear8_tau0.01.export.hip (two eight-tooth Gear
# Workbench gears, module 3, flanks sampled at tau = 0.01) has 8 of them,
# area 1.4e-4 against a 3.95e-5 threshold.  This check asserts:
#   1. the fixture keeps exactly 136 regions, and no kept region is buried
#      (an independent full-scan probe at its interior point);
#   2. every corpus file keeps the regions it kept before the change, so
#      probing every face drops nothing genuine;
# and prints the time of the drop pass over the corpus.

import os
import sys
import time

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from hipair.cspace import cspace  # noqa: E402
from hipair.shared import examples  # noqa: E402

FIXTURE = os.path.join(_HERE, "test", "gear8_tau0.01.export.hip")
FIXTURE_KEPT = 136
# kept regions per corpus file, summed over pairs (2026-11-25, before every face was probed)
CORPUS_KEPT = {
    "3arc": 3, "3finger": 3, "6arc": 3, "bider3finger": 3, "camera": 69,
    "counter": 2, "doublerack": 5, "doublesector": 25, "dwellgear": 21,
    "escapement": 3, "filter": 14, "geneva": 5, "indexer1": 1, "indexer2": 1,
    "indexer3": 9, "indexer4": 19, "interlock": 1, "interlockdrive": 14,
    "intermittent": 1, "inversegeneva": 8, "offset3arc": 3, "ratchet": 3,
    "reciprocating": 3, "sector": 1, "tra": 3,
}


def _p(line):
    print(line)
    sys.stdout.flush()


def main():
    failures = 0

    s, _c0, _m = cspace._parse(open(FIXTURE, encoding="utf-8").read())
    pair = s.pairs[0]
    scale = max(pair.a.rot_radius(), pair.b.rot_radius(), 1.0)
    tol = 1e-6 * scale
    buried = 0
    for reg in pair.regions:
        p = reg.interior_point()
        if cspace._pair_penetration(pair, p.x, p.y) > tol:
            buried += 1
    ok = len(pair.regions) == FIXTURE_KEPT and buried == 0
    failures += 0 if ok else 1
    _p("fixture  %-28s kept %d (want %d), buried kept %d  %s"
       % (os.path.basename(FIXTURE), len(pair.regions), FIXTURE_KEPT, buried,
          "OK" if ok else "FAIL"))

    total = 0.0
    for path in examples.collect_files(sys.argv[1:]):
        name = os.path.basename(path)[:-4]
        if name not in CORPUS_KEPT:
            continue
        t0 = time.perf_counter()
        s, _c0, _m = cspace._parse(open(path, encoding="utf-8").read())
        total += time.perf_counter() - t0
        kept = sum(len(p.regions or []) for p in s.pairs)
        ok = kept == CORPUS_KEPT[name]
        failures += 0 if ok else 1
        if not ok:
            _p("corpus   %-28s kept %d (want %d)  FAIL" % (name, kept, CORPUS_KEPT[name]))
    _p("corpus   %d files, parse + drop %.2f s" % (len(CORPUS_KEPT), total))
    _p("%d failure(s)" % failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
