# hipair configuration-space input — exported from FreeCAD
# document 'rt_bider3finger' by the hipair importer addon (round-trip test,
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

# ── part 0: FreeCAD container '3-finger-propeller' (object __finger_propeller) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
3-finger-propeller 1 255 0 0 10 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion '__finger_propeller_slice0' (sketch '__finger_propeller_slice0_sketch'): z 3.0 .. 6.0
# nboundaries lb ub
2 3.0 6.0
#   boundary 0 (outer boundary): sketch '__finger_propeller_slice0_sketch' edges 0..11
1        # 1 segment group (offsets were expanded on import)
12        # segments in this boundary
# line: t -> h, in=1
0 0 -1.9364916731037085 0.5 -6.48074069840786 0.5 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -6.48074069840786 0.5 -6.48074069840786 -0.5 1 -6.48074069840786 0.0 0.5 1.5707963267948966 -1.5707963267948966
# line: t -> h, in=1
0 0 -6.48074069840786 -0.5 -1.936491673103708 -0.5 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -1.9364916731037085 -0.5 0.5352331346596345 -1.9270509831248424 1 0.0 0.0 2.0 -2.8889123984477147 -1.2998778063386767
# line: t -> h, in=1
0 0 0.5352331346596346 -1.9270509831248424 2.8073576473117097 -5.862486080160912 1
# arc: CCW t -> h about o, radius r, in=1
0 1 2.8073576473117097 -5.862486080160912 3.673383051096148 -5.362486080160912 1 3.240370349203929 -5.612486080160912 0.5 -2.6179938779914944 0.523598775598299
# line: t -> h, in=1
0 0 3.673383051096148 -5.362486080160912 1.4012585384440732 -1.4270509831248424 1
# arc: CCW t -> h about o, radius r, in=1
0 1 1.4012585384440732 -1.4270509831248424 1.4012585384440739 1.427050983124842 1 0.0 0.0 2.0 -0.7945172960545193 0.7945172960545188
# line: t -> h, in=1
0 0 1.4012585384440739 1.4270509831248417 3.6733830510961525 5.36248608016091 1
# arc: CCW t -> h about o, radius r, in=1
0 1 3.6733830510961525 5.36248608016091 2.807357647311714 5.86248608016091 1 3.240370349203933 5.61248608016091 0.5 -0.5235987755982986 2.617993877991494
# line: t -> h, in=1
0 0 2.8073576473117137 5.86248608016091 0.5352331346596357 1.9270509831248424 1
# arc: CCW t -> h about o, radius r, in=1
0 1 0.5352331346596361 1.9270509831248424 -1.9364916731037087 0.5000000000000001 1 0.0 0.0 2.0 1.2998778063386758 2.8889123984477147
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch '__finger_propeller_slice0_sketch' edges 12..12
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 1.0 0.0 1.0 0.0 0 0.0 0.0 1.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'follower1' (object follower1) ──
# name nslices  r g b a   p0..p6
#   motion p0=1.0 (translation along axis (1.0, 0.0)), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
follower1 1 0 255 0 5 1.0 0.0 0.0 0.0 -10.0 10.0 0.0
# slice 0 <- Part::Extrusion 'follower1_slice0' (sketch 'follower1_slice0_sketch'): z 3.0 .. 6.0
# nboundaries lb ub
2 3.0 6.0
#   boundary 0 (outer boundary): sketch 'follower1_slice0_sketch' edges 0..7
1        # 1 segment group (offsets were expanded on import)
8        # segments in this boundary
# line: t -> h, in=1
0 0 -30.0 -1.0 -10.954451560974121 -1.0 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -10.954451560974123 -1.0000000000000002 10.954451560974123 -1.0000000000000009 1 0.0 0.0 11.0 -3.0505578789480046 -0.09103477464178884
# line: t -> h, in=1
0 0 10.954451560974121 -1.0 30.0 -1.0 1
# line: t -> h, in=1
0 0 30.0 -1.0 30.0 1.0 1
# line: t -> h, in=1
0 0 30.0 1.0 10.954451560974121 1.0 1
# arc: CCW t -> h about o, radius r, in=1
0 1 10.954451560974123 1.0000000000000002 -10.954451560974123 0.999999999999999 1 0.0 0.0 11.0 0.09103477464178877 3.0505578789480046
# line: t -> h, in=1
0 0 -10.954451560974121 1.0 -30.0 1.0 1
# line: t -> h, in=1
0 0 -30.0 1.0 -30.0 -1.0 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'follower1_slice0_sketch' edges 8..15
1        # 1 segment group (offsets were expanded on import)
8        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=0
0 1 4.9749369621276855 -7.500000000000002 8.24863624572754 -3.599999904632568 0 0.0 0.0 9.0 -0.9851108040234325 -0.41151683658654276
# line: t -> h, in=0
0 0 8.248636245727539 -3.5999999046325684 5.0 2.0 0
# line: t -> h, in=0
0 0 5.0 2.0 5.0 7.5 0
# line: t -> h, in=0
0 0 5.0 7.5 -4.9749369621276855 7.5 0
# arc: CCW t -> h about o, radius r, in=0
0 1 -4.9749369621276855 7.500000000000002 -8.24863624572754 3.599999904632568 0 0.0 0.0 9.0 2.1564818495663607 2.7300758170032506
# line: t -> h, in=0
0 0 -8.248636245727539 3.5999999046325684 -5.0 -2.0 0
# line: t -> h, in=0
0 0 -5.0 -2.0 -5.0 -7.5 0
# line: t -> h, in=0
0 0 -5.0 -7.5 4.9749369621276855 -7.5 0
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: '3-finger-propeller' <-> 'follower1'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.4 1 0 -1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
-0.23999999999999996 0.0
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-20.0 20.0 -20.0 20.0
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
