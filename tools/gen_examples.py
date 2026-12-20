#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_examples.py -- regenerate hipair/shared/examples.py from the parent
repo's ex/*.hip inputs.

The addon ships as a standalone FreeCAD package and cannot rely on the parent
hipair repo's ex/ directory being present (it is only there when checked out as
the freecad/addon submodule).  So the 25 tracked example inputs are baked into
hipair/shared/examples.py, mirroring the js_v2 pattern (js_v2/tools/gen-examples.mjs
-> js_v2/shared/examples.js).  This script is the single source of that file: it
reads every top-level *.hip in ex/ (ex/orig and any extension-less WIP scratch
files are skipped), sorts them, and writes each one's verbatim text as a Python
string literal.  Run it whenever the ex/ inputs change.

  python3 tools/gen_examples.py           rewrite hipair/shared/examples.py
  python3 tools/gen_examples.py --check   verify it is up to date (exit 1 if not)

The ex/ source is located, in order:
  --ex DIR            explicit ex/ directory (highest priority)
  HIPAIR_EX           env var pointing at an ex/ directory
  ../../../ex          the parent hipair repo's ex/ when this is the submodule

(c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
Co-authored with Claude (glm-5.2).
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ADDON = os.path.dirname(_HERE)
_OUT = os.path.join(_ADDON, "hipair", "shared", "examples.py")
_DEFAULT_EX = os.path.join(_ADDON, "..", "..", "ex")  # parent repo's ex/ (addon is freecad/addon)

_HEADER = '''# -*- coding: utf-8 -*-
"""Baked-in hipair example inputs (self-contained samples).

Generated from the parent repo's ex/*.hip by tools/gen_examples.py -- DO NOT
EDIT BY HAND.  The 25 tracked top-level example inputs are embedded verbatim so
the addon is usable without the parent hipair repo's ex/ directory (e.g. a
standalone FreeCAD Addon Manager install).  Mirrors js_v2/shared/examples.js.

The example mechanisms come from the HIPAIR distribution by Elisha Sacks and
Leo Joskowicz (https://www.cs.purdue.edu/archives/2008/eps/hipair.html) and are
included under the LGPL-2.1-or-later with Elisha Sacks's permission
(2026-12-15).  Two were changed in this project: ex/indexer4.hip has added
comments and collapsed slice depths, and one line of ex/6arc.hip is split in
two (same data).

Generator and file layout (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
Co-authored with Claude (glm-5.2).
"""

EXAMPLES = [
'''

_FOOTER = ''']

# -- helpers ---------------------------------------------------------------

def names():
    """Sorted sample names (without the .hip extension)."""
    return [e["name"] for e in EXAMPLES]


def by_name(name):
    """Return the sample dict {"name", "text"} for `name`, or None."""
    for e in EXAMPLES:
        if e["name"] == name:
            return e
    return None


import os as _os
import tempfile as _tempfile

_CACHE_DIR = None


def materialize(dir=None):
    """Write the baked-in samples to a directory and return sorted .hip paths.

    `dir=None` uses a cached temp directory (created on first call, reused).
    The parent ex/ is authoritative when present -- prefer it via HIPAIR_EX in
    the headless harnesses rather than calling this.
    """
    global _CACHE_DIR
    if dir is None:
        if _CACHE_DIR is None or not _os.path.isdir(_CACHE_DIR):
            _CACHE_DIR = _tempfile.mkdtemp(prefix="hipair-ex-")
        dir = _CACHE_DIR
    paths = []
    for e in EXAMPLES:
        p = _os.path.join(dir, e["name"] + ".hip")
        with open(p, "w", encoding="utf-8") as f:
            f.write(e["text"])
        paths.append(p)
    return sorted(paths)


def path_for(name):
    """Return the cached temp .hip path for sample `name`, materializing first.

    Convenience for the Import dialog's sample dropdown (issue #26): the chosen
    sample is written to the shared temp dir and its path returned so the rest
    of the import flow (which expects a file path) works unchanged.
    """
    if by_name(name) is None:
        raise KeyError("no baked-in sample named %r" % name)
    materialize()                       # ensures _CACHE_DIR is populated
    return _os.path.join(_CACHE_DIR, name + ".hip")


def _parent_ex_dir():
    """The parent hipair repo's ex/ when this is checked out as the
    freecad/addon submodule (hipair/shared -> ../../../../ex), else None."""
    p = _os.path.normpath(_os.path.join(_os.path.dirname(__file__),
                                        "..", "..", "..", "..", "ex"))
    return p if _os.path.isdir(p) else None


def collect_files(args, ex_env=None):
    """Collect .hip file paths for a headless harness, with fallback.

    Order (first non-empty wins):
      1. explicit args -- files (.hip) and/or directories scanned for *.hip;
      2. HIPAIR_EX (or `ex_env`) -- a directory of .hip inputs;
      3. the parent repo's ex/ auto-detected when this is the submodule;
      4. the baked-in set, materialized to a temp dir.

    The parent ex/ is authoritative when present (corpus stays the source of
    truth); the baked-in set is the standalone-install fallback.
    """
    files = []
    for a in args:
        if _os.path.isdir(a):
            files += sorted(_os.path.join(a, f) for f in _os.listdir(a)
                            if f.endswith(".hip"))
        elif a.endswith(".hip") and _os.path.isfile(a):
            files.append(a)
    if files:
        return files
    exdir = ex_env or _os.environ.get("HIPAIR_EX")
    if exdir and _os.path.isdir(exdir):
        return sorted(_os.path.join(exdir, f) for f in _os.listdir(exdir)
                      if f.endswith(".hip"))
    parent = _parent_ex_dir()
    if parent:
        return sorted(_os.path.join(parent, f) for f in _os.listdir(parent)
                       if f.endswith(".hip"))
    return materialize()
'''


def _ex_dir(args):
    """Resolve the ex/ source directory from CLI / env / default."""
    for a in args:
        if a.startswith("--ex="):
            return a[len("--ex="):]
    if "--ex" in args:
        i = args.index("--ex")
        if i + 1 < len(args):
            return args[i + 1]
    env = os.environ.get("HIPAIR_EX")
    if env and os.path.isdir(env):
        return env
    return _DEFAULT_EX


def generate(ex_dir):
    names = sorted(
        f for f in os.listdir(ex_dir)
        if f.endswith(".hip") and os.path.isfile(os.path.join(ex_dir, f))
    )
    if not names:
        raise SystemExit("no *.hip files in %s" % ex_dir)
    body = ""
    for name in names:
        with open(os.path.join(ex_dir, name), "r", encoding="utf-8") as f:
            text = f.read()
        label = name[:-len(".hip")]                 # drop .hip extension
        # repr() is a valid Python string literal and survives any content
        # (the JS port needs String.raw guards; Python repr needs none).
        body += "    {\"name\": %s, \"text\": %s},\n" % (repr(label), repr(text))
    return {"source": _HEADER + body + _FOOTER, "count": len(names)}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-") or a.startswith("--ex")]
    ex_dir = _ex_dir(sys.argv[1:])
    if not os.path.isdir(ex_dir):
        raise SystemExit(
            "ex/ directory not found (%s); pass --ex DIR or set HIPAIR_EX" % ex_dir)
    result = generate(ex_dir)
    if "--check" in sys.argv[1:]:
        try:
            with open(_OUT, "r", encoding="utf-8") as f:
                current = f.read()
        except IOError:
            current = ""
        if current != result["source"]:
            sys.stderr.write("hipair/shared/examples.py is OUT OF DATE -- run "
                             "`python3 tools/gen_examples.py`.\n")
            sys.exit(1)
        print("hipair/shared/examples.py is up to date (%d examples)."
              % result["count"])
    else:
        with open(_OUT, "w", encoding="utf-8") as f:
            f.write(result["source"])
        print("Wrote hipair/shared/examples.py (%d examples) from %s."
              % (result["count"], ex_dir))


if __name__ == "__main__":
    main()