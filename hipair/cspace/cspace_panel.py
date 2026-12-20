# -*- coding: utf-8 -*-
# hipair/cspace/cspace_panel.py — the c-space dock panel (Qt QWidget / QPainter).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (glm-5.2 / Fable-class).
#
# A 2D dock panel plotting, per part pair, the EXACT configuration space as
# hipair itself displays it: the free (apart) Regions filled, bounded by the
# contact curves (the arrangement edges), with the current modeled
# configuration as a point — blue = APART (free, inside a region), green =
# CONTACT (the parts touch — genuinely on a contact curve, which the motion
# path rides), red = PENETRATING (the parts overlap, blocked; a point near a
# curve but overlapping is red, not green — on-curve uses the tight
# ON_CURVE_TOL, the loose ON_TRAJ_TOL only drives the branch highlight) —
# ported from the parked #27 branch.  A GRID shows every pair at once
# (multiview, #24); Refresh
# recomputes from the live document.  Left-drag a point to move the parts in 3D
# (updates all pairs), right-drag to zoom a cell, double-click to reset it, and
# Snap rides the trajectory / contact branches.  With "Live" on, a document
# observer moves the points in real time (cheap point-only recompute) and marks
# the panel stale to Refresh when geometry/DOF changes.
#
# No new dependencies: QWidget / QPainter only (PySide ships with FreeCAD).

import math
import signal

import FreeCAD

try:
    _PI = math.pi
except Exception:                                   # pragma: no cover
    _PI = 3.141592653589793


# c-space compute timeout — a true infinite loop in the arrangement (degenerate
# geometry) would otherwise freeze FreeCAD.  SIGALRM interrupts the pure-Python
# sweep at the next bytecode; Unix-only, falls back to no-timeout elsewhere.
CSPACE_TIMEOUT_S = 60


class _CSTimeout(Exception):
    """Raised when the c-space compute exceeds CSPACE_TIMEOUT_S."""


def _cstimeout_handler(signum, frame):
    raise _CSTimeout("c-space computation timed out")


def _fmt_axis_val(v, rot):
    """Format a c-space axis value the way js_v2 does (app.js fmtAxisVal): a
    rotating axis reads in multiples of π (−π, −π/2, 0, π/2, π), a translating
    one in plain units.  These are the part's configuration RANGE endpoints."""
    if not rot:
        return "%.4g" % v
    k = v / _PI
    if abs(k) < 5e-3:
        return "0"
    if abs(abs(k) - 1.0) < 1e-2:
        return "-π" if k < 0 else "π"
    if abs(abs(k) - 0.5) < 1e-2:
        return "-π/2" if k < 0 else "π/2"
    return "%.2fπ" % k

try:
    from PySide import QtGui, QtCore
except Exception:                                    # pragma: no cover - headless
    QtGui = QtCore = None

from . import cspace, cspace_live


def _enum(cls, enum_name, member):
    """Resolve a Qt enum member across PySide2 (flat) and PySide6 (nested)."""
    try:
        holder = getattr(cls, enum_name, None) or cls
        return getattr(holder, member)
    except Exception:
        return None


def _wrap_frame(frame, delta, last, loop):
    """Advance the playback head (#27).  `frame` in [0, last]; `delta` is the
    signed frame step.  Returns (new_frame, pause): when `loop` is on the head
    wraps in either direction and never pauses; otherwise it clamps to the end
    it hit and asks playback to pause.  Pure (no Qt) so the wrap math is
    unit-testable headless."""
    if last <= 0:
        return 0.0, True
    f = frame + delta
    if f > last or f < 0:
        if loop:
            return f % last, False
        return (float(last), True) if f > last else (0.0, True)
    return f, False


_PLAY_SAMPLES = 200   # a contact branch is resampled to this many points so
                      # playback advances at a uniform speed (#27)


def _polyline_of(branch):
    """Flatten a snap-branch's segments into one (x, y) point list, appending
    the first point when the branch is CLOSED so arc-length playback wraps the
    loop seamlessly.  Pure (no Qt)."""
    pts = []
    for seg in branch.get("segments", []):
        for p in seg:
            xy = (float(p[0]), float(p[1]))
            if (not pts or abs(xy[0] - pts[-1][0]) > 1e-12
                    or abs(xy[1] - pts[-1][1]) > 1e-12):
                pts.append(xy)
    if branch.get("closed") and len(pts) >= 2:
        pts.append(pts[0])
    return pts


def _resample_by_arclen(pts, n, scale=None):
    """Resample a polyline into `n` points evenly spaced by arc length, so
    playback speed is uniform regardless of the raw vertex spacing.  `scale` =
    optional (sx, sy) axis weights for the LENGTH metric only — pass the
    inverse bbox extents so the spacing is uniform in SCREEN distance (the
    plot stretches each axis to the same size: 3arc's x spans 2π but y only
    ~1.2, so raw-unit spacing looked slower on x, faster on y).  Pure."""
    if n < 2 or len(pts) < 2:
        return [pts[0]] * n if (pts and n > 0) else list(pts)
    sx, sy = scale if scale else (1.0, 1.0)
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot((pts[i][0] - pts[i - 1][0]) * sx,
                                        (pts[i][1] - pts[i - 1][1]) * sy))
    total = cum[-1]
    if total <= 0.0:
        return [pts[0]] * n
    out, j = [], 0
    for k in range(n):
        s = total * k / (n - 1)
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        seg = cum[j + 1] - cum[j]
        u = 0.0 if seg <= 0 else (s - cum[j]) / seg
        out.append((pts[j][0] + u * (pts[j + 1][0] - pts[j][0]),
                    pts[j][1] + u * (pts[j + 1][1] - pts[j][1])))
    return out


def _nearest_index(pts, xy):
    """Index of the point in `pts` nearest xy — where a chain replay resumes."""
    best, bi = None, 0
    for i, p in enumerate(pts):
        d = (p[0] - xy[0]) ** 2 + (p[1] - xy[1]) ** 2
        if best is None or d < best:
            best, bi = d, i
    return bi


def _orient_polyline(pts, closed):
    """Give a branch polyline a DETERMINISTIC playback direction.  A contact
    chain's stored vertex order is whatever way its region boundary happened to
    be traced — arbitrary per loop — so without a convention the same slider
    sign plays one branch forward and the next backward (Brad, on 3arc).
    Convention: an OPEN chain runs toward increasing x (the pair's a-part DOF —
    the direction a positively-driven driver advances; y breaks a vertical
    tie), a CLOSED loop runs counterclockwise.  Pure."""
    if len(pts) < 2:
        return pts
    if closed:
        area2 = 0.0                      # shoelace; pts[-1] == pts[0]
        for i in range(len(pts) - 1):
            area2 += (pts[i][0] * pts[i + 1][1]
                      - pts[i + 1][0] * pts[i][1])
        return pts if area2 >= 0.0 else pts[::-1]
    dx = pts[-1][0] - pts[0][0]
    if abs(dx) > 1e-12:
        return pts if dx > 0.0 else pts[::-1]
    return pts if pts[-1][1] - pts[0][1] >= 0.0 else pts[::-1]


def _interp_rows(times, rows, t):
    """The mechanism's configuration at simulated time `t`: PLAIN linear
    interpolation between the two raw sim rows bracketing t — exactly the
    original C++ viewer's replay.  No resampling, no unwrap heuristics: the
    motion is linear in the raw coordinates between consecutive rows (the sim
    writes a duplicate-time row pair at a ±π seam, so interpolation never
    crosses the seam, and a legitimately large step — a part driven 10 rad/s
    between events — interpolates straight instead of being folded the "short
    way", which corrupted the motion).  Pure."""
    m = len(times)
    if m == 0:
        return []
    if t <= times[0]:
        return list(rows[0])
    if t >= times[-1]:
        return list(rows[-1])
    lo, hi = 0, m - 1
    while hi - lo > 1:                     # bracket t: times are monotonic
        mid = (lo + hi) // 2
        if times[mid] <= t:
            lo = mid
        else:
            hi = mid
    dt = times[hi] - times[lo]
    if dt <= 0.0:                          # duplicate-time seam pair: land post
        return list(rows[hi])
    u = (t - times[lo]) / dt
    return [a + u * (b - a) for a, b in zip(rows[lo], rows[hi])]


# ── the plot widget ───────────────────────────────────────────────────────────

_PAD = 38   # plot-area margin (px) — shared by the draw + the drag inverse-map


class CSpaceView(QtGui.QWidget if QtGui else object):
    """Paints one pair's c-space: free regions (filled), contact curves
    (boundary polylines), bbox frame, and the classified config point."""

    def __init__(self, parent=None):
        if QtGui is None:
            return
        super().__init__(parent)
        self.setMinimumSize(320, 320)
        self._result = None
        self._live_point = None        # (config, apart) override from live_point
        self._loading = False          # paint a "Loading…" message (#20)
        self._dragging = False         # interactive config-point drag (#21)
        self._drag_begin_cb = None     # panel callbacks (wired by CSpacePanel)
        self._drag_to_cb = None
        self._drag_end_cb = None
        self.setMouseTracking(True)    # so we can show a hover cursor over the dot
        self.setToolTip(
            "Drag the configuration point to move the parts to that "
            "configuration in the 3D view.  Point color: green = CONTACT "
            "(the parts touch — on a contact curve or riding the motion "
            "path), blue = APART (free, inside a region), red = PENETRATING "
            "(the parts overlap, blocked).  A point near a curve but "
            "overlapping is red, not green.  Hipair c-space is built from "
            "line segments and circular arcs only — no other curve types.")
        self._view_bbox = None         # zoom window (None = full pair extent) (#22)
        self._zoom_anchor = None       # right-drag zoom-box start, widget px (#22)
        self._zoom_cur = None
        self._snap = False             # snap the drag to the trajectory (#23)
        self._show_traj = True         # draw the (green) c-space trajectory (#23)
        ncm = _enum(QtCore.Qt, "ContextMenuPolicy", "NoContextMenu")
        if ncm is not None:
            self.setContextMenuPolicy(ncm)   # right-drag zooms; no context menu

    def set_result(self, result):
        self._result = result
        self._live_point = None
        self._view_bbox = None         # reset zoom for the new pair (#22)
        self.update()

    def reset_zoom(self):
        """Reset the zoom window to the full pair extent (#22)."""
        if self._view_bbox is not None:
            self._view_bbox = None
            self.update()

    def set_live_point(self, index, point_apart):
        """Override the config point for `index` without a full recompute."""
        if self._result is None or self._result.get("index") != index:
            return False
        self._live_point = point_apart
        self.update()
        return True

    def clear_live_point(self):
        """Drop the live config-point overlay (e.g. when the panel goes stale)."""
        if self._live_point is not None:
            self._live_point = None
            self.update()

    def set_loading(self, on):
        """Show/hide a 'Loading…' message — painted on an empty panel while the
        first c-space computes, or as a translucent overlay over the previous
        plot while a Refresh recomputes (#20)."""
        if self._loading != bool(on):
            self._loading = bool(on)
            self.update()

    def _draw_loading(self, p, scrim):
        """Paint the 'Loading…' message: on a plain background when there's no
        plot yet, or as a translucent scrim over the stale plot on a Refresh."""
        if scrim:
            p.fillRect(self.rect(), QtGui.QColor(140, 140, 140, 180))
        else:
            p.fillRect(self.rect(), QtGui.QColor(140, 140, 140))
        p.setPen(QtGui.QColor(25, 25, 25))
        f = QtGui.QFont(p.font())
        f.setPointSize(14)
        f.setBold(True)
        p.setFont(f)
        center = _enum(QtCore.Qt, "AlignmentFlag", "AlignCenter") or 0x84
        p.drawText(self.rect(), int(center), "Loading…")

    # -- paint ----------------------------------------------------------------
    def paintEvent(self, _ev):
        if QtGui is None:
            return
        if self._result is None and not self._loading:
            return
        p = QtGui.QPainter(self)
        # Antialiasing + smooth transform so the contact-curve polylines and the
        # config dot render without stairstepping (the curves are already
        # tessellated at the file's accuracy; the jaggedness was aliasing).
        try:
            try:
                aa = _enum(QtGui.QPainter, "RenderHint", "Antialiasing")
                if aa is not None:
                    p.setRenderHint(aa, True)
                sp = _enum(QtGui.QPainter, "RenderHint", "SmoothPixmapTransform")
                if sp is not None:
                    p.setRenderHint(sp, True)
            except Exception:
                pass
            if self._result is None:
                self._draw_loading(p, scrim=False)     # empty panel + "Loading…"
            else:
                self._draw(p)
                if self._loading:
                    self._draw_loading(p, scrim=True)  # overlay on the stale plot
                elif self._zoom_anchor is not None and self._zoom_cur is not None:
                    self._draw_zoom_rect(p)            # right-drag zoom box (#22)
        finally:
            p.end()

    def _transform(self):
        """(view rect, x0, x1, y0, y1, sx, sy) mapping c-space -> widget pixels
        for the current result + size — shared by _draw and the drag inverse-map
        (#21).  None if there is no result."""
        if self._result is None:
            return None
        w, h = self.width(), self.height()
        view = QtCore.QRectF(_PAD, _PAD, max(1, w - 2 * _PAD), max(1, h - 2 * _PAD))
        x0, x1, y0, y1 = self._view_bbox or self._result["bbox"]   # zoom (#22)
        sx = view.width() / max(1e-9, (x1 - x0))
        sy = view.height() / max(1e-9, (y1 - y0))
        return view, x0, x1, y0, y1, sx, sy

    def _draw(self, p):
        r = self._result
        w, h = self.width(), self.height()
        pad = _PAD
        view, x0, x1, y0, y1, sx, sy = self._transform()
        # js_v2 c-space palette (app.js renderCS): canvas 0.55 gray, plot area
        # 0.85 gray, free regions white, boundary loops + origin axes black,
        # cell border 0.35 gray, config dot green (0,0.8,0) / red (1,0.15,0.15).
        p.fillRect(self.rect(), QtGui.QColor(140, 140, 140))      # canvas bg

        def map_pt(x, y):
            # c-space y-up: widget y grows downward -> flip
            return QtCore.QPointF(view.left() + (x - x0) * sx,
                                  view.bottom() - (y - y0) * sy)

        # plot area (the bbox frame interior) — 0.85 gray
        frame = QtCore.QRectF(map_pt(x0, y0), map_pt(x1, y1))
        p.setPen(QtGui.QPen(QtGui.QColor(89, 89, 89), 1))         # 0.35 cell border
        p.setBrush(QtGui.QColor(216, 216, 216))                   # 0.85 plot area
        p.drawRect(frame)

        # clip the plotted content (axes, regions, curves, trajectory, point) to
        # the plot area so a zoom window (#22) can't spill into the margins/labels
        p.save()
        p.setClipRect(frame)

        # free regions: filled WHITE (js_v2) — the apart/free configuration space.
        # Fill each region as ONE path (outer loop + holes, odd-even) rather than
        # per-triangle: adjacent triangles' antialiased edges don't perfectly
        # complement at shared edges, so a per-triangle fill shows a faint gray
        # mesh (the background bleeding through the seams).  A single path per
        # region has no interior seams.
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QBrush(QtGui.QColor(255, 255, 255)))
        odd = _enum(QtCore.Qt, "FillRule", "OddEvenFill")
        for reg in r["regions"]:
            path = QtGui.QPainterPath()
            if odd is not None:
                path.setFillRule(odd)
            for loop in reg["loops"]:
                if len(loop) >= 2:
                    path.addPolygon(QtGui.QPolygonF([map_pt(x, y)
                                                     for x, y in loop]))
            p.drawPath(path)

        # origin axes (x=0, y=0) — drawn ON TOP of the white free-region fill
        # so they stay visible (the fill used to paint over them; Brad,
        # ported from the parked #27 branch).  black, js_v2.
        p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0), 1))
        if y0 <= 0.0 <= y1:
            p.drawLine(map_pt(x0, 0.0), map_pt(x1, 0.0))
        if x0 <= 0.0 <= x1:
            p.drawLine(map_pt(0.0, y0), map_pt(0.0, y1))

        # contact curves: region boundary polylines (the arrangement edges) —
        # black, round cap/join so the tessellated arcs read smooth.
        cap = _enum(QtCore.Qt, "PenCapStyle", "RoundCap")
        join = _enum(QtCore.Qt, "PenJoinStyle", "RoundJoin")
        pen = QtGui.QPen(QtGui.QColor(0, 0, 0), 1.4)
        if cap is not None:
            pen.setCapStyle(cap)
        if join is not None:
            pen.setJoinStyle(join)
        p.setPen(pen)
        p.setBrush(QtCore.Qt.NoBrush)
        for reg in r["regions"]:
            for loop in reg["loops"]:
                if len(loop) < 2:
                    continue
                poly = QtGui.QPolygonF([map_pt(x, y) for x, y in loop])
                p.drawPolyline(poly)

        # config point + active-branch resolve — computed up here so the
        # trajectory color below can reflect WHICH branch is ridden: green when
        # the trajectory itself is the active branch, neutral gray when a
        # CONTACT CHAIN is ridden (so the original trajectory does not stay
        # green-highlighted after snapping to a different branch, #34).
        cfg, apart = (self._live_point if self._live_point else
                      (r["config"], r["apart"]))
        cp = map_pt(*cfg)
        bi, bdist = cspace.active_branch(r, cfg)
        on_traj = bdist is not None and bdist <= cspace.ON_TRAJ_TOL
        # genuinely ON a contact curve (the parts touch) vs merely NEAR one
        # (the parts may overlap): the trajectory rides the contact curves so
        # its points measure ~0; a penetrating point near a curve measures
        # ~0.01.  ON_CURVE_TOL separates them so green = touching, red =
        # overlapping (a point off every curve but not in a free region is
        # penetrating, even if a branch is within the loose ON_TRAJ_TOL).
        on_curve = bdist is not None and bdist <= cspace.ON_CURVE_TOL

        # the #41 BACKWARD reach (the REVERSED motion program) — an overlay,
        # drawn first (under the real trajectory), DASHED and faint, and never
        # snapped/highlighted: for a non-reversible mechanism it is a different
        # physical path (reversing camera's ratchet swings the pawl through
        # free space on branches the forward motion never takes — Brad), so it
        # must read as "reach", not as the mechanism's motion.
        bsegs = r.get("trajectory_back") if self._show_traj else None
        if bsegs:
            bpen = QtGui.QPen(QtGui.QColor(150, 170, 150, 130), 1.2)
            dash = _enum(QtCore.Qt, "PenStyle", "DashLine")
            if dash is not None:
                bpen.setStyle(dash)
            p.setPen(bpen)
            p.setBrush(QtCore.Qt.NoBrush)
            for seg in bsegs:
                if len(seg) >= 2:
                    p.drawPolyline(QtGui.QPolygonF([map_pt(x, y)
                                                    for x, y in seg]))

        # trajectory (#23; recolored GREEN per Brad — ported from the parked
        # #27 branch): the event-simulated FORWARD motion path (the file's
        # motion program — what the original C++ viewer draws).  Green when it
        # is the ridden branch (matches the green on-branch config point
        # below); neutral gray when a contact chain is ridden instead, so the
        # original trajectory clears its green highlight on a branch snap (#34).
        segs = r.get("trajectory") if self._show_traj else None
        if segs:
            traj_active = on_traj and bi == 0
            tcol = QtGui.QColor(20, 170, 40) if traj_active else QtGui.QColor(150, 150, 150)
            tpen = QtGui.QPen(tcol, 1.6)
            if cap is not None:
                tpen.setCapStyle(cap)
            if join is not None:
                tpen.setJoinStyle(join)
            p.setPen(tpen)
            p.setBrush(QtCore.Qt.NoBrush)
            for seg in segs:
                if len(seg) >= 2:
                    p.drawPolyline(QtGui.QPolygonF([map_pt(x, y)
                                                    for x, y in seg]))

        # active-branch highlight — lights the branch nearest the config point
        # (the trajectory, grouped across its wraps, or a contact chain — frame
        # segments dropped, #29) within the loose ON_TRAJ_TOL.  The DOT color
        # below is stricter: green only when genuinely ON a curve (ON_CURVE_TOL
        # — the parts touch), red when off every curve but not free (overlap).
        # Proximity, not containment: the motion rides ALONG contact curves,
        # where the region test is None.
        if on_traj and self._show_traj:
            # highlight the WHOLE branch the point rides — whatever was
            # snapped to, not just the re-simulated path out of the current
            # config (Brad): bright green over the black curve / muted-green
            # trajectory.
            branches = cspace.snap_branches(r)
            if 0 <= bi < len(branches):
                br = branches[bi]
                gpen = QtGui.QPen(QtGui.QColor(0, 190, 30), 2.4)
                if cap is not None:
                    gpen.setCapStyle(cap)
                if join is not None:
                    gpen.setJoinStyle(join)
                p.setPen(gpen)
                p.setBrush(QtCore.Qt.NoBrush)
                for seg in br["segments"]:
                    if len(seg) < 2:
                        continue
                    poly = QtGui.QPolygonF([map_pt(x, y) for x, y in seg])
                    if br["closed"]:
                        p.drawPolygon(poly)
                    else:
                        p.drawPolyline(poly)
        # dot color: APART (blue) inside a free region; CONTACT (green) when
        # genuinely on a contact curve (the trajectory rides them, so a
        # riding/snap point is green); PENETRATING (red) when off every curve
        # and not in a free region (overlap) — even if a branch is within the
        # loose ON_TRAJ_TOL (a near-but-overlapping point is NOT contact).
        if apart:
            col = QtGui.QColor(40, 120, 230)              # blue — APART (free)
        elif on_curve:
            col = QtGui.QColor(0, 204, 0)                 # green — CONTACT (on a contact curve)
        else:
            col = QtGui.QColor(255, 38, 38)               # red — PENETRATING (overlap)
        p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0), 1))
        p.setBrush(QtGui.QBrush(col))
        p.drawEllipse(cp, 5.0, 5.0)
        # guide lines to the axes
        p.setPen(QtGui.QPen(QtGui.QColor(120, 120, 120), 1,
                            _enum(QtCore.Qt, "PenStyle", "DashLine") or 2))
        p.drawLine(QtCore.QPointF(cp.x(), view.bottom()), cp)
        p.drawLine(QtCore.QPointF(view.left(), cp.y()), cp)

        p.restore()                                  # drop the plot-area clip

        # axis labels
        p.setPen(QtGui.QColor(40, 40, 45))
        f = p.font()
        f.setPointSize(9)
        p.setFont(f)
        xa = "θ %s (rad)" % r["name_a"] if r["rot_a"] else "x %s" % r["name_a"]
        ya = "θ %s (rad)" % r["name_b"] if r["rot_b"] else "y %s" % r["name_b"]
        p.drawText(QtCore.QRectF(view.left(), view.bottom() + 4,
                                 view.width(), pad - 8),
                   int(_enum(QtCore.Qt, "AlignmentFlag", "AlignCenter") or 4), xa)
        p.save()
        p.translate(QtCore.QPointF(pad - 30, view.top() + view.height() / 2))
        p.rotate(-90)
        p.drawText(QtCore.QRectF(-view.height() / 2, -10,
                                 view.height(), 20),
                   int(_enum(QtCore.Qt, "AlignmentFlag", "AlignCenter") or 4), ya)
        p.restore()

        # part ranges: numeric extent labels at the axis ends (the part's DOF
        # min/max), π-formatted for rotating axes — mirrors js_v2 app.js
        # updateCSAxisLabels (the "part ranges" of the c-space view).
        p.setPen(QtGui.QColor(90, 90, 100))
        small = QtGui.QFont(p.font())
        small.setPointSize(8)
        p.setFont(small)
        ax_lo = _fmt_axis_val(x0, r["rot_a"])
        ax_hi = _fmt_axis_val(x1, r["rot_a"])
        ay_lo = _fmt_axis_val(y0, r["rot_b"])
        ay_hi = _fmt_axis_val(y1, r["rot_b"])
        left = _enum(QtCore.Qt, "AlignmentFlag", "AlignLeft") or 1
        right = _enum(QtCore.Qt, "AlignmentFlag", "AlignRight") or 2
        top = _enum(QtCore.Qt, "AlignmentFlag", "AlignTop") or 0x20
        bot = _enum(QtCore.Qt, "AlignmentFlag", "AlignBottom") or 0x40
        # x-axis extents at the bottom edge
        p.drawText(QtCore.QRectF(view.left() - 2, view.bottom() + pad - 16,
                                 40, 12), int(left), ax_lo)
        p.drawText(QtCore.QRectF(view.right() - 38, view.bottom() + pad - 16,
                                 40, 12), int(right), ax_hi)
        # y-axis extents at the left edge
        p.drawText(QtCore.QRectF(2, view.top() - 10, pad - 6, 12),
                   int(left | top), ay_hi)
        p.drawText(QtCore.QRectF(2, view.bottom() - 2, pad - 6, 12),
                   int(left | bot), ay_lo)

        # status (config coords + state)
        p.setPen(QtGui.QColor(40, 40, 45))
        if apart:
            state = "APART (free)"
        elif on_curve:
            state = ("CONTACT — on the trajectory" if bi == 0 and r.get("trajectory")
                     else "CONTACT — on a contact curve")
        else:
            state = "PENETRATING (overlap, blocked)"
        p.drawText(QtCore.QRectF(pad, 4, w - 2 * pad, pad - 8),
                   int(_enum(QtCore.Qt, "AlignmentFlag", "AlignLeft") or 1),
                   "config (%.4g, %.4g)  —  %s" % (cfg[0], cfg[1], state))

    # -- interactive drag of the config point (#21) ---------------------------
    def _pos(self, ev):
        try:
            pt = ev.position()                       # PySide6 (QPointF)
            return pt.x(), pt.y()
        except Exception:
            return float(ev.x()), float(ev.y())      # PySide2

    def _widget_to_cspace(self, px, py):
        t = self._transform()
        if t is None:
            return None
        view, x0, x1, y0, y1, sx, sy = t
        return (x0 + (px - view.left()) / sx,
                y0 + (view.bottom() - py) / sy)

    def _config_screen(self):
        """Screen position of the currently displayed config point, or None."""
        t = self._transform()
        if t is None:
            return None
        view, x0, x1, y0, y1, sx, sy = t
        cfg = self._live_point[0] if self._live_point else self._result["config"]
        return (view.left() + (cfg[0] - x0) * sx,
                view.bottom() - (cfg[1] - y0) * sy)

    def _near_config(self, px, py, r=14.0):
        sc = self._config_screen()
        return sc is not None and (sc[0] - px) ** 2 + (sc[1] - py) ** 2 <= r * r

    def _set_cursor(self, name):
        shape = _enum(QtCore.Qt, "CursorShape", name)
        if shape is not None:
            self.setCursor(QtGui.QCursor(shape))

    def _snap_targets(self):
        """Polylines the drag can snap to (#23): the trajectory (open segments)
        plus the CONTACT CHAINS ('branches' — a ratchet has several).  Each is
        (points, closed).  Flattened from cspace.snap_branches, the same set the
        point coloring and the active-branch highlight use — and frame segments
        are already dropped there (#29), so snapping cannot ride the c-space
        edge."""
        if self._result is None:
            return []
        out = []
        for br in cspace.snap_branches(self._result):
            for seg in br["segments"]:
                if len(seg) >= 2:
                    out.append((seg, br["closed"]))
        return out

    def _snap_to_traj(self, cx, cy):
        """If snapping is on (#23), return the nearest point on any snap target
        (trajectory or contact branch) to (cx, cy) — measured in screen space so
        it feels uniform under zoom — else return (cx, cy) unchanged."""
        if not self._snap or self._result is None:
            return cx, cy
        t = self._transform()
        targets = self._snap_targets()
        if t is None or not targets:
            return cx, cy
        view, x0, x1, y0, y1, sx, sy = t

        def scr(px, py):
            return view.left() + (px - x0) * sx, view.bottom() - (py - y0) * sy

        qx, qy = scr(cx, cy)
        best, bestd = None, None
        for pts, closed in targets:
            m = len(pts)
            for i in (range(m) if closed else range(m - 1)):
                a, b = pts[i], pts[(i + 1) % m]
                ax, ay = scr(*a)
                bx, by = scr(*b)
                dx, dy = bx - ax, by - ay
                L2 = dx * dx + dy * dy
                u = 0.0 if L2 < 1e-12 else max(0.0, min(
                    1.0, ((qx - ax) * dx + (qy - ay) * dy) / L2))
                ex, ey = ax + u * dx, ay + u * dy
                d = (ex - qx) ** 2 + (ey - qy) ** 2
                if bestd is None or d < bestd:
                    bestd = d
                    best = (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]))
        return best if best is not None else (cx, cy)

    def _apply_zoom(self):
        """Turn the right-drag box into the view window if it is big enough
        (js_v2: > 1% of the current view on both axes) (#22)."""
        if self._zoom_anchor is None or self._zoom_cur is None:
            return
        a = self._widget_to_cspace(*self._zoom_anchor)
        b = self._widget_to_cspace(*self._zoom_cur)
        if a is None or b is None:
            return
        cx0, cx1 = sorted((a[0], b[0]))
        cy0, cy1 = sorted((a[1], b[1]))
        vx0, vx1, vy0, vy1 = self._view_bbox or self._result["bbox"]
        if (abs(cx1 - cx0) > 0.01 * abs(vx1 - vx0)
                and abs(cy1 - cy0) > 0.01 * abs(vy1 - vy0)):
            self._view_bbox = (cx0, cx1, cy0, cy1)

    def _draw_zoom_rect(self, p):
        (ax, ay), (bx, by) = self._zoom_anchor, self._zoom_cur
        pen = QtGui.QPen(QtGui.QColor(0, 90, 220), 1,
                         _enum(QtCore.Qt, "PenStyle", "DashLine") or 2)
        p.setPen(pen)
        p.setBrush(QtGui.QColor(0, 90, 220, 40))
        p.drawRect(QtCore.QRectF(QtCore.QPointF(ax, ay),
                                 QtCore.QPointF(bx, by)).normalized())

    def mousePressEvent(self, ev):
        if self._result is None:
            return
        px, py = self._pos(ev)
        rb = _enum(QtCore.Qt, "MouseButton", "RightButton")
        lb = _enum(QtCore.Qt, "MouseButton", "LeftButton")
        # RIGHT button -> start a zoom-window selection (#22)
        if rb is not None and ev.button() == rb:
            self._zoom_anchor = (px, py)
            self._zoom_cur = (px, py)
            ev.accept()
            return
        # LEFT button on the dot -> drag the config point (#21)
        if lb is not None and ev.button() != lb:
            return
        if self._drag_begin_cb is None or self._dragging:
            return
        if not self._near_config(px, py):
            return                                   # only grab near the dot
        if self._drag_begin_cb(self._result["index"]):
            self._dragging = True
            self._set_cursor("ClosedHandCursor")
            cs = self._widget_to_cspace(px, py)
            if cs is not None:
                self._drag_to_cb(self._result["index"], *self._snap_to_traj(*cs))
            ev.accept()

    def mouseMoveEvent(self, ev):
        px, py = self._pos(ev)
        if self._dragging:
            cs = self._widget_to_cspace(px, py)
            if cs is not None and self._drag_to_cb is not None:
                self._drag_to_cb(self._result["index"], *self._snap_to_traj(*cs))
            ev.accept()
            return
        if self._zoom_anchor is not None:            # updating the zoom box (#22)
            self._zoom_cur = (px, py)
            self.update()
            ev.accept()
            return
        # hover feedback: an open-hand cursor over the draggable point
        if self._drag_begin_cb is not None and self._near_config(px, py):
            self._set_cursor("OpenHandCursor")
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, ev):
        if self._dragging:
            self._dragging = False
            self.unsetCursor()
            if self._drag_end_cb is not None:
                self._drag_end_cb(self._result["index"])
            ev.accept()
            return
        if self._zoom_anchor is not None:            # apply the zoom window (#22)
            self._apply_zoom()
            self._zoom_anchor = self._zoom_cur = None
            self.update()
            ev.accept()

    def mouseDoubleClickEvent(self, ev):
        # double-click resets the zoom to the full pair extent (#22)
        self._zoom_anchor = self._zoom_cur = None
        self.reset_zoom()
        ev.accept()


# ── the panel (controls + view) ──────────────────────────────────────────────

class CSpacePanel(QtGui.QWidget if QtGui else object):
    """C-space dock panel.  A pair selector chooses what to plot: \"All pairs\"
    shows the multiview grid (one cell per pair, #24); a specific pair shows
    that pair's c-space full-size in the persistent single view.  That single
    view is always present — it carries the single-pair plot AND the \"Loading…\"
    surface on first open / refresh (#20), so there is always a view to paint
    the message on (the grid is only built after the compute, so without the
    persistent view a first-open dock had nothing to paint on).  Left-drag a
    point to move the parts in 3D (updates all pairs), right-drag to zoom a
    cell, double-click to reset it, Snap rides the trajectory / contact
    branches.  With \"Live\" on, a document observer moves the points in real
    time (cheap point-only recompute) and marks the panel stale to Refresh
    when geometry/DOF changes.

    Holds the last compute_document output + LiveCache so live_refresh() can
    do a cheap point-only update of EVERY cell (and the single view) when only
    Placements changed."""

    def __init__(self, doc):
        if QtGui is None:
            return
        super().__init__()
        self.doc = doc
        self.results = None            # full compute_document output
        self.cache = None              # LiveCache
        self._observer = None
        self.live = True
        self.snap = False
        self.busy = False              # re-entrancy guard for compute/refresh
        self._busy_cursor = False      # whether we pushed an override cursor
        self.dragging = False          # a c-space point drag is in progress (#21)
        self.views = []                # one CSpaceView per pair (grid cells) (#24)
        self._play_timer = None        # animate the config point along a branch (#27)
        self._play_frame = 0.0         # chain mode: index into _play_frames
        self._playing = False
        self._play_mode = "traj"       # "traj" (whole mechanism) | "chain" (one pair)
        self._play_pair = None         # the pair result, in chain mode
        self._play_frames = None       # chain mode: resampled (cx, cy) points
        self._play_times = None        # traj mode: raw sim-row times
        self._play_rows = None         # traj mode: raw sim-row configs
        self._play_t = 0.0             # traj mode: the simulated-time cursor
        self._active_pair_index = None  # the pair the user last dragged/snapped

        v = QtGui.QVBoxLayout(self)
        row = QtGui.QHBoxLayout()
        v.addLayout(row)
        row.addWidget(QtGui.QLabel("Pair:"))
        self.pair_combo = QtGui.QComboBox()
        self.pair_combo.setToolTip(
            "Pick a part pair to view its c-space full-size, or \"All pairs\" "
            "for the grid of every pair at once.")
        self.pair_combo.currentIndexChanged.connect(self._on_pair)
        row.addWidget(self.pair_combo, 1)
        self.refresh_btn = QtGui.QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        row.addWidget(self.refresh_btn)
        self.live_chk = QtGui.QCheckBox("Live")
        self.live_chk.setChecked(self.live)
        self.live_chk.setToolTip(
            "Track every pair's configuration point live as you move parts in "
            "the 3D view — the dots follow the current configuration via a "
            "cheap point-only update.\nEditing geometry or DOFs needs a Refresh.")
        self.live_chk.toggled.connect(self._on_live)
        row.addWidget(self.live_chk)
        self.snap_chk = QtGui.QCheckBox("Snap")
        self.snap_chk.setToolTip(
            "Snap the dragged configuration point to a branch — the red "
            "trajectory or a contact curve — so it rides a valid motion path.")
        self.snap_chk.toggled.connect(self._on_snap)
        row.addWidget(self.snap_chk)
        self.reset_btn = QtGui.QPushButton("Reset view")
        self.reset_btn.setToolTip("Reset the current view's zoom to the full "
                                  "extent (or double-click a view).")
        self.reset_btn.clicked.connect(self._reset_all)
        row.addWidget(self.reset_btn)
        row.addStretch(1)

        # ── playback row: animate the config point along the trajectory (#27),
        # driving the 3-D parts + every pair's dot — so an authored/imported
        # motion can be tested without exporting.
        prow = QtGui.QHBoxLayout()
        self.play_btn = QtGui.QPushButton("▶ Play")
        self.play_btn.setToolTip(
            "Play the motion program: animate the configuration point along the "
            "trajectory, driving the 3-D parts — no export needed.")
        self.play_btn.clicked.connect(self._toggle_play)
        prow.addWidget(self.play_btn)
        self.stop_btn = QtGui.QPushButton("■ Stop")
        self.stop_btn.setToolTip("Stop and return to the start of the trajectory.")
        self.stop_btn.clicked.connect(self._stop_play)
        prow.addWidget(self.stop_btn)
        self.step_btn = QtGui.QPushButton("⏭ Step")
        self.step_btn.setToolTip(
            "Advance one frame, in the slider's current direction.")
        self.step_btn.clicked.connect(self._step_frame)
        prow.addWidget(self.step_btn)
        prow.addWidget(QtGui.QLabel("Speed:"))
        self.speed_slider = QtGui.QSlider(
            _enum(QtCore.Qt, "Orientation", "Horizontal"))
        self.speed_slider.setRange(-10, 10)
        self.speed_slider.setValue(3)
        self.speed_slider.setMaximumWidth(160)
        self.speed_slider.setToolTip(
            "Playback speed and direction — drag left of centre to run the "
            "mechanism backward; centre pauses the motion.")
        prow.addWidget(self.speed_slider)
        self.loop_chk = QtGui.QCheckBox("Loop")
        self.loop_chk.setChecked(True)
        self.loop_chk.setToolTip(
            "At the end of the trajectory, wrap around and keep playing.")
        prow.addWidget(self.loop_chk)
        prow.addStretch(1)
        v.addLayout(prow)
        self._update_play_controls()              # disabled until a motion exists

        # stacked plot area: page 0 = the persistent single view (also the
        # Loading… surface, #20); page 1 = the scrollable multiview grid (#24).
        self._stack = QtGui.QStackedWidget()
        v.addWidget(self._stack, 1)

        self.view = CSpaceView(self)              # persistent single-pair view
        self.view._drag_begin_cb = self._drag_begin   # c-space point -> 3D (#21)
        self.view._drag_to_cb = self._drag_to
        self.view._drag_end_cb = self._drag_end
        self.view._snap = self.snap
        self._stack.addWidget(self.view)          # page 0

        self._grid_host = QtGui.QWidget()
        self._grid = QtGui.QGridLayout(self._grid_host)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._scroll = QtGui.QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setWidget(self._grid_host)
        self._stack.addWidget(self._scroll)       # page 1

        self.status = QtGui.QLabel("(not computed)")
        self.status.setWordWrap(True)
        v.addWidget(self.status)

        # small navigation help in the c-space window
        help_lbl = QtGui.QLabel(
            "Left-drag point: move parts (updates all pairs)   ·   "
            "Right-drag: zoom   ·   Double-click: reset   ·   "
            "Snap: ride a trajectory / contact branch")
        help_lbl.setWordWrap(True)
        hf = help_lbl.font()
        hf.setPointSize(8)
        help_lbl.setFont(hf)
        help_lbl.setStyleSheet("color: #777;")
        v.addWidget(help_lbl)

    # -- actions --------------------------------------------------------------
    def _compute_with_timeout(self):
        """Run cspace.compute_document guarded by a SIGALRM timeout so a
        degenerate-geometry infinite loop can't freeze FreeCAD — the user gets
        a 'timed out' status instead.  No-op fallback where SIGALRM is
        unavailable (non-Unix / non-main-thread)."""
        try:
            _old = signal.signal(signal.SIGALRM, _cstimeout_handler)
            signal.setitimer(signal.ITIMER_REAL, CSPACE_TIMEOUT_S)
        except (AttributeError, ValueError):
            return cspace.compute_document(self.doc)
        try:
            return cspace.compute_document(self.doc)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, _old)

    def refresh(self):
        """Full recompute from the live document + rebuild the grid (#20/#24).
        Expensive — camera.hip is ~3.8s — so guard re-entrancy and never call
        this from the observer.  Shows a 'Loading…' state for the duration
        (painted on the persistent single view, or as a scrim over the grid
        when refreshing the multiview)."""
        if self.busy:
            return
        self.busy = True
        self._set_computing(True)
        try:
            res = self._compute_with_timeout()
        except _CSTimeout:
            self.status.setText(
                "c-space computation timed out — the geometry may be too "
                "complex or degenerate.  Try simplifying the parts (fewer / "
                "coarser edges) or widening the workspace bbox, then Refresh.")
            FreeCAD.Console.PrintError(
                "HIPAIR c-space: computation timed out after %ds\n"
                % CSPACE_TIMEOUT_S)
            return
        except cspace.CSpaceError as e:
            self.status.setText("c-space unavailable: %s" % e)
            FreeCAD.Console.PrintError("HIPAIR c-space: %s\n" % e)
            return
        except Exception as e:
            self.status.setText("c-space failed: %s" % e)
            FreeCAD.Console.PrintError("HIPAIR c-space: %s\n" % e)
            return
        finally:
            self._set_computing(False)
            self.busy = False
        self.results = res
        self.cache = res["cache"]
        self._build_grid(res["pairs"])
        # repopulate the pair selector: "All pairs" + one entry per pair.
        self.pair_combo.blockSignals(True)
        self.pair_combo.clear()
        self.pair_combo.addItem("All pairs (grid)", -1)
        for pr in res["pairs"]:
            self.pair_combo.addItem("%s  <->  %s" % (pr["name_a"], pr["name_b"]),
                                    pr["index"])
        self.pair_combo.blockSignals(False)
        self._show_current()
        self._reset_playback()          # new trajectory: rewind + enable/disable (#27)
        # attached regardless of the Live checkbox: the observer also drives
        # the dock's show/hide on document activation (#42); its point-refresh
        # path self-guards on panel.live.
        if self._observer is None:
            self._observer = cspace_live.attach(self.doc, self)

    def _build_grid(self, pairs):
        """(Re)build the multiview grid of per-pair cells — cols ≈ √n (#24).
        The grid is always rebuilt after a compute (even when the selector is
        on a single pair) so switching to \"All pairs\" is instant."""
        for vw in self.views:
            self._grid.removeWidget(vw)
            vw.setParent(None)
            vw.deleteLater()
        self.views = []
        n = len(pairs)
        if not n:
            return
        cols = max(1, int(math.ceil(math.sqrt(n))))
        for i, pr in enumerate(pairs):
            vw = CSpaceView(self._grid_host)
            vw._drag_begin_cb = self._drag_begin       # c-space point -> 3D (#21)
            vw._drag_to_cb = self._drag_to
            vw._drag_end_cb = self._drag_end
            vw._snap = self.snap
            vw.set_result(pr)
            self._grid.addWidget(vw, i // cols, i % cols)
            self.views.append(vw)

    def _show_current(self):
        """Show whatever the pair selector points at: \"All pairs\" -> grid;
        a specific pair -> that pair full-size in the persistent single view."""
        if self.results is None or not self.results["pairs"]:
            self.view.set_result(None)
            self._stack.setCurrentIndex(0)
            self.status.setText("(no contact pairs)")
            return
        data = self.pair_combo.itemData(self.pair_combo.currentIndex())
        if data is None or data < 0:
            # "All pairs" -> multiview grid
            if not self.views:
                self._show_pair(self.results["pairs"][0])   # grid not built yet
                return
            self._stack.setCurrentIndex(1)
            n = len(self.results["pairs"])
            self.status.setText("%d part pair(s) — drag any point to move the "
                                "parts (updates all pairs)" % n)
        else:
            pr = self._pair_by_index(data) or self.results["pairs"][0]
            self._show_pair(pr)

    def _show_pair(self, pr):
        """Show one pair full-size in the persistent single view (page 0)."""
        self.view.set_result(pr)
        self._stack.setCurrentIndex(0)
        cfg, apart = pr["config"], pr["apart"]
        bi, bdist = cspace.active_branch(pr, cfg)
        on_curve = bdist is not None and bdist <= cspace.ON_CURVE_TOL
        if apart:
            state = "APART (free)"
        elif on_curve:
            state = ("CONTACT — on the trajectory" if bi == 0 and pr.get("trajectory")
                     else "CONTACT — on a contact curve")
        else:
            state = "PENETRATING (overlap, blocked)"
        ntris = sum(len(reg["triangles"]) for reg in pr["regions"])
        self.status.setText(
            "pair %d: %s <-> %s  |  %d free region(s), %d triangles  |  "
            "config (%.4g, %.4g) — %s"
            % (pr["index"], pr["name_a"], pr["name_b"], len(pr["regions"]),
               ntris, cfg[0], cfg[1], state))

    def _on_pair(self, _idx):
        self._show_current()

    def _pair_by_index(self, pi):
        if self.results:
            for pr in self.results["pairs"]:
                if pr["index"] == pi:
                    return pr
        return None

    def _cell_for_pair(self, pi):
        """The grid cell currently showing pair `pi`, or None."""
        for vw in self.views:
            if vw._result is not None and vw._result["index"] == pi:
                return vw
        return None

    def _set_computing(self, on):
        """Enter/leave the 'Loading…' busy state around a full compute (#20):
        disable the controls, push a wait cursor, and paint a loading overlay;
        force a paint BEFORE the blocking call so the message actually appears
        (the compute runs synchronously on the GUI thread, so without this the
        dock looks frozen).  Cheap live updates skip this.

        Loading surface: the persistent single view (page 0) is always present,
        so a first-open dock — whose grid is not built yet — has something to
        paint \"Loading…\" on (the #20 regression: the multiview-only panel had
        no view until after the compute, so the message only appeared in the
        status text).  On a refresh while the multiview grid is up and
        populated, the grid cells get a translucent scrim over the stale plot
        instead.  Either way the painted message is forced to screen before the
        blocking compute."""
        if QtGui is None:
            return
        self.refresh_btn.setEnabled(not on)
        self.pair_combo.setEnabled(not on)
        self.view.set_loading(on)
        for vw in self.views:
            vw.set_loading(on)
        if on:
            use_grid = bool(self.views) and self._stack.currentIndex() == 1
            if not use_grid:
                self._stack.setCurrentIndex(0)   # single view is the loading surface
            self.status.setText("Loading…  (computing the configuration space — "
                                "may take a few seconds for many-pair mechanisms)")
            wait = _enum(QtCore.Qt, "CursorShape", "WaitCursor")
            if wait is not None:
                QtGui.QApplication.setOverrideCursor(QtGui.QCursor(wait))
                self._busy_cursor = True
            QtGui.QApplication.processEvents()
            self.status.repaint()
            if use_grid:
                for vw in self.views:
                    vw.repaint()
            else:
                self.view.repaint()
            QtGui.QApplication.processEvents()
        elif self._busy_cursor:
            QtGui.QApplication.restoreOverrideCursor()
            self._busy_cursor = False

    def live_refresh(self):
        """Observer callback: CHEAP point-only update of EVERY cell (and the
        single view if a specific pair is shown).  Never auto-trigger a full
        compute (freeze risk); mark stale on a geom/DOF change."""
        if self.busy or self.dragging or self.results is None or self.cache is None:
            return
        try:
            pts = cspace.live_point(self.doc, self.cache)
        except Exception as e:                       # stale refs / closed doc, etc.
            FreeCAD.Console.PrintLog("HIPAIR c-space live_point failed: %s\n" % e)
            pts = None
        if pts is None:
            # geometry/DOF changed or doc lost -> do NOT auto-recompute (storm);
            # flag stale and let the user click Refresh.
            self.view.clear_live_point()
            for vw in self.views:
                vw.clear_live_point()
            self.status.setText("stale — geometry changed; press Refresh to "
                                "recompute the c-space.")
            return
        for i, pr in enumerate(self.results["pairs"]):
            if i < len(pts):
                pr["config"], pr["apart"] = pts[i]
        for vw in self.views:
            if vw._result is not None:
                j = vw._result["index"]
                if 0 <= j < len(pts):
                    vw.set_live_point(j, pts[j])
        if self.view._result is not None and self._stack.currentIndex() == 0:
            j = self.view._result["index"]
            if 0 <= j < len(pts):
                self.view.set_live_point(j, pts[j])
        self.results["c0"] = [s.x for s in self.cache.system.parts]

    # -- interactive drag: c-space point -> 3D parts (#21), all pairs (#…) -----
    def _drag_begin(self, pi):
        """Start a drag on pair `pi`: guard, open ONE undo transaction, suppress
        the Live observer for the drag.  Returns False if not draggable."""
        if (self.busy or self.dragging or self.doc is None
                or self.results is None or self.cache is None
                or self._pair_by_index(pi) is None):
            return False
        self.dragging = True
        try:
            self.doc.openTransaction("Drag c-space config")
        except Exception:
            pass
        return True

    def _drag_to(self, pi, cx, cy):
        """Drive the mechanism to the dragged config — clamped — then refresh
        EVERY cell + the single view from the live placements.

        When SNAP is ON and the dragged point rides the TRAJECTORY, the sim
        rows determine EVERY part's config, so the drag scrubs the WHOLE
        mechanism through them (Brad: parts outside the dragged pair must
        follow the simulated part-to-part interactions — in the single-pair
        view as much as in the multiview).  Riding a contact chain or
        free-dragging determines only this pair's two parts, so those keep
        the pairwise write.

        The scrub is GATED ON THE SNAP CHECKBOX (#46): it used to engage on
        bare ON_TRAJ_TOL proximity, which was tolerable while the trajectory
        covered a short forward reach — but after #41/#43 the trajectory
        legitimately spans the whole jam-to-jam reach through the central
        free region, putting much of that region's interior inside the
        tolerance and making free dragging there impossible (Brad's live
        test).  Snap OFF = pure pairwise free drag, everywhere."""
        pr = self._pair_by_index(pi)
        if pr is None:
            return
        self._active_pair_index = pi      # Play follows the pair you last touched (#27)
        x0, x1, y0, y1 = pr["bbox"]
        cx = min(max(cx, x0), x1)
        cy = min(max(cy, y0), y1)
        try:
            drove_all = False
            bi, bdist = cspace.active_branch(pr, (cx, cy))
            if (self.snap and bi == 0 and pr.get("trajectory")
                    and bdist is not None and bdist <= cspace.ON_TRAJ_TOL):
                xs = cspace.trajectory_row_interp(self.results, self.cache,
                                                  pr, cx, cy)
                if xs:
                    cspace.set_all_configs(self.cache, xs)
                    drove_all = True
            if not drove_all:
                cspace.set_pair_config(self.cache, pr, cx, cy)
        except Exception as e:
            FreeCAD.Console.PrintLog("HIPAIR c-space drag: %s\n" % e)
            return
        try:
            # check_signature=False: a drag writes Placements only, and the
            # signature excludes Placements, so re-hashing every mousemove is
            # O(total geometry) for nothing (#1).  _drag_end's live_refresh
            # re-validates the cache on release.
            pts = cspace.live_point(self.doc, self.cache, check_signature=False)
        except Exception:
            pts = None
        if pts:
            for i, p2 in enumerate(self.results["pairs"]):
                if i < len(pts):
                    p2["config"], p2["apart"] = pts[i]
        for vw in self.views:
            if vw._result is not None:
                j = vw._result["index"]
                if pts and 0 <= j < len(pts):
                    vw.set_live_point(j, pts[j])
                else:
                    vw.update()
        if self.view._result is not None:
            j = self.view._result["index"]
            if pts and 0 <= j < len(pts):
                self.view.set_live_point(j, pts[j])
            else:
                self.view.update()
        cfg, apart = pr["config"], pr["apart"]
        bi, bdist = cspace.active_branch(pr, cfg)
        on_curve = bdist is not None and bdist <= cspace.ON_CURVE_TOL
        if apart:
            dstate = "APART (free)"
        elif on_curve:
            dstate = ("CONTACT — on the trajectory"
                      if bi == 0 and pr.get("trajectory")
                      else "CONTACT — on a contact curve")
        else:
            dstate = "PENETRATING (overlap, blocked)"
        self.status.setText("drag pair %d: config (%.4g, %.4g) — %s"
                            % (pi, cfg[0], cfg[1], dstate))

    def _drag_end(self, pi):
        """Commit the drag as one undo step, re-enable the observer, sync cells."""
        self.dragging = False
        try:
            self.doc.commitTransaction()
        except Exception:
            pass
        self.live_refresh()

    # -- playback: animate the config point along a branch (#27) ---------------
    #
    # Play follows WHATEVER branch the focused pair's dot is on:
    #   * the whole-mechanism motion TRAJECTORY (branch 0) — replayed in
    #     simulated time over the PURE FORWARD sim rows (results
    #     ["traj_forward"], flat, stride nparts+1), driving EVERY part via
    #     set_all_configs (all parts + dots animate — the C++ viewer's replay);
    #   * a CONTACT CHAIN the dot is snapped to — playback rides that pair along
    #     the chain polyline via set_pair_config (only the pair's two parts move:
    #     a chain, unlike the driven trajectory, does not determine the rest).
    # So snapping the dot to a different branch changes what Play animates.
    def _play_traj(self):
        """The rows playback replays: the PURE FORWARD simulation from c0 —
        what the original C++ viewer animates.  NOT the #41 jam-to-jam stitch
        (results["traj"], kept for the scrub/highlight): its backward half is
        a different physical path for non-reversible mechanisms — reversing
        camera's ratchet swings the pawl through free space on branches the
        forward motion never takes (Brad)."""
        return self.results.get("traj_forward",
                                self.results.get("traj")) or []

    def _nframes(self):
        if self.results is None or self.cache is None:
            return 0
        n = len(self.cache.containers)
        return len(self._play_traj()) // (n + 1) if n > 0 else 0

    def _frame_configs(self, k):
        """The per-part config list at frame k (skips the row's time column)."""
        stride = len(self.cache.containers) + 1
        base = k * stride
        return list(self._play_traj()[base + 1:base + stride])

    def _play_len(self):
        """Number of keyframes on the CURRENT play path."""
        return len(self._play_frames or [])

    def _rotate_mask(self):
        """Which part indices are rotating DOFs (their angle wraps at 2π)."""
        mask = []
        for _c, solid in self.cache.containers:
            try:
                mask.append(str(getattr(solid, "HipairMotion", "")) == "rotate")
            except Exception:
                mask.append(False)
        return mask

    def _focused_pair(self):
        """The pair whose branch Play follows: the one the user last dragged /
        snapped, else the single-view pair, else the first pair."""
        pairs = (self.results or {}).get("pairs") or []
        if not pairs:
            return None
        if self._active_pair_index is not None:
            for pr in pairs:
                if pr["index"] == self._active_pair_index:
                    return pr
        if self.view._result is not None:
            return self.view._result
        return pairs[0]

    def _frame_time(self, k):
        """The simulated time of forward sim row k."""
        stride = len(self.cache.containers) + 1
        return float(self._play_traj()[k * stride])

    def _live_configs(self):
        """Every part's CURRENT config, read from the live placements (via the
        cached system, which live_point keeps in sync)."""
        try:
            return [float(p.x) for p in self.cache.system.parts]
        except Exception:
            return None

    def _config_dist(self, a, b):
        """Bbox-normalized, wrap-aware distance between two FULL config
        vectors — the metric for finding/keeping a trajectory-replay position.
        Matching only the focused pair's two coordinates teleported the OTHER
        parts of a multi-pair mechanism (camera) on resume."""
        rot = self._rotate_mask()
        sc = self._part_scales()
        tot = 0.0
        for i in range(min(len(a), len(b))):
            d = a[i] - b[i]
            if i < len(rot) and rot[i]:
                d = (d + math.pi) % (2.0 * math.pi) - math.pi
            s = sc[i] if i < len(sc) else 1.0
            tot += (d * s) ** 2
        return math.sqrt(tot)

    def _nearest_row(self, cfg):
        """Raw sim row nearest the FULL current configuration — where a
        trajectory replay starts/resumes (every part consistent, no teleport)."""
        rows = self._play_rows
        if not rows or cfg is None:
            return 0
        best, bi = None, 0
        for k, r in enumerate(rows):
            d = self._config_dist(r, cfg)
            if best is None or d < best:
                best, bi = d, k
        return bi

    def _any_playable(self):
        """True if there is anything to play: a motion trajectory, or any pair
        with a contact branch the dot could ride."""
        if self.results is None:
            return False
        if self._nframes() >= 2:
            return True
        for pr in self.results.get("pairs", []):
            try:
                if len(cspace.snap_branches(pr)) >= 1:
                    return True
            except Exception:
                pass
        return False

    def _pair_scales(self, pr):
        """(1/x-extent, 1/y-extent) of a pair's bbox — the axis weights that
        make arc length uniform in SCREEN distance."""
        x0, x1, y0, y1 = pr["bbox"]
        return (1.0 / max(x1 - x0, 1e-12), 1.0 / max(y1 - y0, 1e-12))

    def _part_scales(self):
        """Per-part inverse DOF-range extents (from the pairs' bboxes; 1.0 for
        a part no pair covers) — the trajectory-resampling length weights."""
        ext = [1.0] * len(self.cache.containers)
        for p2 in self.results.get("pairs", []):
            x0, x1, y0, y1 = p2["bbox"]
            if 0 <= p2["ia"] < len(ext):
                ext[p2["ia"]] = max(x1 - x0, 1e-12)
            if 0 <= p2["ib"] < len(ext):
                ext[p2["ib"]] = max(y1 - y0, 1e-12)
        return [1.0 / e for e in ext]

    def _resume_on_current_path(self, pr):
        """STICKY resume: if the mechanism still sits where playback left it,
        keep the same path (and the same time cursor, in traj mode).
        Re-detecting the branch from scratch on every Play teleported the dot:
        the trajectory rides ALONG contact chains, so a paused dot often lies
        on BOTH — and a fresh nearest_branch could hop to the other one,
        resuming the motion somewhere else entirely (Brad).  Only a real drag
        off the path (or a recompute) triggers re-detection."""
        if self._play_mode == "chain":
            frames = self._play_frames
            if (not frames or pr is None or not pr.get("config")
                    or self._play_pair is None
                    or self._play_pair["index"] != pr["index"]):
                return False
            cx, cy = pr["config"]
            k = _nearest_index(frames, (cx, cy))
            sx, sy = self._pair_scales(pr)
            d = math.hypot((frames[k][0] - cx) * sx, (frames[k][1] - cy) * sy)
            if d <= cspace.ON_TRAJ_TOL:
                self._play_frame = float(k)
                return True
            return False
        if not self._play_times:
            return False
        live = self._live_configs()
        if live is None:
            return False
        at = _interp_rows(self._play_times, self._play_rows, self._play_t)
        if at and self._config_dist(at, live) <= cspace.ON_TRAJ_TOL:
            return True                    # keep _play_t: continue right here
        return False

    def _build_play_path(self):
        """Choose what Play animates.  First STICK to the path playback was
        already on (see _resume_on_current_path); else detect from the focused
        pair's snapped branch: a contact chain the dot rides -> that pair's
        resampled chain polyline; otherwise -> the whole-mechanism trajectory,
        replayed IN SIMULATED TIME over the raw sim rows (linear interpolation
        between rows — the original C++ viewer's replay; resampling the rows
        distorted the pacing and folded fast parts' large steps, Brad's camera/
        pawl reports).  Positions the play head at the current configuration.
        Returns True if playable."""
        pr = self._focused_pair()
        if self._resume_on_current_path(pr):
            return True
        if pr is not None and pr.get("config"):
            # nearest_branch (NOT active_branch): active_branch prefers the
            # trajectory whenever the dot is within ON_TRAJ_TOL of it, so a dot
            # snapped exactly onto a contact chain that runs near the trajectory
            # would still play the trajectory.  nearest_branch honors what the
            # user actually snapped to.
            try:
                bi, bdist = cspace.nearest_branch(pr, pr["config"])
            except Exception:
                bi, bdist = -1, None
            if (bi is not None and bi >= 1 and bdist is not None
                    and bdist <= cspace.ON_TRAJ_TOL):
                brs = cspace.snap_branches(pr)
                if 0 <= bi < len(brs):
                    raw = _orient_polyline(_polyline_of(brs[bi]),
                                           brs[bi].get("closed"))
                    pts = _resample_by_arclen(raw, _PLAY_SAMPLES,
                                              self._pair_scales(pr))
                    if len(pts) >= 2:
                        self._play_mode = "chain"
                        self._play_pair = pr
                        self._play_frames = pts
                        self._play_frame = float(_nearest_index(pts, pr["config"]))
                        return True
        # whole-mechanism trajectory: RAW rows + times, cursor at the row
        # nearest the full current configuration (all parts consistent)
        nf = self._nframes()
        if nf >= 2:
            self._play_mode = "traj"
            self._play_pair = None
            self._play_frames = None
            self._play_rows = [self._frame_configs(k) for k in range(nf)]
            self._play_times = [self._frame_time(k) for k in range(nf)]
            live = self._live_configs()
            self._play_t = self._play_times[self._nearest_row(live)]
            return True
        self._play_mode = "traj"
        self._play_pair = None
        self._play_frames = None
        self._play_rows = None
        self._play_times = None
        return False

    def _update_play_controls(self):
        on = self._any_playable() and not self.busy
        for name in ("play_btn", "stop_btn", "step_btn", "speed_slider",
                     "loop_chk"):
            w = getattr(self, name, None)
            if w is not None:
                w.setEnabled(on)
        if not on and self._playing:
            self._pause_play()

    def _reset_playback(self):
        """After a (re)compute: stop any playback, rewind, re-enable/disable."""
        self._halt_playback()
        self._play_mode = "traj"
        self._play_pair = None
        self._play_frames = None
        self._play_rows = None
        self._play_times = None
        self._play_t = 0.0
        self._play_frame = 0.0
        self._update_play_controls()

    def _halt_playback(self):
        """Stop the timer WITHOUT touching the document (teardown / close safe)."""
        self._playing = False
        if self._play_timer is not None:
            self._play_timer.stop()
        if getattr(self, "play_btn", None) is not None:
            self.play_btn.setText("▶ Play")

    def _ensure_play_timer(self):
        if self._play_timer is None:
            self._play_timer = QtCore.QTimer(self)
            self._play_timer.setInterval(33)              # ~30 fps
            self._play_timer.timeout.connect(self._on_play_tick)

    def _toggle_play(self):
        if self._playing:
            self._pause_play()
        else:
            self._start_play()

    def _start_play(self):
        if self.dragging or not self._build_play_path():
            if not self._playing:
                self.status.setText("nothing to play — snap the point to a "
                                    "branch, or add a motion program.")
            return
        self._ensure_play_timer()
        self._playing = True
        self.dragging = True          # suppress the Live observer, as a drag does
        self.play_btn.setText("⏸ Pause")
        self._play_timer.start()

    def _pause_play(self):
        self._playing = False
        if self._play_timer is not None:
            self._play_timer.stop()
        if getattr(self, "play_btn", None) is not None:
            self.play_btn.setText("▶ Play")
        self.dragging = False
        self.live_refresh()

    def _stop_play(self):
        """Pause and return to the start of the current branch."""
        self._pause_play()                # live_refresh -> current dot in pr.config
        self._build_play_path()           # re-detect the branch under the dot
        if self._play_mode == "traj" and self._play_times:
            self._play_t = self._play_times[0]
            self._apply_time(self._play_t)
        elif self._play_len() >= 1:
            self._play_frame = 0.0
            self._apply_frame(0)
        self.live_refresh()

    def _step_frame(self):
        if not self._build_play_path():
            return
        if self._playing:
            self._pause_play()
        sign = 1.0 if self.speed_slider.value() >= 0 else -1.0
        if self._play_mode == "traj" and self._play_times:
            span = self._play_times[-1] - self._play_times[0]
            self._advance_time(sign * span / 100.0)
        else:
            self._advance(sign)

    def _on_play_tick(self):
        if self.results is None or self.cache is None:
            self._halt_playback()
            return
        speed = self.speed_slider.value() / 3.0    # slider 3 -> 1x real time
        if speed == 0.0:
            return
        if self._play_mode == "traj":
            self._advance_time(0.033 * speed)      # simulated seconds per tick
        else:
            self._advance(speed)                   # chain keyframes per tick

    def _advance(self, delta):
        """CHAIN mode: move the play head by `delta` keyframes (signed),
        wrapping when Loop is on, else clamping + pausing at the ends."""
        n = self._play_len()
        if n < 2:
            return
        self._play_frame, pause = _wrap_frame(
            self._play_frame, delta, n - 1, self.loop_chk.isChecked())
        if pause:
            self._pause_play()
        self._apply_frame(int(round(self._play_frame)))

    def _advance_time(self, dt):
        """TRAJ mode: move the simulated-time cursor by `dt` (signed),
        wrapping when Loop is on, else clamping + pausing at the ends."""
        times = self._play_times
        if not times or times[-1] <= times[0]:
            return
        t0 = times[0]
        off, pause = _wrap_frame(self._play_t - t0, dt, times[-1] - t0,
                                 self.loop_chk.isChecked())
        self._play_t = t0 + off
        if pause:
            self._pause_play()
        self._apply_time(self._play_t)

    def _apply_frame(self, k):
        """CHAIN mode: drive the pair to keyframe k."""
        frames = self._play_frames
        n = len(frames or [])
        if n < 1 or self._play_pair is None:
            return
        k = max(0, min(k, n - 1))
        try:
            cx, cy = frames[k]
            cspace.set_pair_config(self.cache, self._play_pair, cx, cy)
        except Exception as e:
            FreeCAD.Console.PrintLog("HIPAIR c-space play: %s\n" % e)
            return
        self._sync_points_live()
        self.status.setText(
            "play: contact branch of %s ↔ %s — %d / %d   (%.3g, %.3g)"
            % (self._play_pair["name_a"], self._play_pair["name_b"],
               k, n - 1, cx, cy))

    def _apply_time(self, t):
        """TRAJ mode: drive EVERY part to the interpolated config at simulated
        time t — the C++ viewer's time-based replay."""
        if not self._play_times:
            return
        cfg = _interp_rows(self._play_times, self._play_rows, t)
        if not cfg:
            return
        try:
            cspace.set_all_configs(self.cache, cfg)
        except Exception as e:
            FreeCAD.Console.PrintLog("HIPAIR c-space play: %s\n" % e)
            return
        self._sync_points_live()
        self.status.setText("play: motion trajectory — t = %.3f / %.3f s"
                            % (t, self._play_times[-1]))

    def _sync_points_live(self):
        """Refresh every pair's dot from the live placements after a whole-
        mechanism write (the point-only path _drag_to uses)."""
        try:
            pts = cspace.live_point(self.doc, self.cache, check_signature=False)
        except Exception:
            pts = None
        if pts:
            for i, p2 in enumerate(self.results["pairs"]):
                if i < len(pts):
                    p2["config"], p2["apart"] = pts[i]
        for vw in self.views:
            if vw._result is not None:
                j = vw._result["index"]
                if pts and 0 <= j < len(pts):
                    vw.set_live_point(j, pts[j])
                else:
                    vw.update()
        if self.view._result is not None:
            j = self.view._result["index"]
            if pts and 0 <= j < len(pts):
                self.view.set_live_point(j, pts[j])
            else:
                self.view.update()

    def _on_live(self, on):
        self.live = on
        if on and self.results is not None and self._observer is None:
            self._observer = cspace_live.attach(self.doc, self)
        # Live OFF does NOT uninstall the observer: it also drives the dock's
        # show/hide on document activation (#42).  The observer's point-refresh
        # path (_kick) self-guards on panel.live, so no live updates fire.

    def _on_snap(self, on):
        self.snap = bool(on)
        self.view._snap = self.snap
        for vw in self.views:
            vw._snap = self.snap
        if on:
            self._snap_all()

    def _snap_all(self):
        """Snap every pair's config point onto its nearest branch (trajectory or
        contact curve) if it's off it — when Snap is toggled on (#23).  Uses each
        pair's grid cell for the snap geometry (the cell holds that pair's
        trajectory + contact loops); the single view falls in only when there
        is no cell yet."""
        if (self.busy or self.dragging or self.doc is None
                or self.results is None or self.cache is None
                or not self.results["pairs"]):
            return
        moved = False
        try:
            self.doc.openTransaction("Snap c-space configs")
            for pr in self.results["pairs"]:
                vw = self._cell_for_pair(pr["index"])
                if vw is None and (self.view._result is not None
                                   and self.view._result["index"] == pr["index"]):
                    vw = self.view                 # single-view-only fallback
                if vw is None:
                    continue
                cx, cy = pr["config"]
                sx, sy = vw._snap_to_traj(cx, cy)
                if abs(sx - cx) < 1e-9 and abs(sy - cy) < 1e-9:
                    continue
                # clamp to the pair bbox — a trajectory endpoint on a ±π seam
                # the wrap test (#2) didn't split could hand set_pair_config a
                # value just past the extent; mirror _drag_to's clamp.
                x0, x1, y0, y1 = pr["bbox"]
                sx = min(max(sx, x0), x1)
                sy = min(max(sy, y0), y1)
                cspace.set_pair_config(self.cache, pr, sx, sy)
                moved = True
            self.doc.commitTransaction()
        except Exception as e:
            FreeCAD.Console.PrintLog("HIPAIR c-space snap: %s\n" % e)
            return
        if moved:
            self.live_refresh()

    def _reset_all(self):
        """Reset zoom on the visible view(s): the single view and every grid
        cell (Reset is global; double-click resets one)."""
        self.view.reset_zoom()
        for vw in self.views:
            vw.reset_zoom()

    def teardown(self):
        """Uninstall the observer + drop cached results/FreeCAD refs (document
        close / before reattaching to a different document)."""
        self._halt_playback()
        if self._observer is not None:
            self._observer.uninstall()
            self._observer = None
        self.results = None
        self.cache = None
        self._build_grid([])
        self.view.set_result(None)
        self.pair_combo.blockSignals(True)
        self.pair_combo.clear()
        self.pair_combo.blockSignals(False)

    def _on_doc_closed(self):
        """The watched document closed: clear the panel so it doesn't refresh a
        stale doc.  Called by the observer's slotDeletedDocument."""
        self._halt_playback()
        self._observer = None            # the observer is uninstalling itself
        self.results = None
        self.cache = None
        self.doc = None
        self._build_grid([])
        self.view.set_result(None)
        self.pair_combo.blockSignals(True)
        self.pair_combo.clear()
        self.pair_combo.blockSignals(False)
        self.status.setText("document closed — open a hipair assembly and "
                            "press Show C-Space.")
        try:
            wd = self.parent()
            if wd is not None:
                wd.setWindowTitle("HIPAIR c-space")    # no document named (#42)
        except Exception:
            pass


# ── dock singleton ───────────────────────────────────────────────────────────

_DOCK_NAME = "HipairCSpaceDock"


def show_cspace_dock(doc, results=None):
    """Find or create the singleton c-space dock for `doc`; if `results` (a
    compute_document output) is given, populate it directly, else let the panel
    refresh itself."""
    if not FreeCAD.GuiUp or QtGui is None:
        FreeCAD.Console.PrintMessage(
            "HIPAIR c-space: headless — no dock. Run compute_document() "
            "directly for the data.\n")
        return None
    import FreeCADGui
    mw = FreeCADGui.getMainWindow()
    dock = mw.findChild(QtGui.QDockWidget, _DOCK_NAME)
    if dock is None:
        dock = QtGui.QDockWidget("HIPAIR c-space", mw)
        dock.setObjectName(_DOCK_NAME)
        try:
            area = _enum(QtCore.Qt, "DockWidgetArea", "RightDockWidgetArea") or 2
        except Exception:
            area = 2
        mw.addDockWidget(area, dock)
    panel = dock.findChild(CSpacePanel, "HipairCSpacePanel")
    if panel is None:
        panel = CSpacePanel(doc)
        panel.setObjectName("HipairCSpacePanel")
        dock.setWidget(panel)
    else:
        # Reusing the singleton panel for a (possibly different) document: tear
        # the previous observer down first so we never accumulate observers
        # across documents (a leaked observer storm froze FreeCAD on camera.hip),
        # and drop any stale refs to the old document's objects.
        if panel._observer is not None or panel.doc is not doc:
            panel.teardown()
        panel.doc = doc
    # Name the document in the dock title: with several assembly documents
    # open, an unlabeled singleton dock reads as if it belonged to whichever
    # document is active (#42).
    try:
        dock.setWindowTitle("HIPAIR c-space — %s" % (doc.Label or doc.Name))
    except Exception:
        pass
    # Pop the dock up IMMEDIATELY — before the (possibly slow) compute below —
    # so the user gets an instant response: the panel appears showing "Loading…"
    # rather than the UI freezing with no window (#20).
    dock.show()
    dock.raise_()
    if results is not None:
        panel.results = results
        panel.cache = results.get("cache")
        panel._build_grid(results["pairs"])
        panel.pair_combo.blockSignals(True)
        panel.pair_combo.clear()
        panel.pair_combo.addItem("All pairs (grid)", -1)
        for pr in results["pairs"]:
            panel.pair_combo.addItem("%s  <->  %s" % (pr["name_a"], pr["name_b"]),
                                      pr["index"])
        panel.pair_combo.blockSignals(False)
        panel._show_current()
        # attached regardless of the Live checkbox — see refresh() (#42)
        if panel._observer is None:
            panel._observer = cspace_live.attach(doc, panel)
    else:
        panel.refresh()             # pops the loading view, then the grid
    return panel