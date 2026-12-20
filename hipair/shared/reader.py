# -*- coding: utf-8 -*-
# FreeCAD -> hipair importer: hipair-file reader / stats.
# (c) 2025 Brad Eric Hollister.  LGPL-2.1-or-later.
#
# Pure-Python, no FreeCAD dependency, so it can be unit-tested standalone and
# reused by the FreeCAD dialog.  This parses the *structure* of a hipair input
# file (the format written by the exporter and consumed by the C++/py_v2/js_v2
# implementations) far enough to report statistics -- it does NOT build geometry
# yet (that is a later issue).
#
# hipair input format (see js_v2/shared/system.js in the hipair repo):
#   header : type version nparts npairs nlinkages nfpairs
#   part   : name nslices  r g b a  p0..p6  <nslices slices>
#            p0 = motion code (3 rotate; 1/5 translate x; 2 translate y; 4 angled)
#     slice: nboundaries lb ub  <nboundaries boundaries>
#     bound: ngroups <ngroups sgroups>
#     sgroup: nseg <nseg features> noff <noff offsets>
#     feature: idx circle t.x t.y h.x h.y in  [o.x o.y r sa ea] (bracket if circle)
#   pairs  : npairs * (ia ib acc)
#   motions: nmotions * (time nm <nm * (part_index velocity)>)
#            then c0[nparts], 2 floats, bbox[4] (xmin xmax ymin ymax), 1 float
#
# Tracking: hipair issue #31 (importer) / the "basic UI" issue.

import math
import re

_TOKEN_RE = re.compile(r"#[^\n]*|([^\s#]+)")   # '#' starts a line comment


class _Reader:
    """istream>>-style token cursor over hipair text ('#' = line comment)."""

    def __init__(self, text):
        self.toks = [m.group(1) for m in _TOKEN_RE.finditer(text) if m.group(1) is not None]
        self.i = 0

    def eof(self):
        return self.i >= len(self.toks)

    def rint(self):
        if self.i >= len(self.toks):
            raise _ParseError("unexpected end of file (expected an integer)")
        t = self.toks[self.i]; self.i += 1
        return int(float(t))                       # tolerate "3" and "3.0"

    def rfloat(self):
        if self.i >= len(self.toks):
            raise _ParseError("unexpected end of file (expected a number)")
        t = self.toks[self.i]; self.i += 1
        return float(t)

    def rstr(self):
        if self.i >= len(self.toks):
            raise _ParseError("unexpected end of file (expected a name)")
        t = self.toks[self.i]; self.i += 1
        return t


class _ParseError(Exception):
    pass


def _motion_kind(code):
    return {
        3.0: "rotation",
        1.0: "translation (x-axis)",
        5.0: "translation (x-axis)",
        2.0: "translation (y-axis)",
        4.0: "translation (angled)",
    }.get(float(code), "translation (code %g)" % code)


def _read_feature(rd):
    rd.rint()                        # index
    circle = rd.rint()
    rd.rfloat(); rd.rfloat()         # t
    rd.rfloat(); rd.rfloat()         # h
    rd.rint()                        # in/out
    if circle:
        rd.rfloat(); rd.rfloat()     # o
        rd.rfloat()                  # r
        rd.rfloat(); rd.rfloat()     # sa, ea
        return "arc"
    return "line"


def _read_part(rd):
    part = {"name": rd.rstr()}
    nslices = rd.rint()
    rd.rint(); rd.rint(); rd.rint(); rd.rint()     # r g b a
    pars = [rd.rfloat() for _ in range(7)]
    part["motion"] = _motion_kind(pars[0])
    part["origin"] = (pars[1], pars[2])
    part["slices"] = nslices
    nbound = nseg = narc = nline = 0
    for _ in range(nslices):
        nb = rd.rint()
        rd.rfloat(); rd.rfloat()                    # lb, ub
        nbound += nb
        for _ in range(nb):
            ngroups = rd.rint()
            for _ in range(ngroups):
                ns = rd.rint()
                for _ in range(ns):
                    kind = _read_feature(rd)
                    nseg += 1
                    if kind == "arc":
                        narc += 1
                    else:
                        nline += 1
                noff = rd.rint()
                for _ in range(noff):
                    rd.rfloat()
    part["boundaries"] = nbound
    part["segments"] = nseg
    part["arcs"] = narc
    part["lines"] = nline
    return part


def parse_stats(text):
    """Parse hipair `text` and return a stats dict.

    On a structural parse error partway through, returns what was gathered so
    far plus an "error" key -- the file-level counts are always reported.
    """
    stats = {
        "chars": len(text),
        "lines": text.count("\n") + (1 if text and not text.endswith("\n") else 0),
        "nonblank_lines": sum(1 for ln in text.splitlines() if ln.strip()),
        "tokens": None,
        "parts": [],
        "motions": [],
    }
    rd = _Reader(text)
    stats["tokens"] = len(rd.toks)
    try:
        stats["type"] = rd.rint()
        stats["version"] = rd.rint()
        nparts = rd.rint()
        npairs = rd.rint()
        stats["nlinkages"] = rd.rint()
        stats["nfpairs"] = rd.rint()
        stats["nparts"] = nparts
        stats["npairs"] = npairs

        for _ in range(nparts):
            stats["parts"].append(_read_part(rd))

        pairs = []
        for _ in range(npairs):
            ia = rd.rint(); ib = rd.rint(); acc = rd.rfloat()
            pairs.append((ia, ib, acc))
        stats["pairs"] = pairs

        # motions / animation
        nmotions = rd.rint()
        for _ in range(nmotions):
            time = rd.rfloat()
            nm = rd.rint()
            elts = []
            for _ in range(nm):
                aj = rd.rint(); vj = rd.rfloat()
                elts.append((aj, vj))
            stats["motions"].append({"time": time, "elts": elts})
        stats["c0"] = [rd.rfloat() for _ in range(nparts)]
        rd.rfloat(); rd.rfloat()
        stats["bbox"] = [rd.rfloat() for _ in range(4)]   # xmin xmax ymin ymax
    except (_ParseError, ValueError, IndexError) as e:
        stats["error"] = str(e)
    return stats


def format_stats(stats):
    """Human-readable multi-line summary of a parse_stats() dict."""
    L = []
    L.append("hipair file statistics")
    L.append("=" * 40)
    L.append("lines            : %d (%d non-blank)" % (stats["lines"], stats["nonblank_lines"]))
    L.append("tokens           : %s" % stats["tokens"])
    if "type" in stats:
        L.append("format type/ver  : %d / %d" % (stats["type"], stats["version"]))
    if "nparts" in stats:
        L.append("parts            : %d" % stats["nparts"])
        L.append("pairs            : %d" % stats["npairs"])
        L.append("linkages/fpairs  : %d / %d" % (stats["nlinkages"], stats["nfpairs"]))
    if stats["parts"]:
        L.append("")
        L.append("Parts")
        L.append("-" * 40)
        for i, p in enumerate(stats["parts"]):
            L.append("  [%d] %s" % (i, p["name"]))
            L.append("        motion=%s  slices=%d  boundaries=%d" %
                     (p["motion"], p["slices"], p["boundaries"]))
            L.append("        segments=%d (lines=%d, arcs=%d)" %
                     (p["segments"], p["lines"], p["arcs"]))
    if "pairs" in stats and stats["pairs"]:
        L.append("")
        L.append("Contact pairs")
        L.append("-" * 40)
        for (ia, ib, acc) in stats["pairs"]:
            L.append("  parts %d <-> %d   (accuracy %g)" % (ia, ib, acc))
    L.append("")
    L.append("Animation")
    L.append("-" * 40)
    if stats["motions"]:
        L.append("  motions          : %d" % len(stats["motions"]))
        for j, m in enumerate(stats["motions"]):
            drive = ", ".join("part %d @ v=%g" % (a, v) for (a, v) in m["elts"])
            L.append("  [%d] time=%g   %s" % (j, m["time"], drive or "(no driven parts)"))
    else:
        L.append("  (no motion/animation records found)")
    if "bbox" in stats:
        b = stats["bbox"]
        L.append("")
        L.append("bounding box     : x[%g, %g]  y[%g, %g]" % (b[0], b[1], b[2], b[3]))
    if "error" in stats:
        L.append("")
        L.append("!! parse stopped early: %s" % stats["error"])
        L.append("   (file-level counts above are still valid)")
    return "\n".join(L)


def stats_for_file(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return parse_stats(f.read())


# ── geometry model (for assembly construction) ────────────────────────────────
#
# parse_model() returns the actual geometry (not just counts), mirroring the
# js_v2 system.js/cs.js reconstruction so a FreeCAD builder can rebuild the parts:
#
#   model = {type, version, nlinkages, nfpairs, parts:[part...], pairs,
#            motions?, c0?, float2?, bbox?, tail?}
#   part  = {name, color:(r,g,b), rgba:(r,g,b,a) raw ints, pars:[7 raw floats],
#            motion:'rotate'|'translate', origin:(x,y), axis:(cx,cy),
#            slices:[slice...]}
#   slice = {lb, ub, loops:[loop...]}          # extrude each loop's face lb->ub
#   loop  = [edge...]                            # a closed boundary (see below)
#   edge  = {kind:'line', p0, p1, idx, in_}
#         | {kind:'arc',  p0, p1, center, radius, idx, in_}  # CCW arc p0 -> p1
#
# float2 is the two floats between c0 and the bbox, tail the tokens after the
# bbox — kept verbatim (as floats) so the round-trip exporter (#3) can reproduce
# the full file; idx / in_ likewise ride along for the exporter, they do not
# affect the built shape.
#
# Geometry model notes (validated against all ex/*.hip — every loop's vertices
# have degree 2, i.e. each is a closed wire):
#  * `loops[0]` is the OUTER boundary of the slice; `loops[1:]` are HOLES.
#  * Edges are UNORDERED and UNDIRECTED — build the wire with Part.sortEdges /
#    Part.Wire, which chains edges by matching endpoints. (The raw file order is a
#    closed chain only for outer boundaries; holes are stored reversed, and offset
#    groups interleave sub-loops — but the SET of edges is always a valid closed
#    loop, so endpoint-matching assembly is order-independent and robust.)
#  * An arc is the CCW arc from p0 (=t) to p1 (=h) about `center` (the file encodes
#    the intended arc via the t/h order; verified vs Feature.discretize) — the in_
#    flag and sa/ea are not needed for the shape.
#  * Each feature's points are rotated by `th` on read (Angle(pars[3]) for a
#    translate part, identity for a rotate part), then an "sgroup" is replicated
#    at each offset u (rotate part: rotate by u about the origin; translate part:
#    translate by u along the part's axis) — mirroring shift_feature.


def _rot(c, s, x, y):
    return (c * x - s * y, s * x + c * y)


def _read_feature_geo(rd, thc, ths):
    idx = rd.rint()                              # feature index (kept for round-trip)
    circle = rd.rint()
    tx, ty = rd.rfloat(), rd.rfloat()
    hx, hy = rd.rfloat(), rd.rfloat()
    in_ = rd.rint() == 1
    tx, ty = _rot(thc, ths, tx, ty)
    hx, hy = _rot(thc, ths, hx, hy)
    f = {"idx": idx, "circle": bool(circle), "in_": in_, "t": (tx, ty), "h": (hx, hy)}
    if circle:
        ox, oy = rd.rfloat(), rd.rfloat()
        f["r"] = rd.rfloat()
        rd.rfloat(); rd.rfloat()                 # sa, ea (recomputable from t/h/o)
        f["o"] = _rot(thc, ths, ox, oy)
    return f


def _shift_feature(f, u, rot, tc, ts):
    """Mirror system.js shift_feature (Feature.move): u==0 → unchanged; rotate
    part → rotate by u about origin; translate part → translate by u along axis."""
    if u == 0.0:
        ac, as_, dx, dy = 1.0, 0.0, 0.0, 0.0
    elif rot:
        ac, as_, dx, dy = math.cos(u), math.sin(u), 0.0, 0.0
    else:
        ac, as_, dx, dy = 1.0, 0.0, u * tc, u * ts

    def mv(p):
        x, y = _rot(ac, as_, p[0], p[1])
        return (x + dx, y + dy)

    g = {"idx": f["idx"], "circle": f["circle"], "in_": f["in_"],
         "t": mv(f["t"]), "h": mv(f["h"])}
    if f["circle"]:
        g["o"] = mv(f["o"])
        g["r"] = f["r"]
    return g


def _edge(f):
    # Edge geometry plus the non-geometric per-feature attributes (idx, in_) the
    # round-trip exporter must reproduce. Direction/order don't matter for the
    # shape — the builder assembles the wire via Part.sortEdges. An arc is the CCW
    # arc from t to h (the file encodes the intended arc by the t/h ordering;
    # verified against Feature.discretize), so sa / ea are not needed.
    if not f["circle"]:
        return {"kind": "line", "p0": f["t"], "p1": f["h"],
                "idx": f["idx"], "in_": f["in_"]}
    return {"kind": "arc", "p0": f["t"], "p1": f["h"], "center": f["o"],
            "radius": f["r"], "idx": f["idx"], "in_": f["in_"]}


def _read_boundary_geo(rd, thc, ths, rot, tc, ts):
    ngroups = rd.rint()
    loop = []
    for _ in range(ngroups):
        nseg = rd.rint()
        segs = [_read_feature_geo(rd, thc, ths) for _ in range(nseg)]
        noff = rd.rint()
        offs = [rd.rfloat() for _ in range(noff)]
        for u in offs:
            for f in segs:
                loop.append(_edge(_shift_feature(f, u, rot, tc, ts)))
    return loop


def _read_slice_geo(rd, thc, ths, rot, tc, ts):
    nb = rd.rint()
    lb, ub = rd.rfloat(), rd.rfloat()
    loops = [_read_boundary_geo(rd, thc, ths, rot, tc, ts) for _ in range(nb)]
    return {"lb": lb, "ub": ub, "loops": loops}


def _read_part_geo(rd):
    name = rd.rstr()
    nslices = rd.rint()
    dc = [rd.rint(), rd.rint(), rd.rint(), rd.rint()]
    color = tuple(dc[i] / 255.0 for i in range(3))
    pars = [rd.rfloat() for _ in range(7)]
    rot = pars[0] == 3.0
    ox, oy = pars[1], pars[2]
    tc, ts = 1.0, 0.0
    if not rot:
        if pars[0] in (1.0, 5.0):
            tc, ts = 1.0, 0.0
        elif pars[0] == 2.0:
            tc, ts = 0.0, 1.0
        elif pars[0] == 4.0:
            tc, ts = math.cos(pars[6]), math.sin(pars[6])
        # remove the along-axis component of the origin (sequential update, exactly
        # matching system.js: the 2nd line uses the already-updated ox).
        ox = ox - (tc * ox + ts * oy) * tc
        oy = oy - (tc * ox + ts * oy) * ts
    thc, ths = (1.0, 0.0) if rot else (math.cos(pars[3]), math.sin(pars[3]))
    slices = [_read_slice_geo(rd, thc, ths, rot, tc, ts) for _ in range(nslices)]
    return {"name": name, "color": color, "rgba": tuple(dc), "pars": pars,
            "motion": "rotate" if rot else "translate",
            "origin": (ox, oy), "axis": (tc, ts), "slices": slices}


def parse_model(text):
    """Full geometry model of a hipair file (see module notes above)."""
    rd = _Reader(text)
    model = {"type": rd.rint(), "version": rd.rint()}
    nparts = rd.rint()
    npairs = rd.rint()
    model["nlinkages"] = rd.rint()
    model["nfpairs"] = rd.rint()
    model["parts"] = [_read_part_geo(rd) for _ in range(nparts)]
    model["pairs"] = [(rd.rint(), rd.rint(), rd.rfloat()) for _ in range(npairs)]
    try:                                         # motions / bbox are optional trailing data
        nm = rd.rint()
        motions = []
        for _ in range(nm):
            t = rd.rfloat()
            elts = [(rd.rint(), rd.rfloat()) for _ in range(rd.rint())]
            motions.append({"time": t, "elts": elts})
        model["motions"] = motions
        model["c0"] = [rd.rfloat() for _ in range(nparts)]
        model["float2"] = [rd.rfloat(), rd.rfloat()]
        model["bbox"] = [rd.rfloat() for _ in range(4)]
        tail = []                                # e.g. the trailing "1" after the bbox
        while not rd.eof():
            tail.append(rd.rfloat())
        model["tail"] = tail
    except (_ParseError, ValueError, IndexError):
        pass
    return model


def model_for_file(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return parse_model(f.read())


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        sys.stderr.write("usage: python3 reader.py <hipair-file> [...]\n")
        sys.exit(2)
    for path in sys.argv[1:]:
        print("### %s" % path)
        print(format_stats(stats_for_file(path)))
        print()
