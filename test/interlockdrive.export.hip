# hipair configuration-space input — exported from FreeCAD
# document 'rt_interlockdrive' by the FreeCAD-HIPAIR-Addon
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
interlock-lock 1 255 0 0 10 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'interlock_lock_slice0' (sketch 'interlock_lock_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'interlock_lock_slice0_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 1.8371647596359253 1.6955311298370361 1.8371647596359244 -1.695531129837037 1 0.0 0.0 2.5 0.74532740138484 -0.7453274013848404
# arc: CCW t -> h about o, radius r, in=0
0 1 3.0594115257263184 -0.5000000000000001 1.8371647596359253 -1.6955311298370361 0 2.6643539696133116 -1.318659652608659 0.9089962043107285 1.1211926996240442 -2.7140874574578153
# arc: CCW t -> h about o, radius r, in=1
0 1 3.0594115257263184 -0.5 3.0594115257263184 0.5000000000000002 1 0.0 0.0 3.0999999046325684 -0.16199796406276767 0.16199796406276773
# arc: CCW t -> h about o, radius r, in=0
0 1 1.8371647596359255 1.6955311298370361 3.059411525726319 0.5000000000000003 0 2.6643539696133116 1.318659652608659 0.9089962043107285 2.7140874574578153 -1.1211926996240436
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'interlock_lock_slice0_sketch' edges [4]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.5 0.0 0.5 0.0 0 0.0 0.0 0.5 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'rack-gear' (object rack_gear) ──
# name nslices  r g b a   p0..p6
#   motion p0=1.0 (translation along axis (1.0, 0.0)), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
rack-gear 1 0 255 0 5 1.0 0.0 0.0 0.0 -15.0 15.0 0.0
# slice 0 <- Part::Extrusion 'rack_gear_slice0' (sketch 'rack_gear_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'rack_gear_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]
1        # 1 segment group (offsets were expanded on import)
23        # segments in this boundary
# line: t -> h, in=1
0 0 -0.75 -3.9000000953674316 -0.75 -6.900000095367432 1
# line: t -> h, in=1
0 0 -0.75 -6.900000095367432 14.25 -6.900000095367432 1
# line: t -> h, in=1
0 0 14.25 -6.900000095367432 14.25 -3.9000000953674316 1
# line: t -> h, in=1
0 0 14.25 -3.9000000953674316 12.75 -3.9000000953674316 1
# line: t -> h, in=1
0 0 12.75 -3.9000000953674316 12.75 -2.4000000953674316 1
# arc: CCW t -> h about o, radius r, in=0
0 1 11.25 -2.4000000953674316 12.75 -2.4000000953674316 0 12.0 -0.0151519775390625 2.5 -1.875488967095974 -1.266103686493819
# line: t -> h, in=1
0 0 11.25 -2.4000000953674316 11.25 -3.9000000953674316 1
# line: t -> h, in=1
0 0 11.25 -3.9000000953674316 9.75 -3.9000000953674316 1
# line: t -> h, in=1
0 0 9.75 -3.9000000953674316 9.75 -2.4000000953674316 1
# arc: CCW t -> h about o, radius r, in=0
0 1 8.25 -2.4000000953674316 9.75 -2.4000000953674316 0 9.0 -0.0151519775390625 2.5 -1.875488967095974 -1.266103686493819
# line: t -> h, in=1
0 0 8.25 -2.4000000953674316 8.25 -3.9000000953674316 1
# line: t -> h, in=1
0 0 8.25 -3.9000000953674316 6.75 -3.9000000953674316 1
# line: t -> h, in=1
0 0 6.75 -3.9000000953674316 6.75 -2.4000000953674316 1
# arc: CCW t -> h about o, radius r, in=0
0 1 5.25 -2.4000000953674316 6.75 -2.4000000953674316 0 6.0 -0.0151519775390625 2.5 -1.875488967095974 -1.266103686493819
# line: t -> h, in=1
0 0 5.25 -2.4000000953674316 5.25 -3.9000000953674316 1
# line: t -> h, in=1
0 0 5.25 -3.9000000953674316 3.75 -3.9000000953674316 1
# line: t -> h, in=1
0 0 3.75 -3.9000000953674316 3.75 -2.4000000953674316 1
# arc: CCW t -> h about o, radius r, in=0
0 1 2.25 -2.4000000953674316 3.7500000000000004 -2.4000000953674316 0 3.0 -0.0151519775390625 2.5 -1.875488967095974 -1.2661036864938189
# line: t -> h, in=1
0 0 2.25 -2.4000000953674316 2.25 -3.9000000953674316 1
# line: t -> h, in=1
0 0 2.25 -3.9000000953674316 0.75 -3.9000000953674316 1
# line: t -> h, in=1
0 0 0.75 -3.9000000953674316 0.75 -2.4000000953674316 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -0.75 -2.4000000953674316 0.75 -2.4000000953674316 0 0.0 -0.0151519775390625 2.5 -1.875488967095974 -1.266103686493819
# line: t -> h, in=1
0 0 -0.75 -2.4000000953674316 -0.75 -3.9000000953674316 1
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'interlock-lock' <-> 'rack-gear'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.29 1 0 1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
-1.4300000000000002 -7.3
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-8.5 8.5 -8.5 8.5
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
