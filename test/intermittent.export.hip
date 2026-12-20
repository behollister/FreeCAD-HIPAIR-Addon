# hipair configuration-space input — exported from FreeCAD
# document 'rt_intermittent' by the FreeCAD-HIPAIR-Addon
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

# ── part 0: FreeCAD container '3098-driver' (object _3098_driver) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
3098-driver 2 255 0 0 70 3.0 -1.0 0.0 0.14 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion '_3098_driver_slice0' (sketch '_3098_driver_slice0_sketch'): z -1.0 .. 0.0
# nboundaries lb ub
2 -1.0 0.0
#   boundary 0 (outer boundary): sketch '_3098_driver_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 8.911943965913734 -1.2558880317981285 8.911943965913734 -1.2558880317981285 1 0.0 0.0 9.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch '_3098_driver_slice0_sketch' edges [1]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.3960864043872021 -0.05581724668943638 0.3960864043872021 -0.05581724668943638 1 0.0 0.0 0.4000000059604645 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion '_3098_driver_slice1' (sketch '_3098_driver_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch '_3098_driver_slice1_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 -4.170178656816903 -0.9271515357420097 -4.1004070994947845 -0.43204353763569114 1
# line: t -> h, in=1
0 0 -4.1004070994947845 -0.43204353763569114 -6.080839091920059 -0.15295730834721816 1
# line: t -> h, in=1
0 0 -6.080839091920059 -0.15295730834721816 -6.150610649242178 -0.6480653064535367 1
# line: t -> h, in=1
0 0 -6.150610649242178 -0.6480653064535367 -4.170178656816903 -0.9271515357420097 1
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container '3098-cam' (object _3098_cam) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
3098-cam 3 0 255 0 75 3.0 0.0 0.0 -0.10000000149011612 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion '_3098_cam_slice0' (sketch '_3098_cam_slice0_sketch'): z 1.0 .. 2.0
# nboundaries lb ub
2 1.0 2.0
#   boundary 0 (outer boundary): sketch '_3098_cam_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 10.199999809265137 0.0 10.199999809265137 0.0 1 0.0 0.0 10.199999809265137 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch '_3098_cam_slice0_sketch' edges [1]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.37142854928970337 0.0 0.37142854928970337 0.0 0 0.0 0.0 0.37142854928970337 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion '_3098_cam_slice1' (sketch '_3098_cam_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch '_3098_cam_slice1_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 -5.199999809265137 -1.0 -5.199999809265137 1.0 1
# line: t -> h, in=1
0 0 -5.199999809265137 1.0 -7.199999809265137 1.0 1
# line: t -> h, in=1
0 0 -7.199999809265137 1.0 -7.199999809265137 -1.0 1
# line: t -> h, in=1
0 0 -7.199999809265137 -1.0 -5.199999809265137 -1.0 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 2 <- Part::Extrusion '_3098_cam_slice2' (sketch '_3098_cam_slice2_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch '_3098_cam_slice2_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 7.199999809265137 -1.0 7.199999809265137 1.0 1
# line: t -> h, in=1
0 0 7.199999809265137 1.0 5.199999809265137 1.0 1
# line: t -> h, in=1
0 0 5.199999809265137 1.0 5.199999809265137 -1.0 1
# line: t -> h, in=1
0 0 5.199999809265137 -1.0 7.199999809265137 -1.0 1
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: '3098-driver' <-> '3098-cam'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.29 1 0 1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.14 -2.66
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-10.5 10.5 -10.5 10.5
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
