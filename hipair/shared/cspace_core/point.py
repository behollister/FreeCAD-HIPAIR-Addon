# SPDX-License-Identifier: LGPL-2.1-or-later
# A Python port of HIPAIR's point.h / point.C.
# The original algorithm and its C++ implementation are by Elisha Sacks and
# Leo Joskowicz (https://www.cs.purdue.edu/archives/2008/eps/hipair.html).
# Port (c) 2026 Brad Eric Hollister. Released under the LGPL-2.1-or-later with
# Elisha Sacks's permission (2026-12-15).

"""
point.py — direct port of point.h / point.C

Geometric primitives: Point, Angle, Triangle, plus the free helper
functions used by the rest of the geometry pipeline.

Faithful to the C++:
  Point::operator%  -> dot product            (Point.__mod__)
  Point::operator*  -> cross product (scalar)  (Point.__mul__ with Point)
  k * Point         -> scaling                  (Point.__rmul__ / __mul__ scalar)
  Angle::operator%  -> cos of angle between     (Angle.__mod__)
  Angle::operator*  -> Angle*Angle = sin,       Angle*Point = rotate
  k * Angle         -> Point(k*c, k*s)

The C++ stream I/O helpers (read_points/write_points/write_profile/
write_triangles) are serialization, not geometry, and are intentionally
omitted from this port.
"""

import math
import random as _random


def _ieee_div(a, b):
    """
    Float division matching C++ IEEE semantics: x/0 -> +-inf, 0/0 -> nan,
    never raising.  The C++ Angle constructors divide by a magnitude that
    can be zero for degenerate inputs (e.g. Angle(0,0), or contact_cc when
    the signed radii cancel); C++ propagates inf/nan harmlessly, so we must
    too rather than raise ZeroDivisionError.
    """
    if b != 0.0:
        return a / b
    if a == 0.0:
        return math.nan
    return math.copysign(math.inf, a)


class Point:
    """Mirrors class Point in point.h."""
    __slots__ = ('x', 'y')

    def __init__(self, x=0.0, y=0.0):
        self.x = x
        self.y = y

    # -- comparisons (point.h:17-19) -----------------------------------------
    def __eq__(self, b):
        return self.x == b.x and self.y == b.y

    def __ne__(self, b):
        return self.x != b.x or self.y != b.y

    def __lt__(self, b):
        # x < b.x || x == b.x && y < b.y
        return self.x < b.x or (self.x == b.x and self.y < b.y)

    def __hash__(self):
        return hash((self.x, self.y))

    # -- arithmetic (point.h:20-24, 40-43) -----------------------------------
    def __add__(self, b):
        return Point(self.x + b.x, self.y + b.y)

    def __sub__(self, b):
        return Point(self.x - b.x, self.y - b.y)

    def __neg__(self):
        return Point(-self.x, -self.y)

    def __mod__(self, b):
        """operator% : dot product."""
        return self.x * b.x + self.y * b.y

    def __mul__(self, b):
        """operator* : Point*Point = cross (scalar); Point*scalar = scaling."""
        if isinstance(b, Point):
            return self.x * b.y - self.y * b.x
        return Point(self.x * b, self.y * b)

    def __rmul__(self, k):
        """k * Point -> Point(k*x, k*y)  (point.h:40)."""
        return Point(k * self.x, k * self.y)

    # -- metrics (point.h:25-31) ---------------------------------------------
    def dist2(self, b):
        return (self.x - b.x) ** 2 + (self.y - b.y) ** 2

    def distance(self, b):
        return math.sqrt(self.dist2(b))

    def polar(self):
        """Return (r, a).  Mirrors Point::polar() point.C:3 (returns by ref)."""
        if self.x == 0.0 and self.y == 0.0:
            return 0.0, 0.0
        return math.sqrt(self.x * self.x + self.y * self.y), math.atan2(self.y, self.x)

    def norm(self):
        return math.sqrt(self.x * self.x + self.y * self.y)

    def normalize(self):
        d = self.norm()
        if d == 0.0:
            return
        self.x /= d
        self.y /= d

    def __repr__(self):
        return f'Point({self.x}, {self.y})'


# typedef vector<Point> Points;     -> list[Point]
# typedef vector<Points> Profile;   -> list[list[Point]]


def signed_area(*args):
    """
    Two overloads from point.h / point.C:
      signed_area(a, b, c) -> (c - b) * (a - b)         (point.h:55, 2x triangle area)
      signed_area(polygon) -> shoelace sum * 0.5        (point.C:20)
    """
    if len(args) == 3:
        a, b, c = args
        return (c - b) * (a - b)
    polygon = args[0]
    a = 0.0
    n = len(polygon)
    t = polygon[n - 1]
    for i in range(n):
        a += t * polygon[i]
        t = polygon[i]
    return 0.5 * a


def point_in_triangle(p, a, b, c):
    """pointInTriangle() point.C:13."""
    return (signed_area(p, a, b) >= 0.0 and
            signed_area(p, b, c) >= 0.0 and
            signed_area(p, c, a) >= 0.0)


def random_point(bbox):
    """random_point() point.C:32."""
    return Point(random(bbox[0], bbox[1]), random(bbox[2], bbox[3]))


def random(rmin, rmax):
    """random() point.C:37."""
    return rmin + (rmax - rmin) * _random.random()


class Angle:
    """
    Mirrors class Angle in point.h.

    Constructor overloads, dispatched by argument shape:
      Angle()              -> uninitialised (c=s=0.0)
      Angle(c, s)          -> normalised by sqrt(c*c+s*s)
      Angle(c, s, d)       -> normalised by d (d=-1.0 recomputes)
      Angle(point)         -> from a Point direction
      Angle(theta)         -> from a scalar angle (radians)
    """
    __slots__ = ('c', 's')

    def __init__(self, *args):
        if len(args) == 0:                       # Angle()
            self.c = 0.0
            self.s = 0.0
        elif len(args) == 1:
            a = args[0]
            if isinstance(a, Point):             # Angle(const Point &p)
                d = a.norm()
                self.c = _ieee_div(a.x, d)
                self.s = _ieee_div(a.y, d)
            else:                                # Angle(double th)
                self.c = math.cos(a)
                self.s = math.sin(a)
        else:                                    # Angle(ic, is, d=-1.0)
            ic, is_ = args[0], args[1]
            d = args[2] if len(args) > 2 else -1.0
            if d == -1.0:
                d = math.sqrt(ic * ic + is_ * is_)
            self.c = _ieee_div(ic, d)
            self.s = _ieee_div(is_, d)

    def angle(self):
        return math.atan2(self.s, self.c)

    def inv(self):
        """Angle(-c, -s, 1.0) — the antipodal direction (point.h:84)."""
        return Angle(-self.c, -self.s, 1.0)

    def __eq__(self, b):
        return self.s == b.s and self.c == b.c

    def __ne__(self, b):
        return self.s != b.s or self.c != b.c

    def __hash__(self):
        return hash((self.c, self.s))

    def __add__(self, b):
        """Angle composition (point.h:87)."""
        return Angle(self.c * b.c - self.s * b.s,
                     self.s * b.c + self.c * b.s)

    def __neg__(self):
        """operator- : conjugate Angle(c, -s) (point.h:89)."""
        return Angle(self.c, -self.s)

    def __mod__(self, b):
        """operator% : c*b.c + s*b.s (point.h:91)."""
        return self.c * b.c + self.s * b.s

    def __mul__(self, b):
        """
        operator* overloads (point.h:92-94):
          Angle * Angle -> c*b.s - s*b.c   (scalar, "sin" of difference)
          Angle * Point -> rotate the point by this angle
        """
        if isinstance(b, Angle):
            return self.c * b.s - self.s * b.c
        if isinstance(b, Point):
            return Point(self.c * b.x - self.s * b.y,
                         self.s * b.x + self.c * b.y)
        return NotImplemented

    def __rmul__(self, k):
        """k * Angle -> Point(k*c, k*s)  (point.h:102)."""
        return Point(k * self.c, k * self.s)

    def in_arc(self, s, e):
        """Angle::in_arc() point.C:67 — is self within CCW arc s..e?"""
        cflag = (s * e) > 0.0
        if cflag:
            return (s * self) >= 0.0 and (self * e) >= 0.0
        return (s * self) >= 0.0 or (self * e) >= 0.0

    def in_arc_strict(self, s, e):
        """Angle::in_arc_strict() point.C:74."""
        return self != s and self != e and self.in_arc(s, e)

    def midpoint(self, e):
        """Angle::midpoint() point.C:79."""
        x = 0.5 * (self.c + e.c)
        y = 0.5 * (self.s + e.s)
        d = math.sqrt(x * x + y * y)
        if d == 0.0:
            return Angle(-self.s, self.c)
        if (self * e) < 0.0:
            d = -d
        return Angle(x, y, d)

    def __repr__(self):
        return f'Angle(c={self.c}, s={self.s})'


# typedef vector<Angle> Angles;   -> list[Angle]


class Triangle:
    """Mirrors class Triangle in point.h:109."""
    __slots__ = ('a', 'b', 'c')

    def __init__(self, a=None, b=None, c=None):
        self.a = a
        self.b = b
        self.c = c


# typedef vector<Triangle> Triangles;   -> list[Triangle]
