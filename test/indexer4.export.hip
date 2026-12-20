# hipair configuration-space input — exported from FreeCAD
# document 'rt_indexer4' by the FreeCAD-HIPAIR-Addon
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
1 1 3 3 0 0

# ── part 0: FreeCAD container 'counter' (object counter) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
counter 11 0 255 0 200 3.0 2.01 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'counter_slice0' (sketch 'counter_slice0_sketch'): z -0.05 .. 0.0
# nboundaries lb ub
2 -0.05 0.0
#   boundary 0 (outer boundary): sketch 'counter_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 1.0 0.0 1.0 0.0 1 0.0 0.0 1.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'counter_slice0_sketch' edges [1]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.14 0.0 0.14 0.0 0 0.0 0.0 0.14 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion 'counter_slice1' (sketch 'counter_slice1_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice1_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.9375 0.0 0.9375 0.0 1 0.875 0.0 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 2 <- Part::Extrusion 'counter_slice2' (sketch 'counter_slice2_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice2_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.770389870078079 0.514312095755914 0.770389870078079 0.514312095755914 1 0.707889870078079 0.514312095755914 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 3 <- Part::Extrusion 'counter_slice3' (sketch 'counter_slice3_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice3_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.332889870078079 0.8321744517582593 0.332889870078079 0.8321744517582593 1 0.270389870078079 0.8321744517582593 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 4 <- Part::Extrusion 'counter_slice4' (sketch 'counter_slice4_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice4_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -0.2078898700780789 0.8321744517582594 -0.2078898700780789 0.8321744517582594 1 -0.2703898700780789 0.8321744517582594 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 5 <- Part::Extrusion 'counter_slice5' (sketch 'counter_slice5_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice5_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -0.6453898700780789 0.5143120957559141 -0.6453898700780789 0.5143120957559141 1 -0.7078898700780789 0.5143120957559141 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 6 <- Part::Extrusion 'counter_slice6' (sketch 'counter_slice6_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice6_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -0.8125 1.0715305595945801e-16 -0.8125 1.0715305595945801e-16 1 -0.875 1.0715305595945801e-16 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 7 <- Part::Extrusion 'counter_slice7' (sketch 'counter_slice7_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice7_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -0.6453898700780791 -0.5143120957559139 -0.6453898700780791 -0.5143120957559139 1 -0.7078898700780791 -0.5143120957559139 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 8 <- Part::Extrusion 'counter_slice8' (sketch 'counter_slice8_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice8_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -0.20788987007807913 -0.8321744517582593 -0.20788987007807913 -0.8321744517582593 1 -0.27038987007807913 -0.8321744517582593 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 9 <- Part::Extrusion 'counter_slice9' (sketch 'counter_slice9_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice9_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.3328898700780788 -0.8321744517582594 0.3328898700780788 -0.8321744517582594 1 0.2703898700780788 -0.8321744517582594 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 10 <- Part::Extrusion 'counter_slice10' (sketch 'counter_slice10_sketch'): z 0.005 .. 0.06
# nboundaries lb ub
1 0.005 0.06
#   boundary 0 (outer boundary): sketch 'counter_slice10_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.7703898700780789 -0.5143120957559142 0.7703898700780789 -0.5143120957559142 1 0.7078898700780789 -0.5143120957559142 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'driver' (object driver) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
driver 2 255 0 0 200 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'driver_slice0' (sketch 'driver_slice0_sketch'): z 0.0 .. 0.005
# nboundaries lb ub
2 0.0 0.005
#   boundary 0 (outer boundary): sketch 'driver_slice0_sketch' edges [0, 1, 2]
1        # 1 segment group (offsets were expanded on import)
3        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 0.5090414205856806 -0.8607420241443497 6.123031769111886e-17 -1.0 1 0.0 0.0 1.0 -1.0367255700670261 -1.5707963267948966
# line: t -> h, in=1
0 0 6.123031769111886e-17 -1.0 0.2262741699796953 -0.7737258300203048 1
# line: t -> h, in=1
0 0 0.2262741699796953 -0.7737258300203048 0.5090414205856806 -0.8607420241443497 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'driver_slice0_sketch' edges [3]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.14 0.0 0.14 0.0 0 0.0 0.0 0.14 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion 'driver_slice1' (sketch 'driver_slice1_sketch'): z 0.02 .. 0.08
# nboundaries lb ub
1 0.02 0.08
#   boundary 0 (outer boundary): sketch 'driver_slice1_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=0
0 1 0.14142135623730956 -0.1414213562373095 0.14142135623730956 0.1414213562373095 0 0.0 0.0 0.2 -0.7853981633974482 0.7853981633974482
# line: t -> h, in=1
0 0 0.14142135623730953 -0.1414213562373095 1.25 -0.05000000000000003 1
# arc: CCW t -> h about o, radius r, in=1
0 1 1.25 -0.05000000000000003 1.25 0.05 1 1.2458766409243187 0.0 0.05016973280840754 -1.4885153347164621 1.4885153347164621
# line: t -> h, in=1
0 0 1.25 0.05 0.14142135623730945 0.1414213562373095 1
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 2: FreeCAD container 'lock' (object lock) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
lock 1 0 0 255 200 3.0 1.04 -1.03 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'lock_slice0' (sketch 'lock_slice0_sketch'): z 0.0 .. 0.02
# nboundaries lb ub
2 0.0 0.02
#   boundary 0 (outer boundary): sketch 'lock_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6]
1        # 1 segment group (offsets were expanded on import)
7        # segments in this boundary
# line: t -> h, in=1
0 0 1.1663865225713115 0.09142611922045518 0.9120495048642696 0.27299960688836306 1
# arc: CCW t -> h about o, radius r, in=0
0 1 0.10069709286617601 0.13960278783719854 0.9120495048642696 0.272999606888363 0 0.44 0.61 0.58 -2.1956825647104856 -0.6200000000000001
# arc: CCW t -> h about o, radius r, in=1
0 1 0.10069709286617605 0.1396027878371986 -0.16816552350322841 0.03673145230592302 1 0.0 0.0 0.17213030785895078 0.9459100888793074 2.9265457132243404
# arc: CCW t -> h about o, radius r, in=0
0 1 -0.9486345784498931 0.022592975013344674 -0.16816552350322844 0.036731452305922896 0 -0.57 0.67 0.75 -2.1 -1.0053658975970488
# line: t -> h, in=1
0 0 -0.9486345784498931 0.022592975013344785 -1.0597007214618617 -0.1673130856494075 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -1.0597007214618617 -0.1673130856494075 -0.050294077064175324 -0.14902732168433963 1 -0.57 0.67 0.97 -2.1 -1.0053658975970483
# line: t -> h, in=1
0 0 -0.050294077064175324 -0.14902732168433963 1.1663865225713115 0.09142611922045518 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'lock_slice0_sketch' edges [7]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.0625 0.0 0.0625 0.0 0 0.0 0.0 0.0625 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'driver' <-> 'counter'
1 0 0.001
# pair: 'driver' <-> 'lock'
1 2 0.001
# pair: 'counter' <-> 'lock'
0 2 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.283185307179586 1 1 -1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.0 0.25 0.0
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.1 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-1.2999999523162842 3.0999999046325684 -2.200000047683716 2.200000047683716
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
0.0
