"""Run one headless test harness under freecadcmd and exit with its real status.

    HIPAIR_CI_HARNESS=tools/roundtrip_check.py freecadcmd tools/ci_run.py

Why this exists: freecadcmd (FreeCAD 1.1.1, checked) exits 0 when a script
raises an uncaught exception, so a harness that crashes would pass in CI.
This wrapper runs the harness, prints the traceback of anything it raises,
and leaves with exit 1; a harness's own sys.exit(code) keeps its code.

The harness is named by an environment variable, not an argument, because
freecadcmd treats every extra command-line argument as a file to process:
it runs another .py and imports a .hip into a new document.
"""

import os
import runpy
import sys
import traceback


def _run(path):
    """Run the harness at `path` as __main__; return the exit code it means."""
    sys.argv = [path]
    try:
        runpy.run_path(path, run_name="__main__")
    except SystemExit as e:
        if e.code is None:
            return 0
        if isinstance(e.code, int):
            return e.code
        print(e.code, file=sys.stderr)
        return 1
    except BaseException:
        traceback.print_exc()
        print("ci_run: %s raised; failing the run" % path, file=sys.stderr)
        return 1
    return 0


def main():
    path = os.environ.get("HIPAIR_CI_HARNESS", "")
    if not path or not os.path.isfile(path):
        print("ci_run: set HIPAIR_CI_HARNESS to a harness script (got %r)"
              % path, file=sys.stderr)
        code = 2
    else:
        code = _run(path)
        print("ci_run: %s exit %d" % (path, code))
    sys.stdout.flush()
    sys.stderr.flush()
    # os._exit, not sys.exit: nothing FreeCAD does on the way out can turn
    # the code back into 0.
    os._exit(code)


# freecadcmd does not run scripts as __main__, so call main() unguarded,
# as the harnesses do.
main()
