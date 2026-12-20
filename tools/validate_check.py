# -*- coding: utf-8 -*-
# Headless pre-export validation check (importer #4 / hipair #37).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (Fable 5).
#
# Two phases, run under FreeCAD's headless interpreter:
#
#   HIPAIR_EX=/path/to/hipair/ex freecadcmd tools/validate_check.py
#   freecadcmd tools/validate_check.py        # falls back to the baked-in set
#
# 1. PRISTINE: every ex/*.hip imports and validates CLEAN (no findings).
# 2. MUTATIONS: import a file, deliberately break the document one way at a
#    time (b-spline edge, deleted edge, moved endpoint, tilted part, tapered
#    extrusion, …), and assert the validator reports it — and that the
#    exporter refuses on errors / annotates warnings.

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import FreeCAD  # noqa: E402

from hipair.shared import examples  # noqa: E402
from hipair.importer import assembly; from hipair.exporter import exporter, validate  # noqa: E402


def _p(line):
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def _by_basename(files, name):
    for f in files:
        if os.path.basename(f) == name:
            return f
    raise SystemExit("needed %s for the mutation battery but it was not found "
                     "in the inputs (set HIPAIR_EX to the hipair ex/ dir)\n" % name)


def _import(path, tag):
    doc = FreeCAD.newDocument("vc_" + tag)
    assembly.build_assembly_from_file(path, doc=doc)
    return doc


class _Doc:
    """Convenience accessors into an imported document."""

    def __init__(self, doc):
        self.doc = doc
        self.root = validate.find_root(doc)
        self.containers = [doc.getObject(n) for n in self.root.HipairParts]
        self.solids = [[o for o in c.Group if "HipairSlices" in o.PropertiesList][0]
                       for c in self.containers]
        self.exts = [self.doc.getObject(self.solids[0].HipairSlices[0])][0]
        self.sketch = self.exts.Base


def _findings_have(findings, severity, substring):
    return any(f["severity"] == severity and substring in f["message"]
               for f in findings)


# ── the mutation battery ──────────────────────────────────────────────────────
# each entry: (name, mutate(d) -> None, expected severity, expected substring)

def _mut_bspline(d):
    import Part
    pts = [FreeCAD.Vector(0, 0, 0), FreeCAD.Vector(1, 1, 0), FreeCAD.Vector(2, 0, 0)]
    bs = Part.BSplineCurve()
    bs.interpolate(pts)
    d.sketch.addGeometry(bs, False)
    # #39: with curve sampling ON (default) a non-native curve is a WARNING (it is
    # sampled to line segments — see tools/curve_sampling_check.py); it remains an
    # ERROR only in STRICT mode, so this battery entry turns sampling off.
    for o in d.doc.Objects:
        if "HipairSampleCurves" in o.PropertiesList:
            o.HipairSampleCurves = False


def _mut_delete_edge(d):
    d.sketch.delGeometry(0)


def _mut_move_endpoint(d):
    # find a line/arc edge in ANY slice sketch (the first sketch can be a lone
    # full circle, which has no endpoints) and drag one endpoint off its partner
    for solid in d.solids:
        for n in solid.HipairSlices:
            sketch = d.doc.getObject(n).Base
            # FreeCAD 1.1 dropped SketchObject.movePoint; moveGeometry takes
            # the same (geoId, pointPos, vector) arguments (#71)
            move = getattr(sketch, "movePoint", None) or sketch.moveGeometry
            for i, g in enumerate(sketch.Geometry):
                if g.TypeId in ("Part::GeomLineSegment", "Part::GeomArcOfCircle"):
                    p = g.EndPoint
                    move(i, 2, FreeCAD.Vector(p.x + 0.05, p.y + 0.05, 0))
                    return
    raise RuntimeError("no line/arc edge to move")


def _mut_delete_gap(d):
    # delete one edge of a MULTI-edge loop (leaves a gap the #28 rebuild
    # re-chains around; the validator must report the loop as not closed)
    for solid in d.solids:
        for n in solid.HipairSlices:
            sketch = d.doc.getObject(n).Base
            kinds = [g.TypeId for g in sketch.Geometry]
            if len([k for k in kinds
                    if k in ("Part::GeomLineSegment",
                             "Part::GeomArcOfCircle")]) >= 2:
                for i, k in enumerate(kinds):
                    if k in ("Part::GeomLineSegment", "Part::GeomArcOfCircle"):
                        sketch.delGeometry(i)
                        return
    raise RuntimeError("no multi-edge loop to break")


def _mut_construction(d):
    d.sketch.toggleConstruction(0)


def _mut_tilt_part(d):
    c = d.containers[0]
    pl = c.Placement
    pl.Rotation = FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 10)
    c.Placement = pl


def _mut_zoffset_part(d):
    c = d.containers[0]
    pl = c.Placement
    pl.Base = FreeCAD.Vector(pl.Base.x, pl.Base.y, 2.0)
    c.Placement = pl


def _mut_origin_drift(d):
    # first part of geneva is a rotate part: shift its base off HipairOrigin
    c = d.containers[0]
    pl = c.Placement
    pl.Base = FreeCAD.Vector(pl.Base.x + 0.5, pl.Base.y, pl.Base.z)
    c.Placement = pl


def _mut_taper(d):
    d.exts.TaperAngle = 5.0


def _mut_dirmode(d):
    d.exts.DirMode = "Custom"


def _mut_not_solid(d):
    d.exts.Solid = False


def _mut_zero_length(d):
    d.exts.LengthFwd = 0.0


def _mut_move_sketch(d):
    pl = d.sketch.Placement
    pl.Base = FreeCAD.Vector(1.0, 0.0, pl.Base.z)
    d.sketch.Placement = pl


def _mut_remove_root(d):
    d.doc.removeObject(d.root.Name)


def _mut_foreign_object(d):
    box = d.doc.addObject("Part::Box", "intruder")
    d.containers[0].addObject(box)


def _mut_label_space(d):
    # #81: exported as Driver_Gear_3 (tools/roundtrip_check.py reads it back)
    d.containers[0].Label = "Driver Gear 3"


_MUTATIONS = [
    ("b-spline edge (strict)", _mut_bspline,      "error",   "line segments and circular arcs only"),
    # deleting the ONLY edge leaves an empty sketch — not rebuildable (#28's
    # bookkeeping rebuild deliberately skips empty sketches), so the
    # count-based stale error still fires:
    ("deleted edge",         _mut_delete_edge,    "error",   "stale"),
    # deleting one edge of a MULTI-edge loop IS rebuildable — the #28 rebuild
    # re-chains the remainder and the validator reports the true geometric
    # problem (the gap where the edge was), not a bookkeeping complaint:
    ("deleted edge (gap)",   _mut_delete_gap,     "error",   "not closed"),
    ("moved endpoint",       _mut_move_endpoint,  "error",   "not closed"),
    ("construction geometry", _mut_construction,  "error",   "construction geometry"),
    ("tilted part",          _mut_tilt_part,      "error",   "non-z axis"),
    ("part z-offset",        _mut_zoffset_part,   "error",   "offset in z"),
    ("origin drift",         _mut_origin_drift,   "error",   "drifted off its DOF origin"),
    ("tapered extrusion",    _mut_taper,          "error",   "tapered"),
    ("DirMode changed",      _mut_dirmode,        "error",   "DirMode"),
    ("non-solid extrusion",  _mut_not_solid,      "error",   "not Solid"),
    ("zero-length extrusion", _mut_zero_length,   "warning", "length is 0"),
    ("moved sketch plane",   _mut_move_sketch,    "error",   "moved in x/y"),
    ("root object deleted",  _mut_remove_root,    "error",   "no HipairModel root"),
    ("foreign object",       _mut_foreign_object, "warning", "will NOT be exported"),
    ("label with spaces",    _mut_label_space,    "warning", "not a single hipair token"),
]


def _mut_offaxis(d):
    # a translate part shifted PERPENDICULAR to its axis (needs a translate part)
    for c, s in zip(d.containers, d.solids):
        if s.HipairMotion != "rotate":
            a = s.HipairAxis
            pl = c.Placement
            pl.Base = FreeCAD.Vector(pl.Base.x - a.y * 0.3,
                                     pl.Base.y + a.x * 0.3, pl.Base.z)
            c.Placement = pl
            return
    raise RuntimeError("no translate part in this file")


def main():
    files = examples.collect_files(sys.argv[1:])
    if not files:
        sys.stderr.write("no .hip inputs: pass files/dirs or set HIPAIR_EX\n")
        sys.exit(2)
    failures = 0

    _p("phase 1: pristine imports validate clean")
    for path in files:
        doc = _import(path, "clean")
        findings = validate.validate_document(doc)
        FreeCAD.closeDocument(doc.Name)
        ok = not findings
        failures += 0 if ok else 1
        _p("  %-24s %s" % (os.path.basename(path),
                           "OK" if ok else "FAIL: %d finding(s)" % len(findings)))
        if not ok:
            for f in findings[:10]:
                _p("      [%s] %s: %s" % (f["severity"], f["where"], f["message"]))

    _p("")
    _p("phase 2: mutations are detected (geneva.hip)")
    target = _by_basename(files, "geneva.hip")
    for name, mutate, severity, substring in _MUTATIONS:
        doc = _import(target, "mut")
        try:
            d = _Doc(doc)
            mutate(d)
            doc.recompute()
            findings = validate.validate_document(doc)
            ok = _findings_have(findings, severity, substring)
            # errors must also make the exporter refuse; warnings must annotate
            if ok and severity == "error":
                try:
                    exporter.export_text(doc)
                    ok, note = False, "exporter did NOT refuse"
                except exporter.ExportError:
                    note = "exporter refused"
            elif ok:
                text = exporter.export_text(doc)
                ok = "# VALIDATION WARNING" in text
                note = "warning annotated" if ok else "warning NOT annotated"
            else:
                note = "expected %s '%s' not reported: %s" % (
                    severity, substring,
                    ["[%s] %s" % (f["severity"], f["message"]) for f in findings][:4])
        except Exception as e:
            ok, note = False, "exception: %s: %s" % (type(e).__name__, e)
        finally:
            FreeCAD.closeDocument(doc.Name)
        failures += 0 if ok else 1
        _p("  %-24s %s (%s)" % (name, "OK" if ok else "FAIL", note))

    _p("")
    _p("phase 2b: off-axis translate part (doublerack.hip)")
    doc = _import(_by_basename(files, "doublerack.hip"), "mut")
    try:
        d = _Doc(doc)
        _mut_offaxis(d)
        doc.recompute()
        findings = validate.validate_document(doc)
        ok = _findings_have(findings, "error", "off its DOF axis")
        note = "" if ok else str([f["message"] for f in findings][:4])
    except Exception as e:
        ok, note = False, "exception: %s: %s" % (type(e).__name__, e)
    finally:
        FreeCAD.closeDocument(doc.Name)
    failures += 0 if ok else 1
    _p("  %-24s %s %s" % ("off-axis translate", "OK" if ok else "FAIL", note))

    _p("")
    _p("%d failure(s)" % failures)
    sys.exit(1 if failures else 0)


main()
