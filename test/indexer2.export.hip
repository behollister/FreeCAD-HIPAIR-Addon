# hipair configuration-space input — exported from FreeCAD
# document 'rt_indexer2' by the FreeCAD-HIPAIR-Addon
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

# ── part 0: FreeCAD container 'driver' (object driver) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
driver 1 255 0 0 200 3.0 0.0 33.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'driver_slice0' (sketch 'driver_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'driver_slice0_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 9.539392014169456 3.0 9.539392014169456 -3.0 1 0.0 0.0 10.0 0.3046926540153975 -0.3046926540153979
# line: t -> h, in=1
0 0 9.539392014169456 -3.0 6.3595946761129705 -2.0 1
# arc: CCW t -> h about o, radius r, in=0
0 1 6.3595946761129705 2.0 6.3595946761129705 -2.0 0 6.988565578146122 0.0 2.096569673443837 1.8754889808102941 -1.8754889808102941
# line: t -> h, in=1
0 0 6.3595946761129705 2.0 9.539392014169456 3.0 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'driver_slice0_sketch' edges [4]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 1.0 0.0 1.0 0.0 0 0.0 0.0 1.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'counter' (object counter) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
counter 11 0 255 0 200 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'counter_slice0' (sketch 'counter_slice0_sketch'): z -1.0 .. 0.0
# nboundaries lb ub
2 -1.0 0.0
#   boundary 0 (outer boundary): sketch 'counter_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 30.0 0.0 30.0 0.0 1 0.0 0.0 30.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'counter_slice0_sketch' edges [1]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 2.5 0.0 2.5 0.0 0 0.0 0.0 2.5 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion 'counter_slice1' (sketch 'counter_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice1_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 27.0 0.0 27.0 0.0 1 25.0 0.0 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 2 <- Part::Extrusion 'counter_slice2' (sketch 'counter_slice2_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice2_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 22.225424859373685 14.694631307311829 22.225424859373685 14.694631307311829 1 20.225424859373685 14.694631307311829 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 3 <- Part::Extrusion 'counter_slice3' (sketch 'counter_slice3_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice3_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 9.725424859373685 23.776412907378838 9.725424859373685 23.776412907378838 1 7.725424859373686 23.776412907378838 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 4 <- Part::Extrusion 'counter_slice4' (sketch 'counter_slice4_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice4_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -5.725424859373684 23.77641290737884 -5.725424859373684 23.77641290737884 1 -7.725424859373684 23.77641290737884 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 5 <- Part::Extrusion 'counter_slice5' (sketch 'counter_slice5_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice5_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -18.225424859373682 14.69463130731183 -18.225424859373682 14.69463130731183 1 -20.225424859373682 14.69463130731183 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 6 <- Part::Extrusion 'counter_slice6' (sketch 'counter_slice6_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice6_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -23.0 3.061515884555943e-15 -23.0 3.061515884555943e-15 1 -25.0 3.061515884555943e-15 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 7 <- Part::Extrusion 'counter_slice7' (sketch 'counter_slice7_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice7_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -18.22542485937369 -14.694631307311825 -18.22542485937369 -14.694631307311825 1 -20.22542485937369 -14.694631307311825 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 8 <- Part::Extrusion 'counter_slice8' (sketch 'counter_slice8_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice8_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -5.725424859373689 -23.776412907378838 -5.725424859373689 -23.776412907378838 1 -7.725424859373689 -23.776412907378838 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 9 <- Part::Extrusion 'counter_slice9' (sketch 'counter_slice9_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice9_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 9.725424859373682 -23.77641290737884 9.725424859373682 -23.77641290737884 1 7.725424859373681 -23.77641290737884 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 10 <- Part::Extrusion 'counter_slice10' (sketch 'counter_slice10_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'counter_slice10_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 22.225424859373682 -14.694631307311834 22.225424859373682 -14.694631307311834 1 20.225424859373682 -14.694631307311834 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'driver' <-> 'counter'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.29 2 0 1.0 1 -10.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
-1.2 0.778
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-37.0 37.0 -30.5 43.5
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
0.0
