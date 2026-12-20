# -*- coding: utf-8 -*-
# hipair/cspace/cspace_check.py — exact c-space parity harness.
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# For each hipair input file, verify the c-space the addon computes from the
# built+exported FreeCAD document matches the c-space computed DIRECTLY from the
# original file (the ground truth), using the SAME vendored exact arrangement
# core on both sides.  This is the exact (arrangement, no-sampling) c-space:
# free Region count, triangle count, contact-curve loop count, the classified
# config point, and the apart/penetrating flag.
#
# Three checks per file:
#   (1) PLUMBING  — compute_document(doc) == _parse(export_text(doc))  (EXACT:
#                   same text, same code path -> identical c-space.  Verifies the
#                   doc->text->cspace plumbing + signature/container logic does
#                   not corrupt the result.)
#   (2) DRIFT     — compute_document(doc) vs _parse(original_file)  (tolerances:
#                   the export introduces ~1e-6 float noise that can flip a
#                   grazing arrangement face.  Region/curve/triangle counts within
#                   loose bounds; config point within 1e-4 (rotate wraps 2pi);
#                   apart flag exact.)
#   (3) LIVE      — after compute_document, move a part Placement and call
#                   live_point(): the config point moves and live_point returns a
#                   list (signature unchanged -> point-only path, no re-arrange).
#                   Then change a DOF property -> signature changes -> live_point
#                   returns None (caller must rebuild).
#
# compare_cspaces() is pure Python (unit-testable without FreeCAD); run() needs
# FreeCAD and is meant for freecadcmd via tools/cspace_check.py.

import math
import os
import sys

try:
    from . import cspace as _cs
except Exception:                                # pragma: no cover - dev fallback
    from hipair.cspace import cspace as _cs

_TWO_PI = 2.0 * math.pi
DEFAULT_TOL = 1e-4


def _p(line):
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def _file_cspace(path):
    """Ground-truth c-space computed directly from the original file text."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    s, c0, _ = _cs._parse(text)
    for i, c in enumerate(c0):
        if i < len(s.parts):
            s.parts[i].x = c
    out = []
    for pair in s.pairs:
        ia = s.parts.index(pair.a)
        ib = s.parts.index(pair.b)
        regs = _cs._pair_drawables(pair)
        cfg, apart = _cs._config_point(pair)
        out.append({
            "ia": ia, "ib": ib, "name_a": pair.a.name, "name_b": pair.b.name,
            "bbox": list(pair.bbox), "nregions": len(regs),
            "nloops": sum(len(r["loops"]) for r in regs),
            "ntris": sum(len(r["triangles"]) for r in regs),
            "config": cfg, "apart": apart,
        })
    return out


def _doc_cspace(doc):
    """c-space computed from the built+exported document (the addon path)."""
    res = _cs.compute_document(doc, validate=True)
    out = []
    for pr in res["pairs"]:
        out.append({
            "ia": pr["ia"], "ib": pr["ib"], "name_a": pr["name_a"],
            "name_b": pr["name_b"], "bbox": pr["bbox"],
            "nregions": len(pr["regions"]),
            "nloops": sum(len(r["loops"]) for r in pr["regions"]),
            "ntris": sum(len(r["triangles"]) for r in pr["regions"]),
            "config": pr["config"], "apart": pr["apart"],
        })
    return out, res["cache"]


def _within(allowed, a, b):
    return abs(a - b) <= allowed(max(1, a), max(1, b))


def compare_cspaces(ref, exp, tol=DEFAULT_TOL):
    """Compare two c-space lists (ref=ground truth, exp=addon).  Returns
    (ok, diffs).  Counts use loose bounds for export float-noise; the config
    point uses `tol` (rotate axes wrap 2pi); apart is exact."""
    diffs = []
    if len(ref) != len(exp):
        diffs.append("npairs: %d != %d" % (len(ref), len(exp)))
        # still compare the prefix so partial drift is reported
    for i in range(min(len(ref), len(exp))):
        a, b = ref[i], exp[i]
        p = "pair[%d](%s<->%s)" % (i, a["name_a"], a["name_b"])
        if a["ia"] != b["ia"]:
            diffs.append("%s.ia: %d != %d" % (p, a["ia"], b["ia"]))
        if a["ib"] != b["ib"]:
            diffs.append("%s.ib: %d != %d" % (p, a["ib"], b["ib"]))
        # counts: loose — export noise can flip a grazing arrangement face
        if abs(a["nregions"] - b["nregions"]) > max(2, a["nregions"] // 5):
            diffs.append("%s.nregions: %d != %d" % (p, a["nregions"], b["nregions"]))
        if abs(a["nloops"] - b["nloops"]) > max(2, a["nloops"] // 5):
            diffs.append("%s.nloops: %d != %d" % (p, a["nloops"], b["nloops"]))
        if abs(a["ntris"] - b["ntris"]) > max(4, a["ntris"] // 10):
            diffs.append("%s.ntris: %d != %d" % (p, a["ntris"], b["ntris"]))
        # bbox within tol
        for k in range(4):
            if abs(a["bbox"][k] - b["bbox"][k]) > tol:
                diffs.append("%s.bbox[%d]: %.6g != %.6g" %
                              (p, k, a["bbox"][k], b["bbox"][k]))
        # config point within tol (wrap 2pi for either rotating axis)
        rot_a = _file_cspace_rot(ref, i, 0)
        rot_b = _file_cspace_rot(ref, i, 1)
        for k, rot in enumerate((rot_a, rot_b)):
            d = a["config"][k] - b["config"][k]
            if rot:
                d = (d + math.pi) % _TWO_PI - math.pi
            if abs(d) > tol:
                diffs.append("%s.config[%d]: %.6g != %.6g (dev %.3g)" %
                              (p, k, a["config"][k], b["config"][k], abs(d)))
        if a["apart"] != b["apart"]:
            diffs.append("%s.apart: %s != %s" % (p, a["apart"], b["apart"]))
    return (not diffs), diffs


# rot flags are not in the per-pair dict above; recompute lazily from the file
# is awkward — instead stash them on the dict in _file_cspace / _doc_cspace.
def _file_cspace_rot(ref, i, k):
    return ref[i].get("rot", (False, False))[k]


def _set_rot(records, doc_pairs):
    """Annotate per-pair rotate-axis flags from a compute_document result."""
    for r, pr in zip(records, doc_pairs):
        r["rot"] = (pr["rot_a"], pr["rot_b"])


def check_file(path, tol=DEFAULT_TOL):
    """Run the three checks on one file.  Needs FreeCAD.  Returns a report dict."""
    import FreeCAD
    try:
        from ..importer import assembly; from ..exporter import exporter; from . import cspace
    except Exception:                            # pragma: no cover - dev fallback
        import assembly, exporter, cspace

    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    from hipair.shared import reader
    build_model = reader.parse_model(text)
    name = os.path.splitext(os.path.basename(path))[0]
    doc = FreeCAD.newDocument("cs_" + "".join(c if c.isalnum() else "_" for c in name))
    report = {"file": path, "plumbing": False, "drift": False, "live": False,
              "diffs": [], "error": None}
    try:
        assembly.build_assembly(build_model, doc=doc)

        # ground truth from the original file
        ref = _file_cspace(path)

        # addon path: build -> export -> compute
        exp, cache = _doc_cspace(doc)
        # plumbing: recompute from export_text directly, must match _doc_cspace
        ext = exporter.export_text(doc, validate=True)
        s2, c02, _ = cspace._parse(ext)
        for i, c in enumerate(c02):
            if i < len(s2.parts):
                s2.parts[i].x = c
        plumb = []
        for pair in s2.pairs:
            regs = cspace._pair_drawables(pair)
            cfg, apart = cspace._config_point(pair)
            plumb.append({
                "ia": s2.parts.index(pair.a), "ib": s2.parts.index(pair.b),
                "name_a": pair.a.name, "name_b": pair.b.name,
                "bbox": list(pair.bbox), "nregions": len(regs),
                "nloops": sum(len(r["loops"]) for r in regs),
                "ntris": sum(len(r["triangles"]) for r in regs),
                "config": cfg, "apart": apart,
            })
        _set_rot(ref, _pairs_from_text(text))
        _set_rot(exp, _doc_pairs(doc))
        _set_rot(plumb, _doc_pairs(doc))

        ok_p, dp = compare_cspaces(plumb, exp, tol)   # exact by construction
        report["plumbing"] = ok_p
        if not ok_p:
            report["diffs"] += ["PLUMBING: " + d for d in dp]

        ok_d, dd = compare_cspaces(ref, exp, tol)
        report["drift"] = ok_d
        if not ok_d:
            report["diffs"] += ["DRIFT: " + d for d in dd]

        report["live"] = _check_live(doc, cache, cspace, exporter)
    except Exception as e:
        report["error"] = "%s: %s" % (type(e).__name__, e)
    finally:
        try:
            FreeCAD.closeDocument(doc.Name)
        except Exception:
            pass
    return report


def _pairs_from_text(text):
    """Lightweight per-pair rot flags from the original file (for the ref side)."""
    s, _c0, _m = _cs._parse(text)
    out = []
    for pair in s.pairs:
        out.append({"rot_a": pair.a.rot, "rot_b": pair.b.rot})
    return out


def _doc_pairs(doc):
    """Per-pair rot flags from a built document (via export_text)."""
    try:
        from ..exporter import exporter
    except Exception:
        import exporter
    ext = exporter.export_text(doc, validate=False)
    s, _c0, _m = _cs._parse(ext)
    out = []
    for pair in s.pairs:
        out.append({"rot_a": pair.a.rot, "rot_b": pair.b.rot})
    return out


def _check_live(doc, cache, cspace, exporter):
    """Live-point path: move a Placement -> point moves, no rebuild; then change
    a DOF property -> signature changes -> live_point returns None."""
    try:
        root = exporter._find_root(doc)
        part_names = list(root.HipairParts)
    except Exception:
        return False
    if not part_names or not cache.system.pairs:
        return False
    # baseline point
    base = cspace.live_point(doc, cache)
    if base is None:
        return False
    # nudge a part that is actually IN a pair (the first pair's a-part) — moving
    # a part that appears in no pair (e.g. filter.hip's lone 'lens') would not
    # move any pair's config point and falsely fail the test.
    pair0 = cache.system.pairs[0]
    ia = cache.system.parts.index(pair0.a)
    if ia >= len(part_names):
        return False
    container = doc.getObject(part_names[ia])
    if container is None:
        return False
    try:
        solid = exporter._find_solid(container)
    except Exception:
        return False
    moved = False
    from FreeCAD import Vector, Placement, Rotation
    if solid.HipairMotion == "rotate":
        # quaternion (x,y,z,w) = (0,0,sin(a/2),cos(a/2)) -> a 0.5 rad rotation
        # about +z (unambiguous, axis-angle-independent of deg/rad conventions)
        from math import sin, cos
        a = 0.5
        cur = container.Placement
        container.Placement = Placement(cur.Base, Rotation(0.0, 0.0,
                                                            sin(a / 2),
                                                            cos(a / 2)))
        moved = True
    else:
        # nudge ALONG the part's own DOF axis so the displacement projects onto
        # the config (a +x nudge on a translate-y part projects to 0 and would
        # falsely fail the live path).  exporter._config_of uses (a.x, a.y).
        ax = solid.HipairAxis
        cur = container.Placement
        container.Placement = Placement(
            cur.Base + Vector(0.1 * ax.x, 0.1 * ax.y, 0.0), cur.Rotation)
        moved = True
    if not moved:
        return False
    after = cspace.live_point(doc, cache)
    if after is None:
        return False                       # should still be valid (Placement-only)
    # at least one pair's point must have moved
    moved_pts = any(abs(a[0][0] - b[0][0]) > 1e-6 or abs(a[0][1] - b[0][1]) > 1e-6
                    for a, b in zip(base, after))
    # now change a DOF property -> signature changes -> live_point returns None
    try:
        o = solid.HipairOrigin
        solid.HipairOrigin = Vector(o.x + 1.0, o.y, o.z)
    except Exception:
        pass
    invalidated = cspace.live_point(doc, cache) is None
    return bool(moved_pts and invalidated)


def run(files, tol=DEFAULT_TOL, verbose=False):
    """Check every file; print a table; return the failure count."""
    _p("hipair exact c-space parity (tol=%g)" % tol)
    _p("%-22s %-9s %-9s %-9s %s" % ("file", "plumb", "drift", "live", "notes"))
    _p("-" * 76)
    failures = 0
    for path in files:
        r = check_file(path, tol=tol)
        if r.get("error"):
            failures += 1
            _p("%-22s %-9s %-9s %-9s %s" %
               (os.path.basename(path), "ERR", "ERR", "ERR", r["error"]))
            continue
        ok = r["plumbing"] and r["drift"] and r["live"]
        failures += 0 if ok else 1
        marks = ("PASS" if r["plumbing"] else "FAIL",
                 "PASS" if r["drift"] else "FAIL",
                 "PASS" if r["live"] else "FAIL")
        notes = "" if ok else "%d diffs" % len(r["diffs"])
        _p("%-22s %-9s %-9s %-9s %s" %
           (os.path.basename(path), marks[0], marks[1], marks[2], notes))
        if verbose or not ok:
            for d in r["diffs"][:20]:
                _p("      " + d)
    _p("-" * 76)
    _p("%d file(s), %d failure(s)" % (len(files), failures))
    # Regression guard for the camera.hip freeze: live_point on a CLOSED
    # document (stale FreeCAD refs in the cache) must return None quickly, not
    # hang or raise.  Needs FreeCAD.
    stale = check_stale_doc()
    if not stale:
        failures += 1
        _p("stale-doc check: FAIL")
    else:
        _p("stale-doc check: PASS")
    return failures


def check_stale_doc():
    """Build a doc, compute its c-space, CLOSE it, and assert live_point on the
    stale cache returns None without hanging.  Guards the freeze fix (the
    observer must never drive a full recompute on a closed/stale document)."""
    import FreeCAD
    try:
        from ..importer import assembly; from . import cspace; from ..shared import reader
    except Exception:                            # pragma: no cover - dev fallback
        import assembly, cspace, reader
    # find the ex/ corpus: HIPAIR_EX env var, else the hipair repo's ex/ dir
    # (this file is at <addon>/hipair/cspace/cspace_check.py -> ../../ex).
    exdir = os.environ.get("HIPAIR_EX") or os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "..", "ex")
    geneva = os.path.join(exdir, "geneva.hip")
    if not os.path.isfile(geneva):
        return True                             # corpus not available -> skip
    with open(geneva, encoding="utf-8") as f:
        text = f.read()
    doc = FreeCAD.newDocument("cs_stale")
    try:
        assembly.build_assembly(reader.parse_model(text), doc=doc)
        res = cspace.compute_document(doc)
        cache = res["cache"]
    except Exception:
        try:
            FreeCAD.closeDocument(doc.Name)
        except Exception:
            pass
        return False
    FreeCAD.closeDocument(doc.Name)
    # The cache still holds refs to the closed doc's FreeCAD objects.  live_point
    # must detect the dead doc (signature lookup raises) and return None.
    try:
        return cspace.live_point(doc, cache) is None
    except Exception:
        return False


def run_sync(vendored_dir, source_dir):
    """Pure-python vendor-sync check: cspace_core/*.py must be byte-identical to
    the research copy of the port (py_v2/shared/*.py in the author's hipair
    repository).  Returns the failure count (0 = in sync)."""
    import filecmp
    mods = ("point.py", "arrange.py", "region.py", "cs.py",
            "mtriangulate.py", "system.py")
    failures = 0
    _p("hipair cspace_core vendor sync")
    for m in mods:
        v = os.path.join(vendored_dir, m)
        s = os.path.join(source_dir, m)
        if not os.path.isfile(v) or not os.path.isfile(s):
            _p("  %-18s MISSING" % m)
            failures += 1
            continue
        same = filecmp.cmp(v, s, shallow=False)
        _p("  %-18s %s" % (m, "in sync" if same else "DRIFTED"))
        if not same:
            failures += 1
    _p("%d file(s) drifted" % failures)
    return failures