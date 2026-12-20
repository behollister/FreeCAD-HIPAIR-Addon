# SPDX-License-Identifier: LGPL-2.1-or-later
# A Python port of HIPAIR's system.h / system.C.
# The original algorithm and its C++ implementation are by Elisha Sacks and
# Leo Joskowicz (https://www.cs.purdue.edu/archives/2008/eps/hipair.html).
# Port (c) 2026 Brad Eric Hollister. Released under the LGPL-2.1-or-later with
# Elisha Sacks's permission (2026-12-15).

"""
system.py — direct port of system.h / system.C (geometry core)

Parts, Slices, the exact configuration-space computation (Part.cspace ->
cspace_slice -> boundary_contacts + form_curves + arrange + form_regions,
with no sampling), region set operations (intersection / complement),
the System parser, and the event-driven trajectory simulation used by the
viewers.

The 3D extrusion / VTK output and the sampled/sliced-cspace helpers in
system.C are display-format utilities, not c-space geometry, and are
omitted.  glRegion is reduced to the 2D data the viewers need
(triangulated fill + boundary loops).

C++ istream parsing is replaced by a whitespace tokenizer (Reader);
out-parameters become return values where noted.
"""

import math

from .point import Point, Angle
from .cs import (Feature, fillet, boundary_contacts, form_curves,
                 form_curves_bbox, EPSILON, BIGNUMBER, M_PI)
from .arrange import Segment, arrange
from .region import Region
from .mtriangulate import triangulate

MINAREA = 1e-10                                    # system.h:8


# ── token reader (replaces istream >>) ────────────────────────────────────────

class Reader:
    """
    Mirrors istream extraction, including its EOF semantics: a C++ stream
    read past end-of-input fails silently (since C++11 the target is set to
    0; the program carries on).  Some example files (ex/orig/*) end one
    token short of the trailing dummy, so raising here would diverge.
    """

    def __init__(self, text):
        self.toks = text.split()
        self.i = 0

    def rint(self):
        if self.i >= len(self.toks):
            return 0
        v = int(self.toks[self.i]); self.i += 1; return v

    def rfloat(self):
        if self.i >= len(self.toks):
            return 0.0
        v = float(self.toks[self.i]); self.i += 1; return v

    def rstr(self):
        if self.i >= len(self.toks):
            return ''
        v = self.toks[self.i]; self.i += 1; return v

    def rpoint(self):
        x = self.rfloat(); y = self.rfloat(); return Point(x, y)


# ── glRegion (2D reduction of system.C:3) ─────────────────────────────────────

class glRegion:
    """
    2D render data for a profile: triangulated fill + the boundary loops.
    (The C++ glRegion also builds 3D extrusion buffers; not needed here.)
    """
    __slots__ = ('boundary', 'triangles', 'nvb')

    def __init__(self, profile, z1=0.0, z2=0.0):
        self.boundary = profile
        self.triangles = []
        triangulate(profile, self.triangles)
        self.nvb = [0]
        for loop in profile:
            self.nvb.append(self.nvb[-1] + len(loop))


# ── Slice (system.h:29) ───────────────────────────────────────────────────────

class Slice:
    __slots__ = ('lb', 'ub', 'boundaries')

    def __init__(self, lb, ub):
        self.lb = lb
        self.ub = ub
        self.boundaries = []                       # list[Boundary] (Boundary = list[Feature])


# ── Part (system.h:44) ────────────────────────────────────────────────────────

class Part:
    def __init__(self, rot=False):
        self.name = ''
        self.color = [0.0, 0.0, 0.0]
        self.rot = rot
        self.o = Point()
        self.t = Angle(1.0, 0.0)
        self.slices = []
        self.x = 0.0
        self.v = 0.0
        self.profiles = []
        self.regions = []                          # glRegions
        self.traversed = False

    # -- configuration-space bbox (system.C:91-187) --------------------------
    def cspace(self, b, acc, bbox, ibbox=None, usebbox=False):
        """cspace() system.C:63 — exact c-space Regions for the pair (self, b)."""
        if usebbox:
            for i in range(4):
                bbox[i] = ibbox[i]
        else:
            self.form_bbox(b, bbox, ibbox)
        rlist = []
        for sa in self.slices:
            for sb in b.slices:
                if sa.lb < sb.ub and sa.ub > sb.lb:
                    reg = self.cspace_slice(sa.boundaries, sb.boundaries, b, acc, bbox)
                    if reg is not None:
                        rlist.append(reg)
        if not rlist:
            return None
        if len(rlist) == 1:
            return rlist[0]
        return intersection(rlist, bbox)

    def form_bbox(self, b, bbox, ibbox):
        """form_bbox() system.C:91."""
        if self.rot and b.rot:
            bbox[0] = bbox[2] = -M_PI
            bbox[1] = bbox[3] = M_PI
        elif self.rot:
            self.form_bbox_rt(b, bbox)
        else:
            self.form_bbox_tt(b, bbox)
        if ibbox:
            bbox[0] = max(bbox[0], ibbox[0])
            bbox[1] = min(bbox[1], ibbox[1])
            bbox[2] = max(bbox[2], ibbox[2])
            bbox[3] = min(bbox[3], ibbox[3])

    def form_bbox_rt(self, b, bbox):
        """form_bbox_rt() system.C:109."""
        bbox[0] = -M_PI
        bbox[1] = M_PI
        d = self.rot_radius()
        lbb, ubb = b.x_range()
        w = 0.1 * (2.0 * d - lbb + ubb)
        bbox[2] = -d - ubb - w
        bbox[3] = d - lbb + w

    def form_bbox_tt(self, b, bbox):
        """form_bbox_tt() system.C:120."""
        albx, aubx = self.x_range()
        alby, auby = self.y_range()
        blbx, bubx = b.x_range()
        blby, buby = b.y_range()
        wx = 0.1 * (bubx - albx - blbx + aubx)
        wy = 0.1 * (auby - blby - alby + buby)
        bbox[0] = blbx - aubx - wx
        bbox[1] = bubx - albx + wx
        bbox[2] = alby - buby - wy
        bbox[3] = auby - blby + wy

    def rot_radius(self):
        """rot_radius() system.C:135."""
        d = 0.0
        for sl in self.slices:
            for boundary in sl.boundaries:
                for f in boundary:
                    d = max(d, f.t.norm())
                    if f.circle:
                        d = max(d, f.o.norm() + f.r)
        return d

    def x_range(self):
        """x_range() system.C:149.  Returns (lb, ub)."""
        lb = 1e10
        ub = -1e10
        for sl in self.slices:
            for boundary in sl.boundaries:
                for f in boundary:
                    xt = f.t.x
                    lb = min(lb, xt)
                    ub = max(ub, xt)
                    if f.circle:
                        lb = min(lb, f.o.x - f.r)
                        ub = max(ub, f.o.x + f.r)
        return lb, ub

    def y_range(self):
        """y_range() system.C:169.  Returns (lb, ub)."""
        lb = 1e10
        ub = -1e10
        for sl in self.slices:
            for boundary in sl.boundaries:
                for f in boundary:
                    yt = f.t.y
                    lb = min(lb, yt)
                    ub = max(ub, yt)
                    if f.circle:
                        lb = min(lb, f.o.y - f.r)
                        ub = max(ub, f.o.y + f.r)
        return lb, ub

    # -- exact c-space per slice pair (system.C:189-253) ---------------------
    def cspace_slice(self, ba, bb, b, acc, bbox):
        """cspace_slice() system.C:189."""
        regions = []
        oab = b.o - self.o
        for i in range(len(ba)):
            for j in range(len(bb)):
                if i == 0 or j == 0:
                    if not ba[i] or not bb[j]:
                        continue
                    contacts = []
                    boundary_contacts(ba[i], self.rot, bb[j], b.rot, oab, contacts)
                    curves = []
                    form_curves(self.rot, b.rot, contacts, acc, bbox, curves)
                    arr = arrange(curves)
                    self.form_regions(arr, b, ba[i], i == 0, bb[j], j == 0, acc, regions)
        if not regions:
            return None
        return regions

    def form_regions(self, arr, b, ba, aout, bb, bout, acc, regions):
        """form_regions() system.C:217."""
        f = None
        flag = False
        for i in range(1, len(arr.faces)):
            f = arr.faces[i]
            if f.in_:
                region = Region()
                f.discretize(acc, region.boundary, EPSILON)
                flag = len(region.boundary[0]) >= 3 and region.area() > MINAREA
                if flag:
                    p = region.interior_point()
                    flag = not self.overlap(b, p.x, p.y, ba, aout, bb, bout)
                if flag:
                    regions.append(region)
                    break
        if not flag:
            return
        arr.set_crossing_numbers(f, 0)
        for i in range(1, len(arr.faces)):
            g = arr.faces[i]
            if g is not f and g.cn == 0 and g.in_:
                region = Region()
                g.discretize(acc, region.boundary, EPSILON)
                regions.append(region)

    def overlap(self, b, u, v, ba, aout, bb, bout):
        """Part::overlap() system.C:254."""
        th = Angle(u) if self.rot else Angle(0.0)
        thb = Angle(v) if b.rot else Angle(0.0)
        d = Point(0.0, 0.0) if self.rot else Point(u, 0.0)
        if b.rot:
            db = b.o - self.o
        else:
            db = Point(v, 0.0) if self.rot else Point(0.0, v)
        mba = move_boundary(ba, th, d)
        mbb = move_boundary(bb, thb, db)
        res = overlap(mba, mbb)
        if not res:
            if aout and bout:
                res = contains(mbb, mba[0].t)
                if not res:
                    res = contains(mba, mbb[0].t)
            elif aout and not bout:
                res = not contains(mbb, mba[0].t)
            else:
                res = not contains(mba, mbb[0].t)
        return res

    # -- parsing (system.C:385-457) ------------------------------------------
    def read(self, rd):
        """Part::read() system.C:385."""
        self.name = rd.rstr()
        nslices = rd.rint()
        dc = [rd.rint() for _ in range(4)]
        for i in range(3):
            self.color[i] = dc[i] / 255.0
        pars = [rd.rfloat() for _ in range(7)]
        self.rot = pars[0] == 3.0
        self.o = Point(pars[1], pars[2])
        if not self.rot:
            if pars[0] == 1.0 or pars[0] == 5.0:
                self.t = Angle(1.0, 0.0)
            elif pars[0] == 2.0:
                self.t = Angle(0.0, 1.0)
            elif pars[0] == 4.0:
                self.t = Angle(pars[6])
            # remove the along-t component of o (sequential, matching C++)
            self.o.x -= (self.t.c * self.o.x + self.t.s * self.o.y) * self.t.c
            self.o.y -= (self.t.c * self.o.x + self.t.s * self.o.y) * self.t.s
        th = Angle(0.0) if self.rot else Angle(pars[3])
        for _ in range(nslices):
            self.slices.append(self.read_slice(rd, th))

    def read_slice(self, rd, th):
        """read_slice() system.C:414."""
        nboundaries = rd.rint()
        lb = rd.rfloat()
        ub = rd.rfloat()
        slice_ = Slice(lb, ub)
        for i in range(nboundaries):
            slice_.boundaries.append(self.read_boundary(rd, th, i == 0))
        return slice_

    def read_boundary(self, rd, th, flag):
        """read_boundary() system.C:425."""
        segments = []
        ngroups = rd.rint()
        for _ in range(ngroups):
            sgroup = []
            self.read_sgroup(rd, th, sgroup)
            segments.extend(sgroup)
        if not flag:
            segments.reverse()
        return fillet(segments)

    def read_sgroup(self, rd, th, sgroup):
        """read_sgroup() system.C:442."""
        nsegments = rd.rint()
        segments = [read_feature(rd, th) for _ in range(nsegments)]
        noffsets = rd.rint()
        offsets = [rd.rfloat() for _ in range(noffsets)]
        for off in offsets:
            for seg in segments:
                sgroup.append(self.shift_feature(seg, off))

    def shift_feature(self, f, u):
        """shift_feature() system.C:459."""
        if u == 0.0:
            return f
        if self.rot:
            return f.move(u, 0.0, 0.0)
        return f.move(0.0, u * self.t.c, u * self.t.s)

    # -- rigid transforms (system.C:471-512) ---------------------------------
    def move(self, a, d):
        """Part::move() system.C:471."""
        res = Part()
        res.name = self.name
        res.color = list(self.color)
        res.rot = self.rot
        res.o = self.o
        res.t = self.t
        for sl in self.slices:
            s = Slice(sl.lb, sl.ub)
            res.slices.append(s)
            for boundary in sl.boundaries:
                s.boundaries.append([f.move(a, d) for f in boundary])
        return res

    def offset(self, d):
        """Part::offset() system.C:496."""
        from .cs import offset_boundary
        p = Part()
        p.name = self.name
        p.color = list(self.color)
        p.rot = self.rot
        p.o = self.o
        p.t = self.t
        for sl in self.slices:
            slice_ = Slice(sl.lb, sl.ub)
            p.slices.append(slice_)
            for boundary in sl.boundaries:
                slice_.boundaries.append(offset_boundary(boundary, d))
        return p

    def wrap(self):
        """Part::wrap() system.C:514."""
        if not self.rot:
            return False
        if self.v > 0.0 and abs(self.x - M_PI) < EPSILON:
            self.x = -M_PI
            return True
        if self.v < 0.0 and abs(self.x + M_PI) < EPSILON:
            self.x = M_PI
            return True
        return False

    def config(self, mp):
        """Part::config() system.C:529.  Returns [c0, c1, c2]."""
        if self.rot:
            return [self.o.x, self.o.y, mp]
        return [self.t.c * mp + self.o.x, self.t.s * mp + self.o.y, 0.0]

    # -- display profiles (system.C:543-563) ---------------------------------
    def form_profiles(self, acc, z):
        """form_profiles() system.C:543."""
        for sl in self.slices:
            z[0] = min(z[0], sl.lb)
            z[1] = max(z[1], sl.ub)
            profile = []
            self.profiles.append(profile)
            for boundary in sl.boundaries:
                points = []
                profile.append(points)
                for f in boundary:
                    f.discretize(acc, points)

    def triangulate(self):
        """Part::triangulate() system.C:560."""
        for i in range(len(self.profiles)):
            self.regions.append(glRegion(self.profiles[i],
                                         self.slices[i].lb, self.slices[i].ub))


# ── boundary free functions (system.C:285-313) ────────────────────────────────

def move_boundary(b, a, d):
    """move(Boundary*, Angle, Point) system.C:285."""
    return [f.move(a, d) for f in b]


def overlap(b1, b2):
    """overlap(Boundary*, Boundary*) system.C:295."""
    for f1 in b1:
        for f2 in b2:
            if f1.intersects(f2):
                return True
    return False


def contains(boundary, p):
    """contains(Boundary, Point) system.C:304."""
    p = Point(p.x, p.y)
    for f in boundary:
        if f.t.x == p.x or f.h.x == p.x:
            p.x += EPSILON
    in_ = False
    for f in boundary:
        if f.above(p):
            in_ = not in_
    return in_


def read_feature(rd, th):
    """read_feature() system.C:972."""
    rd.rint()                                       # index
    circle = rd.rint()
    t = rd.rpoint()
    h = rd.rpoint()
    in_ = rd.rint() == 1
    if not circle:
        return Feature(th * t, th * h, in_)
    o = rd.rpoint()
    r = rd.rfloat()
    rd.rfloat()                                     # sa
    rd.rfloat()                                     # ea
    return Feature(th * t, th * h, th * o, r, in_)


# ── region set operations (system.C:986-1098) ─────────────────────────────────

def intersection(rlist, bbox):
    """intersection() system.C:986 — boolean AND of region sets via arrangement."""
    n = len(rlist)
    for r in rlist:
        if r is None:
            return None
    segments = []
    for ri in rlist:
        for region in ri:
            region_segments(region, bbox, segments)
    brot = bbox[2] == -M_PI and bbox[3] == M_PI
    form_curves_bbox(brot, bbox, segments)
    arr = arrange(segments)
    f0 = None
    p0 = None
    for i in range(1, len(arr.faces)):
        fi = arr.faces[i]
        ri = Region()
        fi.traverse(ri.boundary)
        if len(ri.boundary[0]) >= 3 and ri.area() > MINAREA:
            f0 = fi
            p0 = ri.interior_point()
            break
    if f0 is None:
        return None
    cn0 = 0
    for ri in rlist:
        for region in ri:
            if region.contains(p0):
                cn0 += 1
                break
    arr.set_crossing_numbers(f0, cn0)
    regions = []
    for f in arr.faces:
        if f.cn == n:
            r = Region()
            f.traverse(r.boundary)
            regions.append(r)
    return regions


def region_segments(region, bbox, segs):
    """region_segments() system.C:1037."""
    for points in region.boundary:
        t = points[-1]
        for h in points:
            if not bbox_segment(t, h, bbox):
                segs.append(Segment(h, t, True))
            t = h


def bbox_segment(t, h, bbox):
    """bbox_segment() system.C:1051 — is the segment along a bbox edge?"""
    return ((t.x == h.x and (t.x == bbox[0] or t.x == bbox[1])) or
            (t.y == h.y and (t.y == bbox[2] or t.y == bbox[3])))


def complement(regions, bbox):
    """complement() system.C:1057 — bbox minus the region set, via arrangement."""
    segments = []
    if regions:
        for region in regions:
            region_segments(region, bbox, segments)
    brot = bbox[2] == -M_PI and bbox[3] == M_PI
    form_curves_bbox(brot, bbox, segments)
    arr = arrange(segments)
    f0 = None
    p0 = None
    for i in range(1, len(arr.faces)):
        fi = arr.faces[i]
        ri = Region()
        fi.traverse(ri.boundary)
        if len(ri.boundary[0]) >= 3 and ri.area() > MINAREA:
            f0 = fi
            p0 = ri.interior_point()
            break
    if f0 is None:
        return None
    cn0 = 0
    if regions:
        for region in regions:
            if region.contains(p0):
                cn0 = 1
                break
    arr.set_crossing_numbers(f0, cn0)
    res = []
    for f in arr.faces:
        if f.cn == 0:
            r = Region()
            f.traverse(r.boundary)
            res.append(r)
    return res


def triangulate_regions(regions, triangles):
    """triangulate_regions() system.C:1312."""
    if regions:
        for region in regions:
            triangulate(region.boundary, triangles)


# ── simulation: ContactElt / MotionElt / Motion / events (system.h:165-206) ───

class MotionElt:
    __slots__ = ('part', 'v')

    def __init__(self, part=None, v=0.0):
        self.part = part
        self.v = v


class Motion:
    __slots__ = ('time', 'elts')

    def __init__(self, time=0.0):
        self.time = time
        self.elts = []


class SimulateEvent:
    __slots__ = ('pair', 'time', 'edge', 'p')

    def __init__(self):
        self.pair = None
        self.time = 0.0
        self.edge = [0, 0]
        self.p = None


# ── Pair (system.h:208, system.C:1100-1310) ───────────────────────────────────

class Pair:
    def __init__(self, a, b, ra=None, tb=None, acc=0.0):
        self.a = a
        self.b = b
        self.ra = ra
        self.tb = tb
        self.acc = acc
        self.bbox = [0.0, 0.0, 0.0, 0.0]
        self.regions = None
        self.czone = None
        self.region = None
        self.edge = [0, 0]
        self.free = False
        self.traversed = False
        self.glregions = []
        self.glczone = []
        self.ctriangles = []
        self.gltraj = None

    def set_region(self):
        """Pair::set_region() system.C:1110."""
        p = Point(self.a.x, self.b.x)
        d, edata, q = self.regions[0].distance(p)
        self.region = self.regions[0]
        self.edge[0], self.edge[1] = edata[0], edata[1]
        i = 1
        while i < len(self.regions) and d > 0.0:
            di, edatai, qi = self.regions[i].distance(p)
            if di < d:
                self.region = self.regions[i]
                d = di
                self.edge[0] = edatai[0]
                self.edge[1] = edatai[1]
            i += 1

    def set_velocity(self, aflag):
        """Pair::set_velocity() system.C:1127.  Returns (changed, blocked)."""
        blocked = False
        loop = self.region.boundary[self.edge[0]]
        n = len(loop)
        p = loop[self.edge[1]]
        if p.x == self.a.x and p.y == self.b.x:
            v = Angle(self.a.v, self.b.v)
            tb = Angle(loop[(self.edge[1] - 1) % n] - p)
            tf = Angle(loop[(self.edge[1] + 1) % n] - p)
            if (tf * tb) > 0.0 and (v % tf) < 0.0:
                if (v % tb) < 0.0:
                    self.a.v = self.b.v = 0.0
                    return True, True
                else:
                    self.edge[1] = (self.edge[1] - 1) % n
                    p = loop[self.edge[1]]
        f = loop[(self.edge[1] + 1) % n]
        nf = Angle(p.y - f.y, f.x - p.x)
        kf = self.a.v * nf.c + self.b.v * nf.s
        if kf > 0.0:
            self.free = True
            return False, blocked
        if self.a.traversed and self.b.traversed:
            return False, blocked
        if aflag and abs(nf.s) < EPSILON:
            self.a.v = 0.0
            return False, blocked
        if aflag:
            self.b.v -= kf / nf.s
            return True, blocked
        if abs(nf.c) < EPSILON:
            self.b.v = 0.0
            return False, blocked
        self.a.v -= kf / nf.c
        return True, blocked

    def next_event(self, event):
        """Pair::next_event() system.C:1171.  Returns bool; fills event."""
        if self.a.v == 0.0 and self.b.v == 0.0:
            return False
        p = Point(self.a.x, self.b.x)
        v = Point(self.a.v, self.b.v)
        event.pair = self
        if self.free:
            event.edge[0] = self.edge[0]
            event.edge[1] = self.edge[1]
            ok, t, q = self.region.ray_intersection(p, v, event.edge)
            if not ok:
                event.time = 0.0
                _, edata, qp = self.region.distance(p)
                event.edge[0], event.edge[1] = edata[0], edata[1]
                event.p = qp
            else:
                event.time = t
                event.p = q
            return True
        n = len(self.region.boundary[self.edge[0]])
        t, h = self.contact_segment()
        k = (v % h) - (v % t)
        if k == 0.0:
            return False
        event.edge[0] = self.edge[0]
        if k > 0.0:
            event.p = h
            event.edge[1] = (self.edge[1] + 1) % n
        else:
            event.p = t
            event.edge[1] = (self.edge[1] - 1) % n
        event.time = ((event.p.x - p.x) / v.x if abs(v.x) > abs(v.y)
                      else (event.p.y - p.y) / v.y)
        return event.time >= 0.0

    def wrap(self):
        """Pair::wrap() system.C:1206."""
        self.set_region()
        loop = self.region.boundary[self.edge[0]]
        n = len(loop)
        i = self.edge[1]
        if abs(self.a.x) == M_PI:
            while loop[i].x == self.a.x and loop[(i + 1) % n].x == self.a.x:
                if (self.b.x >= loop[(i + 1) % n].y if self.a.x == M_PI
                        else self.b.x <= loop[(i + 1) % n].y):
                    i = (i + 1) % n
                elif (self.b.x <= loop[i].y if self.a.x == M_PI
                      else self.b.x >= loop[i].y):
                    i = (i - 1) % n
                else:
                    break
        if abs(self.b.x) == M_PI:
            while loop[i].y == self.b.x and loop[(i + 1) % n].y == self.b.x:
                if (self.a.x <= loop[(i + 1) % n].x if self.b.x == M_PI
                        else self.a.x >= loop[(i + 1) % n].x):
                    i = (i + 1) % n
                elif (self.a.x >= loop[i].x if self.b.x == M_PI
                      else self.a.x <= loop[i].x):
                    i = (i - 1) % n
                else:
                    break
        self.edge[1] = i

    def contact_segment(self):
        """Pair::contact_segment() system.C:1232.  Returns (t, h)."""
        loop = self.region.boundary[self.edge[0]]
        n = len(loop)
        return loop[self.edge[1]], loop[(self.edge[1] + 1) % n]

    def form_czone(self, d):
        """Pair::form_czone() system.C:1240 — contact zones of width d."""
        self.czone = None
        self.ctriangles = []
        self.glczone = []
        aa = self.ra if self.ra else self.a
        bb = self.tb if self.tb else self.b
        ap = aa.offset(d)
        am = aa.offset(-d)
        bp = bb.offset(d)
        bm = bb.offset(-d)
        bboxp = list(self.bbox)
        bboxm = list(self.bbox)
        rp = ap.cspace(bp, self.acc, bboxp, self.bbox)
        rm = am.cspace(bm, self.acc, bboxm, self.bbox)
        rpc = complement(rp, self.bbox)
        rl = [rpc, rm]
        self.czone = intersection(rl, self.bbox)
        triangulate_regions(self.czone, self.ctriangles)
        for region in (self.czone or []):
            self.glczone.append(glRegion(region.boundary, 0.0, 0.0))

    def enclosing_region(self, p):
        """Pair::enclosing_region() system.C:1280."""
        if not self.regions:
            return None
        for region in self.regions:
            if region.contains(p):
                return region
        return None

    def path(self, p, q, optimize=False):
        """Pair::path() system.C:1271.  Returns (ok, res)."""
        rp = self.enclosing_region(p)
        if rp is None:
            return False, []
        return rp.path(p, q)


def form_pair(a, b, acc, bbox=None, usebbox=False):
    """form_pair() system.C:1290 — orient the pair and compute its c-space."""
    if (not a.rot) and (b.rot or a.t.c != 1.0):
        a, b = b, a
    if not (a.rot or b.rot or (a.t.c == 1.0 and b.t.s == 1.0)):
        return None
    o = Point(0.0, 0.0)
    ra = (None if (not a.rot or b.rot or b.t.c == 1.0)
          else a.move(-b.t, o))
    if b.rot:
        tb = None
    elif a.rot:
        tb = b.move(-b.t, b.o - a.o)
    else:
        tb = b.move(Angle(0.0), b.o - a.o)
    pair = Pair(a, b, ra, tb, acc)
    pa = ra if ra else a
    pb = tb if tb else b
    pair.regions = pa.cspace(pb, acc, pair.bbox, bbox, usebbox)
    if pair.regions:
        for region in pair.regions:
            pair.glregions.append(glRegion(region.boundary, 0.0, 0.0))
    return pair


# ── System (system.h:244, system.C:1319-1557) ─────────────────────────────────

class System:
    def __init__(self):
        self.parts = []
        self.pairs = []

    def read(self, rd):
        """System::read() system.C:1327."""
        rd.rint()                                   # type
        rd.rint()                                   # version
        nparts = rd.rint()
        npairs = rd.rint()
        rd.rint()                                   # nlinkages
        rd.rint()                                   # nfpairs
        for _ in range(nparts):
            part = Part()
            part.read(rd)
            self.parts.append(part)
        for _ in range(npairs):
            ia = rd.rint()
            ib = rd.rint()
            acc = rd.rfloat()
            pair = form_pair(self.parts[ia], self.parts[ib], acc)
            if pair:
                self.pairs.append(pair)

    def read_motions(self, rd, motions, c0, pb):
        """System::read_motions() system.C:1346."""
        nmotions = rd.rint()
        for _ in range(nmotions):
            motion = Motion()
            motion.time = rd.rfloat()
            nm = rd.rint()
            for _ in range(nm):
                aj = rd.rint()
                vj = rd.rfloat()
                motion.elts.append(MotionElt(self.parts[aj], vj))
            motions.append(motion)
        for i in range(len(self.parts)):
            c0[i] = rd.rfloat()
        rd.rfloat()
        rd.rfloat()
        for i in range(4):
            pb[i] = rd.rfloat()
        rd.rfloat()

    # -- event-driven simulation (system.C:1369-1511) ------------------------
    def simulate(self, c0, motions, traj):
        """System::simulate() system.C:1369."""
        t = 0.0
        self.set_state(c0)
        self.write_state(t, traj)
        for p in self.pairs:
            if not p.regions or len(p.regions) == 0:
                return
        self.set_regions()
        for m in motions:
            ti = 0.0
            n = 0
            while ti < m.time and n < 100:
                if not self.set_velocity(m):
                    break
                event = SimulateEvent()
                if self.next_event(event) and ti + event.time < m.time:
                    n = n + 1 if event.time < EPSILON else 0
                    ti += event.time
                    self.update_state_event(event)
                    self.write_state(t + ti, traj)
                    if self.wrap():
                        self.write_state(t + ti, traj)
                else:
                    self.update_state_time(m.time - ti)
                    ti = m.time
                    self.write_state(t + ti, traj)
            t += ti

    def set_state(self, state):
        for i in range(len(self.parts)):
            self.parts[i].x = state[i]

    def write_state(self, t, traj):
        traj.append(t)
        for p in self.parts:
            traj.append(p.x)

    def set_regions(self):
        for p in self.pairs:
            p.set_region()
            p.free = True

    def set_velocity_motion(self, motion):
        """System::set_velocity(Motion) system.C:1425."""
        for p in self.parts:
            p.v = 0.0
            p.traversed = False
        for pr in self.pairs:
            pr.traversed = False
        for elt in motion.elts:
            elt.part.v = elt.v
        for elt in motion.elts:
            if not self.set_velocity_part(elt.part):
                return False
        return True

    # alias matching the C++ overload used in simulate()
    def set_velocity(self, motion):
        return self.set_velocity_motion(motion)

    def set_velocity_part(self, p):
        """System::set_velocity(Part*) system.C:1441."""
        p.traversed = True
        for pr in self.pairs:
            if pr.traversed or pr.free:
                continue
            if pr.a is p:
                pr.traversed = True
                changed, blocked = pr.set_velocity(True)
                if changed:
                    if blocked:
                        return False
                    self.set_velocity_part(pr.b)
            elif pr.b is p:
                pr.traversed = True
                changed, blocked = pr.set_velocity(False)
                if changed:
                    if blocked:
                        return False
                    self.set_velocity_part(pr.a)
        return True

    def next_event(self, event):
        """System::next_event() system.C:1467."""
        flag = False
        for pr in self.pairs:
            ievent = SimulateEvent()
            iflag = pr.next_event(ievent)
            if iflag and (not flag or ievent.time < event.time):
                flag = True
                event.pair = ievent.pair
                event.time = ievent.time
                event.edge = list(ievent.edge)
                event.p = ievent.p
        return flag

    def update_state_event(self, event):
        """System::update_state(SimulateEvent) system.C:1481."""
        self.update_state_time(event.time)
        pe = event.pair
        pe.edge[0] = event.edge[0]
        pe.edge[1] = event.edge[1]
        pe.a.x = event.p.x
        pe.b.x = event.p.y
        pe.free = False

    def update_state_time(self, time):
        """System::update_state(double) system.C:1492."""
        for p in self.parts:
            p.x += p.v * time

    def wrap(self):
        """System::wrap() system.C:1498."""
        wpairs = []
        for pi in self.parts:
            if pi.wrap():
                for pr in self.pairs:
                    if pi is pr.a or pi is pr.b:
                        wpairs.append(pr)
        for pr in wpairs:
            pr.wrap()
        return bool(wpairs)

    def form_profiles(self, z):
        """System::form_profiles() system.C:1513."""
        if self.parts and self.parts[0].profiles:
            return
        z[0] = BIGNUMBER
        z[1] = -BIGNUMBER
        for p in self.parts:
            p.form_profiles(0.01, z)
            p.triangulate()
        z[0] -= 1.0
        z[1] += 1.0

    def form_czone(self, d):
        """System::form_czone() system.C:1553."""
        for p in self.pairs:
            p.form_czone(d)
