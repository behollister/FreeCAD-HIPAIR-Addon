# hipair configuration-space input — exported from FreeCAD
# document 'rt_indexer1' by the FreeCAD-HIPAIR-Addon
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

# ── part 0: FreeCAD container '262-driver' (object _262_driver) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
262-driver 1 255 0 0 75 3.0 0.0 6.1252087342388 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion '_262_driver_slice0' (sketch '_262_driver_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch '_262_driver_slice0_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 1.7320508075688774 0.9999999999999999 1.7320508075688776 -0.9999999999999999 1 0.0 0.0 2.0 0.5235987755982988 -0.5235987755982988
# arc: CCW t -> h about o, radius r, in=1
0 1 1.7320508075688776 -0.9999999999999999 0.9820508075688774 -0.2499999999999999 1 0.9820508075688774 -0.9999999999999999 0.75 0.0 1.5707963267948966
# line: t -> h, in=1
0 0 0.9820508075688774 -0.2499999999999999 0.9820508075688774 0.2500000000000001 1
# arc: CCW t -> h about o, radius r, in=1
0 1 0.9820508075688774 0.2500000000000001 1.7320508075688774 0.9999999999999999 1 0.9820508075688774 0.9999999999999999 0.75 -1.5707963267948966 0.0
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch '_262_driver_slice0_sketch' edges [4]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.4 0.0 0.4 0.0 0 0.0 0.0 0.4 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'interlock-gear' (object interlock_gear) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
interlock-gear 1 0 255 0 70 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'interlock_gear_slice0' (sketch 'interlock_gear_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'interlock_gear_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
1        # 1 segment group (offsets were expanded on import)
10        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=0
0 1 4.045084971874737 2.938926261462366 5.0 6.661338147750939e-16 0 5.7303140273191 1.861891893075684 2.0 2.572916315350034 -1.9445977846320754
# arc: CCW t -> h about o, radius r, in=0
0 1 1.545084971874737 4.755282581475768 4.045084971874737 2.938926261462366 0 3.5415288350934975 4.8744962594500265 2.0 -3.0819504611115933 -1.316279253914117
# arc: CCW t -> h about o, radius r, in=0
0 1 -1.545084971874737 4.755282581475768 1.5450849718747368 4.755282581475768 0 2.220446049250313e-16 6.025208732748683 2.0 -2.453631930393635 -0.6879607231961581
# arc: CCW t -> h about o, radius r, in=0
0 1 -4.045084971874737 2.9389262614623655 -1.5450849718747373 4.755282581475768 0 -3.541528835093497 4.8744962594500265 2.0 -1.8253133996756765 -0.05964219247819975
# arc: CCW t -> h about o, radius r, in=0
0 1 -5.0 4.440892098500626e-16 -4.045084971874737 2.938926261462366 0 -5.7303140273191 1.8618918930756847 2.0 -1.196994868957718 0.568676338239759
# arc: CCW t -> h about o, radius r, in=0
0 1 -4.045084971874737 -2.9389262614623655 -5.0 2.220446049250313e-16 0 -5.7303140273191 -1.8618918930756834 2.0 -0.5686763382397594 1.1969948689577177
# arc: CCW t -> h about o, radius r, in=0
0 1 -1.545084971874738 -4.755282581475768 -4.045084971874737 -2.938926261462366 0 -3.541528835093498 -4.874496259450026 2.0 0.059642192478199296 1.8253133996756763
# arc: CCW t -> h about o, radius r, in=0
0 1 1.5450849718747366 -4.755282581475768 -1.545084971874738 -4.755282581475768 0 -8.881784197001252e-16 -6.025208732748683 2.0 0.6879607231961579 2.453631930393635
# arc: CCW t -> h about o, radius r, in=0
0 1 4.045084971874737 -2.938926261462367 1.545084971874736 -4.755282581475768 0 3.541528835093496 -4.8744962594500265 2.0 1.3162792539141162 3.0819504611115933
# arc: CCW t -> h about o, radius r, in=0
0 1 5.0 -2.220446049250313e-16 4.045084971874737 -2.938926261462367 0 5.7303140273191 -1.8618918930756851 2.0 1.9445977846320752 -2.572916315350034
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'interlock_gear_slice0_sketch' edges [10]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 1.0 0.0 1.0 0.0 0 0.0 0.0 1.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: '262-driver' <-> 'interlock-gear'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.29 2 0 1.0 1 -2.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
-1.78 1.6000000000000003
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-7.0 7.0 -5.5 8.5
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
