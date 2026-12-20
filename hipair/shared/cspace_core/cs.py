# SPDX-License-Identifier: LGPL-2.1-or-later
# A Python port of HIPAIR's cs.h / cs.C.
# The original algorithm and its C++ implementation are by Elisha Sacks and
# Leo Joskowicz (https://www.cs.purdue.edu/archives/2008/eps/hipair.html).
# Port (c) 2026 Brad Eric Hollister. Released under the LGPL-2.1-or-later with
# Elisha Sacks's permission (2026-12-15).

"""
cs.py — direct port of cs.h / cs.C

Configuration-space contact curves: the ContactFunction (algebraic
contact equations), ContactInterval, Feature, Contact, and the free
functions that assemble exact contact curves between feature pairs.

Built incrementally, mirroring cs.C:
  Part 1 (this section): constants, mod_pi / in_arc, the trig root
          finders (sin_roots / cos_roots / sin_cos_roots), and the
          ContactFunction class (evaluation + domains).
  Later parts: ContactInterval, Feature, Contact, the contact-curve
          assembly pipeline, and form_curves.

Faithful note on the *_domain functions: the C++ keeps a running count n
and only advances it when sin_cos_roots/sin_roots returns true, so roots
from a failed (out-of-range) call are discarded.  We reproduce that by
extending the root list only on a true return.
"""

import math

from .point import Point, Angle
from .arrange import (Segment, line_y, line_intersection,
                      circle_line_intersections, circle_intersections)

# -- constants (cs.h:6-7, arrange.h:9) -----------------------------------------
EPSILON = 1e-14
BIGNUMBER = 1e20
M_PI = math.pi

# -- ContactType enum (cs.h:11) ------------------------------------------------
# enum ContactType { ratl, rlta, rata, rarl, rlra, rara, tata, linear };
RATL = 'ratl'
RLTA = 'rlta'
RATA = 'rata'
RARL = 'rarl'
RLRA = 'rlra'
RARA = 'rara'
TATA = 'tata'
LINEAR = 'linear'


# ── angle / interval helpers (cs.C:1716-1733) ─────────────────────────────────

def mod_pi(alpha, flag=False):
    """mod_pi() cs.C:1716 — wrap to (-pi, pi] (or [-pi,pi) when flag)."""
    k = 2.0 * M_PI
    d = int(alpha / k)
    y = alpha - d * k
    if y > M_PI:
        y -= k
    elif y < -M_PI:
        y += k
    if flag and y == M_PI:
        y = -M_PI
    return y


def in_arc(x, lb, ub):
    """in_arc() cs.C:1730 — scalar arc membership."""
    if lb <= ub:
        return x >= lb and x <= ub
    return x >= lb or x <= ub


# ── trig root finders (cs.C:1677-1714) ────────────────────────────────────────

def sin_roots(a, offset, th, tol=0.0):
    """
    sin_roots() cs.C:1677 — append the two x with sin(x + offset) = a.
    Always writes both roots (clamped when |a|>=1); returns whether a is
    within [-1,1] (to within tol).
    """
    flag = True
    if a >= 1.0:
        as_ = 0.5 * M_PI
        flag = a < 1.0 + tol
    elif a <= -1.0:
        as_ = -0.5 * M_PI
        flag = a > -1.0 - tol
    else:
        as_ = math.asin(a)
    th.append(mod_pi(as_ - offset))
    th.append(mod_pi(M_PI - as_ - offset))
    return flag


def cos_roots(a, offset, th):
    """cos_roots() cs.C:1696 — append the two x with cos(x + offset) = a."""
    if abs(a) >= 1.0:
        return False
    th.append(mod_pi(math.acos(a) - offset))
    th.append(mod_pi(-math.acos(a) - offset))
    return True


def sin_cos_roots(a, b, c, offset, th, tol=0.0):
    """
    sin_cos_roots() cs.C:1705 — solve a*sin(x+offset) + b*cos(x+offset) = -c.
    Returns False (writing nothing) when a==b==0.
    """
    if a == 0.0 and b == 0.0:
        return False
    g, gamma = Point(a, b).polar()        # Point(a,b).polar(g, gamma)
    return sin_roots(-c / g, offset + gamma, th, tol)


# ── ContactFunction (cs.h:13, cs.C:1-137) ─────────────────────────────────────

class ContactFunction:
    """
    Mirrors class ContactFunction in cs.h:13.
      type — one of the RATL..LINEAR constants
      p[10] — algebraic coefficients
      in_   — which side is the obstacle
    """
    __slots__ = ('type', 'p', 'in_')

    def __init__(self, iin=None):
        # ContactFunction()           -> uninitialised
        # ContactFunction(bool iin)   -> type=linear, in=iin  (cs.h:16)
        if iin is None:
            self.type = None
        else:
            self.type = LINEAR
        self.p = [0.0] * 10
        self.in_ = iin if iin is not None else False

    def vertical(self):
        """vertical() cs.h:17."""
        return self.type == LINEAR and self.p[1] == 0.0

    def copy(self):
        """Value copy — C++ ContactFunction is copied into each Contact by value."""
        g = ContactFunction()
        g.type = self.type
        g.p = list(self.p)
        g.in_ = self.in_
        return g

    def y(self, x, flag=None):
        """
        y() cs.C:3.  flag, when given as a 1-element list, receives the
        validity bit (mirrors the C++ `bool &flag` out-parameter).
        """
        loc = [True]
        t = self.type
        if t in (RARA, RARL, RLRA):
            v = self.y_rr(x, loc)
        elif t == RATA:
            v = self.y_rata(x, loc)
        elif t == RATL:
            v = self.p[1] * math.cos(x + self.p[0]) + self.p[2]
        elif t == RLTA:
            v = self.y_rlta(x, loc)
        elif t == TATA:
            v = self.y_tata(x, loc)
        elif t == LINEAR:
            v = (-self.p[2] / self.p[0] if self.p[1] == 0.0
                 else -(self.p[0] * x + self.p[2]) / self.p[1])
        else:
            v = 0.0
        if flag is not None:
            flag[0] = loc[0]
        return v

    def y_rr(self, x, flag):
        """y_rr() cs.C:22."""
        s = math.sin(x)
        c = math.cos(x)
        p = self.p
        u = p[0] * s + p[1] * c + p[2]
        v = p[0] * c - p[1] * s + p[3]
        w = p[4] * s + p[5] * c + p[6]
        th = []
        flag[0] = sin_cos_roots(u, v, w, 0.0, th)
        if not th:                       # a==b==0: nothing written (cs.C reads garbage)
            return 0.0
        return th[0] if p[7] == 0.0 else th[1]

    def y_rata(self, x, flag):
        """y_rata() cs.C:32."""
        p = self.p
        temp1 = p[5] - p[1] * math.sin(x + p[2])
        temp2 = p[4] - temp1 * temp1
        if temp2 < 0.0:
            flag[0] = False
            temp3 = 0.0
        else:
            temp3 = p[3] * math.sqrt(temp2)
        return p[0] + p[1] * math.cos(x + p[2]) + temp3

    def y_rlta(self, x, flag):
        """y_rlta() cs.C:46."""
        p = self.p
        temp = math.sin(x + p[1])
        if temp == 0.0:
            flag[0] = False
            temp = 1e-10
        return p[3] + (p[0] * math.cos(x + p[1]) - p[2]) / temp

    def y_tata(self, x, flag):
        """y_tata() cs.C:56."""
        p = self.p
        x1 = p[3] - p[2]
        x2 = p[3] + p[2]
        if x == x1 or x == x2:
            return p[0]
        if (x < x1 and x < x2) or (x > x1 and x > x2):
            flag[0] = False
            return p[0]
        d = p[2] * p[2] - (p[3] - x) * (p[3] - x)
        if d < 0.0:
            flag[0] = False
            return p[0]
        return p[0] + p[1] * math.sqrt(d)

    # -- domains (cs.C:74-137) -----------------------------------------------
    def rara_domain(self, res):
        """rara_domain() cs.C:74."""
        if self.vertical():
            return
        p = self.p
        x = []
        tmp = []
        if sin_cos_roots(p[4], p[5], p[8], 0.0, tmp, 1e-10):
            x.extend(tmp)
        tmp = []
        if sin_cos_roots(p[4], p[5], p[9], 0.0, tmp, 1e-10):
            x.extend(tmp)
        self.domain_aux(x, res)

    def rarl_domain(self, res):
        """rarl_domain() cs.C:86."""
        p = self.p
        u = p[0] * p[2] - p[1] * p[3]
        v = p[1] * p[2] + p[0] * p[3]
        w = 0.5 * (p[0] * p[0] + p[1] * p[1] + p[2] * p[2] + p[3] * p[3]
                   - p[6] * p[6])
        x = []
        tmp = []
        if sin_cos_roots(u, v, w, 0.0, tmp):
            x.extend(tmp)
        self.domain_aux(x, res)

    def rlra_domain(self, res):
        """rlra_domain() cs.C:94."""
        if self.vertical():
            return
        p = self.p
        d = math.sqrt(p[0] * p[0] + p[1] * p[1])
        w1 = p[6] + d
        w2 = p[6] - d
        x = []
        tmp = []
        if sin_cos_roots(p[4], p[5], w1, 0.0, tmp):
            x.extend(tmp)
        tmp = []
        if sin_cos_roots(p[4], p[5], w2, 0.0, tmp):
            x.extend(tmp)
        self.domain_aux(x, res)

    def rata_domain(self, res):
        """rata_domain() cs.C:107."""
        p = self.p
        x = []
        if p[1] != 0.0:
            k = math.sqrt(p[4])
            k1 = (p[5] + k) / p[1]
            k2 = (p[5] - k) / p[1]
            tmp = []
            if sin_roots(k1, p[2], tmp):
                x.extend(tmp)
            tmp = []
            if sin_roots(k2, p[2], tmp):
                x.extend(tmp)
        self.domain_aux(x, res)

    def domain_aux(self, x, res):
        """domain_aux() cs.C:121 — sort roots, keep arcs whose midpoint is valid."""
        x.sort()
        n = len(x)
        for i in range(n):
            j = 0 if i == n - 1 else i + 1
            if x[i] == x[j]:
                continue
            xm = (mod_pi(0.5 * (x[i] + x[j] + 2.0 * M_PI)) if j == 0
                  else 0.5 * (x[i] + x[j]))
            flag = [True]
            self.y(xm, flag)
            if flag[0]:
                res.append(x[i])
                res.append(x[j])


def domain_point(f, x):
    """domain_point() cs.C:139."""
    return Point(x, 0.5 * (f[0].y(x) + f[1].y(x)))


def domain_order(x1, x2, domain):
    """domain_order() cs.C:144."""
    if domain[0] < domain[1]:
        return x1 < x2
    xm = 0.5 * (domain[0] + domain[1])
    if x1 < xm and x2 > xm:
        return False
    if x1 > xm and x2 < xm:
        return True
    return x1 < x2


# ── Feature (cs.h:74, cs.C:350-971) ───────────────────────────────────────────

class Feature:
    """
    Mirrors class Feature in cs.h:74.  A boundary feature is either a line
    segment (circle=False) or a circular arc (circle=True), with tail/head
    points t/h, optional center o and radius r, and outward unit normals
    nt/nh at the tail/head.

    Constructor overloads (cs.h:76-89), dispatched by argument shape:
      Feature()                              uninitialised
      Feature(t, h, iin)                     line, computes normals
      Feature(t, nti, nhi, iin)              degenerate point-circle (r=0)
      Feature(t, h, io, ir, iin)             arc, computes normals
      Feature(t, h, iin, nti, nhi)           line with given normals
      Feature(t, h, io, ir, iin, nti, nhi)   arc with given normals
    """
    __slots__ = ('circle', 'in_', 't', 'h', 'o', 'r', 'nt', 'nh')

    def __init__(self, *args):
        self.o = Point()
        self.r = 0.0
        self.nt = Angle()
        self.nh = Angle()
        n = len(args)
        if n == 0:
            return
        if n == 3:
            it, ih, iin = args
            self.circle = False
            self.in_ = iin
            self.t = it
            self.h = ih
            self.set_normals()
        elif n == 4:
            it, nti, nhi, iin = args            # degenerate point-circle
            self.circle = True
            self.in_ = iin
            self.t = it
            self.h = it
            self.o = it
            self.r = 0.0
            self.nt = nti
            self.nh = nhi
        elif n == 5:
            if isinstance(args[2], Point):
                it, ih, io, ir, iin = args      # arc
                self.circle = True
                self.in_ = iin
                self.t = it
                self.h = ih
                self.o = io
                self.r = ir
                self.set_normals()
            else:
                it, ih, iin, nti, nhi = args     # line with normals
                self.circle = False
                self.in_ = iin
                self.t = it
                self.h = ih
                self.nt = nti
                self.nh = nhi
        elif n == 7:
            it, ih, io, ir, iin, nti, nhi = args  # arc with normals
            self.circle = True
            self.in_ = iin
            self.t = it
            self.h = ih
            self.o = io
            self.r = ir
            self.nt = nti
            self.nh = nhi

    # -- normals / queries (cs.C:350-377) ------------------------------------
    def set_normals(self):
        """set_normals() cs.C:350."""
        if self.circle:
            if self.in_:
                self.nt = Angle(self.t.x - self.o.x, self.t.y - self.o.y)
                self.nh = Angle(self.h.x - self.o.x, self.h.y - self.o.y)
            else:
                self.nt = Angle(self.o.x - self.t.x, self.o.y - self.t.y)
                self.nh = Angle(self.o.x - self.h.x, self.o.y - self.h.y)
        else:
            if self.in_:
                self.nt = Angle(self.h.y - self.t.y, self.t.x - self.h.x)
            else:
                self.nt = Angle(self.t.y - self.h.y, self.h.x - self.t.x)
            self.nh = self.nt

    def full_circle(self):
        """full_circle() cs.h:91."""
        return self.circle and self.nt == self.nh

    def point(self, th):
        """point() cs.C:370."""
        if th == self.nt:
            return self.t
        if th == self.nh:
            return self.h
        return self.o + (self.r if self.in_ else -self.r) * th

    def split_vertical(self, ints):
        """split_vertical() cs.C:379."""
        zero = Angle(1.0, 0.0)
        pi = Angle(-1.0, 0.0)
        if self.full_circle():
            ints.extend([zero, pi, pi, zero])
            return
        tmp = [self.nt]
        if zero.in_arc_strict(self.nt, self.nh):
            tmp.append(zero)
            tmp.append(zero)
        tmp.append(self.nh)
        for i in range(0, len(tmp), 2):
            ints.append(tmp[i])
            if pi.in_arc_strict(tmp[i], tmp[i + 1]):
                ints.append(pi)
                ints.append(pi)
            ints.append(tmp[i + 1])

    def merge(self, f):
        """merge() cs.C:406."""
        if not (self.in_ == f.in_ and self.circle == f.circle and
                (not self.circle or (self.o == f.o and self.r == f.r))):
            return False
        if self.h == f.t and self.nh == f.nt:
            self.h = f.h
            self.nh = f.nh
            return True
        if self.t == f.h and self.nt == f.nh:
            self.t = f.t
            self.nt = f.nt
            return True
        return False

    def trim(self, f):
        """trim() cs.C:424.  Snaps adjacent feature endpoints to a shared point."""
        p = self.h if self.in_ else self.t          # reference to be replaced
        q = f.t if f.in_ else f.h
        if p == q:
            return
        r = self.closest_point(f, 0.5 * (p + q))
        if self.in_:
            self.h = r
        else:
            self.t = r
        if f.in_:
            f.t = r
        else:
            f.h = r
        if self.circle:
            self.set_normals()
        if f.circle:
            f.set_normals()

    def closest_point(self, f, p):
        """closest_point() cs.C:435."""
        a = b = c = u = v = w = 0.0
        if not self.circle:
            a, b, c = self.line_equation()
        if not f.circle:
            u, v, w = f.line_equation()
        xy = [0.0, 0.0, 0.0, 0.0]
        if self.circle and f.circle:
            n = 2 if circle_intersections(self.o.x, self.o.y, self.r,
                                          f.o.x, f.o.y, f.r, xy) else 0
        elif self.circle:
            n = 2 if circle_line_intersections(self.o.x, self.o.y, self.r,
                                               u, v, w, xy) else 0
        elif f.circle:
            n = 2 if circle_line_intersections(f.o.x, f.o.y, f.r,
                                               a, b, c, xy) else 0
        else:
            n = 1 if line_intersection(a, b, c, u, v, w, xy) else 0
        if n == 0:
            return p
        q = Point(xy[0], xy[1])
        d = p.dist2(q)
        for i in range(1, n):
            qi = Point(xy[2 * i], xy[2 * i + 1])
            di = p.dist2(qi)
            if di < d:
                d = di
                q = qi
        return q

    def line_equation(self, flag=True):
        """line_equation() cs.C:466.  Returns (a, b, c) for a*x+b*y+c = 0."""
        inflag = self.in_ if flag else not self.in_
        dx = self.t.x - self.h.x if inflag else self.h.x - self.t.x
        dy = self.h.y - self.t.y if inflag else self.t.y - self.h.y
        den = 1.0 / math.sqrt(dx * dx + dy * dy)
        a = dy * den
        b = dx * den
        c = -a * self.t.x - b * self.t.y
        return a, b, c

    def move(self, *args):
        """move() cs.C:478 — rotate by Angle a then translate by Point d."""
        if len(args) == 3:                       # move(th, x, y)
            a = Angle(args[0])
            d = Point(args[1], args[2])
        else:                                    # move(a, d)
            a, d = args
        if self.circle:
            return Feature(a * self.t + d, a * self.h + d, a * self.o + d,
                           self.r, self.in_, a + self.nt, a + self.nh)
        return Feature(a * self.t + d, a * self.h + d, self.in_,
                       a + self.nt, a + self.nh)

    def compatible(self, b):
        """compatible() cs.C:494."""
        if (not self.circle and self.t == self.h) or (not b.circle and b.t == b.h):
            return False
        if self.circle and b.circle and self.r == 0.0 and b.r == 0.0:
            return False
        return True

    def aa_r(self, arc):
        """aa_r() cs.C:503 — signed-radius sum."""
        ra = self.r if self.in_ else -self.r
        rb = arc.r if arc.in_ else -arc.r
        return ra + rb

    # -- contact-function creators (cs.C:510-676) ----------------------------
    def rara_function(self, arc, q):
        """rara_function() cs.C:510.  Returns list of ContactFunction (0/2)."""
        ob = arc.o
        if self.o.x == 0.0 and self.o.y == 0.0 and ob.x == 0.0 and ob.y == 0.0:
            return []
        flag = self.in_ == arc.in_
        sr = self.aa_r(arc)
        o = self.o
        k1 = -0.5 * ((ob % ob) + (q % q) + (o % o) - sr * sr)
        if ob.x == 0.0 and ob.y == 0.0:
            th = []
            if not sin_cos_roots(o * q, o % q, k1, 0.0, th):
                return []
            funcs = []
            for i in range(2):
                f = ContactFunction()
                f.type = LINEAR
                f.p[0] = 1.0
                f.p[1] = 0.0
                f.p[2] = -th[i]
                f.in_ = (not flag) if i == 0 else flag
                funcs.append(f)
            return funcs
        k2 = 0.5 * (sr * sr + (ob % ob) - (q % q) - (o % o)) + sr * ob.norm()
        k3 = 0.5 * (sr * sr + (ob % ob) - (q % q) - (o % o)) - sr * ob.norm()
        funcs = []
        for i in range(2):
            f = ContactFunction()
            f.type = RARA
            f.p[0] = o % ob
            f.p[1] = -(o * ob)
            f.p[2] = -(ob * q)
            f.p[3] = -(ob % q)
            f.p[4] = o * q
            f.p[5] = o % q
            f.p[6] = k1
            f.p[7] = float(i)
            f.p[8] = k2
            f.p[9] = k3
            f.in_ = flag if i == 0 else not flag
            funcs.append(f)
        return funcs

    def rarl_function(self, line, q):
        """rarl_function() cs.C:550.  Returns list of 2 ContactFunction."""
        a, b, c = line.line_equation(self.in_)
        n = Point(a, b)
        o = self.o
        funcs = []
        for i in range(2):
            f = ContactFunction()
            f.type = RARL
            f.p[0] = n % o
            f.p[1] = n * o
            f.p[2] = -(n * q)
            f.p[3] = -(n % q)
            f.p[4] = 0.0
            f.p[5] = 0.0
            f.p[6] = -self.r - (n % line.t)
            f.p[7] = float(i)
            f.in_ = (i == 1)
            funcs.append(f)
        return funcs

    def rlra_function(self, arc, q):
        """rlra_function() cs.C:571.  Returns list of ContactFunction (0/2)."""
        a, b, c = self.line_equation(arc.in_)
        n = Point(a, b)
        o = arc.o
        if o.x == 0.0 and o.y == 0.0:
            th = []
            if not sin_cos_roots(n * q, n % q, -arc.r - (n % self.t), 0.0, th):
                return []
            funcs = []
            for i in range(2):
                f = ContactFunction()
                f.type = LINEAR
                f.p[0] = 1.0
                f.p[1] = 0.0
                f.p[2] = -th[i]
                f.in_ = (i == 0)
                funcs.append(f)
            return funcs
        funcs = []
        for i in range(2):
            f = ContactFunction()
            f.type = RLRA
            f.p[0] = n % o
            f.p[1] = -(n * o)
            f.p[2] = 0.0
            f.p[3] = 0.0
            f.p[4] = n * q
            f.p[5] = n % q
            f.p[6] = -arc.r - (n % self.t)
            f.p[7] = 1.0 if i == 0 else 0.0
            f.in_ = (i == 0)
            funcs.append(f)
        return funcs

    def rata_function(self, arc):
        """rata_function() cs.C:604.  Returns list of ContactFunction (0/2)."""
        d, alpha = self.o.polar()
        s = abs(self.aa_r(arc))
        if d == 0.0 and abs(arc.o.y) >= s:
            return []
        flag = self.in_ == arc.in_
        funcs = []
        for i in range(2):
            f = ContactFunction()
            f.type = RATA
            f.p[0] = -arc.o.x
            f.p[1] = d
            f.p[2] = alpha
            f.p[3] = -1.0 if i == 0 else 1.0
            f.p[4] = s * s
            f.p[5] = arc.o.y
            f.in_ = flag if i == 0 else not flag
            funcs.append(f)
        return funcs

    def ratl_function(self, line):
        """ratl_function() cs.C:625.  Returns list of ContactFunction (0/1/2)."""
        a, b, c = line.line_equation(self.in_)
        d, alpha = self.o.polar()
        beta = math.atan2(-b, -a)
        if abs(a) < EPSILON:
            th = []
            if d == 0.0 or not cos_roots((c - self.r) / d, alpha - beta, th):
                return []
            funcs = []
            for i in range(2):
                f = ContactFunction()
                f.type = LINEAR
                f.p[0] = 1.0
                f.p[1] = 0.0
                f.p[2] = -th[i]
                f.in_ = (i == 0)
                funcs.append(f)
            return funcs
        f = ContactFunction()
        f.type = RATL
        f.p[0] = alpha - beta
        f.p[1] = -d / a
        f.p[2] = (c - self.r) / a
        f.in_ = a > 0.0
        return [f]

    def rlta_function(self, arc):
        """rlta_function() cs.C:652.  Returns list of 1 ContactFunction."""
        a, b, c = self.line_equation(arc.in_)
        f = ContactFunction()
        f.type = RLTA
        f.p[0] = arc.o.y
        f.p[1] = math.atan2(-a, b)
        f.p[2] = -c + arc.r
        f.p[3] = -arc.o.x
        return [f]

    def tata_function(self, arc, upper):
        """tata_function() cs.C:664.  Returns a single ContactFunction."""
        f = ContactFunction()
        sr = self.aa_r(arc)
        in_ = sr > 0.0
        f.type = TATA
        f.p[0] = self.o.y - arc.o.y
        f.p[1] = -1.0 if in_ == upper else 1.0
        f.p[2] = abs(sr)
        f.p[3] = arc.o.x - self.o.x
        f.in_ = not in_
        return f

    # -- endpoint solvers (cs.C:678-767) -------------------------------------
    def rarp_endpoints(self, oa, p, n, op, flag, res):
        """rarp_endpoints() cs.C:678."""
        d, alpha = self.o.polar()
        if d < EPSILON:
            # This arc's centre lies on its own rotation axis, so the arc does
            # not sweep as the part turns and its polar angle `alpha` is
            # undefined; the parameterization degenerates (d == 0 makes a
            # zero-radius circle in circle_intersections -> division by zero).
            # A concentric arc yields no rotate-arc endpoint contacts here.
            # (hipair #47)
            return
        s = self.r if self.in_ else -self.r
        q = Point(s * n.c + p.x, s * n.s + p.y)
        e, beta = q.polar()
        c = [0.0, 0.0, 0.0, 0.0]
        if flag:
            ok = circle_intersections(oa.x, oa.y, d, op.x, op.y, e, c, True)
        else:
            ok = circle_intersections(op.x, op.y, e, oa.x, oa.y, d, c, True)
        if not ok:
            return
        for i in range(2):
            theta = mod_pi(math.atan2(c[2 * i + 1] - oa.y, c[2 * i] - oa.x) - alpha)
            psi = mod_pi(math.atan2(c[2 * i + 1] - op.y, c[2 * i] - op.x) - beta)
            res.append(Point(theta, psi) if flag else Point(psi, theta))

    def rlrp_endpoints(self, ol, p, n, op, flag, res):
        """rlrp_endpoints() cs.C:695."""
        a, b, c = self.line_equation()
        alpha = math.atan2(b, a)
        beta = math.atan2(-n.s, -n.c)
        st = math.sin(alpha - beta)
        ct = math.cos(alpha - beta)
        k = c + a * (ct * p.x - st * p.y) + b * (st * p.x + ct * p.y)
        th = []
        if not sin_cos_roots(op.y - ol.y, op.x - ol.x, k, alpha, th):
            return
        for i in range(2):
            v = mod_pi(th[i] + alpha - beta)
            res.append(Point(th[i], v) if flag else Point(v, th[i]))

    def ratp_endpoints(self, p, n, res):
        """ratp_endpoints() cs.C:713."""
        s = self.r if self.in_ else -self.r
        q = Point(p.x + s * n.c, p.y + s * n.s)
        th = []
        if not sin_cos_roots(self.o.x, self.o.y, -q.y, 0.0, th):
            return
        for i in range(2):
            x = math.cos(th[i]) * self.o.x - math.sin(th[i]) * self.o.y - q.x
            res.append(Point(th[i], x))

    def rltp_endpoints(self, p, n, res):
        """rltp_endpoints() cs.C:726."""
        a, b, c = self.line_equation()
        alpha = math.atan2(b, a)
        beta = math.atan2(-n.s, -n.c)
        th = mod_pi(beta - alpha)
        st = math.sin(th + alpha)
        ct = math.cos(th + alpha)
        if ct == 0.0:
            return
        x = -(c + p.x * ct + p.y * st) / ct
        res.append(Point(th, x))

    def rpta_endpoints(self, p, n, res):
        """rpta_endpoints() cs.C:741."""
        s = self.r if self.in_ else -self.r
        q = Point(p.x + s * n.c, p.y + s * n.s)
        th = []
        if not sin_cos_roots(q.x, q.y, -self.o.y, 0.0, th):
            return
        for i in range(2):
            x = math.cos(th[i]) * q.x - math.sin(th[i]) * q.y - self.o.x
            res.append(Point(th[i], x))

    def rptl_endpoints(self, p, n, res):
        """rptl_endpoints() cs.C:754."""
        a, b, c = self.line_equation()
        if a == 0.0:
            return
        alpha = math.atan2(b, a)
        beta = math.atan2(-n.s, -n.c)
        th = mod_pi(alpha - beta)
        st = math.sin(th)
        ct = math.cos(th)
        x = (a * (ct * p.x - st * p.y) + b * (st * p.x + ct * p.y) + c) / a
        res.append(Point(th, x))

    # -- contact / intersection tests (cs.C:769-912) -------------------------
    def contact(self, *args):
        """
        Two C++ overloads:
          contact(Feature b, bool aflag)  cs.C:769
          contact(Point p, Angle n)       cs.C:800
        """
        if isinstance(args[0], Feature):
            b, aflag = args
            if self.circle and b.circle:
                return self.contact_cc(b, aflag)
            elif self.circle:
                return self.contact_cl(b, aflag)
            elif b.circle:
                return b.contact_cl(self, not aflag)
            return False
        p, n = args
        if self.full_circle():
            return True
        elif self.circle:
            k1 = self.nt * n
            k2 = n * self.nh
            k3 = self.nt * self.nh
            return (k1 >= 0.0 and k2 >= 0.0) if k3 > 0.0 else (k1 >= 0.0 or k2 >= 0.0)
        else:
            pt = p - self.t
            ht = self.h - self.t
            k = pt % ht
            return k >= 0.0 and k <= (ht % ht)

    def contact_cc(self, arc, aflag):
        """contact_cc() cs.C:782."""
        sr = self.r if self.in_ else -self.r
        ss = arc.r if arc.in_ else -arc.r
        d = sr + ss
        n = Angle(arc.o.x - self.o.x, arc.o.y - self.o.y, d)
        m = Angle(-n.c, -n.s, 1.0)
        p = Point(self.o.x + sr * n.c, self.o.y + sr * n.s)
        return arc.contact(p, m) if aflag else self.contact(p, n)

    def contact_cl(self, line, aflag):
        """contact_cl() cs.C:791."""
        a, b, c = line.line_equation()
        p = Point(self.o.x - self.r * a, self.o.y - self.r * b)
        n = Angle(-a, -b)
        return line.contact(p, n) if aflag else self.contact(p, n)

    def intersects(self, b):
        """intersects() cs.C:815."""
        if self.circle and b.circle:
            return self.intersects_cc(b)
        elif self.circle:
            return self.intersects_cl(b)
        elif b.circle:
            return b.intersects_cl(self)
        return self.intersects_ll(b)

    def intersects_cc(self, arc):
        """intersects_cc() cs.C:827."""
        xy = [0.0, 0.0, 0.0, 0.0]
        if not circle_intersections(self.o.x, self.o.y, self.r,
                                    arc.o.x, arc.o.y, arc.r, xy):
            return False
        for i in range(2):
            p = Point(xy[2 * i], xy[2 * i + 1])
            if self.contains(p) and arc.contains(p):
                return True
        return False

    def intersects_cl(self, line):
        """intersects_cl() cs.C:840."""
        a, b, c = line.line_equation()
        xy = [0.0, 0.0, 0.0, 0.0]
        if not circle_line_intersections(self.o.x, self.o.y, self.r, a, b, c, xy):
            return False
        for i in range(2):
            p = Point(xy[2 * i], xy[2 * i + 1])
            if self.contains(p) and line.contains(p):
                return True
        return False

    def intersects_ll(self, line):
        """intersects_ll() cs.C:854."""
        a1 = self.t.y - self.h.y
        b1 = self.h.x - self.t.x
        c1 = -a1 * self.h.x - b1 * self.h.y
        a2 = line.t.y - line.h.y
        b2 = line.h.x - line.t.x
        c2 = -a2 * line.h.x - b2 * line.h.y
        xy = [0.0, 0.0]
        if not line_intersection(a1, b1, c1, a2, b2, c2, xy):
            return False
        p = Point(xy[0], xy[1])
        return self.contains(p) and line.contains(p)

    def contains(self, p):
        """contains() cs.C:869."""
        if self.circle:
            if self.r > 0.0 and self.t == self.h:
                return True
            d = (p - self.o) if self.in_ else (self.o - p)
            n = Angle(d.x, d.y)
            k1 = self.nt * n
            k2 = n * self.nh
            return ((k1 >= 0.0 and k2 >= 0.0) if self.nt * self.nh > 0.0
                    else (k1 >= 0.0 or k2 >= 0.0))
        pt = p - self.t
        ht = self.h - self.t
        k = pt % ht
        return k >= 0.0 and k <= (ht % ht)

    def above(self, p):
        """above() cs.C:884 — used by point-in-region tests."""
        if not self.circle:
            inc = self.h.x > self.t.x
            if (p.x <= self.t.x or p.x >= self.h.x) if inc else \
               (p.x <= self.h.x or p.x >= self.t.x):
                return False
            return p.y < line_y(p.x, self.t, self.h)
        if p.x <= self.o.x - self.r or p.x >= self.o.x + self.r or p.y >= self.o.y + self.r:
            return False
        if p.dist2(self.o) < self.r * self.r:
            s = self.nt.angle() if self.in_ else self.nt.inv().angle()
            e = self.nh.angle() if self.in_ else self.nh.inv().angle()
            if s == e:
                return True
            if s < 0.0:
                return e < s or (e > 0.0 and p.x > self.h.x)
            elif e > s:
                return p.x > self.h.x and p.x < self.t.x
            elif e < 0.0:
                return p.x < self.t.x
            else:
                return p.x < self.t.x or p.x > self.h.x
        elif p.y < self.o.y:
            return ((self.t.x < p.x and self.h.x > p.x) or
                    (self.t.x > p.x and self.h.x < p.x))
        else:
            return False

    def offset(self, d):
        """offset() cs.C:914.  Returns a new Feature or None."""
        ot = Point(self.t.x + d * self.nt.c, self.t.y + d * self.nt.s)
        oh = Point(self.h.x + d * self.nh.c, self.h.y + d * self.nh.s)
        if not self.circle:
            return Feature(ot, oh, self.in_, self.nt, self.nh)
        elif self.r > 0.0:
            return Feature(ot, oh, self.o, self.r + d if self.in_ else self.r - d,
                           self.in_, self.nt, self.nh)
        elif (self.in_ if d >= 0.0 else not self.in_):
            return Feature(ot, oh, self.o, abs(d), self.in_, self.nt, self.nh)
        else:
            return None

    def discretize(self, acc, points):
        """discretize() cs.C:927 — append a polyline approximation to points."""
        if not points:
            points.append(self.t if self.in_ else self.h)
        if not self.circle:
            points.append(self.h if self.in_ else self.t)
            return
        if self.r == 0.0:
            return
        at = self.nt.angle() if self.in_ else mod_pi(self.nt.angle() + M_PI)
        ah = self.nh.angle() if self.in_ else mod_pi(self.nh.angle() + M_PI)
        ar = ah - at if at < ah else 2.0 * M_PI + ah - at
        da = math.acos(1.0 - acc / self.r)
        n = int(ar / da)
        if not self.in_:
            da = -da
        beta = at + da if self.in_ else ah + da
        while n > 0:
            points.append(self.o + self.r * Point(math.cos(beta), math.sin(beta)))
            n -= 1
            beta += da
        points.append(self.h if self.in_ else self.t)

    def split(self, parts):
        """split() cs.C:951.  Fills parts[0] (and maybe parts[1]); returns count."""
        if self.full_circle():
            parts[0] = self._copy()
            parts[1] = self._copy()
            parts[0].t = Point(self.o.x + self.r, self.o.y)
            parts[1].h = Point(self.o.x + self.r, self.o.y)
            parts[0].nt = Angle(0.0) if self.in_ else Angle(M_PI)
            parts[1].nh = Angle(0.0) if self.in_ else Angle(M_PI)
            parts[0].h = Point(self.o.x - self.r, self.o.y)
            parts[1].t = Point(self.o.x - self.r, self.o.y)
            parts[0].nh = Angle(M_PI) if self.in_ else Angle(0.0)
            parts[1].nt = Angle(M_PI) if self.in_ else Angle(0.0)
            return 2
        s = self.nt if self.in_ else self.nt.inv()
        e = self.nh if self.in_ else self.nh.inv()
        if s * e >= 0.0:
            parts[0] = self._copy()
            return 1
        m = s.midpoint(e)
        parts[0] = self._copy()
        parts[1] = self._copy()
        parts[0].h = self.o + self.r * m
        parts[1].t = self.o + self.r * m
        parts[0].nh = m if self.in_ else m.inv()
        parts[1].nt = m if self.in_ else m.inv()
        return 2

    def _copy(self):
        """Shallow value-copy (C++ `*this` assignment of a Feature)."""
        f = Feature()
        f.circle = self.circle
        f.in_ = self.in_
        f.t = self.t
        f.h = self.h
        f.o = self.o
        f.r = self.r
        f.nt = self.nt
        f.nh = self.nh
        return f


# typedef vector<Feature *> Boundary;   -> list[Feature]


# ── ContactInterval (cs.h:39, cs.C:156-348) ───────────────────────────────────

class ContactInterval:
    """
    Mirrors class ContactInterval in cs.h:39.  An interval on a contact
    curve with tail/head points t/h and lower/upper-branch flags.

    Constructors (by argument count):
      ContactInterval()
      ContactInterval(it, itlower, ih, ihlower)
      ContactInterval(it, ih, lower)
    """
    __slots__ = ('t', 'h', 'tlower', 'hlower')

    def __init__(self, *args):
        if len(args) == 0:
            self.t = None
            self.h = None
            self.tlower = False
            self.hlower = False
        elif len(args) == 4:
            self.t, self.tlower, self.h, self.hlower = args
        else:                                    # 3 args: (it, ih, lower)
            self.t, self.h, lower = args
            self.tlower = lower
            self.hlower = lower

    def intersect(self, bint, f, ints, domain=None):
        """ContactInterval::intersect() — 3-arg (cs.C:156) or domain (cs.C:243)."""
        if domain is None:
            if f[0].vertical():
                self.intersect_v(bint, f, ints)
            else:
                self.intersect_g(bint, f, ints)
            return
        # domain version (cs.C:243)
        sints = []
        if self.t == self.h and self.tlower and not self.hlower:
            bint.simple_intervals(f, domain, sints)
        elif bint.t == bint.h and bint.tlower and not bint.hlower:
            self.simple_intervals(f, domain, sints)
        else:
            intersect_ep(self.t, self.tlower, bint.t, bint.tlower, ints)
            intersect_ep(self.h, self.hlower, bint.h, bint.hlower, ints)
            intersect_ep(self.t, self.tlower, bint.h, bint.hlower, ints)
            intersect_ep(self.h, self.hlower, bint.t, bint.tlower, ints)
            rints = []
            if (not (self.tlower == bint.hlower and self.t.x == bint.h.x) and
                    bint.contains(self.t, self.tlower, domain)):
                if self.contains(bint.h, bint.hlower, domain):
                    rints.append(ContactInterval(self.t, self.tlower,
                                                 bint.h, bint.hlower))
                else:
                    rints.append(self)
            if (self.t != bint.t and
                    not (self.hlower == bint.tlower and self.h.x == bint.t.x) and
                    self.contains(bint.t, bint.tlower, domain)):
                if bint.contains(self.h, self.hlower, domain):
                    rints.append(ContactInterval(bint.t, bint.tlower,
                                                 self.h, self.hlower))
                else:
                    rints.append(bint)
            for ri in rints:
                ri.simple_intervals(f, domain, sints)
        for si in sints:
            si.simple_intervals_g(f, ints)

    def intersect_v(self, bint, f, ints):
        """intersect_v() cs.C:166."""
        aints = []
        bints = []
        self.simple_intervals_v(f, aints)
        bint.simple_intervals_v(f, bints)
        for ai in aints:
            for bj in bints:
                if ai.tlower == bj.tlower:
                    lb = bj.t if ai.t.y < bj.t.y else ai.t
                    ub = ai.h if ai.h.y < bj.h.y else bj.h
                    if lb.y < ub.y:
                        ints.append(ContactInterval(lb, ub, ai.tlower))

    def simple_intervals_v(self, f, ints):
        """simple_intervals_v() cs.C:187."""
        if self.t == self.h:
            return
        if self.t.y < self.h.y:
            ints.append(self)
        else:
            g = f[0] if (self.tlower or len(f) < 2) else f[1]
            p = Point(g.y(0.0), M_PI)
            q = Point(p.x, -M_PI)
            ints.append(ContactInterval(self.t, p, self.tlower))
            ints.append(ContactInterval(q, self.h, self.tlower))

    def intersect_g(self, bint, f, ints):
        """intersect_g() cs.C:202."""
        aints = []
        bints = []
        self.simple_intervals_g(f, aints)
        bint.simple_intervals_g(f, bints)
        for ai in aints:
            for bj in bints:
                if ai.tlower == bj.tlower:
                    lb = bj.t if ai.t < bj.t else ai.t
                    ub = ai.h if ai.h < bj.h else bj.h
                    if lb.x < ub.x:
                        ints.append(ContactInterval(lb, ub, ai.tlower))

    def simple_intervals_g(self, f, ints):
        """simple_intervals_g() cs.C:223."""
        if self.t == self.h or (self.t.x == M_PI and self.h.x == -M_PI):
            return
        nt = Point(self.t.x, self.t.y)
        nh = Point(self.h.x, self.h.y)
        if nt.x == M_PI:
            nt.x = -nt.x
        if nh.x == -M_PI:
            nh.x = -nh.x
        if nt < nh:
            ints.append(ContactInterval(nt, nh, self.tlower))
        else:
            g = f[0] if (self.tlower or len(f) < 2) else f[1]
            p = Point(M_PI, g.y(M_PI))
            q = Point(-p.x, p.y)
            ints.append(ContactInterval(nt, p, self.tlower))
            ints.append(ContactInterval(q, nh, self.tlower))

    def contains(self, p, plower, domain):
        """ContactInterval::contains() cs.C:287."""
        if p.x == self.t.x and plower == self.tlower:
            return self.t.y <= p.y
        if p.x == self.h.x and plower == self.hlower:
            return self.h.y <= p.y
        if self.tlower and self.hlower and domain_order(self.t.x, self.h.x, domain):
            return plower and in_arc(p.x, self.t.x, self.h.x)
        elif (not self.tlower and not self.hlower and
              domain_order(self.h.x, self.t.x, domain)):
            return (not plower) and in_arc(p.x, self.h.x, self.t.x)
        elif self.tlower and self.hlower:
            return (not plower or domain_order(self.t.x, p.x, domain) or
                    domain_order(p.x, self.h.x, domain))
        elif not self.tlower and not self.hlower:
            return (plower or domain_order(p.x, self.t.x, domain) or
                    domain_order(self.h.x, p.x, domain))
        elif self.tlower:
            return (domain_order(self.t.x, p.x, domain) if plower
                    else domain_order(self.h.x, p.x, domain))
        else:
            return (domain_order(p.x, self.h.x, domain) if plower
                    else domain_order(p.x, self.t.x, domain))

    def simple_intervals(self, f, domain, ints):
        """ContactInterval::simple_intervals() cs.C:312."""
        if self.tlower and self.hlower and domain_order(self.t.x, self.h.x, domain):
            ints.append(ContactInterval(self.t, self.h, True))
        elif (not self.tlower and not self.hlower and
              domain_order(self.h.x, self.t.x, domain)):
            ints.append(ContactInterval(self.h, self.t, False))
        else:
            lb = domain_point(f, domain[0])
            ub = domain_point(f, domain[1])
            if self.tlower and self.hlower:
                ints.append(simple_interval(lb, self.h, True, domain))
                ints.append(simple_interval(self.t, ub, True, domain))
                ints.append(ContactInterval(lb, ub, False))
            elif not self.tlower and not self.hlower:
                ints.append(simple_interval(lb, self.t, False, domain))
                ints.append(simple_interval(self.h, ub, False, domain))
                ints.append(ContactInterval(lb, ub, True))
            elif self.tlower:
                ints.append(simple_interval(self.t, ub, True, domain))
                ints.append(simple_interval(self.h, ub, False, domain))
            else:
                ints.append(simple_interval(lb, self.t, False, domain))
                ints.append(simple_interval(lb, self.h, True, domain))


def intersect_ep(a, alower, b, blower, ints):
    """intersect_ep() cs.C:277."""
    if alower == blower and a.x == b.x:
        if a.y < b.y:
            ints.append(ContactInterval(a, b, alower))
        elif a.y > b.y:
            ints.append(ContactInterval(b, a, alower))


def simple_interval(t, h, lower, domain):
    """simple_interval() cs.C:343."""
    if (t.x == h.x and t.y < h.y) or domain_order(t.x, h.x, domain):
        return ContactInterval(t, h, lower)
    return ContactInterval(h, t, lower)


# ── Contact (cs.h:139, cs.C:973-1037) ─────────────────────────────────────────

class Contact:
    """Mirrors class Contact in cs.h:139 — one contact curve over [lb, ub]."""
    __slots__ = ('a', 'b', 'lb', 'ub', 'f')

    def __init__(self, a, b, lb, ub, f):
        self.a = a
        self.b = b
        self.lb = lb
        self.ub = ub
        self.f = f.copy()          # C++ Contact stores ContactFunction by value

    def rlta_set_in(self):
        """rlta_set_in() cs.C:973."""
        u, v, w = self.a.line_equation(self.b.in_)
        alpha = math.atan2(-v, -u)
        th = 0.5 * (self.lb.x + self.ub.x)
        self.f.in_ = math.cos(th + alpha) > 0.0

    def discretize(self, ytol, xtol, rflag, res):
        """discretize() cs.C:982 — append Segment(s) approximating the curve."""
        if self.f.type == LINEAR or self.lb.x == self.ub.x:
            res.append(Segment(self.lb, self.ub, not self.f.in_))
        elif self.f.type == TATA:
            o = Point(self.f.p[3], self.f.p[0])
            r = self.f.p[2]
            upper = self.f.p[1] > 0.0
            res.append(Segment(self.lb, self.ub, o, r, upper, not self.f.in_))
        else:
            self.discretize_pline(ytol, xtol, rflag, res)

    def discretize_pline(self, ytol, xtol, rflag, res):
        """discretize_pline() cs.C:997 — adaptive subdivision to a polyline."""
        pline = [self.lb]
        st = [self.ub]
        f = self.f
        while st:
            p = pline[-1]
            q = st[-1]
            m = 0.5 * (p + q)
            if p.x == m.x or q.x == m.x or p.x == q.x:
                pline.append(q)
                st.pop()
            else:
                ym = f.y(m.x)
                if abs(ym - m.y) < ytol:
                    r = 0.5 * (p + m)
                    yr = f.y(r.x)
                    if abs(yr - r.y) < ytol:
                        pline.append(q)
                        st.pop()
                    else:
                        st.append(Point(m.x, ym))
                        st.append(Point(r.x, yr))
                elif rflag and q.x - p.x < xtol and abs(q.y - p.y) > 6.2:
                    s = 1.0 if p.y > 0.0 else -1.0
                    pline.append(Point(m.x, s * M_PI))
                    res.append(Segment(pline, not f.in_))
                    pline = [Point(m.x, -s * M_PI), q]
                    st.pop()
                else:
                    st.append(Point(m.x, ym))
        res.append(Segment(pline, not f.in_))


# typedef vector<Contact *> Contacts;   -> list[Contact]


# ── contact dispatch (cs.C:1039-1402) ─────────────────────────────────────────

def boundary_contacts(a, ra, b, rb, ob, res):
    """boundary_contacts() cs.C:1039."""
    for fa in a:
        for fb in b:
            ff_contacts(fa, ra, fb, rb, ob, res)


def ff_contacts(a, ra, b, rb, ob, res):
    """ff_contacts() cs.C:1047."""
    if not a.compatible(b):
        return
    if ra and rb:
        if a.circle and b.circle:
            rara_contacts(a, b, ob, res)
        elif a.circle:
            rarl_contacts(a, b, ob, res)
        elif b.circle:
            rlra_contacts(a, b, ob, res)
        else:
            rlrl_contacts(a, b, ob, res)
    elif ra:
        if a.circle and b.circle:
            rata_contacts(a, b, res)
        elif a.circle:
            ratl_contacts(a, b, res)
        elif b.circle:
            rlta_contacts(a, b, res)
        else:
            rltl_contacts(a, b, res)
    elif a.circle and b.circle:
        tata_contacts(a, b, res)
    elif a.circle:
        tatl_contacts(a, b, res)
    elif b.circle:
        tlta_contacts(a, b, res)


def rara_contacts(a, b, ob, res):
    """rara_contacts() cs.C:1080."""
    f = a.rara_function(b, ob)
    if not f:
        return
    domain = []
    f[0].rara_domain(domain)
    apoints = []
    bpoints = []
    rara_endpoints(a, b, ob, apoints, bpoints)
    contacts(a, b, len(f), f, domain, apoints, bpoints, res, ob)


def rara_endpoints(a, b, ob, apoints, bpoints):
    """rara_endpoints() cs.C:1092."""
    oa = Point(0.0, 0.0)
    if not b.full_circle():
        a.rarp_endpoints(oa, b.t, b.nt, ob, True, apoints)
        a.rarp_endpoints(oa, b.h, b.nh, ob, True, apoints)
    if not a.full_circle():
        b.rarp_endpoints(ob, a.t, a.nt, oa, False, bpoints)
        b.rarp_endpoints(ob, a.h, a.nh, oa, False, bpoints)


def rarl_contacts(a, b, ob, res):
    """rarl_contacts() cs.C:1106."""
    f = a.rarl_function(b, ob)
    if not f:
        return
    domain = []
    f[0].rarl_domain(domain)
    apoints = []
    bpoints = []
    rarl_endpoints(a, b, ob, apoints, bpoints)
    contacts(a, b, len(f), f, domain, apoints, bpoints, res, ob)


def rarl_endpoints(a, b, ob, apoints, bpoints):
    """rarl_endpoints() cs.C:1118."""
    oa = Point(0.0, 0.0)
    a.rarp_endpoints(oa, b.t, b.nt, ob, True, apoints)
    a.rarp_endpoints(oa, b.h, b.nh, ob, True, apoints)
    if not a.full_circle():
        b.rlrp_endpoints(ob, a.t, a.nt, oa, False, bpoints)
        b.rlrp_endpoints(ob, a.h, a.nh, oa, False, bpoints)


def rlra_contacts(a, b, ob, res):
    """rlra_contacts() cs.C:1130."""
    f = a.rlra_function(b, ob)
    if not f:
        return
    domain = []
    f[0].rlra_domain(domain)
    apoints = []
    bpoints = []
    rlra_endpoints(a, b, ob, apoints, bpoints, f[0].vertical())
    contacts(a, b, len(f), f, domain, apoints, bpoints, res, ob)


def rlrl_contacts(a, b, ob, res):
    """rlrl_contacts() cs.C:1142."""
    oa = Point()
    ep = []
    for bp, bn in ((b.t, b.nt), (b.h, b.nh)):
        pt = []
        a.rlrp_endpoints(oa, bp, bn, ob, True, pt)
        for p in pt:
            mp = Angle(p.y) * bp + ob
            if a.move(p.x, 0.0, 0.0).contains(mp):
                ep.append(p)
    for ap, an in ((a.t, a.nt), (a.h, a.nh)):
        pt = []
        b.rlrp_endpoints(ob, ap, an, oa, False, pt)
        for p in pt:
            if b.move(p.y, ob.x, ob.y).contains(Angle(p.x) * ap):
                ep.append(p)
    if len(ep) < 2:
        return
    f = ContactFunction()
    f.type = LINEAR
    ep.sort(key=lambda pp: (pp.x, pp.y))
    for i in range(len(ep) - 1):
        e0, e1 = ep[i], ep[i + 1]
        if e0 == e1:
            continue
        if e1.x - e0.x > 0.5 * M_PI:
            p = Point(-M_PI, e0.y)
            q = Point(-p.x, p.y)
            res.append(Contact(a, b, e0, p, f))
            res.append(Contact(a, b, q, e1, f))
        elif abs(e0.y - e1.y) > 0.5 * M_PI:
            p = Point(e0.x, M_PI if e0.y > 0.0 else -M_PI)
            q = Point(p.x, -p.y)
            res.append(Contact(a, b, e0, p, f))
            res.append(Contact(a, b, q, e1, f))
        else:
            res.append(Contact(a, b, e0, e1, f))


def rlra_endpoints(a, b, ob, apoints, bpoints, vflag):
    """rlra_endpoints() cs.C:1190."""
    oa = Point(0.0, 0.0)
    if not b.full_circle():
        a.rlrp_endpoints(oa, b.t, b.nt, ob, True, apoints)
        a.rlrp_endpoints(oa, b.h, b.nh, ob, True, apoints)
    if vflag:
        return
    b.rarp_endpoints(ob, a.t, a.nt, oa, False, bpoints)
    b.rarp_endpoints(ob, a.h, a.nh, oa, False, bpoints)


def rata_contacts(a, b, res):
    """rata_contacts() cs.C:1204."""
    f = a.rata_function(b)
    if not f:
        return
    domain = []
    f[0].rata_domain(domain)
    apoints = []
    bpoints = []
    rata_endpoints(a, b, apoints, bpoints)
    contacts(a, b, len(f), f, domain, apoints, bpoints, res)


def rata_endpoints(a, b, apoints, bpoints):
    """rata_endpoints() cs.C:1216."""
    if not b.full_circle():
        a.ratp_endpoints(b.t, b.nt, apoints)
        a.ratp_endpoints(b.h, b.nh, apoints)
    if not a.full_circle():
        b.rpta_endpoints(a.t, a.nt, bpoints)
        b.rpta_endpoints(a.h, a.nh, bpoints)


def ratl_contacts(a, b, res):
    """ratl_contacts() cs.C:1229."""
    f = a.ratl_function(b)
    if not f:
        return
    domain = []
    apoints = []
    bpoints = []
    ratl_endpoints(a, b, apoints, bpoints, f[0].vertical())
    contacts(a, b, len(f), f, domain, apoints, bpoints, res)


def ratl_endpoints(a, b, apoints, bpoints, vflag):
    """ratl_endpoints() cs.C:1240."""
    a.ratp_endpoints(b.t, b.nt, apoints)
    a.ratp_endpoints(b.h, b.nh, apoints)
    if vflag or a.full_circle():
        return
    b.rptl_endpoints(a.t, a.nt, bpoints)
    b.rptl_endpoints(a.h, a.nh, bpoints)


def rlta_contacts(a, b, res):
    """rlta_contacts() cs.C:1251."""
    f = a.rlta_function(b)
    if not f:
        return
    domain = []
    apoints = []
    bpoints = []
    rlta_endpoints(a, b, apoints, bpoints)
    p = Point(mod_pi(-f[0].p[1]), 0.0)
    q = Point(mod_pi(M_PI - f[0].p[1]), 0.0)
    if not find_x(p.x, apoints):
        apoints.append(p)
    if not find_x(q.x, apoints):
        apoints.append(q)
    np_ = len(res)
    contacts(a, b, len(f), f, domain, apoints, bpoints, res)
    for i in range(np_, len(res)):
        res[i].rlta_set_in()


def find_x(x, points):
    """find_x() cs.C:1270."""
    return any(p.x == x for p in points)


def rlta_endpoints(a, b, apoints, bpoints):
    """rlta_endpoints() cs.C:1278."""
    if not b.full_circle():
        a.rltp_endpoints(b.t, b.nt, apoints)
        a.rltp_endpoints(b.h, b.nh, apoints)
    b.rpta_endpoints(a.t, a.nt, bpoints)
    b.rpta_endpoints(a.h, a.nh, bpoints)


def rltl_contacts(a, b, res):
    """rltl_contacts() cs.C:1289."""
    ep = []
    pt = []
    a.rltp_endpoints(b.t, b.nt, pt)
    if pt and a.move(pt[0].x, 0.0, 0.0).contains(b.t + Point(pt[0].y, 0.0)):
        ep.append(pt[0])
    pt = []
    a.rltp_endpoints(b.h, b.nh, pt)
    if pt and a.move(pt[0].x, 0.0, 0.0).contains(b.h + Point(pt[0].y, 0.0)):
        ep.append(pt[0])
    pt = []
    b.rptl_endpoints(a.t, a.nt, pt)
    if pt and b.move(0.0, pt[0].y, 0.0).contains(Angle(pt[0].x) * a.t):
        ep.append(pt[0])
    pt = []
    b.rptl_endpoints(a.h, a.nh, pt)
    if pt and b.move(0.0, pt[0].y, 0.0).contains(Angle(pt[0].x) * a.h):
        ep.append(pt[0])
    if len(ep) != 2 or ep[0] == ep[1]:
        return
    f = ContactFunction()
    f.type = LINEAR
    ep.sort(key=lambda pp: (pp.x, pp.y))
    if ep[1].x - ep[0].x > 0.5 * M_PI:
        p = Point(-M_PI, ep[0].y)
        q = Point(-p.x, p.y)
        res.append(Contact(a, b, ep[0], p, f))
        res.append(Contact(a, b, q, ep[1], f))
    else:
        res.append(Contact(a, b, ep[0], ep[1], f))


def tata_contacts(a, b, res):
    """tata_contacts() cs.C:1325."""
    aints = []
    bints = []
    a.split_vertical(aints)
    b.split_vertical(bints)
    for i in range(0, len(aints), 2):
        for j in range(0, len(bints), 2):
            s, e = intersect(aints[i].inv(), aints[i + 1].inv(),
                             bints[j], bints[j + 1])
            if s is not None:
                res.append(tata_contact(a, b, s, e))


def intersect(s1, e1, s2, e2):
    """intersect() cs.C:1339.  Returns (s, e) or (None, None)."""
    if upper_arc(s1) != upper_arc(s2):
        return None, None
    if s1.in_arc(s2, e2):
        s = s1
        e = e1 if e1.in_arc(s2, e2) else e2
        return s, e
    if s2.in_arc(s1, e1):
        s = s2
        e = e2 if e2.in_arc(s1, e1) else e1
        return s, e
    return None, None


def upper_arc(s):
    """upper_arc() cs.C:1357."""
    return (s.c == 1.0 and s.s == 0.0) or s.s > 0.0


def tata_contact(a, b, s, e):
    """tata_contact() cs.C:1362."""
    upper = upper_arc(s)
    f = a.tata_function(b, upper)
    p = b.point(s) - a.point(s.inv())
    q = b.point(e) - a.point(e.inv())
    pr = Point(p.x, -p.y)
    qr = Point(q.x, -q.y)
    if pr < qr:
        return Contact(a, b, pr, qr, f)
    f.in_ = not f.in_
    return Contact(a, b, qr, pr, f)


def tatl_contacts(a, b, res):
    """tatl_contacts() cs.C:1377."""
    if not b.nt.in_arc(a.nt.inv(), a.nh.inv()):
        return
    pa = a.point(b.nt.inv())
    p = b.h - pa
    q = b.t - pa
    in_ = b.in_ if a.in_ else not b.in_
    pr = Point(p.x, -p.y)
    qr = Point(q.x, -q.y)
    if pr < qr:
        res.append(Contact(a, b, pr, qr, ContactFunction(in_)))
    else:
        res.append(Contact(a, b, qr, pr, ContactFunction(not in_)))


def tlta_contacts(a, b, res):
    """tlta_contacts() cs.C:1390."""
    if not a.nt.inv().in_arc(b.nt, b.nh):
        return
    pb = b.point(a.nt.inv())
    p = pb - a.t
    q = pb - a.h
    in_ = a.in_ if b.in_ else not a.in_
    pr = Point(p.x, -p.y)
    qr = Point(q.x, -q.y)
    if pr < qr:
        res.append(Contact(a, b, pr, qr, ContactFunction(not in_)))
    else:
        res.append(Contact(a, b, qr, pr, ContactFunction(in_)))


# ── contacts pipeline (cs.C:1403-1675) ────────────────────────────────────────

def contacts(a, b, n, f, domain, apoints, bpoints, res, ob=None):
    """contacts() cs.C:1403."""
    agroups = [[] for _ in range(6)]
    bgroups = [[] for _ in range(6)]
    assign_groups(n, f, domain, apoints, agroups)
    assign_groups(n, f, domain, bpoints, bgroups)
    if not domain:
        aints = []
        bints = []
        form_intervals1(a, b, ob, n, f, agroups, True, aints)
        form_intervals1(a, b, ob, n, f, bgroups, False, bints)
        intersect_intervals1(a, b, n, f, aints, bints, res)
    else:
        for i in range(0, len(domain), 2):
            di = [domain[i], domain[i + 1]]
            nf = [f[0], f[1]]
            xt = di[0] + max(0.0001, 0.5 * (di[1] - di[0]))
            if f[0].y(xt) > f[1].y(xt):
                nf = [f[1], f[0]]
                agroups[i], agroups[i + 1] = agroups[i + 1], agroups[i]
                bgroups[i], bgroups[i + 1] = bgroups[i + 1], bgroups[i]
            aints = []
            bints = []
            form_intervals2(a, b, ob, nf, di, agroups[i:i + 2], True, aints)
            form_intervals2(a, b, ob, nf, di, bgroups[i:i + 2], False, bints)
            intersect_intervals2(a, b, n, nf, di, aints, bints, res)


def assign_groups(n, f, domain, points, groups):
    """assign_groups() cs.C:1435."""
    for p in points:
        if len(domain) == 4 and domain[1] == domain[2] and p.x == domain[1]:
            add_point(p, groups[0], 0, f, domain)
            add_point(p, groups[2], 2, f, domain)
            continue
        i = 0
        j = 0
        if len(domain) == 4 and (
                in_arc(p.x, domain[2], domain[3]) or
                min(abs(p.x - domain[2]), abs(p.x - domain[3])) <
                min(abs(p.x - domain[0]), abs(p.x - domain[1]))):
            i = 1
        if f[0].vertical():
            if abs(p.x - f[1].y(p.x)) < abs(p.x - f[0].y(p.x)):
                j = 1
        elif n == 2:
            ytrans = f[0].type == RATA
            d0 = p.y - f[0].y(p.x) if ytrans else mod_pi(p.y - f[0].y(p.x))
            d1 = p.y - f[1].y(p.x) if ytrans else mod_pi(p.y - f[1].y(p.x))
            if abs(d1) < abs(d0):
                j = 1
        add_point(p, groups[2 * i + j], i, f, domain)


def add_point(p, points, i, f, domain):
    """add_point() cs.C:1466."""
    n = len(points)
    if n == 0:
        points.append(p)
        return
    if f[0].vertical():
        if p.y < points[0].y:
            points.insert(0, p)
        elif p.y > points[n - 1].y:
            points.append(p)
        else:
            for j in range(1, n):
                if in_arc(p.y, points[j - 1].y, points[j].y):
                    if not (p == points[j - 1] or p == points[j]):
                        points.insert(j, p)
                    return
    else:
        # The C++ assign_groups calls add_point(.., groups[2], 2, ..) for the
        # domain[1]==domain[2] case, indexing domain[4]/[5] past a size-4 vector
        # (UB read of garbage).  Treat the out-of-range case as the [-pi,pi]
        # branch so we match the non-crashing C++ behavior instead of raising.
        if not domain or 2 * i + 1 >= len(domain) or domain[2 * i] < domain[2 * i + 1]:
            x1 = -M_PI
            ub = M_PI
        else:
            x1 = ub = 0.5 * (domain[2 * i] + domain[2 * i + 1])
        for j in range(n + 1):
            x2 = points[j].x if j < n else ub
            if in_arc(p.x, x1, x2):
                if (j == 0 or p != points[j - 1]) and (j == n or p != points[j]):
                    points.insert(j, p)
                return
            x1 = x2


def form_intervals1(a, b, ob, n, f, groups, aflag, ints):
    """form_intervals1() cs.C:1507."""
    for i in range(n):
        group = groups[i]
        if f[i].vertical() and (not aflag or not group):
            if contact_occurs(a, b, ob, f[i].y(0.0), 0.0, False):
                lim = -M_PI if ob is not None else -1e10
                lb = Point(f[i].y(0.0), lim)
                ub = Point(lb.x, -lb.y)
                ints.append(ContactInterval(lb, ub, i == 0))
        elif not f[i].vertical() and len(group) < 2:
            lb = Point(-M_PI, f[i].y(-M_PI))
            ub = Point(M_PI, lb.y)
            if contact_occurs1(a, b, ob, f[i], lb, ub, aflag):
                ints.append(ContactInterval(lb, ub, i == 0))
        elif f[0].vertical() and ob is None and a.circle and not b.circle:
            for j in range(len(group) - 1):
                if contact_occurs1(a, b, ob, f[i], group[j], group[j + 1], aflag):
                    ints.append(ContactInterval(group[j], group[j + 1], i == 0))
        else:
            m = len(group)
            for j in range(m):
                k = 0 if j == m - 1 else j + 1
                if contact_occurs1(a, b, ob, f[i], group[j], group[k], aflag):
                    ints.append(ContactInterval(group[j], group[k], i == 0))


def contact_occurs1(a, b, ob, f, lb, ub, aflag):
    """contact_occurs1() cs.C:1540."""
    if lb == ub:
        return False
    if f.type == LINEAR:
        u = 0.5 * (lb.x + ub.x)
        v = (0.5 * (lb.y + ub.y) if lb.y < ub.y
             else mod_pi(0.5 * (lb.y + ub.y) + M_PI))
    else:
        u = (0.5 * (lb.x + ub.x) if lb.x < ub.x
             else mod_pi(0.5 * (lb.x + ub.x) + M_PI))
        flag = [True]
        v = f.y(u, flag)
        if not flag[0]:
            return False
    return contact_occurs(a, b, ob, u, v, aflag)


def intersect_intervals1(a, b, n, f, aints, bints, res):
    """intersect_intervals1() cs.C:1560."""
    for ai in aints:
        for bj in bints:
            ints = []
            ai.intersect(bj, f, ints)
            for seg in ints:
                fk = f[0] if (seg.tlower or len(f) < 2) else f[1]
                res.append(Contact(a, b, seg.t, seg.h, fk))


def form_intervals2(a, b, ob, f, domain, groups, aflag, ints):
    """form_intervals2() cs.C:1576."""
    if len(groups[0]) + len(groups[1]) < 2:
        lb = domain_point(f, domain[0])
        ub = domain_point(f, domain[1])
        if contact_occurs1(a, b, ob, f[0], lb, ub, aflag):
            ints.append(ContactInterval(lb, True, lb, False))
        return
    groups[1].reverse()
    nl = len(groups[0])
    nu = len(groups[1])
    n = nl + nu
    for i in range(n):
        j = i + 1 if i < n - 1 else 0
        tlower = i < nl
        hlower = j < nl
        t = groups[0][i] if tlower else groups[1][i - nl]
        h = groups[0][j] if hlower else groups[1][j - nl]
        cint = ContactInterval(t, tlower, h, hlower)
        if contact_occurs2(a, b, ob, f, domain, aflag, cint):
            ints.append(cint)


def contact_occurs2(a, b, ob, f, domain, aflag, cint):
    """contact_occurs2() cs.C:1599."""
    tlower = cint.tlower
    hlower = cint.hlower
    lb = domain[0]
    ub = domain[1]
    tx = cint.t.x
    hx = cint.h.x
    if ub < lb:
        if tx < 0.5 * (lb + ub):
            tx += 2.0 * M_PI
        if hx < 0.5 * (lb + ub):
            hx += 2.0 * M_PI
        ub += 2.0 * M_PI
    if tlower and hlower and tx < hx:
        u = 0.5 * (tx + hx)
        v = f[0].y(u)
    elif tlower and hlower:
        u = 0.5 * (lb + ub)
        v = f[1].y(u)
    elif not tlower and not hlower and tx > hx:
        u = 0.5 * (tx + hx)
        v = f[1].y(u)
    elif not tlower and not hlower:
        u = 0.5 * (lb + ub)
        v = f[0].y(u)
    elif tlower:
        dt = ub - tx
        dh = ub - hx
        d = 0.5 * (dt + dh)
        if dt < dh:
            u = hx + d
            v = f[1].y(u)
        else:
            u = tx + d
            v = f[0].y(u)
    else:
        dt = tx - lb
        dh = hx - lb
        d = 0.5 * (dt + dh)
        if dt < dh:
            u = hx - d
            v = f[0].y(u)
        else:
            u = tx - d
            v = f[1].y(u)
    return contact_occurs(a, b, ob, u, v, aflag)


def intersect_intervals2(a, b, n, f, domain, aints, bints, res):
    """intersect_intervals2() cs.C:1653."""
    for ai in aints:
        for bj in bints:
            ints = []
            ai.intersect(bj, f, ints, domain)
            for seg in ints:
                fk = f[0] if (seg.tlower or len(f) < 2) else f[1]
                res.append(Contact(a, b, seg.t, seg.h, fk))


def contact_occurs(a, b, ob, u, v, aflag):
    """contact_occurs() cs.C:1669."""
    ma = a.move(u, 0.0, 0.0)
    if ob is not None:
        mb = b.move(v, ob.x, ob.y)
    else:
        mb = b.move(0.0, v, 0.0)
    return ma.contact(mb, aflag)


# ── fillet / offset / form_curves (cs.C:1735-1855) ────────────────────────────

def fillet(fin):
    """fillet() cs.C:1735 — close a feature loop, inserting fillet arcs."""
    if not fin:                          # nothing to fillet -- an empty
        return []                        # boundary must not index fin[0] (#49)
    fp = fin[0]
    boundary = [fp]
    n = len(fin)
    if n == 1 or (n == 2 and fp.merge(fin[1])):
        fp.h = fp.t
        fp.nh = fp.nt
        return boundary
    for i in range(1, n):
        if fp.merge(fin[i]):
            pass
        else:
            fillet_pair(fp, fin[i], boundary)
            boundary.append(fin[i])
            fp = fin[i]
    if boundary[0].merge(fp):
        boundary.pop()
    else:
        fillet_pair(fp, boundary[0], boundary)
    return boundary


def fillet_pair(a, b, boundary):
    """fillet(Feature*, Feature*, Boundary&) cs.C:1765 (renamed to avoid overload)."""
    pb = b.t if b.in_ else b.h
    if a.in_:
        a.h = pb
    else:
        a.t = pb
    na = a.nh if a.in_ else a.nt
    nb = b.nt if b.in_ else b.nh
    k = na * nb
    if abs(k) < 1e-10:
        if a.circle:
            if a.in_:
                a.nh = nb
            else:
                a.nt = nb
        else:
            if b.in_:
                b.nt = na
            else:
                b.nh = na
    elif k > 0.0:
        boundary.append(Feature(pb, na, nb, True))
    else:
        boundary.append(Feature(pb, nb, na, False))


def offset_boundary(boundary, d):
    """offset(Boundary*, double) cs.C:1782 (renamed)."""
    b = []
    for f in boundary:
        of = f.offset(d)
        if of is not None:
            b.append(of)
    n = len(b)
    np_ = n - 1
    for i in range(n):
        b[np_].trim(b[i])
        np_ = i
    return fillet(b)


def delete_boundary(boundary):
    """delete_boundary() cs.C:1799.  No-op in Python (GC)."""
    pass


def form_curves(arot, brot, contacts_list, acc, bbox, curves):
    """form_curves() cs.C:1806."""
    for c in contacts_list:
        c.discretize(acc, acc, brot, curves)
    form_curves_bbox(brot, bbox, curves)


def form_curves_bbox(brot, bbox, curves):
    """form_curves_bbox() cs.C:1814."""
    bl = Point(bbox[0], bbox[2])
    br = Point(bbox[1], bbox[2])
    tr = Point(bbox[1], bbox[3])
    tl = Point(bbox[0], bbox[3])
    curves.append(Segment(br, tr, True))
    curves.append(Segment(bl, tl, False))
    if brot:
        form_bbox_y(curves, bbox)
    else:
        curves.append(Segment(bl, br, True))
        curves.append(Segment(tl, tr, False))


def form_bbox_y(curves, bbox):
    """form_bbox_y() cs.C:1828."""
    xl = []
    xu = []
    for s in list(curves):
        p = s.tail()
        q = s.head()
        if p.y == bbox[2]:
            xl.append(p.x)
        elif p.y == bbox[3]:
            xu.append(p.x)
        if q.y == bbox[2]:
            xl.append(q.x)
        elif q.y == bbox[3]:
            xu.append(q.x)
    form_bbox_y_aux(curves, bbox, bbox[2], True, xl)
    form_bbox_y_aux(curves, bbox, bbox[3], False, xu)


def form_bbox_y_aux(curves, bbox, y, in_, x):
    """form_bbox_y_aux() cs.C:1846."""
    x.append(bbox[0])
    x.append(bbox[1])
    x.sort()
    for i in range(len(x) - 1):
        if x[i] < x[i + 1]:
            curves.append(Segment(Point(x[i], y), Point(x[i + 1], y), in_))
