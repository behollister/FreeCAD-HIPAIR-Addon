# -*- coding: utf-8 -*-
# Headless check for c-space trajectory playback (#27).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort xhigh).
#
#   freecadcmd tools/play_motion_check.py
#
# The Play controls are GUI (a QTimer over the panel), so this exercises the two
# pieces that carry the behavior: the pure play-head wrap/loop math
# (cspace_panel._wrap_frame) and the frame -> whole-mechanism drive path — the
# simulated rows in compute_document's results["traj"] fed through
# cspace.set_all_configs, the same writer playback ticks call.  Distinct configs
# at distinct frames = the mechanism actually animates.

import os
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD
import Part

from hipair.importer import seed, seed_dialog
from hipair.cspace import cspace, cspace_panel

FAILS = []


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def check(cond, msg):
    _log(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def _square(sketch, lo, hi):
    x0, y0 = lo
    x1, y1 = hi
    V = lambda x, y: FreeCAD.Vector(x, y, 0.0)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        sketch.addGeometry(
            Part.LineSegment(V(*corners[i]), V(*corners[(i + 1) % 4])), False)


def main():
    W = cspace_panel._wrap_frame

    # ---- 1) pure wrap/loop math ---------------------------------------------
    # loop on: wraps in either direction, never pauses
    check(W(0.0, 1.0, 4, True) == (1.0, False), "wrap: plain forward step")
    f, p = W(3.5, 1.0, 4, True)
    check(abs(f - 0.5) < 1e-9 and not p, "wrap: forward past end wraps (loop)")
    f, p = W(0.5, -1.0, 4, True)
    check(abs(f - 3.5) < 1e-9 and not p, "wrap: backward past start wraps (loop)")
    # loop off: clamps to the hit end and asks to pause
    check(W(3.5, 1.0, 4, False) == (4.0, True), "no-loop: clamps + pauses at end")
    check(W(0.5, -1.0, 4, False) == (0.0, True), "no-loop: clamps + pauses at start")
    check(W(0.0, 0.0, 0, True) == (0.0, True), "degenerate single frame pauses")

    # ---- 2) a real motion -> trajectory -> playback drive -------------------
    doc = FreeCAD.newDocument("play_test")
    seed.new_assembly(doc)
    _, s0 = seed.add_part(doc, "A", motion="rotate", origin=(0.0, 0.0),
                          axis=(1.0, 0.0), height=1.0)
    _square(seed._sketch_of(s0), (-1.0, -1.0), (1.0, 1.0))
    _, s1 = seed.add_part(doc, "B", motion="translate", origin=(2.5, 0.0),
                          axis=(1.0, 0.0), height=1.0)
    _square(seed._sketch_of(s1), (-1.0, -1.0), (1.0, 1.0))
    seed.set_bbox(doc, (-5.0, 5.0, -5.0, 5.0))
    for sk in (seed._sketch_of(s0), seed._sketch_of(s1)):
        sk.recompute()
    doc.recompute()
    seed.add_pair(doc, 0, 1, acc=0.01)
    seed.set_motions(doc, seed_dialog.build_single_span(3.0, [(0, 1.0), (1, 0.5)]))

    results = cspace.compute_document(doc)
    cache = results["cache"]
    nparts = len(cache.containers)
    stride = nparts + 1
    # playback replays the PURE FORWARD sim (the C++ viewer's animation), not
    # the #41 jam-to-jam stitch whose backward half is a different physical
    # path for non-reversible mechanisms (camera's pawl, Brad)
    traj = results["traj_forward"]
    nframes = len(traj) // stride
    check(nframes >= 2, "compute_document produced a multi-frame trajectory "
                        "(%d frames)" % nframes)
    check(abs(traj[0]) < 1e-12 and traj[1:stride] == list(results["c0"]),
          "traj_forward starts at t=0 at the file's c0 (the C++ animation)")
    st = results["traj"]
    check(len(st) >= len(traj) and st[len(st) - len(traj):] == traj,
          "the #41 stitched trajectory ends with the forward pass "
          "(backward prefix only prepended)")

    def frame_cfg(k):
        return list(traj[k * stride + 1:k * stride + stride])

    check(frame_cfg(0) != frame_cfg(nframes - 1),
          "start and end frames are distinct configurations")

    # drive the mechanism to frame 0 vs the last frame -> the pair's config moves
    cspace.set_all_configs(cache, frame_cfg(0))
    p0 = cspace.live_point(doc, cache, check_signature=False)[0][0]
    cspace.set_all_configs(cache, frame_cfg(nframes - 1))
    p1 = cspace.live_point(doc, cache, check_signature=False)[0][0]
    moved = abs(p0[0] - p1[0]) > 1e-6 or abs(p0[1] - p1[1]) > 1e-6
    check(moved, "set_all_configs drives the pair's config point between frames "
                 "(%.3g,%.3g)->(%.3g,%.3g)" % (p0[0], p0[1], p1[0], p1[1]))

    # ---- 3) contact-branch playback: helpers + drive a pair along a chain ----
    import math
    br_open = {"segments": [[(0.0, 0.0), (2.0, 0.0), (2.0, 2.0)]], "closed": False}
    check(cspace_panel._polyline_of(br_open)
          == [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0)],
          "_polyline_of flattens a branch's segments")
    br_closed = {"segments": [[(0.0, 0.0), (2.0, 0.0), (2.0, 2.0)]], "closed": True}
    check(cspace_panel._polyline_of(br_closed)[-1] == (0.0, 0.0),
          "_polyline_of closes a closed branch (wrap point)")
    rs = cspace_panel._resample_by_arclen(cspace_panel._polyline_of(br_open), 5)
    check(len(rs) == 5 and rs[0] == (0.0, 0.0)
          and abs(rs[-1][0] - 2.0) < 1e-9 and abs(rs[-1][1] - 2.0) < 1e-9,
          "_resample_by_arclen keeps endpoints and the requested count")
    check(abs(rs[2][0] - 2.0) < 1e-9 and abs(rs[2][1] - 0.0) < 1e-9,
          "_resample_by_arclen spaces points uniformly by arc length (mid = corner)")
    check(cspace_panel._nearest_index([(0, 0), (1, 0), (2, 0)], (1.6, 0.1)) == 2,
          "_nearest_index finds the closest point (chain replay resume)")

    # deterministic branch direction (3arc: the same slider sign played one
    # branch forward and the next backward — vertex order is arbitrary)
    fwd = [(0.0, 0.0), (1.0, 0.5), (2.0, 0.0)]
    check(cspace_panel._orient_polyline(fwd, False) == fwd,
          "_orient_polyline keeps an open chain already running toward +x")
    check(cspace_panel._orient_polyline(fwd[::-1], False) == fwd,
          "_orient_polyline reverses an open chain stored toward -x")
    vert = [(1.0, 2.0), (1.0, 0.0)]
    check(cspace_panel._orient_polyline(vert, False) == vert[::-1],
          "_orient_polyline orients a vertical chain toward +y")
    ccw = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)]
    check(cspace_panel._orient_polyline(ccw, True) == ccw,
          "_orient_polyline keeps a counterclockwise closed loop")
    got = cspace_panel._orient_polyline(ccw[::-1], True)
    check(got == ccw and got[0] == got[-1],
          "_orient_polyline reverses a clockwise loop (closure preserved)")

    def near(a, b):
        d = abs(a - b)
        return d < 1e-4 or abs(d - 2.0 * math.pi) < 1e-4

    pr0 = results["pairs"][0]
    chains = cspace.snap_branches(pr0)[1:]     # branch 0 is the trajectory
    check(len(chains) >= 1,
          "the pair has a contact branch to play (%d)" % len(chains))
    if chains:
        cpts = cspace_panel._resample_by_arclen(
            cspace_panel._polyline_of(chains[0]), 50)
        tgt = cpts[len(cpts) // 2]
        cspace.set_pair_config(cache, pr0, tgt[0], tgt[1])
        got = cspace.live_point(doc, cache, check_signature=False)[0][0]
        check(near(got[0], tgt[0]) and near(got[1], tgt[1]),
              "playing a contact branch drives the pair onto the chain point "
              "(%.3g,%.3g)->(%.3g,%.3g)" % (tgt[0], tgt[1], got[0], got[1]))
        # the fix: nearest_branch picks the snapped chain even where
        # active_branch (trajectory-preferring) would not
        nb = cspace.nearest_branch(pr0, tgt)
        check(nb[0] >= 1,
              "nearest_branch selects the contact chain the dot is on "
              "(branch %d, active_branch=%d)"
              % (nb[0], cspace.active_branch(pr0, tgt)[0]))

    # ---- 4) time-based trajectory replay (the C++ viewer's) -----------------
    I = cspace_panel._interp_rows
    check(I([0.0, 1.0], [[0.0, 0.0], [2.0, 4.0]], 0.5) == [1.0, 2.0],
          "_interp_rows: plain linear midpoint between raw rows")
    # a part legitimately advancing >π between rows (10 rad/s) interpolates
    # STRAIGHT — the arc-length resampler folded this the 'short way',
    # corrupting the motion (Brad's pawl / camera reports)
    check(abs(I([0.0, 1.0], [[0.0], [3.5]], 0.5)[0] - 1.75) < 1e-12,
          "_interp_rows: a >π step interpolates straight, never folded")
    # a ±π seam appears as a DUPLICATE-TIME row pair: interpolation stays on
    # one side and lands on the post-wrap row at the seam time
    ts = [0.0, 1.0, 1.0, 2.0]
    rs4 = [[3.0], [3.14], [-3.14], [-3.0]]
    check(abs(I(ts, rs4, 0.5)[0] - 3.07) < 1e-9
          and abs(I(ts, rs4, 1.0)[0] + 3.14) < 1e-9
          and abs(I(ts, rs4, 1.5)[0] + 3.07) < 1e-9,
          "_interp_rows: seam duplicate-time pair — one side, post-wrap at t")
    check(I(ts, rs4, -5.0) == [3.0] and I(ts, rs4, 9.0) == [-3.0],
          "_interp_rows clamps to the end rows outside the time range")

    # ---- 5) SCREEN-uniform chain speed: axis weights in the length metric ---
    # x leg 10 long, y leg 1 long; weights 0.1/1.0 make them EQUAL on screen,
    # so the resampled midpoint is the corner (raw-unit midpoint would be
    # (5.5, 0) — the visual stall Brad saw on stretched axes)
    sc = cspace_panel._resample_by_arclen([(0, 0), (10, 0), (10, 1)], 3,
                                          (0.1, 1.0))
    check(abs(sc[1][0] - 10) < 1e-9 and abs(sc[1][1]) < 1e-9,
          "chain resampling weights axes (screen-uniform): midpoint = corner")

    # ---- 6) STICKY resume: replay continues from the paused position --------
    # a fake panel borrowing the REAL path-building methods (no QWidget)
    class _FakePanel(object):
        pass
    for _name in ("_build_play_path", "_focused_pair",
                  "_resume_on_current_path", "_pair_scales", "_part_scales",
                  "_rotate_mask", "_nframes", "_frame_configs", "_frame_time",
                  "_play_traj", "_live_configs", "_config_dist", "_nearest_row",
                  "_play_len"):
        setattr(_FakePanel, _name, getattr(cspace_panel.CSpacePanel, _name))
    fp = _FakePanel()
    fp.results = results
    fp.cache = cache
    fp._active_pair_index = 0
    fp.view = _FakePanel()
    fp.view._result = None
    fp._play_frames = None
    fp._play_rows = None
    fp._play_times = None
    fp._play_t = 0.0
    fp._play_mode = "traj"
    fp._play_pair = None
    fp._play_frame = 0.0

    pr0 = results["pairs"][0]
    old_cfg = tuple(pr0["config"])
    # park the mechanism exactly on raw sim row 7, then build: the cursor must
    # land on that row's TIME (full-config nearest row — matching only the
    # focused pair's coords teleported the other parts of camera-sized files)
    krow = 7
    cspace.set_all_configs(cache, frame_cfg(krow))
    cspace.live_point(doc, cache, check_signature=False)
    check(fp._build_play_path() and fp._play_mode == "traj",
          "fresh build picks the motion trajectory (raw rows)")
    t_row = fp._play_times[krow]
    check(abs(fp._play_t - t_row) < 1e-9,
          "the time cursor starts at the row the mechanism is parked on "
          "(t=%.4g)" % fp._play_t)
    rows0 = fp._play_rows

    # paused mid-interval: drive to the interpolated config at t*, rebuild —
    # the cursor must stay EXACTLY at t* (no jump back)
    t_mid = 0.5 * (fp._play_times[krow] + fp._play_times[krow + 1])
    fp._play_t = t_mid
    cspace.set_all_configs(
        cache, cspace_panel._interp_rows(fp._play_times, rows0, t_mid))
    cspace.live_point(doc, cache, check_signature=False)
    check(fp._build_play_path() and fp._play_rows is rows0
          and fp._play_t == t_mid,
          "replay STICKS to the trajectory at the exact paused time (t=%.4g)"
          % t_mid)

    # paused on a snapped chain -> replay sticks to THAT chain
    ch = cspace.snap_branches(pr0)[1]
    raw2 = cspace_panel._orient_polyline(
        cspace_panel._polyline_of(ch), ch.get("closed"))
    x0, x1b, y0, y1b = pr0["bbox"]
    cpts = cspace_panel._resample_by_arclen(
        raw2, 200, (1.0 / (x1b - x0), 1.0 / (y1b - y0)))
    fp._play_mode = "chain"
    fp._play_pair = pr0
    fp._play_frames = cpts
    kk = 130
    pr0["config"] = tuple(cpts[kk])
    ok = fp._build_play_path()
    check(ok and fp._play_mode == "chain" and fp._play_frames is cpts
          and abs(fp._play_frame - kk) <= 1,
          "replay STICKS to the snapped chain at the paused frame "
          "(k=%d -> %g)" % (kk, fp._play_frame))

    # dragging the dot OFF the chain re-detects (back to the trajectory here:
    # the live mechanism still sits at t_mid on the trajectory)
    pr0["config"] = old_cfg
    ok = fp._build_play_path()
    check(ok and fp._play_mode == "traj",
          "a dot dragged off the chain re-detects the branch (trajectory)")

    _log("\n%s — %d failure(s)" % ("OK" if not FAILS else "FAILURES", len(FAILS)))
    return 1 if FAILS else 0


sys.exit(main())
