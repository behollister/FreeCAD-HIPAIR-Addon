# hipair configuration-space input — exported from FreeCAD
# document 'rt_interlock' by the FreeCAD-HIPAIR-Addon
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

# ── part 0: FreeCAD container 'interlock-lock' (object interlock_lock) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
interlock-lock 1 255 0 0 75 3.0 7.028203230275509 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'interlock_lock_slice0' (sketch 'interlock_lock_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'interlock_lock_slice0_sketch' edges [0, 1]
1        # 1 segment group (offsets were expanded on import)
2        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 1.4660254037844385 3.7595178675217866 1.4660254037844385 -3.7595178675217866 1 0.1 0.0 4.0 1.2222771884589871 -1.2222771884589874
# line: t -> h, in=1
0 0 1.4660254037844385 -3.7595178675217866 1.4660254037844385 3.7595178675217866 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'interlock_lock_slice0_sketch' edges [2]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.6 0.0 0.6 0.0 0 0.1 0.0 0.5 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'interlock-gear' (object interlock_gear) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
interlock-gear 1 0 255 0 70 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'interlock_gear_slice0' (sketch 'interlock_gear_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'interlock_gear_slice0_sketch' edges [0, 1, 2, 3, 4, 5]
1        # 1 segment group (offsets were expanded on import)
6        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=0
0 1 3.464101615137755 1.9999999999999998 3.4641016151377544 -1.9999999999999984 0 6.92820323027551 0.0 4.0 2.6179938779914944 -2.617993877991495
# arc: CCW t -> h about o, radius r, in=0
0 1 4.440892098500626e-16 3.9999999999999996 3.4641016151377544 1.9999999999999982 0 3.4641016151377557 6.0 4.0 -2.6179938779914944 -1.570796326794897
# arc: CCW t -> h about o, radius r, in=0
0 1 -3.464101615137754 2.0000000000000013 4.440892098500626e-16 3.9999999999999996 0 -3.4641016151377535 6.000000000000001 4.0 -1.5707963267948968 -0.5235987755982993
# arc: CCW t -> h about o, radius r, in=0
0 1 -3.4641016151377553 -1.9999999999999996 -3.4641016151377535 1.9999999999999996 0 -6.92820323027551 8.484601909799255e-16 4.0 -0.523598775598299 0.5235987755982984
# arc: CCW t -> h about o, radius r, in=0
0 1 -2.6645352591003757e-15 -4.0 -3.4641016151377553 -2.0 0 -3.464101615137758 -5.999999999999998 4.0 0.5235987755982984 1.570796326794896
# arc: CCW t -> h about o, radius r, in=0
0 1 3.464101615137755 -1.9999999999999991 -3.1086244689504383e-15 -4.0 0 3.4641016151377504 -6.0000000000000036 4.0 1.5707963267948954 2.6179938779914935
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'interlock_gear_slice0_sketch' edges [6]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.5 0.0 0.5 0.0 0 0.0 0.0 0.5 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'interlock-lock' <-> 'interlock-gear'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
0        # number of motion records

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.6 0.0
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-4.0 9.0 -6.5 6.5
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
