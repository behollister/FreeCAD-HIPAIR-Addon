# SPDX-License-Identifier: LGPL-2.1-or-later
# A Python port of HIPAIR's region.h / region.C.
# The original algorithm and its C++ implementation are by Elisha Sacks and
# Leo Joskowicz (https://www.cs.purdue.edu/archives/2008/eps/hipair.html).
# Port (c) 2026 Brad Eric Hollister. Released under the LGPL-2.1-or-later with
# Elisha Sacks's permission (2026-12-15).

"""
region.py — direct port of region.h / region.C

A Region is a discretized polygonal area (one outer loop plus optional
holes), used for the free-space regions of configuration space.  Provides
area, interior_point, point containment, nearest-boundary distance, and
ray / path queries.

C++ out-parameters become Python return values:
  point_segment_distance      -> (d2, q)
  point_boundary_distance     -> (d2, ei, q)
  ray_line_intersection       -> (ok, t, q, inflag)
  Region.distance             -> (d2, edata, q)        edata = [loop, edge]
  Region.ray_intersection     -> (ok, t, q)            mutates edata list
  Region.ray_intersections    -> list[RegIntersection]
  Region.path                 -> (ok, res)
"""

from .point import Point, Angle, signed_area


class RegIntersection:
    """Mirrors class RegIntersection in region.h:5."""
    __slots__ = ('t', 'p', 'in_', 'np', 'nb')

    def __init__(self, t=0.0, p=None, in_=False, np=0, nb=0):
        self.t = t
        self.p = p
        self.in_ = in_
        self.np = np
        self.nb = nb

    def __lt__(self, b):
        # region.h:10 — t < b.t || t == b.t && in && !b.in
        return self.t < b.t or (self.t == b.t and self.in_ and not b.in_)


class Region:
    """Mirrors class Region in region.h:21.  boundary is a Profile (list of loops)."""
    __slots__ = ('boundary',)

    def __init__(self):
        self.boundary = []                    # list[list[Point]]

    def area(self):
        """area() region.C:3."""
        a = 0.0
        for loop in self.boundary:
            a += signed_area(loop)
        return a

    def interior_point(self):
        """interior_point() region.C:11."""
        b0 = self.boundary[0]
        a = b0[0]
        b = b0[1]
        c = b0[-2]
        if len(self.boundary[0]) == 2:
            return 0.5 * (a + b)
        ba = Angle(b - a)
        ca = Angle(c - a)
        u = ba.midpoint(ca)
        ri = self.ray_intersections(a, Point(u.c, u.s))
        w = 0.0
        t = 0.0
        for i in range(len(ri)):
            if not ri[i].in_:
                tp = 0.0 if i == 0 else ri[i - 1].t
                if ri[i].t - tp > w:
                    w = ri[i].t - tp
                    t = 0.5 * (ri[i].t + tp)
        return a + t * u

    def contains(self, p):
        """contains() region.C:32."""
        if not self.boundary:
            return True
        fi = self.ray_intersections(p, Point(0, 1))
        n = len(fi)
        if not self.boundary[0]:
            return n % 2 == 0
        return n % 2 == 1 and fi[n - 1].nb == 0

    def distance(self, p):
        """distance() region.C:43.  Returns (d2, edata=[loop,edge], q)."""
        d, ei, q = point_boundary_distance(p, self.boundary[0])
        edata = [0, ei]
        i = 1
        while i < len(self.boundary) and d > 0.0:
            di, eii, qi = point_boundary_distance(p, self.boundary[i])
            if di < d:
                d = di
                edata[0] = i
                edata[1] = eii
                q = qi
            i += 1
        return d, edata, q

    def ray_intersections(self, p, v):
        """ray_intersections() region.C:61.  Returns sorted list[RegIntersection]."""
        res = []
        for i in range(len(self.boundary)):
            np_ = len(res)
            ray_boundary_intersections(p, v, self.boundary[i], res)
            for j in range(np_, len(res)):
                res[j].nb = i
        res.sort()
        return res

    def ray_intersection(self, p, v, edata):
        """ray_intersection() region.C:73.  Returns (ok, t, q); mutates edata."""
        fi = self.ray_intersections(p, v)
        i = 0
        if (fi and fi[0].in_ and fi[0].nb == edata[0] and fi[0].np == edata[1]):
            i = 1
        if not (i < len(fi) and not fi[i].in_):
            return False, 0.0, None
        t = fi[i].t
        q = fi[i].p
        edata[0] = fi[i].nb
        edata[1] = fi[i].np
        return True, t, q

    def path(self, p, q):
        """path() region.C:91.  Returns (ok, res)."""
        fi = self.ray_intersections(p, q - p)
        i = 0
        n = len(fi)
        while i < n and fi[i].t <= 0.0:
            i += 1
        if i < n and fi[i].in_:
            i += 1
        j = i
        while j < n and fi[j].t <= 1.0:
            j += 1
        res = [p]
        while i + 1 < j:
            res.append(fi[i].p)
            if fi[i].nb != fi[i + 1].nb:
                return False, res
            b = self.boundary[fi[i].nb]
            npb = len(b)
            n1 = fi[i].np
            n2 = fi[i + 1].np
            sgn = 1 if n2 > n1 else -1
            dk = sgn if abs(n2 - n1) < npb // 2 else -sgn
            k = n1 + dk
            while True:
                if k < 0:
                    k = npb - 1
                elif k == npb:
                    k = 0
                if k == n2:
                    break
                res.append(b[k])
                k += dk
            res.append(fi[i + 1].p)
            i += 2
        if i + 1 == j:
            res.append(fi[i].p)
        if self.contains(q):
            res.append(q)
            return True, res
        return False, res


def delete_regions(regions):
    """delete_regions() region.C:135.  No-op in Python (GC)."""
    pass


def point_boundary_distance(p, boundary):
    """point_boundary_distance() region.C:143.  Returns (d2, ei, q)."""
    j = len(boundary) - 1
    d = 1e20
    ei = j
    q = None
    for i in range(len(boundary)):
        di, qi = point_segment_distance(p, boundary[j], boundary[i])
        if di < d:
            d = di
            ei = j
            q = qi
        j = i
    return d, ei, q


def point_segment_distance(p, a, b):
    """point_segment_distance() region.C:161.  Returns (d2, q)."""
    u = b - a
    v = p - a
    uu = u % u
    uv = u % v
    if uu == 0.0:
        return p.dist2(a), a
    elif 0.0 <= uv <= uu:
        q = a + (uv / uu) * u
        k = u * v
        return k * k / uu, q
    elif uv < 0.0:
        return p.dist2(a), a
    else:
        return p.dist2(b), b


def ray_boundary_intersections(p, v, boundary, res):
    """ray_boundary_intersections() region.C:185.  Appends to res."""
    n = len(boundary)
    if n < 2:
        return
    i = n - 1
    j = 0
    si = (boundary[i] - p) * v
    while j < n:
        sj = (boundary[j] - p) * v
        sk = sj
        k = j
        while si != 0.0 and sk == 0.0:
            k = (k + 1) % n
            sk = (boundary[k] - p) * v
        if si * sk < 0.0:
            ok, t, q, inflag = ray_line_intersection(p, v, boundary[i], boundary[j])
            if ok:
                res.append(RegIntersection(t, q, inflag, i))
        if k < j:
            return
        i = k
        si = sk
        j = i + 1


def ray_line_intersection(p, v, a, b):
    """ray_line_intersection() region.C:212.  Returns (ok, t, q, inflag)."""
    u = b - a
    den = u * v
    if den == 0.0:
        return False, 0.0, None, False
    inflag = den > 0.0
    if p == b:
        q = b
    else:
        k = (p * v - a * v) / den
        q = a + k * u
    t = (q.y - p.y) / v.y if abs(v.x) < abs(v.y) else (q.x - p.x) / v.x
    return (t > 0.0 or (t == 0.0 and inflag)), t, q, inflag
