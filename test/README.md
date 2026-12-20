# Round-trip export products (issue #3 / hipair #36)

The 25 `*.export.hip` files here are the **generated round-trip products** for
direct inspection: each is HIPAIR's example `ex/<name>.hip` imported into
FreeCAD (assembly build, importer #2) and exported back out of the live
document by `hipair/exporter/exporter.py`. All 25 pass the structural parity
check against their originals (`reader.parse_model` compare, tol 1e-5; see the
README's *Round-trip export* section).

The example mechanisms come from the HIPAIR distribution by Elisha Sacks and
Leo Joskowicz (<https://www.cs.purdue.edu/archives/2008/eps/hipair.html>).
These exports of them are included under the LGPL-2.1-or-later with Elisha
Sacks's permission (2026-12-15).

The `#` comments inside each file map every block back to the FreeCAD object
it came from. They are understood by the js_v2 parser and this importer's
reader — **not** by the original C++ parser.

Regenerate (from the addon root, with a folder of the HIPAIR example files):

```
HIPAIR_EX=/path/to/ex HIPAIR_RT_OUT=test freecadcmd tools/roundtrip_check.py
```

Generated with the code at the commit that adds them — they are review
artifacts, not hand-written; regenerate rather than edit.

## `gear8_tau0.01.export.hip` — buried-face regression fixture (#72)

Not a round-trip product: two eight-tooth Gear Workbench involute gears
(module 3), built in FreeCAD 1.1.1 and exported with their flanks sampled to
line segments at tolerance 0.01. The reference algorithm emits 280 faces for
the pair; 8 of them are buried faces larger than the area threshold the
phantom drop used to apply, so they showed as free space.
`tools/prefilter_gap_check.py` asserts that the addon keeps exactly 136 regions
for it and that none of them is buried.
