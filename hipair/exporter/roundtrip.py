# -*- coding: utf-8 -*-
# FreeCAD -> hipair round-trip parity harness (importer issue #3 / hipair #36).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (Fable 5).
#
# For each hipair input file: parse_model(original) -> build the FreeCAD
# assembly -> exporter.export_text(document) -> parse_model(export) -> compare
# the two models STRUCTURALLY. The standard is parity:
#   * every count, name, kind, idx/in flag, pair index: EXACT;
#   * every float within `tol` (default 1e-5), with the maximum deviation
#     reported per file. Deviations have two known benign sources, quantified
#     rather than hidden: the importer's endpoint weld (snaps ~1e-6 file gaps),
#     and c0/arc-center noise from Placement quaternions / three-point arcs.
#   * rotate-part configs compare modulo 2*pi (a Placement rotation is an
#     angle class, not a real number).
#
# compare_models() is pure Python (unit-testable without FreeCAD); run() needs
# FreeCAD and is meant for freecadcmd via tools/roundtrip_check.py.

import math
import os
import sys


def _p(line):
    # print + flush: freecadcmd block-buffers redirected stdout and does not
    # flush it on interpreter shutdown — an unflushed report simply vanishes
    sys.stdout.write(line + "\n")
    sys.stdout.flush()

try:
    from ..shared import reader
except Exception:                                # pragma: no cover - dev fallback
    from hipair.shared import reader

_TWO_PI = 2.0 * math.pi
DEFAULT_TOL = 1e-5


class _Cmp:
    def __init__(self, tol):
        self.tol = tol
        self.diffs = []
        self.max_dev = 0.0

    def exact(self, path, a, b):
        if a != b:
            self.diffs.append("%s: %r != %r" % (path, a, b))

    def num(self, path, a, b, wrap=False):
        d = float(a) - float(b)
        if wrap:
            d = (d + math.pi) % _TWO_PI - math.pi
        d = abs(d)
        if d > self.max_dev:
            self.max_dev = d
        if d > self.tol:
            self.diffs.append("%s: %r != %r (dev %.3g)" % (path, a, b, d))

    def pt(self, path, a, b):
        self.num(path + ".x", a[0], b[0])
        self.num(path + ".y", a[1], b[1])


def _cmp_edge(c, path, a, b):
    c.exact(path + ".kind", a["kind"], b["kind"])
    c.exact(path + ".idx", a.get("idx"), b.get("idx"))
    c.exact(path + ".in", a.get("in_"), b.get("in_"))
    if a["kind"] != b["kind"]:
        return
    c.pt(path + ".p0", a["p0"], b["p0"])
    c.pt(path + ".p1", a["p1"], b["p1"])
    if a["kind"] == "arc":
        c.pt(path + ".center", a["center"], b["center"])
        c.num(path + ".radius", a["radius"], b["radius"])


def _cmp_part(c, path, a, b):
    c.exact(path + ".name", a["name"], b["name"])
    c.exact(path + ".motion", a["motion"], b["motion"])
    c.exact(path + ".rgba", tuple(a.get("rgba", ())), tuple(b.get("rgba", ())))
    pa, pb = a.get("pars", []), b.get("pars", [])
    c.exact(path + ".pars[0]", pa and pa[0], pb and pb[0])   # exact motion code
    if len(pa) == 7 and len(pb) == 7:
        c.num(path + ".pars[4]", pa[4], pb[4])               # raw pass-through
        c.num(path + ".pars[5]", pa[5], pb[5])
    c.pt(path + ".origin", a["origin"], b["origin"])
    c.pt(path + ".axis", a["axis"], b["axis"])
    c.exact(path + ".nslices", len(a["slices"]), len(b["slices"]))
    for si, (sa, sb) in enumerate(zip(a["slices"], b["slices"])):
        sp = "%s.slice[%d]" % (path, si)
        c.num(sp + ".lb", sa["lb"], sb["lb"])
        c.num(sp + ".ub", sa["ub"], sb["ub"])
        c.exact(sp + ".nloops", len(sa["loops"]), len(sb["loops"]))
        for li, (la, lb_) in enumerate(zip(sa["loops"], sb["loops"])):
            lp = "%s.loop[%d]" % (sp, li)
            c.exact(lp + ".nedges", len(la), len(lb_))
            for ei, (ea, eb) in enumerate(zip(la, lb_)):
                _cmp_edge(c, "%s.edge[%d]" % (lp, ei), ea, eb)


def compare_models(ref, exp, tol=DEFAULT_TOL):
    """Structurally compare two reader.parse_model() dicts (reference vs the
    re-parsed export). Returns (ok, diffs, max_dev)."""
    c = _Cmp(tol)
    for k in ("type", "version", "nlinkages", "nfpairs"):
        c.exact(k, ref.get(k), exp.get(k))
    c.exact("nparts", len(ref["parts"]), len(exp["parts"]))
    for i, (a, b) in enumerate(zip(ref["parts"], exp["parts"])):
        _cmp_part(c, "part[%d](%s)" % (i, a["name"]), a, b)
    c.exact("npairs", len(ref["pairs"]), len(exp["pairs"]))
    for i, (a, b) in enumerate(zip(ref["pairs"], exp["pairs"])):
        c.exact("pair[%d].ia" % i, a[0], b[0])
        c.exact("pair[%d].ib" % i, a[1], b[1])
        c.num("pair[%d].acc" % i, a[2], b[2])
    c.exact("has_tail", "bbox" in ref, "bbox" in exp)
    if "bbox" in ref and "bbox" in exp:
        c.exact("nmotions", len(ref.get("motions", [])), len(exp.get("motions", [])))
        for i, (a, b) in enumerate(zip(ref.get("motions", []), exp.get("motions", []))):
            c.num("motion[%d].time" % i, a["time"], b["time"])
            c.exact("motion[%d].nelts" % i, len(a["elts"]), len(b["elts"]))
            for j, (ea, eb) in enumerate(zip(a["elts"], b["elts"])):
                c.exact("motion[%d].elt[%d].part" % (i, j), ea[0], eb[0])
                c.num("motion[%d].elt[%d].vel" % (i, j), ea[1], eb[1])
        c.exact("len(c0)", len(ref.get("c0", [])), len(exp.get("c0", [])))
        for i, (a, b) in enumerate(zip(ref.get("c0", []), exp.get("c0", []))):
            rot = i < len(ref["parts"]) and ref["parts"][i]["motion"] == "rotate"
            c.num("c0[%d]" % i, a, b, wrap=rot)
        for i, (a, b) in enumerate(zip(ref.get("float2", []), exp.get("float2", []))):
            c.num("float2[%d]" % i, a, b)
        c.exact("len(bbox)", len(ref.get("bbox", [])), len(exp.get("bbox", [])))
        for i, (a, b) in enumerate(zip(ref.get("bbox", []), exp.get("bbox", []))):
            c.num("bbox[%d]" % i, a, b)
        c.exact("tail", ref.get("tail", []), exp.get("tail", []))
    return (not c.diffs), c.diffs, c.max_dev


def roundtrip_file(path, tol=DEFAULT_TOL, out_dir=None):
    """Import -> export -> compare one file. Needs FreeCAD. Returns a report
    dict {file, ok, diffs, max_dev, built, failed, error?}."""
    import FreeCAD
    try:
        from ..importer import assembly; from . import exporter
    except Exception:                            # pragma: no cover - dev fallback
        import assembly
        import exporter

    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    # parse TWICE: build_assembly's endpoint weld mutates its model's loops in
    # place, so the reference model must be a pristine parse of the original
    ref = reader.parse_model(text)
    build_model = reader.parse_model(text)

    name = os.path.splitext(os.path.basename(path))[0]
    doc = FreeCAD.newDocument("rt_" + "".join(c if c.isalnum() else "_" for c in name))
    report = {"file": path, "ok": False, "diffs": [], "max_dev": 0.0}
    try:
        res = assembly.build_assembly(build_model, doc=doc)
        report["built"] = res["parts_built"]
        report["failed"] = res["parts_failed"]
        export = exporter.export_text(doc)
        if out_dir:
            out_path = os.path.join(out_dir, name + ".export.hip")
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(export)
            report["export_path"] = out_path
        exp = reader.parse_model(export)
        ok, diffs, max_dev = compare_models(ref, exp, tol)
        report.update(ok=ok, diffs=diffs, max_dev=max_dev)
    except Exception as e:
        report["error"] = "%s: %s" % (type(e).__name__, e)
    finally:
        FreeCAD.closeDocument(doc.Name)
    return report


# #81: part names that are not one hipair token.  Each case renames part 0:
# (Label, also set HipairName, the name the export must write).  Setting
# HipairName too is the Add HIPAIR Part route, where the name typed in the
# dialog becomes both; None means nothing of the Label survives, so the
# container's object Name is written.
LABEL_CASES = [
    ("Driver Gear 3", False, "Driver_Gear_3"),
    ("cam #2\nlobe", True, "cam_2_lobe"),
    (" \t ", False, None),
]


def label_roundtrip(path, tol=DEFAULT_TOL):
    """Import `path`, give part 0 each LABEL_CASES Label, export, and read the
    export back: it must parse, match the original apart from part 0's name,
    write the expected name, and carry the validator's warning.  Needs
    FreeCAD.  Returns [(label, ok, note)]."""
    import FreeCAD
    try:
        from ..importer import assembly; from . import exporter, validate
    except Exception:                            # pragma: no cover - dev fallback
        import assembly
        import exporter
        import validate

    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    results = []
    for label, as_hipair_name, expected in LABEL_CASES:
        ref = reader.parse_model(text)
        doc = FreeCAD.newDocument("rt_label")
        try:
            assembly.build_assembly(reader.parse_model(text), doc=doc)
            container = doc.getObject(validate.find_root(doc).HipairParts[0])
            container.Label = label
            if as_hipair_name:
                exporter._find_solid(container).HipairName = label
            if container.Label != label:
                results.append((label, False, "FreeCAD stored the Label as %r"
                                % container.Label))
                continue
            want = expected or container.Name
            warned = any(f["severity"] == "warning"
                         and "not a single hipair token" in f["message"]
                         for f in validate.validate_document(doc))
            exp = reader.parse_model(exporter.export_text(doc))
            ref["parts"][0]["name"] = want
            ok, diffs, _ = compare_models(ref, exp, tol)
            if not warned:
                ok = False
                diffs = ["Export Validate did not warn"] + diffs
            results.append((label, ok, "written as %s" % want if ok
                            else "; ".join(diffs[:3])))
        except Exception as e:
            results.append((label, False, "%s: %s" % (type(e).__name__, e)))
        finally:
            FreeCAD.closeDocument(doc.Name)
    return results


def run(files, tol=DEFAULT_TOL, out_dir=None, verbose=False):
    """Round-trip every file; print a parity table; return the failure count."""
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    failures = 0
    _p("hipair round-trip parity (tol=%g)" % tol)
    _p("%-24s %-6s %-12s %s" % ("file", "parity", "max_dev", "notes"))
    _p("-" * 72)
    for path in files:
        r = roundtrip_file(path, tol=tol, out_dir=out_dir)
        if r.get("error"):
            failures += 1
            _p("%-24s %-6s %-12s %s" %
                  (os.path.basename(path), "ERROR", "-", r["error"]))
            continue
        ok = r["ok"]
        failures += 0 if ok else 1
        notes = "" if ok else "%d diffs" % len(r["diffs"])
        _p("%-24s %-6s %-12.3g %s" %
              (os.path.basename(path), "PASS" if ok else "FAIL", r["max_dev"], notes))
        if verbose or not ok:
            for d in r["diffs"][:20]:
                _p("      " + d)
            if len(r["diffs"]) > 20:
                _p("      ... %d more" % (len(r["diffs"]) - 20))
    _p("-" * 72)
    _p("%d file(s), %d failure(s)" % (len(files), failures))
    return failures
