# hipair configuration-space input — exported from FreeCAD
# document 'rt_tra' by the FreeCAD-HIPAIR-Addon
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
1 1 3 2 0 0

# ── part 0: FreeCAD container 'ring-gear' (object ring_gear) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
ring-gear 1 230 230 230 200 3.0 0.0 0.0 0.0 -0.05 0.05 0.0
# slice 0 <- Part::Extrusion 'ring_gear_slice0' (sketch 'ring_gear_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'ring_gear_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -347.5739599342242 41.13808911024314 -347.5739599342242 41.13808911024314 1 0.0 0.0 350.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'ring_gear_slice0_sketch' edges [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
1        # 1 segment group (offsets were expanded on import)
21        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=0
0 1 -25.800637172232314 338.31133241695267 40.696381619379 336.84422964230356 0 0.0 0.0 339.2937230781422 1.6469119909998233 1.4505624501504608
# arc: CCW t -> h about o, radius r, in=1
0 1 39.41781965669358 335.9985971033873 40.69638161937885 336.84422964230356 1 39.85437621493198 336.7279244451613 0.85 -2.110166813582344 0.13726024359494832
# line: t -> h, in=0
0 0 39.417819656693574 335.9985971033873 28.14008986462973 342.7491556259716 0
# arc: CCW t -> h about o, radius r, in=0
0 1 28.14008986462973 342.7491556259716 26.791840431948007 341.81887343304953 0 27.677853508847935 341.9769266758581 0.9 1.031425840007367 -2.9650625018249217
# line: t -> h, in=0
0 0 26.791840431948007 341.81887343304953 27.44056378875434 338.18226739316526 0
# arc: CCW t -> h about o, radius r, in=1
0 1 26.196186928684035 337.2870906991986 27.440563788754343 338.18226739316526 1 26.60377366057106 338.0329948860683 0.85 -2.0708969054124706 0.1765301517648092
# line: t -> h, in=0
0 0 26.196186928684032 337.2870906991986 14.662126173709316 343.5896831919901 0
# arc: CCW t -> h about o, radius r, in=0
0 1 14.662126173709316 343.5896831919901 13.35143889997672 342.6071861886004 0 14.23056375171133 342.79990228824596 0.9 1.0706957481772201 -2.925792593655051
# line: t -> h, in=0
0 0 13.35143889997672 342.6071861886004 14.142434597699333 338.99885259964645 0
# arc: CCW t -> h about o, radius r, in=1
0 1 12.934161579167974 338.0555120482078 14.142434597699353 338.99885259964645 1 13.312150015505528 338.81684294998126 0.85 -2.0316269972425984 0.2158000599346579
# line: t -> h, in=0
0 0 12.934161579167968 338.0555120482078 1.161554546961165 343.9004203704037 0
# arc: CCW t -> h about o, radius r, in=0
0 1 1.161554546961165 343.9004203704037 -0.10954958304672248 342.86722349571266 0 0.7613314967214241 343.09430529793786 0.9 1.1099656563471234 -2.8865226854851995
# line: t -> h, in=0
0 0 -0.10954958304672248 342.86722349571266 0.8224987975587859 339.29272614654593 0
# arc: CCW t -> h about o, radius r, in=1
0 1 -0.34780731001644016 338.30267630039094 0.8224987975587772 339.29272614654593 1 -3.094746681142624e-14 339.07826 0.85 -1.9923570890727376 0.2550699681044785
# line: t -> h, in=0
0 0 -0.3478073100164379 338.30267630039094 -12.340808112707268 343.6808880270057 0
# arc: CCW t -> h about o, radius r, in=0
0 1 -12.340808112707268 343.6808880270057 -13.57036914855343 342.5985843957066 0 -12.70907467625403 342.85968175683166 0.9 1.149235564516973 -2.847252777315331
# line: t -> h, in=0
0 0 -13.57036914855343 342.5985843957066 -12.498705236111697 339.0634349021549 0
# arc: CCW t -> h about o, radius r, in=1
0 1 -13.629239905538377 338.028202346386 -12.49870523611169 339.0634349021549 1 -13.312150015505596 338.81684294998126 0.85 -1.953087180902874 0.2943398762744025
# line: t -> h, in=0
0 0 -13.629239905538379 338.028202346386 -25.824142140745522 342.93142466475786 0
# arc: CCW t -> h about o, radius r, in=0
0 1 -25.824142140745522 342.93142466475786 -27.010264188433037 341.80168311060316 0 -26.159884377250794 342.0963934374219 0.9 1.1885054726868665 -2.8079828691454725
# line: t -> h, in=0
0 0 -27.010264188433037 341.80168311060316 -25.800637172232314 338.31133241695267 0
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'ratchet' (object ratchet) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
ratchet 1 204 204 204 200 3.0 -85.17813149793486 322.6037536653205 -0.05 -0.05 0.05 0.0
# slice 0 <- Part::Extrusion 'ratchet_slice0' (sketch 'ratchet_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'ratchet_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8]
1        # 1 segment group (offsets were expanded on import)
9        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=0
0 1 85.17813149793486 10.655246334679532 -14.479903888536327 -4.594576024314506 0 85.17813149793486 -322.6037536653205 333.259 1.5707963267948966 1.8744836166419099
# line: t -> h, in=1
0 0 85.17813149793486 10.655246334679532 95.63813149793486 10.655246334679532 1
# line: t -> h, in=1
0 0 95.63813149793486 10.655246334679532 96.70147581589137 13.49016765414131 1
# line: t -> h, in=1
0 0 96.70147581589137 13.49016765414131 85.07046086809662 19.238573283894226 1
# arc: CCW t -> h about o, radius r, in=1
0 1 85.07046086809662 19.238573283894226 84.50686206125131 18.776451093699833 1 84.89323239176694 18.87997871174084 0.4 1.1117747335203945 -2.879793265790651
# line: t -> h, in=1
0 0 84.50686206125131 18.776451093699833 85.27840163470192 15.89702620553212 1
# line: t -> h, in=1
0 0 85.27840163470192 15.89702620553212 85.27840163470192 11.455231286289006 1
# arc: CCW t -> h about o, radius r, in=1
0 1 85.27840163470192 11.455231286289006 -14.71913652234116 -3.8311837615015634 1 85.17813149793486 -322.6037536653205 334.05899999999997 1.570496169821809 1.8744836166419099
# line: t -> h, in=1
0 0 -14.71913652234116 -3.8311837615015634 -14.479903888536313 -4.594576024314506 1
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 2: FreeCAD container 'anti-reverse' (object anti_reverse) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
anti-reverse 1 178 178 178 200 3.0 81.13610393673092 320.8433678276177 -0.22 -0.31 -0.21 0.0
# slice 0 <- Part::Extrusion 'anti_reverse_slice0' (sketch 'anti_reverse_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'anti_reverse_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
1        # 1 segment group (offsets were expanded on import)
11        # segments in this boundary
# line: t -> h, in=1
0 0 9.0 0.0 9.0 1.0 1
# line: t -> h, in=1
0 0 9.0 1.0 -52.758 0.9999999999999998 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -52.758 0.9999999999999998 -53.458000000000006 1.65 1 -53.716819045102525 0.6840741737109316 1.0 0.318291845858457 1.3089969389957483
# line: t -> h, in=1
0 0 -53.458000000000006 1.65 -60.31800521830497 3.488132858318104 1
# line: t -> h, in=1
0 0 -60.31800521830497 3.488132858318104 -62.31039461448846 3.313821372822785 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -62.31039461448846 3.313821372822785 -63.12203291803997 1.8792555279419647 1 -62.223238871740804 2.3176266747310423 1.0 1.6580627893946098 -2.6878070480712664
# line: t -> h, in=1
0 0 -63.12203291803997 1.8792555279419647 -61.75869865152594 -0.9159939560484451 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -61.75869865152594 -0.9159939560484451 -60.72073150426671 -1.4678908780009374 1 -60.859904605226774 -0.47762280925936706 1.0 -2.6878070480712664 -1.4311699866353507
# line: t -> h, in=1
0 0 -60.72073150426671 -1.4678908780009374 -53.68289633972037 -0.4787876494777523 1
# line: t -> h, in=1
0 0 -53.68289633972037 -0.4787876494777523 -52.758 0.0 1
# line: t -> h, in=1
0 0 -52.758 0.0 9.0 0.0 1
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'ring-gear' <-> 'ratchet'
0 1 0.0001
# pair: 'ring-gear' <-> 'anti-reverse'
0 2 0.0001

# motion/animation records <- HipairModel.HipairMotions
0        # number of motion records

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.0036000000000000003 0.0233 -0.235
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.1 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-10.0 40.0 328.0 355.0
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
