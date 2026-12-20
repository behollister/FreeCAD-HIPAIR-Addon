# SPDX-License-Identifier: LGPL-2.1-or-later
# A Python port of HIPAIR's arrange.h / arrange.C.
# The original algorithm and its C++ implementation are by Elisha Sacks and
# Leo Joskowicz (https://www.cs.purdue.edu/archives/2008/eps/hipair.html).
# Port (c) 2026 Brad Eric Hollister. Released under the LGPL-2.1-or-later with
# Elisha Sacks's permission (2026-12-15).

"""
arrange.py — direct port of arrange.h / arrange.C

The planar arrangement of algebraic curve segments (sweep-line + DCEL),
plus the Segment class and the line/circle intersection helpers used
throughout the geometry pipeline.

This module is built in two parts that mirror arrange.C:
  Part 1 (this section): Rootlist, Segment, and the standalone
          intersection helpers (line_y, line_intersection,
          circle_line_intersections, circle_intersections).
          cs.py depends only on these.
  Part 2: SegmentTree / Event / Eventheap / Edge / Face / Arrangement
          (the sweep-line itself).  Appended below.

Faithful notes:
  * C++ Segment::rootlist uses pointer comparison (`this < &s`) purely to
    pick a canonical (a,b) ordering.  We reproduce that with a per-object
    construction serial number (any consistent total order suffices).
  * nextafter -> math.nextafter (Python 3.9+).
"""

import bisect
import functools
import heapq
import math

from .point import Point

M_PI = math.pi


class Rootlist:
    """Mirrors class Rootlist in arrange.h:12."""
    __slots__ = ('below', 'n', 'x')

    def __init__(self, below=True):
        self.below = below
        self.n = 0
        self.x = [0.0, 0.0]


# ── Segment ───────────────────────────────────────────────────────────────────

class Segment:
    """
    Mirrors class Segment in arrange.h:43 / arrange.C:7.

    Three constructors (dispatched by argument shape):
      Segment(t, h, iin, splat=None)            line segment   (arrange.C:7)
      Segment(t, h, o, r, upper, iin)           circular arc   (arrange.C:23)
      Segment(points_list, iin)                 polyline       (arrange.C:40)
    """
    _counter = 0

    __slots__ = ('circle', 'upper', 'in_', 'np', 'ip', 'points', 'o', 'r',
                 'edge', 'node', 'splat', '_serial')

    def __init__(self, *args):
        self._serial = Segment._counter
        Segment._counter += 1
        self.upper = False
        self.o = Point()
        self.r = 0.0
        self.edge = None        # Edge*  (set during arrangement)
        self.node = None        # SegmentSet iterator analogue
        self.ip = 0

        if isinstance(args[0], (list, tuple)):
            # Segment(const Points &ipoints, bool iin)   arrange.C:40
            ipoints, iin = args[0], args[1]
            self.circle = False
            self.splat = None
            n = len(ipoints)
            self.np = n
            if ipoints[0] < ipoints[n - 1]:
                self.points = [ipoints[i] for i in range(n)]
                self.in_ = iin
            else:
                self.points = [ipoints[n - i - 1] for i in range(n)]
                self.in_ = not iin
        elif len(args) >= 6:
            # Segment(t, h, io, ir, iupper, iin)         arrange.C:23
            t, h, io, ir, iupper, iin = args[:6]
            self.circle = (t.x != h.x)
            self.upper = iupper
            self.np = 2
            self.o = io
            self.r = ir
            self.splat = None
            if t < h:
                self.points = [t, h]
                self.in_ = iin
            else:
                self.points = [h, t]
                self.in_ = not iin
        else:
            # Segment(t, h, iin, isplat=None)            arrange.C:7
            t, h, iin = args[0], args[1], args[2]
            isplat = args[3] if len(args) > 3 else None
            self.circle = False
            self.splat = isplat
            self.np = 2
            if t < h:
                self.points = [t, h]
                self.in_ = iin
            else:
                self.points = [h, t]
                self.in_ = not iin

    # -- accessors (arrange.h:51-56) -----------------------------------------
    def vertical(self):
        return self.points[0].x == self.points[self.np - 1].x

    def tail(self):
        return self.points[0]

    def head(self):
        return self.points[self.np - 1]

    def shift(self):
        self.ip += 1

    def lb(self):
        return self.points[self.ip].x

    def ub(self):
        return self.points[self.ip + 1].x

    # -- ymax/ymin (arrange.C:56-68) -----------------------------------------
    def ymax(self):
        if (self.circle and self.upper and
                self.points[0].x < self.o.x and self.points[1].x > self.o.x):
            return self.o.y + self.r
        return max(self.points[self.ip].y, self.points[self.ip + 1].y)

    def ymin(self):
        if (self.circle and not self.upper and
                self.points[0].x < self.o.x and self.points[1].x > self.o.x):
            return self.o.y - self.r
        return min(self.points[self.ip].y, self.points[self.ip + 1].y)

    # -- y / dy (arrange.C:70-103) -------------------------------------------
    def y(self, x, ipflag=True):
        if self.circle:
            d = self.r * self.r - (x - self.o.x) * (x - self.o.x)
            d = 0.0 if d < 0.0 else math.sqrt(d)
            return self.o.y + d if self.upper else self.o.y - d
        if not ipflag:
            i = 0
            while i < self.np - 2 and self.points[i + 1].x <= x:
                i += 1
        else:
            i = self.ip
        return line_y(x, self.points[i], self.points[i + 1])

    def dy(self, x):
        if self.circle:
            d = self.r * self.r - (x - self.o.x) * (x - self.o.x)
            d = 0.0 if d < 0.0 else math.sqrt(d)
            if d == 0.0:
                return 1e20
            return (self.o.x - x) / d if self.upper else (x - self.o.x) / d
        ip = self.ip
        return ((self.points[ip + 1].y - self.points[ip].y) /
                (self.points[ip + 1].x - self.points[ip].x))

    # -- rootlists (arrange.C:105-188) ---------------------------------------
    def rootlist(self, s):
        flag = self._serial < s._serial          # mirrors `this < &s`
        a, b = (self, s) if flag else (s, self)
        rl = a.rootlist_g(b) if (self.circle or s.circle) else a.rootlist_ll(b)
        if not flag:
            rl.below = not rl.below
        return rl

    def rootlist_g(self, s):
        if self.ymax() <= s.ymin():
            return Rootlist(True)
        if s.ymax() <= self.ymin():
            return Rootlist(False)
        if self.circle and s.circle:
            rlb = max(self.o.x - self.r, s.o.x - s.r)
            rub = min(self.o.x + self.r, s.o.x + s.r)
        elif self.circle:
            rlb = self.o.x - self.r
            rub = self.o.x + self.r
        else:
            rlb = s.o.x - s.r
            rub = s.o.x + s.r
        xs = rlb
        w = 0.0
        xm = 0.0
        iw = 0
        x = [0.0, 0.0]
        x0 = max(self.lb(), s.lb())
        xn = min(self.ub(), s.ub())
        n = self.intersection(s, x)
        i0 = 0
        for i in range(n + 1):
            xe = rub if i == n else x[i]
            if xe - xs > w:
                w = xe - xs
                xm = 0.5 * (xs + xe)
                iw = i
            if xs <= x0 and x0 < xe:
                i0 = i
            xs = xe
        dy = s.y(xm) - self.y(xm)
        below = (dy > 0.0) if (i0 - iw) % 2 == 0 else (dy < 0.0)
        rl = Rootlist(below)
        for i in range(n):
            if x[i] > x0 and x[i] < xn:
                rl.x[rl.n] = x[i]
                rl.n += 1
        return rl

    def rootlist_ll(self, s):
        ta = self.points[self.ip]
        ha = self.points[self.ip + 1]
        tb = s.points[s.ip]
        hb = s.points[s.ip + 1]
        if max(ta.y, ha.y) < min(tb.y, hb.y):
            return Rootlist(True)
        if max(tb.y, hb.y) < min(ta.y, ha.y):
            return Rootlist(False)
        ua = ha - ta
        ub = hb - tb
        sta = ub * (ta - tb)
        sha = ub * (ha - tb)
        stb = ua * (tb - ta)
        shb = ua * (hb - ta)
        if (sta <= 0.0 and sha <= 0.0) or (stb >= 0.0 and shb >= 0.0):
            return Rootlist(True)
        if (sta >= 0.0 and sha >= 0.0) or (stb <= 0.0 and shb <= 0.0):
            return Rootlist(False)
        below = sha > sta
        rlb = max(ta.x, tb.x)
        rub = min(ha.x, hb.x)
        if rlb < rub and math.nextafter(rlb, rub) == rub:
            return Rootlist(below)
        rl = Rootlist(below)
        rl.n = 1
        n = self.intersection(s, rl.x)
        if n == 0 or rl.x[0] >= rub:
            rl.x[0] = math.nextafter(rub, rlb)
        elif rl.x[0] <= rlb:
            rl.x[0] = math.nextafter(rlb, rub)
        return rl

    # -- intersections (arrange.C:190-288) -----------------------------------
    def intersection(self, s, x):
        if self.circle:
            return self.intersection_cc(s, x) if s.circle else self.intersection_cl(s, x)
        elif s.circle:
            return s.intersection_cl(self, x)
        else:
            return self.intersection_ll(s, x)

    def intersection_ll(self, s, x):
        t = self.points[self.ip]
        h = self.points[self.ip + 1]
        st = s.points[s.ip]
        sh = s.points[s.ip + 1]
        if t == st:
            x[0] = t.x
            return 1
        if h == sh:
            x[0] = h.x
            return 1
        a1 = t.y - h.y
        b1 = h.x - t.x
        c1 = -a1 * h.x - b1 * h.y
        a2 = st.y - sh.y
        b2 = sh.x - st.x
        c2 = -a2 * sh.x - b2 * sh.y
        xy = [0.0, 0.0]
        if not line_intersection(a1, b1, c1, a2, b2, c2, xy):
            return 0
        x[0] = xy[0]
        return 1

    def intersection_cl(self, s, x):
        st = s.points[s.ip]
        sh = s.points[s.ip + 1]
        a = st.y - sh.y
        b = sh.x - st.x
        c = -a * sh.x - b * sh.y
        xx = [0.0, 0.0, 0.0, 0.0]
        if not circle_line_intersections(self.o.x, self.o.y, self.r, a, b, c, xx):
            return 0
        m = 0
        for i in range(2):
            cond = xx[2 * i + 1] > self.o.y if self.upper else xx[2 * i + 1] < self.o.y
            if cond:
                x[m] = xx[2 * i]
                m += 1
        return m

    def intersection_cc(self, s, x):
        xy = [0.0, 0.0, 0.0, 0.0]
        if not circle_intersections(self.o.x, self.o.y, self.r,
                                    s.o.x, s.o.y, s.r, xy):
            return 0
        m = 0
        for i in range(2):
            fa = xy[2 * i + 1] > self.o.y if self.upper else xy[2 * i + 1] < self.o.y
            fb = xy[2 * i + 1] > s.o.y if s.upper else xy[2 * i + 1] < s.o.y
            if fa and fb:
                x[m] = xy[2 * i]
                m += 1
        if m == 2 and x[0] > x[1]:
            x[0], x[1] = x[1], x[0]
        return m

    # -- below / next (arrange.C:311-329) ------------------------------------
    def below(self, s, x):
        rl = self.rootlist(s)
        res = rl.below
        i = 0
        while i < rl.n and x >= rl.x[i]:
            res = not res
            i += 1
        return res

    def next(self, s, x):
        """Returns (found, nx).  C++ returns bool and sets nx by ref."""
        rl = self.rootlist(s)
        for i in range(rl.n):
            if x < rl.x[i]:
                return True, rl.x[i]
        return False, None

    # -- bounding box / discretize (arrange.C:331-393) -----------------------
    def bounding_box(self, xs, xe, bbox):
        if self.circle:
            if self.o.x > xs and self.o.x < xe:
                if self.upper:
                    bbox[1] = self.o.y + self.r
                else:
                    bbox[0] = self.o.y - self.r
            return
        i = 0
        while i < self.np and xs >= self.points[i].x:
            i += 1
        while i < self.np and self.points[i].x < xe:
            if self.points[i].y < bbox[0]:
                bbox[0] = self.points[i].y
            elif self.points[i].y > bbox[1]:
                bbox[1] = self.points[i].y
            i += 1

    def discretize(self, xs, xe, tol, res):
        if self.circle:
            self.discretize_circle(xs, xe, tol, res)
        else:
            self.discretize_pline(xs, xe, res)

    def discretize_circle(self, xs, xe, tol, res):
        th = 2.0 * math.acos(1.0 - tol / self.r)
        if self.upper:
            th = -th
        s = math.sin(th)
        c = math.cos(th)
        px = xs - self.o.x
        py = self.y(xs) - self.o.y
        res.append(Point(xs, self.y(xs)))
        while True:
            nx = c * px - s * py
            ny = s * px + c * py
            if self.o.x + nx >= xe or (ny <= 0.0 if self.upper else ny >= 0.0):
                break
            res.append(Point(self.o.x + nx, self.o.y + ny))
            px = nx
            py = ny
        res.append(Point(xe, self.y(xe)))

    def discretize_pline(self, xs, xe, res):
        if self.vertical():
            res.append(self.points[0])
            res.append(self.points[1])
            return
        i = 1
        while xs >= self.points[i].x:
            i += 1
        res.append(Point(xs, line_y(xs, self.points[i - 1], self.points[i])))
        while xe > self.points[i].x:
            res.append(self.points[i])
            i += 1
        res.append(Point(xe, line_y(xe, self.points[i - 1], self.points[i])))


# typedef vector<Segment *> Segments;   -> list[Segment]


def delete_segments(segments):
    """delete_segments() arrange.C:395.  No-op in Python (GC)."""
    pass


# ── standalone geometric helpers (arrange.C:88-309) ───────────────────────────

def line_y(x, p, q):
    """line_y() arrange.C:88."""
    u = (x - p.x) / (q.x - p.x)
    return (1.0 - u) * p.y + u * q.y


def line_intersection(a1, b1, c1, a2, b2, c2, res):
    """line_intersection() arrange.C:225.  Writes res[0],res[1]; returns bool."""
    delta = a1 * b2 - a2 * b1
    if delta == 0.0:
        return False
    res[0] = (c2 * b1 - c1 * b2) / delta
    res[1] = (c1 * a2 - c2 * a1) / delta
    return True


def circle_line_intersections(ox, oy, r, a, b, c, res):
    """circle_line_intersections() arrange.C:252.  Writes res[0..3]; returns bool."""
    den = 1.0 / math.sqrt(a * a + b * b)
    a *= den
    b *= den
    c *= den
    d = a * ox + b * oy + c
    if abs(d) >= r:
        return False
    e = math.sqrt(r * r - d * d)
    px = ox - d * a
    py = oy - d * b
    res[0] = px - e * b
    res[1] = py + e * a
    res[2] = px + e * b
    res[3] = py - e * a
    return True


def circle_intersections(x1, y1, r1, x2, y2, r2, res, safe=False):
    """circle_intersections() arrange.C:290.  Writes res[0..3]; returns bool."""
    delta = 1e-12 if safe else 0.0
    d = (y2 - y1) * (y2 - y1) + (x2 - x1) * (x2 - x1)
    if d < (r1 - r2) * (r1 - r2) - delta or d > (r1 + r2) * (r1 + r2) + delta:
        return False
    d = math.sqrt(d)
    ct = (r1 * r1 + d * d - r2 * r2) / (2.0 * r1 * d)
    st = 1.0 - ct * ct
    st = 0.0 if st < 0.0 else math.sqrt(st)
    u = r1 * (x2 - x1) / d
    v = r1 * (y2 - y1) / d
    res[0] = x1 + ct * u - st * v
    res[1] = y1 + st * u + ct * v
    res[2] = x1 + ct * u + st * v
    res[3] = y1 - st * u + ct * v
    return True


# ══════════════════════════════════════════════════════════════════════════════
# Part 2 — the sweep-line arrangement (arrange.C:400-1319)
# ══════════════════════════════════════════════════════════════════════════════

# ── OrderedSet: std::set<T, Compare> analogue with stable node iterators ───────
#
# The arrangement holds iterators across insert/erase calls and walks them with
# ++/--, which a list+index structure cannot do.  This is a doubly-linked list
# of nodes ordered by a comparator `comp(a, b)` (== "a < b"); a node reference is
# a stable iterator, and a header sentinel plays the role of end() (so --end() is
# the last element, ++last is end()).  Operations are linear-scan — correct and
# faithful; can be swapped for a balanced tree later if profiling demands.

class _OSNode:
    __slots__ = ('elem', 'prev', 'next')

    def __init__(self, elem=None):
        self.elem = elem
        self.prev = self
        self.next = self


class OrderedSet:
    def __init__(self, comp):
        self.comp = comp                      # comp(a, b) -> a < b
        self._end = _OSNode()                 # header sentinel == end()
        self._size = 0

    def empty(self):
        return self._size == 0

    def __len__(self):
        return self._size

    def begin(self):
        return self._end.next

    def end(self):
        return self._end

    def insert(self, x):
        """
        std::set::insert — insert x only if no equivalent element exists;
        return the node holding the (existing or new) element.
        """
        n = self._end.next
        while n is not self._end and self.comp(n.elem, x):
            n = n.next
        if n is not self._end and not self.comp(x, n.elem):
            return n                          # equivalent present; no insert
        node = _OSNode(x)
        node.prev = n.prev
        node.next = n
        n.prev.next = node
        n.prev = node
        self._size += 1
        return node

    def erase(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev
        self._size -= 1

    def erase_value(self, x):
        """std::set::erase(key) — erase the element equivalent to x, if any."""
        n = self._end.next
        while n is not self._end and self.comp(n.elem, x):
            n = n.next
        if n is not self._end and not self.comp(x, n.elem):
            self.erase(n)

    def upper_bound(self, x):
        """First node whose element compares strictly greater than x (x < elem)."""
        n = self._end.next
        while n is not self._end and not self.comp(x, n.elem):
            n = n.next
        return n

    def __iter__(self):
        n = self._end.next
        while n is not self._end:
            yield n.elem
            n = n.next


# ── SortedDoubles: std::set<double> analogue (for arrange_verticals) ──────────

class SortedDoubles:
    def __init__(self):
        self.data = []

    def insert(self, x):
        i = bisect.bisect_left(self.data, x)
        if i == len(self.data) or self.data[i] != x:
            self.data.insert(i, x)

    def upper_bound(self, x):
        """Index of first element > x (an iterator into self.data)."""
        return bisect.bisect_right(self.data, x)

    def find(self, x):
        i = bisect.bisect_left(self.data, x)
        return i if i < len(self.data) and self.data[i] == x else len(self.data)


# ── SegmentTree: the sweep-line status (arrange.C:401-442) ─────────────────────

class SegmentNode:
    """Mirrors class SegmentNode in arrange.h:23."""
    __slots__ = ('s',)

    def __init__(self, s=None):
        self.s = s


def _segment_order(a, b):
    """SegmentOrder::operator() arrange.C:401 — a < b in the sweep-line order."""
    x = max(a.s.tail().x, b.s.tail().x)
    return a.s.below(b.s, x)


class SegmentTree:
    """Mirrors class SegmentTree in arrange.h:88 / arrange.C:407."""

    def __init__(self):
        self.data = OrderedSet(_segment_order)

    def insert(self, s):
        s.node = self.data.insert(SegmentNode(s))

    def remove(self, s):
        self.data.erase(s.node)

    def swap(self, s, t):
        s.node, t.node = t.node, s.node
        s.node.elem.s = s
        t.node.elem.s = t

    def succ(self, s):
        it = s.node.next
        return None if it is self.data.end() else it.elem.s

    def pred(self, s):
        if s.node is self.data.begin():
            return None
        return s.node.prev.elem.s


# ── Event / Eventheap (arrange.C:444-499) ─────────────────────────────────────

INSERT, SHIFT, REMOVE, SWAP, CHECK = range(5)


class Event:
    """Mirrors class Event in arrange.h:115."""
    __slots__ = ('type', 'x', 'a', 'b')

    def __init__(self, type_=None, x=0.0, a=None, b=None):
        self.type = type_
        self.x = x
        self.a = a
        self.b = b


def event_less(A, B):
    """Event::operator< arrange.C:444 — A < B (defines the max-heap order)."""
    if A.x > B.x:
        return True
    if A.x < B.x:
        return False
    flag1 = (A.a.vertical() or (A.type == INSERT and not B.a.vertical()) or
             B.type == REMOVE or B.type == SHIFT)
    flag2 = (B.a.vertical() or (B.type == INSERT and not A.a.vertical()) or
             A.type == REMOVE or A.type == SHIFT)
    return flag1 and not flag2


class _HeapEvent:
    """Wrapper so heapq (a min-heap) pops the C++ max element per event_less."""
    __slots__ = ('ev',)

    def __init__(self, ev):
        self.ev = ev

    def __lt__(self, other):
        return event_less(other.ev, self.ev)


class Eventheap:
    """Mirrors class Eventheap in arrange.h:127 / arrange.C:457."""

    def __init__(self, segments):
        self.h = []
        for s in segments:
            if s.tail() != s.head():
                s.ip = 0
                heapq.heappush(self.h, _HeapEvent(Event(INSERT, s.tail().x, s)))

    def empty(self):
        return not self.h

    def pop(self):
        return heapq.heappop(self.h).ev

    def push(self, type_, x, a, b=None):
        heapq.heappush(self.h, _HeapEvent(Event(type_, x, a, b)))


# ── Edge (arrange.C:501-617) ──────────────────────────────────────────────────

class Edge:
    """Mirrors class Edge in arrange.h:143."""
    __slots__ = ('segment', 'tail', 'in_', 'traversed', 'twin', 'next',
                 'below', 'above', 'face', 'h', 'ns')

    def __init__(self, isegment, itail, iin, itwin=None, ih=0):
        self.segment = isegment
        self.tail = itail
        self.in_ = iin
        self.traversed = False
        self.twin = itwin
        self.next = None
        self.below = []
        self.above = []
        self.face = None
        self.h = ih
        self.ns = 0

    def inc(self):
        return self.tail.x < self.twin.tail.x

    def tiny(self):
        return self.tail.dist2(self.twin.tail) < 1e-14

    def __lt__(self, b):
        return self.h < b.h

    def set_heights(self, h0):
        if self.h > 0:
            return h0
        for e in self.below:
            h0 = e.set_heights(h0)
        self.h = self.twin.h = h0
        return h0 + 1

    def rank(self):
        if self.twin.tail.x < self.tail.x:
            return 0
        elif self.twin.tail.x > self.tail.x:
            return 2
        elif self.twin.tail.y > self.tail.y:
            return 1
        else:
            return 3

    def contains(self, p):
        in_ = False
        e = self
        while True:
            if e.above_point(p):
                in_ = not in_
            e = e.twin.next
            if e is self:
                break
        return in_

    def above_point(self, p):
        a = self.tail
        b = self.twin.tail
        if p.x == a.x:
            return False
        inc = b.x > a.x
        if (p.x < a.x or p.x > b.x) if inc else (p.x < b.x or p.x > a.x):
            return False
        if p.x == b.x:
            c = self.twin.next.twin.tail
            if (c.x < b.x) if inc else (c.x > b.x):
                return False
        return self.segment.y(p.x, False) > p.y

    def discretize(self, tol, res):
        if self.segment.vertical() or self.tail.x == self.twin.tail.x:
            res.append(self.tail)
            res.append(self.twin.tail)
            return
        xt = self.tail.x
        xh = self.twin.tail.x
        if self.inc():
            self.segment.discretize(xt, xh, tol, res)
        else:
            points = []
            self.segment.discretize(xh, xt, tol, points)
            for i in range(len(points) - 1, -1, -1):
                res.append(points[i])

    def restrict(self, res):
        e = self
        while True:
            te = e.tail
            he = e.twin.tail
            ts = te if te < he else he
            hs = he if te < he else te
            s = e.segment
            if s.circle:
                res.append(Segment(ts, hs, s.o, s.r, s.upper, s.in_))
            else:
                res.append(Segment(ts, hs, s.in_))
            e = e.twin.next
            if e is self:
                break

    def null_loop(self):
        e = self
        while True:
            if e.in_:
                return False
            e = e.twin.next
            if e is self:
                break
        return True

    def loop_length(self):
        e = self
        n = 0
        while True:
            n += 1
            e = e.twin.next
            if e is self:
                break
        return n

    def bounding_box(self, bbox):
        bbox[0] = min(self.tail.x, self.twin.tail.x)
        bbox[1] = max(self.tail.x, self.twin.tail.x)
        bbox[2] = min(self.tail.y, self.twin.tail.y)
        bbox[3] = max(self.tail.y, self.twin.tail.y)
        if not self.segment.vertical():
            # Segment.bounding_box(xs, xe, bbox+2): updates the y-range in place
            sub = [bbox[2], bbox[3]]
            self.segment.bounding_box(bbox[0], bbox[1], sub)
            bbox[2], bbox[3] = sub[0], sub[1]


def edge_order(a, b):
    """edge_order() arrange.C:1262."""
    if a.tail < b.tail:
        return True
    if b.tail < a.tail:
        return False
    ar = a.rank()
    br = b.rank()
    if ar < br:
        return True
    elif ar > br:
        return False
    return (a.h < b.h) if ar < 2 else (b.h < a.h)


def edge_tail_order(a, b):
    """edge_tail_order() arrange.C:1276."""
    return a.tail.y < b.tail.y


def _edge_set_order(a, b):
    """EdgeOrder::operator() arrange.h:175 — a < b for the embed sweep set."""
    if a.segment is not None:
        return a.h < b.h
    return a.tail.y < b.segment.y(a.tail.x, False)


# ── Face (arrange.C:619-697) ──────────────────────────────────────────────────

class Face:
    """Mirrors class Face in arrange.h:183."""
    __slots__ = ('loops', 'in_', 'visited', 'cn', 'bbox')

    def __init__(self):
        self.loops = []
        self.in_ = True
        self.visited = False
        self.cn = 0
        self.bbox = [0.0, 0.0, 0.0, 0.0]

    def form_loop(self, e):
        if not self.loops:
            e.bounding_box(self.bbox)
        self.loops.append(e)
        f = e
        while not f.traversed:
            f.traversed = True
            f.face = self
            if not f.tiny():
                self.in_ = self.in_ and f.in_
            bboxf = [0.0, 0.0, 0.0, 0.0]
            f.bounding_box(bboxf)
            self.bbox[0] = min(self.bbox[0], bboxf[0])
            self.bbox[1] = max(self.bbox[1], bboxf[1])
            self.bbox[2] = min(self.bbox[2], bboxf[2])
            self.bbox[3] = max(self.bbox[3], bboxf[3])
            f = f.twin.next

    def traverse(self, boundary):
        for e0 in self.loops:
            points = []
            boundary.append(points)
            e = e0
            while True:
                points.append(e.tail)
                e = e.twin.next
                if e is e0:
                    break

    def discretize(self, tol, boundary, dmin=0.0):
        for e0 in self.loops:
            points = []
            e = e0
            n = 0
            while True:
                e.discretize(tol, points)
                e = e.twin.next
                nn = len(points)
                if n > 0 and nn > n and points[n - 1].x == points[n].x:
                    points[n] = Point(points[n].x, points[n - 1].y)
                n = nn
                if e is e0:
                    break
            points[n - 1] = points[0]
            if dmin == 0.0:
                boundary.append(points)
            else:
                loop = [points[0]]
                boundary.append(loop)
                for i in range(1, len(points)):
                    p = loop[-1]
                    q = points[i]
                    if abs(p.x - q.x) > dmin or abs(p.y - q.y) > dmin:
                        loop.append(q)

    def contains(self, p):
        if (not self.loops or not bbox_contains(self.bbox, p) or
                not self.loops[0].contains(p)):
            return False
        for i in range(1, len(self.loops)):
            if self.loops[i].contains(p):
                return False
        return True


def bbox_contains(bbox, p):
    """bbox_contains() arrange.C:693."""
    return bbox[0] <= p.x <= bbox[1] and bbox[2] <= p.y <= bbox[3]


# ── Arrangement (arrange.C:699-1259) ──────────────────────────────────────────

class Arrangement:
    """Mirrors class Arrangement in arrange.h:201."""

    def __init__(self):
        self.edges = []
        self.sedges = []
        self.faces = []
        self.nv = 0
        self.nc = 0

    def arrange(self, segments):
        """arrange() arrange.C:707."""
        self.split_near_vertical(segments)
        self.sweep(segments)
        self.set_heights()
        self.embed()
        self.form_vertices()
        self.form_faces()

    def split_near_vertical(self, segments):
        """split_near_vertical() arrange.C:717."""
        n = len(segments)
        for i in range(n):
            s = segments[i]
            if s.np == 2:
                xt = s.points[0].x
                xh = s.points[1].x
                if xt < xh and math.nextafter(xt, xh) == xh:
                    yt = s.points[0].y
                    yh = s.points[1].y
                    if abs(yt - yh) > 1e-14:
                        p = Point(xh, yt)
                        q = Point(xh, yh)
                        s.points[1] = p
                        segments.append(Segment(p, q, s.in_))

    def sweep(self, segments):
        """sweep() arrange.C:736."""
        sweepline = SegmentTree()
        events = Eventheap(segments)
        while not events.empty():
            e = events.pop()
            if e.type == INSERT:
                self.insert(e.x, e.a, events, sweepline)
            elif e.type == SHIFT:
                self.shift(e.x, e.a, events, sweepline)
            elif e.type == REMOVE:
                self.remove(e.x, e.a, events, sweepline)
            elif e.type == SWAP:
                self.swap(e.x, e.a, e.b, events, sweepline)
            elif e.type == CHECK:
                self.check(e.x, e.a, e.b, events, sweepline)

    def insert(self, x, a, events, sweepline):
        """insert() arrange.C:762."""
        if a.vertical():
            self.forward_edge(a, a.tail())
            self.backward_edge(a, a.head())
            return
        sweepline.insert(a)
        pred = sweepline.pred(a)
        succ = sweepline.succ(a)
        self.forward_edge(a, a.tail(), pred, succ)
        self.post_check(x, pred, a, events)
        self.post_check(x, a, succ, events)
        events.push(SHIFT, a.ub(), a)

    def shift(self, x, a, events, sweepline):
        """shift() arrange.C:778."""
        if x < a.head().x:
            a.shift()
            self.post_check(x, sweepline.pred(a), a, events)
            self.post_check(x, a, sweepline.succ(a), events)
            events.push(SHIFT, a.ub(), a)
        else:
            events.push(REMOVE, a.head().x, a)

    def remove(self, x, a, events, sweepline):
        """remove() arrange.C:791."""
        pred = sweepline.pred(a)
        succ = sweepline.succ(a)
        sweepline.remove(a)
        self.backward_edge(a, a.head(), pred, succ)
        self.post_check(x, pred, succ, events)

    def swap(self, x, a, b, events, sweepline):
        """swap() arrange.C:800."""
        if b is not sweepline.succ(a):
            return
        y = a.y(x) if abs(a.dy(x)) < abs(b.dy(x)) else b.y(x)
        p = Point(x, y)
        pred = sweepline.pred(a)
        succ = sweepline.succ(b)
        sweepline.swap(a, b)
        self.backward_edge(a, p, pred, b)
        self.backward_edge(b, p, a, succ)
        self.forward_edge(b, p, pred, a)
        self.forward_edge(a, p, b, succ)
        self.post_check(x, pred, b, events)
        self.post_check(x, a, succ, events)
        if a.circle or b.circle:
            self.post_check(x, b, a, events)

    def check(self, x, a, b, events, sweepline):
        """check() arrange.C:819."""
        if a.head().x <= x or b.head().x <= x or b is not sweepline.succ(a):
            return
        if x >= b.lb() and x >= a.lb() and b.below(a, x):
            events.push(SWAP, x, a, b)
        else:
            found, nx = a.next(b, x)
            if found:
                events.push(SWAP, nx, a, b)

    def post_check(self, x, a, b, events):
        """post_check() arrange.C:833."""
        if a and b:
            events.push(CHECK, x, a, b)

    def forward_edge(self, s, p, pred=None, succ=None):
        """forward_edge() arrange.C:840."""
        e = Edge(s, p, s.in_)
        self.edges.append(e)
        s.edge = e
        if pred:
            pred.edge.above.append(e)
            e.below.append(pred.edge)
        if succ:
            succ.edge.below.append(e)
            e.above.append(succ.edge)

    def backward_edge(self, s, p, pred=None, succ=None):
        """backward_edge() arrange.C:856."""
        e = Edge(s, p, not s.in_, s.edge)
        self.edges.append(e)
        s.edge.twin = e
        if pred:
            pred.edge.above.append(s.edge)
            s.edge.below.append(pred.edge)
        if succ:
            succ.edge.below.append(s.edge)
            s.edge.above.append(succ.edge)

    def set_heights(self):
        """set_heights() arrange.C:872."""
        h = 1
        for e in self.edges:
            if e.inc() and not e.above:
                h = e.set_heights(h)

    def embed(self):
        """embed() arrange.C:882."""
        in_ = []
        out = []
        vertical = []
        sweep = OrderedSet(_edge_set_order)
        n = len(self.edges)
        for i in range(n):
            e = self.edges[i]
            er = e.rank()
            if er == 0:
                in_.append(e)
            elif er == 1:
                vertical.append(e)
            elif er == 2:
                out.append(e)
            if i == n - 1 or e.tail.x < self.edges[i + 1].tail.x:
                self.embed_aux(in_, out, vertical, sweep)
                in_ = []
                out = []
                vertical = []

    def embed_aux(self, in_, out, vertical, sweep):
        """
        embed_aux() arrange.C:925.

        sweep.erase(in[i]) is a value-erase: each in-edge shares its height h
        with the out-edge (its twin) that was inserted on a previous column, so
        the comparator (h-equality) locates and removes it.
        """
        for e in in_:
            sweep.erase_value(e)
        self.intersect_verticals(in_, out, vertical, sweep)
        self.adjust_endpoints(in_, out, vertical, sweep)
        self.arrange_verticals(in_, out, vertical)
        for e in out:
            sweep.insert(e)
        self.add_embed_edges(in_, out, vertical)

    def intersect_verticals(self, in_, out, vertical, sweep):
        """intersect_verticals() arrange.C:938."""
        for v in vertical:
            is_ = edge_above(v.tail, in_, out, sweep)
            ie = edge_above(v.twin.tail, in_, out, sweep)
            if is_ is not sweep.end() and (ie is sweep.end() or is_.elem < ie.elem):
                self.intersect_sweep(v.tail.x, is_, ie, in_, out, sweep)
            elif ie is not sweep.end() and (is_ is sweep.end() or ie.elem < is_.elem):
                self.intersect_sweep(v.tail.x, ie, is_, in_, out, sweep)
        self.intersect_verticals_degenerate(in_, out, sweep)

    def intersect_verticals_degenerate(self, in_, out, sweep):
        """intersect_verticals_degenerate() arrange.C:953."""
        edges = list(in_) + list(out)
        edges.sort(key=lambda e: e.tail.y)
        for i in range(len(edges) - 1):
            if edges[i].tail.y == edges[i + 1].tail.y:
                is_ = sweep.upper_bound(edges[i])
                ie = sweep.upper_bound(edges[i + 1])
                if is_ is not sweep.end() and (ie is sweep.end() or is_.elem < ie.elem):
                    self.intersect_sweep(edges[i].tail.x, is_, ie, in_, out, sweep)
                elif ie is not sweep.end() and (is_ is sweep.end() or ie.elem < is_.elem):
                    self.intersect_sweep(edges[i].tail.x, ie, is_, in_, out, sweep)

    def intersect_sweep(self, x, is_, ie, in_, out, sweep):
        """intersect_sweep() arrange.C:973."""
        while is_ is not ie:
            e = is_.elem
            p = Point(x, e.segment.y(x, False))
            f = self.split_edge(e, p)
            in_.append(f.twin)
            out.append(e)
            os = is_
            is_ = is_.next
            sweep.erase(os)

    def adjust_endpoints(self, in_, out, vertical, sweep):
        """adjust_endpoints() arrange.C:988."""
        I = OrderedSet(_edge_set_order)
        O = OrderedSet(_edge_set_order)
        i = 0
        j = 0
        while i < len(in_) or j < len(out):
            while i < len(in_):
                self.adjust_endpoint(in_[i], I, vertical)
                self.pinch(in_[i], I, O, in_, out, sweep)
                i += 1
            while j < len(out):
                self.adjust_endpoint(out[j], O, vertical)
                self.pinch(out[j], I, O, in_, out, sweep)
                j += 1

    def adjust_endpoint(self, e, E, vertical):
        """adjust_endpoint() arrange.C:1007."""
        ie = E.insert(e)
        self.adjust_endpoint1(ie, E, vertical)
        self.adjust_endpoint2(ie, E, vertical)

    def adjust_endpoint1(self, ie, E, vertical):
        """adjust_endpoint1() arrange.C:1014."""
        t = ie.elem.tail
        ia = ie.next
        if ia is not E.end() and ia.elem.tail.y < t.y:
            cflag = False
            de = abs(ie.elem.segment.dy(t.x))
            ib = ia
            while ib is not E.end() and ib.elem.tail.y < t.y:
                cflag = abs(ib.elem.segment.dy(t.x)) < de
                if cflag:
                    break
                ib = ib.next
            p = ib.elem.tail if cflag else t
            i = ie if cflag else ia
            while i is not ib:
                if i.elem.tail.y != p.y:
                    vertical.append(self.split_edge(i.elem, p))
                i = i.next

    def adjust_endpoint2(self, ie, E, vertical):
        """adjust_endpoint2() arrange.C:1038."""
        t = ie.elem.tail
        ia = ie.prev
        if ie is not E.begin() and ia.elem.tail.y > t.y:
            cflag = False
            de = abs(ie.elem.segment.dy(t.x))
            ib = ia
            while ib.elem.tail.y > t.y:
                cflag = abs(ib.elem.segment.dy(t.x)) < de
                if cflag or ib is E.begin():
                    break
                ib = ib.prev
            p = ib.elem.tail if cflag else t
            if cflag or ib.elem.tail.y <= t.y:
                ib = ib.next
            i = ie if cflag else ia
            while True:
                if i.elem.tail.y != p.y:
                    vertical.append(self.split_edge(i.elem, p))
                if i is ib:
                    break
                i = i.prev

    def pinch(self, e, I, O, in_, out, sweep):
        """pinch() arrange.C:1066."""
        x = e.tail.x
        ep = sweep.upper_bound(e)
        if ep is not sweep.end():
            i = I.upper_bound(ep.elem)
            o = O.upper_bound(ep.elem)
            if i is not I.end() and i.elem.tail.y <= e.tail.y:
                self.intersect_sweep(x, ep, sweep.upper_bound(i.elem), in_, out, sweep)
                ep = sweep.upper_bound(e)
            if o is not O.end() and o.elem.tail.y <= e.tail.y:
                self.intersect_sweep(x, ep, sweep.upper_bound(o.elem), in_, out, sweep)
        ep = sweep.upper_bound(e)
        if ep is sweep.begin():
            return
        em = ep.prev
        i = I.upper_bound(em.elem)
        o = O.upper_bound(em.elem)
        if i is not I.begin():
            i = i.prev
            if i.elem.tail.y >= e.tail.y:
                self.intersect_sweep(x, sweep.upper_bound(i.elem), ep, in_, out, sweep)
                ep = sweep.upper_bound(e)
        if o is not O.begin():
            o = o.prev
            if o.elem.tail.y >= e.tail.y:
                self.intersect_sweep(x, sweep.upper_bound(o.elem), ep, in_, out, sweep)

    def arrange_verticals(self, in_, out, vertical):
        """arrange_verticals() arrange.C:1100."""
        if not vertical:
            return
        unique_verticals(vertical)
        if not vertical:                          # unique_verticals can empty it
            return
        x = vertical[0].tail.x
        y = SortedDoubles()
        for e in in_:
            y.insert(e.tail.y)
        for e in out:
            y.insert(e.tail.y)
        n = len(vertical)
        for i in range(n):
            y.insert(vertical[i].tail.y)
            y.insert(vertical[i].twin.tail.y)
        for i in range(n):
            v = vertical[i]
            ys = y.upper_bound(v.tail.y)
            ye = y.find(v.twin.tail.y)
            while y.data[ys] < y.data[ye]:
                vertical.append(self.split_edge(v, Point(x, y.data[ys])))
                ys += 1
        for i in range(len(vertical)):
            vertical[i].h = vertical[i].twin.h = i

    def split_edge(self, e, p):
        """split_edge() arrange.C:1129."""
        f = Edge(e.segment, e.tail, e.in_, None, e.h)
        f.ns = e.ns
        ft = Edge(e.segment, p, not e.in_, f, e.h)
        f.twin = ft
        e.tail = p
        self.edges.append(f)
        self.edges.append(ft)
        if f.tail.x < p.x:
            self.sedges[e.ns] = f
        return f if f.tail < f.twin.tail else ft

    def add_embed_edges(self, in_, out, vertical):
        """add_embed_edges() arrange.C:1143."""
        nedges = list(in_) + list(out)
        for v in vertical:
            nedges.append(v)
            nedges.append(v.twin)
        nedges.sort(key=functools.cmp_to_key(
            lambda a, b: -1 if edge_order(a, b) else (1 if edge_order(b, a) else 0)))
        ns = len(self.sedges)
        for e in nedges:
            e.ns = ns
            ns += 1
            if e.tail != e.twin.tail:
                self.sedges.append(e)

    def form_vertices(self):
        """form_vertices() arrange.C:1169."""
        s = 0
        e = 1
        n = len(self.sedges)
        while s < n:
            if e == n or self.sedges[s].tail != self.sedges[e].tail:
                self.form_vertex(s, e)
                s = e
            e += 1

    def form_vertex(self, s, e):
        """form_vertex() arrange.C:1181."""
        for i in range(s, e - 1):
            self.sedges[i].next = self.sedges[i + 1]
        self.sedges[e - 1].next = self.sedges[s]

    def form_faces(self):
        """form_faces() arrange.C:1188."""
        self.faces.append(Face())
        s = 0
        e = 1
        n = len(self.sedges)
        while s < n:
            if e == n or self.sedges[s].tail != self.sedges[e].tail:
                self.form_faces_vertex(s, e)
                s = e
            e += 1

    def form_faces_vertex(self, s, e):
        """form_faces_vertex() arrange.C:1201."""
        self.nv += 1
        traversed = any(self.sedges[i].traversed for i in range(s, e))
        if not traversed:
            self.nc += 1
            enc = self.enclosing_face(self.sedges[s].tail)
            enc.form_loop(self.sedges[s])
        for i in range(s, e):
            if not self.sedges[i].traversed:
                f = Face()
                self.faces.append(f)
                f.form_loop(self.sedges[i])

    def enclosing_face(self, p, inflag=True):
        """enclosing_face() arrange.C:1221."""
        for i in range(1, len(self.faces)):
            if self.faces[i].contains(p):
                return self.faces[i] if (inflag or self.faces[i].in_) else None
        return self.faces[0]

    def set_crossing_numbers(self, f0, cn0):
        """set_crossing_numbers() arrange.C:1229."""
        cnmax = 10 + len(self.faces)
        for f in self.faces:
            f.cn = cnmax
        f0.cn = cn0
        if self.faces[0] is not f0:
            self.faces[0].cn = cnmax - 1
        st = [f0]
        while st:
            f = st.pop()
            for e0 in f.loops:
                e = e0.twin.next
                while True:
                    g = e.twin.face
                    if g.cn == cnmax and not e.tiny():
                        g.cn = f.cn + 1 if e.in_ else f.cn - 1
                        st.append(g)
                    e = e.twin.next
                    if e is e0:
                        break

    def planar(self):
        """planar() arrange.C:1257."""
        return self.nv - len(self.sedges) // 2 + len(self.faces) - 1 - self.nc == 0


# ── free functions (arrange.C:1281-1319) ──────────────────────────────────────

def edge_above(p, in_, out, sweep):
    """edge_above() arrange.C:1281.  Returns a node iterator into sweep."""
    for e in in_:
        if e.tail == p:
            return sweep.upper_bound(e)
    for e in out:
        if e.tail == p:
            return sweep.upper_bound(e)
    ep = Edge(None, p, True)
    return sweep.upper_bound(ep)


def unique_verticals(vertical):
    """unique_verticals() arrange.C:1293 — drop duplicate opposite-in verticals."""
    uvertical = []
    i = 0
    while i < len(vertical):
        flag = True
        j = i + 1
        while flag and j < len(vertical):
            if (vertical[i].tail == vertical[j].tail and
                    vertical[i].twin.tail == vertical[j].twin.tail and
                    vertical[i].in_ == (not vertical[j].in_)):
                vertical[j] = vertical[-1]
                vertical.pop()
                flag = False
            else:
                j += 1
        if flag:
            uvertical.append(vertical[i])
        i += 1
    vertical[:] = uvertical


def arrange(segments):
    """arrange() arrange.C:1312 — build and return the planar arrangement."""
    res = Arrangement()
    res.arrange(segments)
    return res
