# SPDX-License-Identifier: LGPL-2.1-or-later
# A Python port of HIPAIR's mtriangulate.h / mtriangulate.C.
# The original algorithm and its C++ implementation are by Elisha Sacks and
# Leo Joskowicz (https://www.cs.purdue.edu/archives/2008/eps/hipair.html).
# Port (c) 2026 Brad Eric Hollister. Released under the LGPL-2.1-or-later with
# Elisha Sacks's permission (2026-12-15).

"""
mtriangulate.py — direct port of mtriangulate.h / mtriangulate.C

Polygon triangulation by the classic two-phase method: make the polygon
y-monotone (sweep that adds diagonals at merge/split vertices), then
triangulate each monotone piece with a stack.

Reuses OrderedSet (the std::set analogue) from arrange.py for the sweep
status PEdgeSet.  C++ out-parameters become return/append conventions.
"""

from .point import Point, Angle, Triangle, signed_area
from .arrange import OrderedSet

# enum PVertexType (mtriangulate.h:7)
START, END, LEFT, RIGHT, MERGE, SPLIT = range(6)


class PVertex:
    """Mirrors class PVertex in mtriangulate.h:11."""
    __slots__ = ('p', 'edge')

    def __init__(self, ip, iedge=None):
        self.p = ip
        self.edge = iedge

    def __lt__(self, w):
        # mtriangulate.h:14 — p.y < w.p.y || p.y == w.p.y && p.x > w.p.x
        return self.p.y < w.p.y or (self.p.y == w.p.y and self.p.x > w.p.x)

    def type(self):
        """PVertex::type() mtriangulate.C:3."""
        prev = self.edge.next.twin.tail
        next_ = self.edge.twin.tail
        pflag = prev < self
        nflag = self < next_
        if pflag and nflag:
            return RIGHT
        if not pflag and not nflag:
            return LEFT
        rflag = signed_area(prev.p, self.p, next_.p) > 0.0
        if pflag:
            return START if rflag else SPLIT
        return END if rflag else MERGE

    def link(self, w):
        """PVertex::link() mtriangulate.C:17."""
        e = PEdge(self)
        f = PEdge(w, e)
        e.twin = f
        self.insert(e)
        w.insert(f)

    def insert(self, e):
        """PVertex::insert() mtriangulate.C:25 — splice e into the rotational order."""
        ae = Angle(e.twin.tail.p - self.p)
        f = self.edge
        af = Angle(f.twin.tail.p - self.p)
        while True:
            g = f.next
            ag = Angle(g.twin.tail.p - self.p)
            if g is self.edge or (ag != af and ae.in_arc(ag, af)):
                f.next = e
                e.next = g
                return
            f = g
            af = ag


class PEdge:
    """Mirrors class PEdge in mtriangulate.h:35."""
    __slots__ = ('tail', 'helper', 'twin', 'next', 'flag', 'in_', 'node')

    def __init__(self, itail=None, itwin=None, inext=None, iflag=False):
        self.tail = itail
        self.helper = None
        self.twin = itwin
        self.next = inext
        self.flag = iflag
        self.in_ = False
        self.node = None

    def left(self, p):
        """PEdge::left() mtriangulate.C:48 — is the edge left of point p?"""
        t = self.tail.p
        h = self.twin.tail.p
        if t.x == h.x:
            return t.x < p.x
        x = t.x + (p.y - t.y) * (h.x - t.x) / (h.y - t.y)
        return x < p.x

    def monotonic_loop(self, pl, pr):
        """PEdge::monotonic_loop() mtriangulate.C:57 — split a monotone loop into chains."""
        e = self.twin.next
        while True:
            pl.append(e.tail.p)
            f = e.twin.next
            if e.tail < f.tail:
                break
            e.flag = True
            e = f
        while not e.flag:
            pr.append(e.tail.p)
            e.flag = True
            e = e.twin.next
        pr.reverse()


def _pedge_order(a, b):
    """PEdgeOrder::operator() mtriangulate.C:43 — a < b in the sweep order."""
    return a.left(b.tail.p) if a.in_ else (not b.left(a.tail.p))


# ── triangulate (mtriangulate.C:76-114) ───────────────────────────────────────

def triangulate(region, triangles):
    """triangulate() mtriangulate.C:76.  Appends Triangle objects to `triangles`."""
    vertices = []
    form_loops(region, vertices)
    if len(vertices) > 3:
        make_y_monotonic(vertices)
    if len(vertices) > 2:
        triangulate_monotonic(vertices, triangles)


def form_loops(region, vertices):
    """form_loops() mtriangulate.C:87."""
    for loop in region:
        form_loop(loop, vertices)


def form_loop(polygon, vertices):
    """form_loop() mtriangulate.C:93 — build the half-edge loop for one polygon."""
    n = len(vertices)
    np = n
    m = len(polygon)
    if m < 3:
        return
    for i in range(m):
        if i == 0 or (vertices[n - 1].p.dist2(polygon[i]) > 1e-12 and
                      polygon[0] != polygon[i]):
            v = PVertex(polygon[i])
            v.edge = PEdge(v)
            v.edge.next = PEdge(v, None, v.edge, True)
            vertices.append(v)
            n += 1
    ip = n - 1
    for i in range(np, n):
        in_ = i + 1 if i < n - 1 else np
        vertices[i].edge.twin = vertices[in_].edge.next
        vertices[i].edge.next.twin = vertices[ip].edge
        ip = i


def make_y_monotonic(vertices):
    """make_y_monotonic() mtriangulate.C:116."""
    # sort by vertex_order(v, w) == (*w < *v): topmost (then leftmost) first
    vertices.sort(key=_VertexKey)
    sweep = OrderedSet(_pedge_order)
    diagonals = []
    for v in vertices:
        t = v.type()
        if t == START:
            handle_start(v, sweep)
        elif t == END:
            handle_end(v, sweep, diagonals)
        elif t == LEFT:
            handle_left(v, sweep, diagonals)
        elif t == RIGHT:
            handle_right(v, sweep, diagonals)
        elif t == MERGE:
            handle_merge(v, sweep, diagonals)
        elif t == SPLIT:
            handle_split(v, sweep, diagonals)
    for i in range(0, len(diagonals), 2):
        diagonals[i].link(diagonals[i + 1])


class _VertexKey:
    """Sort key implementing vertex_order(v, w) == (*w < *v) (mtriangulate.h:55)."""
    __slots__ = ('v',)

    def __init__(self, v):
        self.v = v

    def __lt__(self, other):
        return other.v < self.v          # *other < *self  ->  self comes first


def handle_start(v, sweep):
    """handle_start() mtriangulate.C:147."""
    e = v.edge
    e.node = sweep.insert(e)
    e.in_ = True
    e.helper = v


def handle_end(v, sweep, diagonals):
    """handle_end() mtriangulate.C:155."""
    d = v.edge.next.twin
    check_diagonal(v, d.helper, diagonals)
    sweep.erase(d.node)


def handle_left(v, sweep, diagonals):
    """handle_left() mtriangulate.C:162."""
    d = v.edge.next.twin
    e = v.edge
    check_diagonal(v, d.helper, diagonals)
    sweep.erase(d.node)
    e.node = sweep.insert(e)
    e.in_ = True
    e.helper = v


def handle_right(v, sweep, diagonals):
    """handle_right() mtriangulate.C:172."""
    f = find_left(v, sweep)
    check_diagonal(v, f.helper, diagonals)
    f.helper = v


def handle_merge(v, sweep, diagonals):
    """handle_merge() mtriangulate.C:179."""
    d = v.edge.next.twin
    check_diagonal(v, d.helper, diagonals)
    sweep.erase(d.node)
    f = find_left(v, sweep)
    check_diagonal(v, f.helper, diagonals)
    f.helper = v


def handle_split(v, sweep, diagonals):
    """handle_split() mtriangulate.C:189."""
    e = v.edge
    f = find_left(v, sweep)
    diagonals.append(v)
    diagonals.append(f.helper)
    f.helper = v
    e.node = sweep.insert(e)
    e.in_ = True
    e.helper = v


def find_left(v, sweep):
    """find_left() mtriangulate.C:200 — edge immediately left of v in the sweep."""
    node = sweep.upper_bound(v.edge)
    return node.prev.elem


def check_diagonal(v, w, diagonals):
    """check_diagonal() mtriangulate.C:207."""
    if w.type() == MERGE:
        diagonals.append(v)
        diagonals.append(w)


def triangulate_monotonic(vertices, triangles):
    """triangulate_monotonic(vertices) mtriangulate.C:231."""
    for v in vertices:
        e0 = v.edge
        e = e0
        while True:
            if not e.flag:
                pl = []
                pr = []
                e.monotonic_loop(pl, pr)
                triangulate_monotonic_chains(pl, pr, triangles)
            e = e.next
            if e is e0:
                break


def triangulate_monotonic_chains(pl, pr, triangles):
    """triangulate_monotonic(pl, pr) mtriangulate.C:247 (renamed; overload)."""
    rflag = True
    nl = 0
    nr = 1
    lmax = len(pl)
    rmax = len(pr)
    stack = [pr[0]]
    while nl < lmax and nr < rmax:
        nrflag = pr[nr].y > pl[nl].y
        if rflag and nrflag:
            triangulate_add(pr[nr], stack, rflag, triangles)
            nr += 1
        elif rflag:
            triangulate_pop(pl[nl], stack, triangles)
            nl += 1
        elif nrflag:
            triangulate_pop(pr[nr], stack, triangles)
            nr += 1
        else:
            triangulate_add(pl[nl], stack, rflag, triangles)
            nl += 1
        rflag = nrflag


def triangulate_add(p, stack, rflag, triangles):
    """triangulate_add() mtriangulate.C:268."""
    n = len(stack) - 1
    while n > 0:
        k = signed_area(stack[n - 1], stack[n], p)
        if (k >= 0.0) if rflag else (k <= 0.0):
            break
        triangles.append(Triangle(p, stack[n], stack[n - 1]))
        stack.pop()
        n -= 1
    stack.append(p)


def triangulate_pop(p, stack, triangles):
    """triangulate_pop() mtriangulate.C:283."""
    n = len(stack) - 1
    q = stack[n]
    while n > 0:
        triangles.append(Triangle(p, stack[n], stack[n - 1]))
        n -= 1
    stack.clear()
    stack.append(q)
    stack.append(p)


def delete_loop(vertices):
    """delete_loop() mtriangulate.C:215.  No-op in Python (GC)."""
    pass
