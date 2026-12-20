# -*- coding: utf-8 -*-
# Headless round-trip parity check (importer issue #3 / hipair issue #36).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (Fable 5).
#
# Run under FreeCAD's headless interpreter:
#
#   freecadcmd tools/roundtrip_check.py <file.hip | dir> [...]
#   HIPAIR_EX=/path/to/hipair/ex freecadcmd tools/roundtrip_check.py
#
# With no args and no HIPAIR_EX, falls back to the baked-in sample set in
# hipair/shared/examples.py (materialized to a temp dir) -- so the harness runs
# on a standalone addon install with no parent ex/ (issue #26).
#
# Options via environment (freecadcmd argv handling varies across versions, so
# everything also works with no arguments at all):
#   HIPAIR_EX      directory of .hip inputs (used when no args name any)
#   HIPAIR_RT_OUT  directory to keep the exported .hip files for inspection
#   HIPAIR_RT_TOL  float tolerance (default 1e-5)
#   HIPAIR_RT_V    "1" for verbose per-file diff listings

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from hipair.shared import examples  # noqa: E402
from hipair.exporter import roundtrip  # noqa: E402


def main():
    files = examples.collect_files(sys.argv[1:])
    if not files:
        sys.stderr.write("no .hip inputs: pass files/dirs or set HIPAIR_EX\n")
        sys.exit(2)
    failures = roundtrip.run(
        files,
        tol=float(os.environ.get("HIPAIR_RT_TOL", roundtrip.DEFAULT_TOL)),
        out_dir=os.environ.get("HIPAIR_RT_OUT"),
        verbose=os.environ.get("HIPAIR_RT_V") == "1")

    # #81: part Labels that are not one hipair token still round-trip
    sys.stdout.write("\npart names that are not one token (#81, %s)\n"
                     % os.path.basename(files[0]))
    for label, ok, note in roundtrip.label_roundtrip(files[0]):
        failures += 0 if ok else 1
        sys.stdout.write("  %-18r %s (%s)\n" % (label, "OK" if ok else "FAIL", note))
    sys.stdout.write("%d failure(s) in all\n" % failures)
    sys.stdout.flush()
    sys.exit(1 if failures else 0)


main()
