# hipair configuration-space input — exported from FreeCAD
# document 'rt_6arc' by the FreeCAD-HIPAIR-Addon
# (validated round-trip export).
#
# How FreeCAD maps to hipair:
#   App::Part container   -> one hipair part (Placement = its config c0)
#   Sketcher sketch       -> one slice's boundary curves (z = slice lb)
#   Part::Extrusion       -> the slice's lb..ub extent
#   sketch line/arc/circle-> hipair line/arc features (exact, closed form)
#   other sketch curves   -> line-segment SAMPLED at chordal-deflection tol=0.05
#                            (Bezier/BSpline/...; the c-space is EXACT for the emitted polyline)
#   'hipair' properties   -> everything geometry can't express: contact
#                            pairs, motion code, in flags, raw colors ...
# '#' comments are understood by this add-on's reader
# (NOT by the original C++ parser — strip them for that).

# header: type version nparts npairs nlinkages nfpairs
1 1 2 1 0 0

# ── part 0: FreeCAD container 'arc-cam' (object arc_cam) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
arc-cam 1 255 0 0 5 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'arc_cam_slice0' (sketch 'arc_cam_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'arc_cam_slice0_sketch' edges [0, 1, 2, 3, 4, 5]
1        # 1 segment group (offsets were expanded on import)
6        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 3.0 -0.9999999999999999 3.0 1.0 1 3.0 0.0 1.0 -1.5707963267948966 1.5707963267948966
# arc: CCW t -> h about o, radius r, in=0
0 1 -0.6339745962155616 3.098076211353316 3.0 0.9999999999999991 0 2.885810121680706 4.998369751747508 4.0 -2.6465452264922185 -1.5422449782941725
# arc: CCW t -> h about o, radius r, in=1
0 1 -0.6339745962155607 3.0980762113533165 -2.366025403784438 2.0980762113533165 1 -1.4999999999999993 2.598076211353316 1.0 0.5235987755982993 -2.617993877991495
# arc: CCW t -> h about o, radius r, in=0
0 1 -2.36602540378444 -2.098076211353315 -2.366025403784438 2.0980762113533156 0 -5.771620243361413 4.440892098500626e-16 4.0 -0.5521501240990231 0.5521501240990226
# arc: CCW t -> h about o, radius r, in=1
0 1 -2.36602540378444 -2.098076211353315 -0.6339745962155633 -3.098076211353316 1 -1.5000000000000013 -2.598076211353315 1.0 2.6179938779914944 -0.5235987755982999
# arc: CCW t -> h about o, radius r, in=0
0 1 3.0 -1.0000000000000004 -0.6339745962155625 -3.0980762113533156 0 2.885810121680704 -4.998369751747509 4.0 1.5422449782941718 2.646545226492218
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'arc_cam_slice0_sketch' edges [6]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.5 0.0 0.5 0.0 0 0.0 0.0 0.5 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'arc-follower' (object arc_follower) ──
# name nslices  r g b a   p0..p6
#   motion p0=1.0 (translation along axis (1.0, 0.0)), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
arc-follower 2 0 255 0 10 1.0 0.0 0.0 0.0 -10.0 10.0 0.0
# slice 0 <- Part::Extrusion 'arc_follower_slice0' (sketch 'arc_follower_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'arc_follower_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -3.0 0.0 -3.0 0.0 1 -3.5 0.0 0.5 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion 'arc_follower_slice1' (sketch 'arc_follower_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'arc_follower_slice1_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 3.8000001907348633 0.0 3.8000001907348633 0.0 1 3.3000001907348633 0.0 0.5 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'arc-cam' <-> 'arc-follower'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.4 1 0 1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.6 0.0
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-5.5 5.5 -5.5 5.0
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
