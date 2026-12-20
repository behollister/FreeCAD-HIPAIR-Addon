# hipair configuration-space input — exported from FreeCAD
# document 'rt_indexer3' by the FreeCAD-HIPAIR-Addon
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
driver 2 255 0 0 200 3.0 39.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'driver_slice0' (sketch 'driver_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'driver_slice0_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 -24.041630560342615 -24.041630560342618 -24.041630560342615 24.041630560342618 1 0.0 0.0 34.0 -2.356194490192345 2.356194490192345
# line: t -> h, in=1
0 0 -24.041630560342615 24.041630560342618 -19.35417698550405 15.824532638083985 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -17.677669529663685 -17.67766952966369 -19.35417698550405 15.824532638083989 0 0.0 0.0 25.0 -2.356194490192345 2.456194491682461
# line: t -> h, in=1
0 0 -17.677669529663685 -17.67766952966369 -24.041630560342615 -24.041630560342618 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion 'driver_slice1' (sketch 'driver_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'driver_slice1_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 -5.361902647381804 -4.5 -5.361902647381804 4.5 1 0.0 0.0 7.0 -2.4433701802272334 2.4433701802272325
# line: t -> h, in=1
0 0 -5.361902647381804 4.5 -21.5 5.0 1
# line: t -> h, in=1
0 0 -21.5 5.0 -21.5 0.0 1
# line: t -> h, in=1
0 0 -21.5 0.0 -5.361902647381804 -4.5 1
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'follower' (object follower) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
follower 9 0 255 0 200 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'follower_slice0' (sketch 'follower_slice0_sketch'): z -1.0 .. 0.0
# nboundaries lb ub
2 -1.0 0.0
#   boundary 0 (outer boundary): sketch 'follower_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 22.0 0.0 22.0 0.0 1 0.0 0.0 22.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'follower_slice0_sketch' edges [1]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 7.0 0.0 7.0 0.0 0 0.0 0.0 7.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion 'follower_slice1' (sketch 'follower_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'follower_slice1_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 20.0 7.888609052210118e-31 17.0 3.0 1 17.0 0.0 3.0 2.629536350736706e-31 1.5707963267948966
# line: t -> h, in=1
0 0 17.0 3.0 17.0 1.0 1
# line: t -> h, in=1
0 0 17.0 1.0 18.0 0.0 1
# line: t -> h, in=1
0 0 18.0 0.0 20.0 7.888609052210118e-31 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 2 <- Part::Extrusion 'follower_slice2' (sketch 'follower_slice2_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'follower_slice2_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 14.142135623730951 14.14213562373095 9.899494936611667 14.14213562373095 1 12.020815280171309 12.020815280171307 3.0 0.7853981633974483 2.3561944901923453
# line: t -> h, in=1
0 0 9.899494936611667 14.14213562373095 11.313708498984761 12.727922061357855 1
# line: t -> h, in=1
0 0 11.313708498984761 12.727922061357855 12.727922061357857 12.727922061357855 1
# line: t -> h, in=1
0 0 12.727922061357857 12.727922061357855 14.142135623730951 14.14213562373095 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 3 <- Part::Extrusion 'follower_slice3' (sketch 'follower_slice3_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'follower_slice3_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 1.2246063538223773e-15 20.0 -2.999999999999999 17.0 1 1.0409154007490207e-15 17.0 3.0 1.5707963267948966 3.141592653589793
# line: t -> h, in=1
0 0 -2.999999999999999 17.0 -0.999999999999999 17.0 1
# line: t -> h, in=1
0 0 -0.999999999999999 17.0 1.1021457184401395e-15 18.0 1
# line: t -> h, in=1
0 0 1.1021457184401395e-15 18.0 1.2246063538223773e-15 20.0 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 4 <- Part::Extrusion 'follower_slice4' (sketch 'follower_slice4_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'follower_slice4_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 -14.14213562373095 14.142135623730951 -14.14213562373095 9.899494936611667 1 -12.020815280171307 12.020815280171309 3.0 2.356194490192345 -2.3561944901923444
# line: t -> h, in=1
0 0 -14.14213562373095 9.899494936611667 -12.727922061357855 11.313708498984761 1
# line: t -> h, in=1
0 0 -12.727922061357855 11.313708498984761 -12.727922061357855 12.727922061357857 1
# line: t -> h, in=1
0 0 -12.727922061357855 12.727922061357857 -14.14213562373095 14.142135623730951 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 5 <- Part::Extrusion 'follower_slice5' (sketch 'follower_slice5_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'follower_slice5_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 -20.0 2.4492127076447537e-15 -17.0 -2.999999999999998 1 -17.0 2.0818308014980413e-15 3.0 3.141592653589793 -1.5707963267948966
# line: t -> h, in=1
0 0 -17.0 -2.999999999999998 -17.0 -0.9999999999999979 1
# line: t -> h, in=1
0 0 -17.0 -0.9999999999999979 -18.0 2.204291436880279e-15 1
# line: t -> h, in=1
0 0 -18.0 2.204291436880279e-15 -20.0 2.4492127076447537e-15 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 6 <- Part::Extrusion 'follower_slice6' (sketch 'follower_slice6_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'follower_slice6_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 -14.142135623730955 -14.14213562373095 -9.899494936611669 -14.14213562373095 1 -12.02081528017131 -12.020815280171307 3.0 -2.3561944901923453 -0.7853981633974487
# line: t -> h, in=1
0 0 -9.899494936611669 -14.14213562373095 -11.313708498984763 -12.727922061357855 1
# line: t -> h, in=1
0 0 -11.313708498984763 -12.727922061357855 -12.727922061357859 -12.727922061357855 1
# line: t -> h, in=1
0 0 -12.727922061357859 -12.727922061357855 -14.142135623730955 -14.14213562373095 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 7 <- Part::Extrusion 'follower_slice7' (sketch 'follower_slice7_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'follower_slice7_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 -3.673819061467131e-15 -20.0 2.999999999999997 -17.0 1 -3.122746202247062e-15 -17.0 3.0 -1.5707963267948968 0.0
# line: t -> h, in=1
0 0 2.999999999999997 -17.0 0.9999999999999969 -17.0 1
# line: t -> h, in=1
0 0 0.9999999999999969 -17.0 -3.3064371553204186e-15 -18.0 1
# line: t -> h, in=1
0 0 -3.3064371553204186e-15 -18.0 -3.673819061467131e-15 -20.0 1
1 0.0    # 1 offset, 0.0 (no replication)
# slice 8 <- Part::Extrusion 'follower_slice8' (sketch 'follower_slice8_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'follower_slice8_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 14.142135623730947 -14.142135623730955 14.142135623730947 -9.899494936611669 1 12.020815280171306 -12.02081528017131 3.0 -0.7853981633974487 0.7853981633974487
# line: t -> h, in=1
0 0 14.142135623730947 -9.899494936611669 12.727922061357853 -11.313708498984763 1
# line: t -> h, in=1
0 0 12.727922061357853 -11.313708498984763 12.727922061357852 -12.727922061357859 1
# line: t -> h, in=1
0 0 12.727922061357852 -12.727922061357859 14.142135623730947 -14.142135623730955 1
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'driver' <-> 'follower'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.29 1 0 1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
-0.01 0.615
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-23.0 74.0 -48.5 48.5
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
0.0
