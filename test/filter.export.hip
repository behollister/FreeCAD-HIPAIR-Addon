# hipair configuration-space input — exported from FreeCAD
# document 'rt_filter' by the FreeCAD-HIPAIR-Addon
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
1 1 5 3 0 0

# ── part 0: FreeCAD container 'lens' (object lens) ──
# name nslices  r g b a   p0..p6
#   motion p0=1.0 (translation along axis (1.0, 0.0)), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
lens 1 255 255 0 200 1.0 0.0 0.0 0.0 -1.0 1.0 0.0
# slice 0 <- Part::Extrusion 'lens_slice0' (sketch 'lens_slice0_sketch'): z -1.0 .. 0.0
# nboundaries lb ub
1 -1.0 0.0
#   boundary 0 (outer boundary): sketch 'lens_slice0_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 38.79639763363732 35.19934426057498 38.79639763363732 35.19934426057498 1 51.29639763363732 35.19934426057498 12.5 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'triple-cam' (object triple_cam) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
triple-cam 6 0 255 255 200 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'triple_cam_slice0' (sketch 'triple_cam_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'triple_cam_slice0_sketch' edges [0, 1]
1        # 1 segment group (offsets were expanded on import)
2        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 -4.26923075991975 -4.901394568748271 -4.26923075991975 4.90139456874827 1 0.0 0.0 6.5 -2.287369811538295 2.287369811538295
# arc: CCW t -> h about o, radius r, in=0
0 1 -4.269230759919747 -4.9013945687482705 -4.269230759919747 4.901394568748269 0 -19.49999998807907 -2.3879823884937914e-15 16.0 -0.31134280630025724 0.31134280630025746
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'triple_cam_slice0_sketch' edges [2]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 -2.0 -2.4492127076447545e-16 -2.0 -2.4492127076447545e-16 0 0.0 0.0 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 1 <- Part::Extrusion 'triple_cam_slice1' (sketch 'triple_cam_slice1_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
1 0.0 1.0
#   boundary 0 (outer boundary): sketch 'triple_cam_slice1_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -10.95 -1.340943957435503e-15 -10.95 -1.340943957435503e-15 1 -10.0 -1.2246063538223773e-15 0.95 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 2 <- Part::Extrusion 'triple_cam_slice2' (sketch 'triple_cam_slice2_sketch'): z 1.0 .. 2.0
# nboundaries lb ub
2 1.0 2.0
#   boundary 0 (outer boundary): sketch 'triple_cam_slice2_sketch' edges [0, 1]
1        # 1 segment group (offsets were expanded on import)
2        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 4.90139456874827 -4.269230759919749 -4.9013945687482705 -4.269230759919748 1 0.0 0.0 6.5 -0.7165734847433987 -2.425019168846395
# arc: CCW t -> h about o, radius r, in=0
0 1 4.901394568748271 -4.269230759919745 -4.901394568748271 -4.269230759919745 0 1.1939911942468957e-15 -19.49999998807907 16.0 1.2594535204946393 1.882139133095154
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'triple_cam_slice2_sketch' edges [2]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 -2.0 -2.4492127076447545e-16 -2.0 -2.4492127076447545e-16 0 0.0 0.0 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 3 <- Part::Extrusion 'triple_cam_slice3' (sketch 'triple_cam_slice3_sketch'): z 1.0 .. 2.0
# nboundaries lb ub
1 1.0 2.0
#   boundary 0 (outer boundary): sketch 'triple_cam_slice3_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 -0.9499999999999993 -10.0 -0.9499999999999993 -10.0 1 6.123031769111886e-16 -10.0 0.95 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 4 <- Part::Extrusion 'triple_cam_slice4' (sketch 'triple_cam_slice4_sketch'): z 2.0 .. 3.0
# nboundaries lb ub
2 2.0 3.0
#   boundary 0 (outer boundary): sketch 'triple_cam_slice4_sketch' edges [0, 1]
1        # 1 segment group (offsets were expanded on import)
2        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 4.269230759919749 4.90139456874827 4.269230759919748 -4.9013945687482705 1 0.0 0.0 6.5 0.854222842051498 -0.8542228420514982
# arc: CCW t -> h about o, radius r, in=0
0 1 4.269230759919745 4.901394568748271 4.269230759919745 -4.901394568748271 0 19.49999998807907 0.0 16.0 2.8302498472895357 -2.8302498472895357
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'triple_cam_slice4_sketch' edges [2]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 -2.0 -2.4492127076447545e-16 -2.0 -2.4492127076447545e-16 0 0.0 0.0 2.0 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
# slice 5 <- Part::Extrusion 'triple_cam_slice5' (sketch 'triple_cam_slice5_sketch'): z 2.0 .. 3.0
# nboundaries lb ub
1 2.0 3.0
#   boundary 0 (outer boundary): sketch 'triple_cam_slice5_sketch' edges [0]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=1
0 1 9.05 -1.1633760361312582e-16 9.05 -1.1633760361312582e-16 1 10.0 0.0 0.95 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 2: FreeCAD container 'folllower1' (object folllower1) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
folllower1 1 255 0 0 200 3.0 7.8 14.9 0.43 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'folllower1_slice0' (sketch 'folllower1_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
3 0.0 1.0
#   boundary 0 (outer boundary): sketch 'folllower1_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]
1        # 1 segment group (offsets were expanded on import)
20        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 37.885903485233115 -26.109482026458895 37.885903485233115 26.1094820264589 1 48.0 0.0 28.0 -1.9403697959046962 1.9403697959046957
# line: t -> h, in=1
0 0 37.885903485233115 26.1094820264589 -1.7742496599599349 10.74622754693981 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -4.105453412322339 9.843183215264197 -1.7742496599599367 10.74622754693981 0 -2.9398515361411377 10.294705381102004 1.25 -2.7720191844799946 0.3695734691097986
# arc: CCW t -> h about o, radius r, in=1
0 1 -4.105453412322339 9.843183215264197 -4.605453412322339 10.343183215264197 1 -4.605453412322339 9.843183215264197 0.5 0.0 1.5707963267948966
# line: t -> h, in=1
0 0 -4.605453412322339 10.343183215264197 -6.68 10.29 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -12.143705796875825 3.7885512780652952 -6.68 10.29 0 -13.28 10.29 6.6 -1.3977684600151037 0.0
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.143705796875825 3.7885512780652966 -12.539927818807742 3.427857975338508 1 -12.05762290269975 3.296017283979334 0.5 1.7438241935746912 2.8747559826791944
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.539927818807742 3.427857975338508 -12.68277171945126 2.854347826086957 1 0.0 0.0 13.0 2.8747559826791944 2.9202238630835944
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.68277171945126 2.854347826086957 -11.2193749825915 1.025 1 -11.2193749825915 2.525 1.5 2.920223863083594 -1.5707963267948966
# line: t -> h, in=1
0 0 -11.2193749825915 1.025 -5.725 1.025 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -5.725 -1.0250000000000001 -5.725 1.0250000000000001 0 -5.725 0.0 1.025 -1.5707963267948966 1.5707963267948966
# line: t -> h, in=1
0 0 -5.725 -1.025 -11.2193749825915 -1.0249999999999992 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -11.2193749825915 -1.0249999999999992 -12.68277171945126 -2.8543478260869573 1 -11.2193749825915 -2.525 1.5 1.5707963267948966 -2.920223863083594
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.68277171945126 -2.8543478260869573 -12.53992781880774 -3.4278579753385072 1 0.0 0.0 13.0 -2.9202238630835944 -2.874755982679195
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.53992781880774 -3.4278579753385072 -12.143705796875825 -3.788551278065296 1 -12.05762290269975 -3.296017283979334 0.5 -2.8747559826791944 -1.7438241935746914
# arc: CCW t -> h about o, radius r, in=0
0 1 -6.680000000000001 -10.29 -12.143705796875825 -3.788551278065297 0 -13.28 -10.29 6.6 0.0 1.3977684600151037
# line: t -> h, in=1
0 0 -6.68 -10.29 -4.605453412322339 -10.343183215264197 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -4.605453412322339 -10.343183215264197 -4.10545341232234 -9.843183215264197 1 -4.605453412322339 -9.843183215264197 0.5 -1.5707963267948966 0.0
# arc: CCW t -> h about o, radius r, in=0
0 1 -1.7742496599599367 -10.74622754693981 -4.105453412322339 -9.843183215264197 0 -2.9398515361411377 -10.294705381102004 1.25 -0.3695734691097986 2.7720191844799946
# line: t -> h, in=1
0 0 -1.7742496599599367 -10.74622754693981 37.885903485233115 -26.109482026458895 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'folllower1_slice0_sketch' edges [20]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 35.4 -1.5430040058161952e-15 35.4 -1.5430040058161952e-15 0 48.0 0.0 12.6 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 2 (hole): sketch 'folllower1_slice0_sketch' edges [21]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 -2.75 -3.3676674730115375e-16 -2.75 -3.3676674730115375e-16 0 0.0 0.0 2.75 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 3: FreeCAD container 'follower2' (object follower2) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
follower2 1 0 255 0 200 3.0 7.8 14.9 0.43 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'follower2_slice0' (sketch 'follower2_slice0_sketch'): z 1.0 .. 2.0
# nboundaries lb ub
3 1.0 2.0
#   boundary 0 (outer boundary): sketch 'follower2_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]
1        # 1 segment group (offsets were expanded on import)
20        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 37.885903485233115 -26.109482026458895 37.885903485233115 26.1094820264589 1 48.0 0.0 28.0 -1.9403697959046962 1.9403697959046957
# line: t -> h, in=1
0 0 37.885903485233115 26.1094820264589 -1.7742496599599349 10.74622754693981 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -4.105453412322339 9.843183215264197 -1.7742496599599367 10.74622754693981 0 -2.9398515361411377 10.294705381102004 1.25 -2.7720191844799946 0.3695734691097986
# arc: CCW t -> h about o, radius r, in=1
0 1 -4.105453412322339 9.843183215264197 -4.605453412322339 10.343183215264197 1 -4.605453412322339 9.843183215264197 0.5 0.0 1.5707963267948966
# line: t -> h, in=1
0 0 -4.605453412322339 10.343183215264197 -6.68 10.29 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -12.143705796875825 3.7885512780652952 -6.68 10.29 0 -13.28 10.29 6.6 -1.3977684600151037 0.0
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.143705796875825 3.7885512780652966 -12.539927818807742 3.427857975338508 1 -12.05762290269975 3.296017283979334 0.5 1.7438241935746912 2.8747559826791944
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.539927818807742 3.427857975338508 -12.68277171945126 2.854347826086957 1 0.0 0.0 13.0 2.8747559826791944 2.9202238630835944
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.68277171945126 2.854347826086957 -11.2193749825915 1.025 1 -11.2193749825915 2.525 1.5 2.920223863083594 -1.5707963267948966
# line: t -> h, in=1
0 0 -11.2193749825915 1.025 -5.725 1.025 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -5.725 -1.0250000000000001 -5.725 1.0250000000000001 0 -5.725 0.0 1.025 -1.5707963267948966 1.5707963267948966
# line: t -> h, in=1
0 0 -5.725 -1.025 -11.2193749825915 -1.0249999999999992 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -11.2193749825915 -1.0249999999999992 -12.68277171945126 -2.8543478260869573 1 -11.2193749825915 -2.525 1.5 1.5707963267948966 -2.920223863083594
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.68277171945126 -2.8543478260869573 -12.53992781880774 -3.4278579753385072 1 0.0 0.0 13.0 -2.9202238630835944 -2.874755982679195
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.53992781880774 -3.4278579753385072 -12.143705796875825 -3.788551278065296 1 -12.05762290269975 -3.296017283979334 0.5 -2.8747559826791944 -1.7438241935746914
# arc: CCW t -> h about o, radius r, in=0
0 1 -6.680000000000001 -10.29 -12.143705796875825 -3.788551278065297 0 -13.28 -10.29 6.6 0.0 1.3977684600151037
# line: t -> h, in=1
0 0 -6.68 -10.29 -4.605453412322339 -10.343183215264197 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -4.605453412322339 -10.343183215264197 -4.10545341232234 -9.843183215264197 1 -4.605453412322339 -9.843183215264197 0.5 -1.5707963267948966 0.0
# arc: CCW t -> h about o, radius r, in=0
0 1 -1.7742496599599367 -10.74622754693981 -4.105453412322339 -9.843183215264197 0 -2.9398515361411377 -10.294705381102004 1.25 -0.3695734691097986 2.7720191844799946
# line: t -> h, in=1
0 0 -1.7742496599599367 -10.74622754693981 37.885903485233115 -26.109482026458895 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'follower2_slice0_sketch' edges [20]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 35.4 -1.5430040058161952e-15 35.4 -1.5430040058161952e-15 0 48.0 0.0 12.6 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 2 (hole): sketch 'follower2_slice0_sketch' edges [21]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 -2.75 -3.3676674730115375e-16 -2.75 -3.3676674730115375e-16 0 0.0 0.0 2.75 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 4: FreeCAD container 'follower3' (object follower3) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
follower3 1 0 0 255 200 3.0 7.8 14.9 0.43 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'follower3_slice0' (sketch 'follower3_slice0_sketch'): z 2.0 .. 3.0
# nboundaries lb ub
3 2.0 3.0
#   boundary 0 (outer boundary): sketch 'follower3_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]
1        # 1 segment group (offsets were expanded on import)
20        # segments in this boundary
# arc: CCW t -> h about o, radius r, in=1
0 1 37.885903485233115 -26.109482026458895 37.885903485233115 26.1094820264589 1 48.0 0.0 28.0 -1.9403697959046962 1.9403697959046957
# line: t -> h, in=1
0 0 37.885903485233115 26.1094820264589 -1.7742496599599349 10.74622754693981 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -4.105453412322339 9.843183215264197 -1.7742496599599367 10.74622754693981 0 -2.9398515361411377 10.294705381102004 1.25 -2.7720191844799946 0.3695734691097986
# arc: CCW t -> h about o, radius r, in=1
0 1 -4.105453412322339 9.843183215264197 -4.605453412322339 10.343183215264197 1 -4.605453412322339 9.843183215264197 0.5 0.0 1.5707963267948966
# line: t -> h, in=1
0 0 -4.605453412322339 10.343183215264197 -6.68 10.29 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -12.143705796875825 3.7885512780652952 -6.68 10.29 0 -13.28 10.29 6.6 -1.3977684600151037 0.0
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.143705796875825 3.7885512780652966 -12.539927818807742 3.427857975338508 1 -12.05762290269975 3.296017283979334 0.5 1.7438241935746912 2.8747559826791944
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.539927818807742 3.427857975338508 -12.68277171945126 2.854347826086957 1 0.0 0.0 13.0 2.8747559826791944 2.9202238630835944
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.68277171945126 2.854347826086957 -11.2193749825915 1.025 1 -11.2193749825915 2.525 1.5 2.920223863083594 -1.5707963267948966
# line: t -> h, in=1
0 0 -11.2193749825915 1.025 -5.725 1.025 1
# arc: CCW t -> h about o, radius r, in=0
0 1 -5.725 -1.0250000000000001 -5.725 1.0250000000000001 0 -5.725 0.0 1.025 -1.5707963267948966 1.5707963267948966
# line: t -> h, in=1
0 0 -5.725 -1.025 -11.2193749825915 -1.0249999999999992 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -11.2193749825915 -1.0249999999999992 -12.68277171945126 -2.8543478260869573 1 -11.2193749825915 -2.525 1.5 1.5707963267948966 -2.920223863083594
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.68277171945126 -2.8543478260869573 -12.53992781880774 -3.4278579753385072 1 0.0 0.0 13.0 -2.9202238630835944 -2.874755982679195
# arc: CCW t -> h about o, radius r, in=1
0 1 -12.53992781880774 -3.4278579753385072 -12.143705796875825 -3.788551278065296 1 -12.05762290269975 -3.296017283979334 0.5 -2.8747559826791944 -1.7438241935746914
# arc: CCW t -> h about o, radius r, in=0
0 1 -6.680000000000001 -10.29 -12.143705796875825 -3.788551278065297 0 -13.28 -10.29 6.6 0.0 1.3977684600151037
# line: t -> h, in=1
0 0 -6.68 -10.29 -4.605453412322339 -10.343183215264197 1
# arc: CCW t -> h about o, radius r, in=1
0 1 -4.605453412322339 -10.343183215264197 -4.10545341232234 -9.843183215264197 1 -4.605453412322339 -9.843183215264197 0.5 -1.5707963267948966 0.0
# arc: CCW t -> h about o, radius r, in=0
0 1 -1.7742496599599367 -10.74622754693981 -4.105453412322339 -9.843183215264197 0 -2.9398515361411377 -10.294705381102004 1.25 -0.3695734691097986 2.7720191844799946
# line: t -> h, in=1
0 0 -1.7742496599599367 -10.74622754693981 37.885903485233115 -26.109482026458895 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'follower3_slice0_sketch' edges [20]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 35.4 -1.5430040058161952e-15 35.4 -1.5430040058161952e-15 0 48.0 0.0 12.6 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 2 (hole): sketch 'follower3_slice0_sketch' edges [21]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 -2.75 -3.3676674730115375e-16 -2.75 -3.3676674730115375e-16 0 0.0 0.0 2.75 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'triple-cam' <-> 'folllower1'
1 2 0.001
# pair: 'triple-cam' <-> 'follower2'
1 3 0.001
# pair: 'triple-cam' <-> 'follower3'
1 4 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
6.65 1 1 1.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.0 0.0 1.75 1.75 1.75
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.1 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-30.0 90.0 -8.0 91.0
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
0.0
