# hipair configuration-space input — exported from FreeCAD
# document 'rt_ratchet' by the FreeCAD-HIPAIR-Addon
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

# ── part 0: FreeCAD container 'sector-ratchet' (object sector_ratchet) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
sector-ratchet 1 255 0 0 10 3.0 0.0 0.0 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'sector_ratchet_slice0' (sketch 'sector_ratchet_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'sector_ratchet_slice0_sketch' edges [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]
1        # 1 segment group (offsets were expanded on import)
32        # segments in this boundary
# line: t -> h, in=1
0 0 2.5666714652173015 -2.07417387769848 3.063331549756115 -2.5721585908082725 1
# line: t -> h, in=1
0 0 3.063331549756115 -2.5721585908082725 3.165047212234682 -0.9340641464123036 1
# line: t -> h, in=1
0 0 3.165047212234682 -0.9340641464123036 3.8144717982336176 -1.204078444487897 1
# line: t -> h, in=1
0 0 3.8144717982336176 -1.204078444487897 3.2815732124137575 0.34824838385257373 1
# line: t -> h, in=1
0 0 3.2815732124137575 0.34824838385257373 3.984893293703008 0.34731173000748106 1
# line: t -> h, in=1
0 0 3.984893293703008 0.34731173000748106 2.8985094385380856 1.5775432545553576 1
# line: t -> h, in=1
0 0 2.8985094385380856 1.5775432545553576 3.548650908353777 1.845826841997893 1
# line: t -> h, in=1
0 0 3.548650908353777 1.845826841997893 2.07417387769848 2.5666714652173015 1
# line: t -> h, in=1
0 0 2.07417387769848 2.5666714652173015 2.5721585908082725 3.063331549756115 1
# line: t -> h, in=1
0 0 2.5721585908082725 3.063331549756115 0.9340641464123038 3.165047212234682 1
# line: t -> h, in=1
0 0 0.9340641464123038 3.165047212234682 1.2040784444878971 3.814471798233617 1
# line: t -> h, in=1
0 0 1.2040784444878971 3.814471798233617 -0.34824838385257373 3.2815732124137575 1
# line: t -> h, in=1
0 0 -0.34824838385257373 3.2815732124137575 -0.34731173000748106 3.984893293703008 1
# line: t -> h, in=1
0 0 -0.34731173000748106 3.984893293703008 -1.5775432545553576 2.8985094385380856 1
# line: t -> h, in=1
0 0 -1.5775432545553576 2.8985094385380856 -1.845826841997893 3.5486509083537774 1
# line: t -> h, in=1
0 0 -1.845826841997893 3.5486509083537774 -2.5666714652173015 2.0741738776984806 1
# line: t -> h, in=1
0 0 -2.5666714652173015 2.0741738776984806 -3.0633315497561147 2.572158590808273 1
# line: t -> h, in=1
0 0 -3.0633315497561147 2.572158590808273 -3.165047212234682 0.934064146412304 1
# line: t -> h, in=1
0 0 -3.165047212234682 0.934064146412304 -3.814471798233617 1.2040784444878976 1
# line: t -> h, in=1
0 0 -3.814471798233617 1.2040784444878976 -3.281573212413758 -0.3482483838525734 1
# line: t -> h, in=1
0 0 -3.281573212413758 -0.3482483838525734 -3.9848932937030086 -0.34731173000748083 1
# line: t -> h, in=1
0 0 -3.9848932937030086 -0.34731173000748083 -2.898509438538086 -1.5775432545553574 1
# line: t -> h, in=1
0 0 -2.898509438538086 -1.5775432545553574 -3.5486509083537783 -1.8458268419978907 1
# line: t -> h, in=1
0 0 -3.5486509083537783 -1.8458268419978907 -2.0741738776984815 -2.5666714652173 1
# line: t -> h, in=1
0 0 -2.0741738776984815 -2.5666714652173 -2.572158590808273 -3.0633315497561147 1
# line: t -> h, in=1
0 0 -2.572158590808273 -3.0633315497561147 -0.9340641464123042 -3.165047212234682 1
# line: t -> h, in=1
0 0 -0.9340641464123042 -3.165047212234682 -1.2040784444878958 -3.8144717982336176 1
# line: t -> h, in=1
0 0 -1.2040784444878958 -3.8144717982336176 0.3482483838525747 -3.2815732124137575 1
# line: t -> h, in=1
0 0 0.3482483838525747 -3.2815732124137575 0.34731173000748394 -3.984893293703008 1
# line: t -> h, in=1
0 0 0.34731173000748394 -3.984893293703008 1.5775432545553598 -2.8985094385380847 1
# line: t -> h, in=1
0 0 1.5775432545553598 -2.8985094385380847 1.8458268419978971 -3.5486509083537747 1
# line: t -> h, in=1
0 0 1.8458268419978971 -3.5486509083537747 2.5666714652173015 -2.07417387769848 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'sector_ratchet_slice0_sketch' edges [32]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.6599999666213989 0.0 0.6599999666213989 0.0 0 0.0 0.0 0.6599999666213989 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# ── part 1: FreeCAD container 'ratchet' (object ratchet) ──
# name nslices  r g b a   p0..p6
#   motion p0=3.0 (rotation about origin), origin (p1,p2) <- HipairOrigin,
#   color <- HipairColor; p4/p5/p6 <- HipairPars (raw)
ratchet 1 0 255 0 5 3.0 6.3 3.6 0.0 -3.141592653589793 3.141592653589793 0.0
# slice 0 <- Part::Extrusion 'ratchet_slice0' (sketch 'ratchet_slice0_sketch'): z 0.0 .. 1.0
# nboundaries lb ub
2 0.0 1.0
#   boundary 0 (outer boundary): sketch 'ratchet_slice0_sketch' edges [0, 1, 2, 3]
1        # 1 segment group (offsets were expanded on import)
4        # segments in this boundary
# line: t -> h, in=1
0 0 0.3499999940395355 -0.3499999940395355 0.3499999940395355 0.3499999940395355 1
# line: t -> h, in=1
0 0 0.3499999940395355 0.3499999940395355 -5.0 0.3499999940395355 1
# line: t -> h, in=1
0 0 -5.0 0.3499999940395355 -5.25107479095459 -0.3499999940395355 1
# line: t -> h, in=1
0 0 -5.25107479095459 -0.3499999940395355 0.3499999940395355 -0.3499999940395355 1
1 0.0    # 1 offset, 0.0 (no replication)
#   boundary 1 (hole): sketch 'ratchet_slice0_sketch' edges [4]
1        # 1 segment group (offsets were expanded on import)
1        # segments in this boundary
# full circle (t == h is the seam point), in=0
0 1 0.11666666716337204 0.0 0.11666666716337204 0.0 0 0.0 0.0 0.11666666716337204 -3.141592653589793 3.141592653589793
1 0.0    # 1 offset, 0.0 (no replication)

# contact pairs: ia ib acc  <- HipairModel.HipairPairs (embedded at
# import: FreeCAD assemblies don't model which part pairs interact)
# pair: 'sector-ratchet' <-> 'ratchet'
0 1 0.001

# motion/animation records <- HipairModel.HipairMotions
1        # number of motion records
0.4 2 0 1.0 1 10.0

# initial configuration c0[i] — derived from each part's LIVE
# Placement (move a part in FreeCAD and its c0 moves here)
0.5900000000000001 -0.06
# two trailing floats <- HipairModel.HipairFloat2 (kept verbatim)
0.01 0.001
# workspace bbox: xmin xmax ymin ymax <- HipairModel.HipairBBox
-4.099999904632568 6.900000095367432 -5.5 5.5
# trailing tokens <- HipairModel.HipairTail (kept verbatim)
1.0
