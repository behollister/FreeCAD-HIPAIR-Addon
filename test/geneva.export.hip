# hipair configuration-space input — exported from FreeCAD
# document 'rt_geneva' by the FreeCAD-HIPAIR-Addon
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

# ── part 0: FreeCAD container 'geneva-driver' (object geneva_driver) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
geneva-driver 3 255 0 0 102 3.0 8.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'geneva_driver_slice0' (sketch 'geneva_driver_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'geneva_driver_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -5.200000107288361 0.0 -5.200000107288361 0.0 1 -5.650000095367432 0.0 0.44999998807907104 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion 'geneva_driver_slice1' (sketch 'geneva_driver_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'geneva_driver_slice1_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 -2.8199767466018537 -2.2377958937265316 -3.6033036414089987 -2.859405880673164 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -3.6033036414089987 -2.859405880673164 -3.603303641409 2.859405880673165 1 0.0 0.0 4.599999904632568 -2.4707963029530386 2.4707963029530386
# line: t -> h, in=1
0 0 -3.603303641409 2.859405880673165 -2.8199767466018537 2.2377958937265316 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -2.8199767466018537 -2.2377958937265316 -2.8199767466018537 2.237795893726531 0 0.0 0.0 3.5999999046325684 -2.4707963029530386 2.4707963029530386
1 0.0    # 1 offset, 0.0 (no replication)
# slice 2 <- Part::Extrusion 'geneva_driver_slice2' (sketch 'geneva_driver_slice2_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'geneva_driver_slice2_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.25 0.0 0.25 0.0 1 0.0 0.0 0.25 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'geneva-cam' (object geneva_cam) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
geneva-cam 1 0 255 0 101 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'geneva_cam_slice0' (sketch 'geneva_cam_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'geneva_cam_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]
1        # 1 segment group (offsets were expanded on import)
24        # segments in this boundary
# line: t -> h, in=1
0 0 6.0 -0.5 1.9999998807907104 -0.4999999701976776 1
# arc: CCW t -> h about o, radius r, in=0
0 1 1.9999998807907104 0.4999999701976776 1.9999998807907104 -0.4999999701976776 0 2.0 0.0 0.5 1.5707965652134899 -1.5707965652134899
# line: t -> h, in=1
0 0 1.9999998807907104 0.4999999701976776 6.0 0.5 1
# line: t -> h, in=1
0 0 6.0 0.5 5.958477020263672 0.9982729554176331 1
# arc: CCW t -> h about o, radius r, in=0
0 1 0.9982729227985425 5.958477245596342 5.958477020263673 0.9982729554176331 0 5.656854249492381 5.65685424949238 4.66833550735155 3.076937222295613 -1.5061409432167219
# line: t -> h, in=1
0 0 0.9982729227985425 5.958477245596342 0.5000000306021473 5.999999960581349 1
# line: t -> h, in=1
0 0 0.5000000306021473 5.999999960581349 0.4999999701976777 1.9999998807907104 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -0.4999999701976775 1.9999998807907104 0.4999999701976777 1.9999998807907104 0 1.2246467991473532e-16 2.0 0.5 -3.1415924151712 -2.3841859331241356e-07
# line: t -> h, in=1
0 0 -0.4999999701976775 1.9999998807907104 -0.4999999999999996 6.0 1
# line: t -> h, in=1
0 0 -0.4999999999999996 6.0 -0.9982729554176327 5.958477020263672 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -5.958477245596342 0.9982729227985416 -0.9982729554176331 5.958477020263672 0 -5.65685424949238 5.656854249492381 4.66833550735155 -1.6354517580890766 0.06465538357817448
# line: t -> h, in=1
0 0 -5.958477245596342 0.9982729227985428 -5.999999960581349 0.5000000306021476 1
# line: t -> h, in=1
0 0 -5.999999960581349 0.5000000306021476 -1.9999998807907104 0.49999997019767783 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -1.9999998807907104 -0.49999997019767733 -1.9999998807907104 0.4999999701976779 0 -2.0 2.4492935982947064e-16 0.5 -1.5707960883763032 1.5707960883763032
# line: t -> h, in=1
0 0 -1.9999998807907104 -0.4999999701976774 -6.0 -0.4999999999999993 1
# line: t -> h, in=1
0 0 -6.0 -0.4999999999999993 -5.958477020263672 -0.9982729554176323 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -0.9982729227985434 -5.958477245596342 -5.958477020263672 -0.9982729554176322 0 -5.6568542494923815 -5.656854249492379 4.66833550735155 -0.06465543129418018 1.6354517103730708
# line: t -> h, in=1
0 0 -0.9982729227985433 -5.958477245596342 -0.500000030602148 -5.999999960581349 1
# line: t -> h, in=1
0 0 -0.500000030602148 -5.999999960581349 -0.499999970197678 -1.9999998807907104 1
# arc: CCW t -> h about o, radius r, in=0
0 1 0.4999999701976772 -1.9999998807907104 -0.499999970197678 -1.9999998807907104 0 -3.6739403974420594e-16 -2.0 0.5 2.3841859331241356e-07 3.1415924151712
# line: t -> h, in=1
0 0 0.4999999701976772 -1.9999998807907104 0.4999999999999989 -6.0 1
# line: t -> h, in=1
0 0 0.4999999999999989 -6.0 0.998272955417632 -5.958477020263672 1
# arc: CCW t -> h about o, radius r, in=0
0 1 5.958477245596342 -0.9982729227985434 0.9982729554176313 -5.958477020263671 0 5.656854249492379 -5.6568542494923815 4.66833550735155 1.5061408955007165 -3.0769372700116193
# line: t -> h, in=1
0 0 5.958477245596342 -0.9982729227985436 6.0 -0.5 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'geneva_cam_slice0_sketch' edges [24]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.75 0.0 0.75 0.0 0 0.0 0.0 0.75 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'geneva-driver' <-> 'geneva-cam'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.3 1 0 1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.017 1.55
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-6.5 14.5 -10.5 10.5
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
