# hipair configuration-space input — exported from FreeCAD
# document 'rt_3arc' by the hipair importer addon (round-trip test,
# importer issue #3 / hipair issue #36).
#
# How FreeCAD maps to hipair:
#   App::Part container   -> one hipair part (Placement = its config c0)
#   Sketcher sketch       -> one slice's boundary curves (z = slice lb)
#   Part::Extrusion       -> the slice's lb..ub extent
#   sketch line/arc/circle-> hipair line/arc features (exact, closed form)
#   'hipair' properties   -> everything geometry can't express: contact
#                            pairs, motion code, in flags, raw colors ...
# '#' comments are understood by the js_v2 and importer parsers
# (NOT by the original C++ parser — strip them for that).

# header: type version nparts npairs nlinkages nfpairs
1 1 2 1 0 0

# ── part 0: FreeCAD container '3-arc-cam' (object __arc_cam) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
3-arc-cam 1 255 255 0 5 3.0 0.0 0.0 -1.5707963267948966 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion '__arc_cam_slice0' (sketch '__arc_cam_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch '__arc_cam_slice0_sketch' edges 0..2
1        # 1 segment group (offsets were expanded on import)
3        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 -8.881784197001252e-16 5.000000000000002 -4.330127018922196 -2.4999999999999987 1 4.330127018922194 -2.5 8.660254037844387 2.0943951023931957 3.141592653589793
# arc: CCW t -> h about o, radius r, in=1
0 1 -4.330127018922194 -2.5 4.330127018922193 -2.5 1 8.881784197001252e-16 5.0 8.660254037844387 -2.0943951023931957 -1.0471975511965979
# arc: CCW t -> h about o, radius r, in=1
0 1 4.3301270189221945 -2.500000000000001 -8.881784197001252e-16 5.000000000000002 1 -4.3301270189221945 -2.4999999999999982 8.660254037844387 -3.0767402982137013e-16 1.0471975511965976
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch '__arc_cam_slice0_sketch' edges 3..3
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.5555555555555556 0.0 0.5555555555555556 0.0 0 0.0 0.0 0.5555555555555556 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container '3-arc-follower' (object __arc_follower) ──
# name nslices  r g b a   p0..p6
#   motion p0=2.0 (translation along axis (0.0, 1.0)), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
3-arc-follower 1 0 255 255 10 2.0 0.0 0.0 0.0 -10.0 10.0 0.0
# slice 0 <- Part::Extrusion '__arc_follower_slice0' (sketch '__arc_follower_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch '__arc_follower_slice0_sketch' edges 0..3
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 7.570190529500877 5.380127019667252 -7.570190529500877 5.380127019667252 1
# line: t -> h, in=1
0 0 -7.570190529500877 5.380127019667252 -7.570190529500877 -5.380127019667252 1
# line: t -> h, in=1
0 0 -7.570190529500877 -5.380127019667252 7.570190529500877 -5.380127019667252 1
# line: t -> h, in=1
0 0 7.570190529500877 -5.380127019667252 7.570190529500877 5.380127019667252 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch '__arc_follower_slice0_sketch' edges 4..7
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=0
0 0 6.570190529500877 4.380127019667252 -6.570190529500877 4.380127019667252 0
# line: t -> h, in=0
0 0 -6.570190529500877 4.380127019667252 -6.570190529500877 -4.380127019667252 0
# line: t -> h, in=0
0 0 -6.570190529500877 -4.380127019667252 6.570190529500877 -4.380127019667252 0
# line: t -> h, in=0
0 0 6.570190529500877 -4.380127019667252 6.570190529500877 4.380127019667252 0
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: '3-arc-cam' <-> '3-arc-follower'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.4 1 0 1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.54 0.0
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-9.0 9.0 -9.0 9.0
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
