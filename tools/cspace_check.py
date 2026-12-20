# -*- coding: utf-8 -*-
# Headless exact c-space parity + vendor-sync check.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# Run under FreeCAD's headless interpreter for the parity/live checks:
#
#   freecadcmd tools/cspace_check.py <file.hip | dir> [...]
#   HIPAIR_EX=/path/to/hipair/ex freecadcmd tools/cspace_check.py
#
# The vendor-sync check needs no FreeCAD and can run with plain python:
#
#   python3 tools/cspace_check.py --sync
#
# Options via environment (freecadcmd argv handling varies, so everything also
# works with no arguments):
#   HIPAIR_EX       directory of .hip inputs (when no args name any); falls back
#                   to the baked-in set in hipair/shared/examples.py when unset and
#                   no parent ex/ is auto-detected
#   HIPAIR_CS_TOL   float tolerance for the config point (default 1e-4)
#   HIPAIR_CS_V     "1" for verbose per-pair diff listings
#   HIPAIR_PYV2     path to py_v2/shared, the research copy of the port in
#                   the author's hipair repository, for --sync (auto-detected)

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from hipair.shared import examples  # noqa: E402


def _pyv2_shared():
    p = os.environ.get("HIPAIR_PYV2")
    if p and os.path.isdir(p):
        return p
    # <addon>/../../py_v2/shared  (the hipair repo layout)
    cand = os.path.normpath(os.path.join(_HERE, "..", "..", "py_v2", "shared"))
    return cand if os.path.isdir(cand) else None


def main():
    args = [a for a in sys.argv[1:] if a != "--sync"]
    sync = "--sync" in sys.argv[1:]
    from hipair.cspace import cspace_check

    failures = 0
    if sync:
        vendored = os.path.join(_HERE, "hipair", "shared", "cspace_core")
        src = _pyv2_shared()
        if not src:
            sys.stderr.write("could not locate py_v2/shared for --sync "
                             "(set HIPAIR_PYV2)\n")
            sys.exit(2)
        failures += cspace_check.run_sync(vendored, src)

    if not sync or args or os.environ.get("HIPAIR_EX"):
        files = examples.collect_files(args)
        if not files:
            if sync:
                sys.exit(1 if failures else 0)
            sys.stderr.write("no .hip inputs: pass files/dirs or set HIPAIR_EX\n")
            sys.exit(2)
        failures += cspace_check.run(
            files,
            tol=float(os.environ.get("HIPAIR_CS_TOL", cspace_check.DEFAULT_TOL)),
            verbose=os.environ.get("HIPAIR_CS_V") == "1")

    sys.exit(1 if failures else 0)


main()