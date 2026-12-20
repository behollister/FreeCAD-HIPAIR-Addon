# hipair configuration-space input — exported from FreeCAD
# document 'rt_inversegeneva' by the hipair importer addon (round-trip test,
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

# ── part 0: FreeCAD container '2626-driver' (object _626_driver) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
2626-driver 3 255 0 0 5 3.0 -1.73 1.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion '_626_driver_slice0' (sketch '_626_driver_slice0_sketch'): z -1.0 .. 0.0
# nboundaries lb ub
1 -1.0 0.0
#   boundary 0 (outer boundary): sketch '_626_driver_slice0_sketch' edges 0..0
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.25 0.0 0.25 0.0 1 0.0 0.0 0.25 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion '_626_driver_slice1' (sketch '_626_driver_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch '_626_driver_slice1_sketch' edges 0..0
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 2.0799999940395355 0.0 2.0799999940395355 0.0 1 1.73 0.0 0.3499999940395355 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 2 <- Part::Extrusion '_626_driver_slice2' (sketch '_626_driver_slice2_sketch'): z 1.0 .. 2.0
# nboundaries lb ub
1 1.0 2.0
#   boundary 0 (outer boundary): sketch '_626_driver_slice2_sketch' edges 0..3
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 -0.6118123506612383 0.7910029377811248 -1.2236247013224766 1.5820058755622497 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -1.2236247013224764 1.5820058755622495 -0.9622887850970272 -1.7532827193799883 1 0.0 0.0 2.0 2.229146099088318 -2.072756000669008
# line: t -> h, in=1
0 0 -0.9622887850970274 -1.7532827193799883 -0.4811443925485137 -0.8766413596899941 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -0.6118123506612382 0.7910029377811247 -0.4811443925485136 -0.8766413596899941 0 0.0 0.0 1.0 2.229146099088318 -2.072756000669008
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container '2626-cam' (object _626_cam) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
2626-cam 5 0 255 0 10 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion '_626_cam_slice0' (sketch '_626_cam_slice0_sketch'): z -2.0 .. -1.0
# nboundaries lb ub
1 -2.0 -1.0
#   boundary 0 (outer boundary): sketch '_626_cam_slice0_sketch' edges 0..0
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 0.25 0.0 0.25 0.0 1 0.0 0.0 0.25 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion '_626_cam_slice1' (sketch '_626_cam_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch '_626_cam_slice1_sketch' edges 0..0
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 6.599999904632568 0.0 6.599999904632568 0.0 1 0.0 0.0 6.599999904632568 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch '_626_cam_slice1_sketch' edges 1..12
1        # 1 segment group (offsets were expanded on import)
12        # segments in this boundary
# line: t -> h, in=0
0 0 -0.9946488249074973 -0.10331367339386793 -4.534498491249145 -2.1067328812308492 0
# arc: CCW t -> h about o, radius r, in=0
0 1 -4.534498491249145 -2.1067328812308497 -4.140460053143369 -2.802961032252145 0 -4.351426185321406 -2.462740374805919 0.4000000059604645 2.04576873616943 -1.0157383418397663
# line: t -> h, in=0
0 0 -4.140460053143369 -2.8029610322521448 -0.6006103656980324 -0.7995418617033607 0
# arc: CCW t -> h about o, radius r, in=0
0 1 -0.6006103656980325 -0.7995418617033605 0.5867966781711266 -0.8097343135172991 0 0.0 0.0 1.0 -2.215060611198674 -0.9436991992580548
# line: t -> h, in=0
0 0 0.5867966781711266 -0.809734313517299 4.091733439758471 -2.8736244462285443 0
# arc: CCW t -> h about o, radius r, in=0
0 1 4.091733439758471 -2.8736244462285443 4.497665486319894 -2.1842630732507526 0 4.308508820168238 -2.5370754317781916 0.4000000059604645 -2.1430214686169626 1.0786567605534298
# line: t -> h, in=0
0 0 4.497665486319894 -2.1842630732507526 0.9927287464732308 -0.12037290361907793 0
# arc: CCW t -> h about o, radius r, in=0
0 1 0.9927287464732308 -0.12037290361907788 0.40785214673637094 0.9130479869111666 0 0.0 0.0 1.0 -0.120665508805479 1.1506959031351407
# line: t -> h, in=0
0 0 0.407852146736371 0.9130479869111665 0.44276505149067513 4.980357327459393 0
# arc: CCW t -> h about o, radius r, in=0
0 1 0.44276505149067574 4.980357327459393 -0.35720543317652326 4.9872241055028965 0 0.04291736515317002 4.99981580658411 0.4000000059604645 -0.048626366223766 -3.1101334442329613
# line: t -> h, in=0
0 0 -0.35720543317652353 4.9872241055028965 -0.3921183807751978 0.9199147653224387 0
# arc: CCW t -> h about o, radius r, in=0
0 1 -0.39211838077519773 0.9199147653224382 -0.9946488249074974 -0.10331367339386793 0 0.0 0.0 1.0 1.9737295935877162 -3.03809430165125
1 0.0    # 1 offset, 0.0 (no replication)
# slice 2 <- Part::Extrusion '_626_cam_slice2' (sketch '_626_cam_slice2_sketch'): z 1.0 .. 2.0
# nboundaries lb ub
1 1.0 2.0
#   boundary 0 (outer boundary): sketch '_626_cam_slice2_sketch' edges 0..3
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 -2.033753751805108 3.022315252846066 -2.1822885788952364 4.011222430058016 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -2.1822885788952364 4.011222430058016 -4.671648262878575 0.21340539389812174 1 -1.7300000190734863 1.0 3.0450000762939453 1.7198828260085044 -2.880306416747979
# line: t -> h, in=1
0 0 -4.671648262878575 0.2134053938981213 -3.705589750530242 0.4717287391833008 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -2.033753751805108 3.0223152528460666 -3.705589750530242 0.4717287391833007 0 -1.7300000190734863 1.0 2.0450000762939453 1.7198828260085044 -2.8803064167479784
1 0.0    # 1 offset, 0.0 (no replication)
# slice 3 <- Part::Extrusion '_626_cam_slice3' (sketch '_626_cam_slice3_sketch'): z 1.0 .. 2.0
# nboundaries lb ub
1 1.0 2.0
#   boundary 0 (outer boundary): sketch '_626_cam_slice3_sketch' edges 0..3
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 -1.5988454412961295 -3.273260950792458 -2.3806769237641596 -3.8967507526511915 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -2.3806769237641596 -3.896750752651192 2.1531402026610027 -4.151364461083855 1 0.0 -1.9982242584228516 3.0450000762939453 -2.4683942278205517 -0.7853981633974484
# line: t -> h, in=1
0 0 2.1531402026610027 -4.151364461083855 1.4460334214744555 -3.4442576798973077 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -1.5988454412961295 -3.273260950792458 1.4460334214744555 -3.4442576798973077 0 0.0 -1.9982242584228516 2.0450000762939453 -2.468394227820552 -0.7853981633974485
1 0.0    # 1 offset, 0.0 (no replication)
# slice 4 <- Part::Extrusion '_626_cam_slice4' (sketch '_626_cam_slice4_sketch'): z 1.0 .. 2.0
# nboundaries lb ub
1 1.0 2.0
#   boundary 0 (outer boundary): sketch '_626_cam_slice4_sketch' edges 0..3
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 3.634020042004001 0.25385452871311776 4.565081143175732 -0.11100876881745525 1
# arc: CCW t -> h about o, radius r, in=1
0 1 4.565081143175732 -0.11100876881745525 2.5165946251753653 3.941648243805089 1 1.7300000190734863 1.0 3.0450000762939453 -0.3734859744700217 1.3095100899530818
# line: t -> h, in=1
0 0 2.5165946251753653 3.941648243805089 2.258271279890186 2.975589731456756 1
# arc: CCW t -> h about o, radius r, in=0
0 1 3.6340200420040008 0.25385452871311787 2.2582712798901854 2.9755897314567554 0 1.7300000190734863 1.0 2.0450000762939453 -0.3734859744700217 1.309510089953082
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: '2626-driver' <-> '2626-cam'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.29 1 0 1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.205 0.0
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-7.0 7.0 -7.0 7.0
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
