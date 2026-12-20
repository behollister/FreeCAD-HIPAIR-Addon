# -*- coding: utf-8 -*-
# Headless check for the paged Help panel (#65).
# (c) 2026 Brad Eric Hollister.  LGPL-2.1-or-later.
# Co-authored with Claude (model Opus 4.8, effort xhigh).
#
#   freecadcmd tools/help_pages_check.py
#
# The dock is GUI-only; this exercises the page machinery (help_pages /
# toc_html / page_html / _navigate routing is trivial) and the content
# requirements: the Set Motion Program command section exists, the command
# numbering is contiguous, every page carries the style block and valid
# navigation, and the Contents page links every section.

import os
import re
import sys

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _HERE)

import FreeCAD

from hipair.guide import help_panel

FAILS = []


def _log(m):
    FreeCAD.Console.PrintMessage(str(m) + "\n")


def check(cond, msg):
    _log(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def main():
    doc = help_panel._HELP_HTML

    # ---- content: the motion-program section + contiguous numbering ---------
    check("<h3>7 — Set Motion Program…</h3>" in doc,
          "the Help documents Set Motion Program… (command 7)")
    check("one row per motion" in doc.replace("\n", " ")
          and "spans" in doc,
          "the motion section explains the span table")
    nums = [int(m) for m in re.findall(r"<h3>(\d+) — ", doc)]
    check(nums == list(range(1, len(nums) + 1)) and len(nums) == 11,
          "command sections numbered contiguously 1..11 (got %s)" % nums)
    check("▶ Play" in doc, "the c-space controls table covers playback")

    # ---- pages: split, style, navigation ------------------------------------
    pages = help_panel.help_pages()
    check(len(pages) >= 8, "the help splits into sections (%d pages)" % len(pages))
    check(all(t and h.startswith("<h2>") for t, h in pages),
          "every page has a title and starts at its <h2>")
    titles = [t for t, _h in pages]
    check(len(set(titles)) == len(titles), "page titles are unique")

    style = help_panel._style_block()
    check(style.startswith("<style>") and style.endswith("</style>"),
          "the style block is extracted whole")

    toc = help_panel.toc_html()
    check(all(('page:%d' % i) in toc for i in range(len(pages))),
          "the Contents page links every section")
    check(style in toc, "the Contents page carries the style block")

    ok_nav = True
    for i in range(len(pages)):
        ph = help_panel.page_html(i)
        if style not in ph or 'page:toc' not in ph:
            ok_nav = False
        if i > 0 and ('page:%d' % (i - 1)) not in ph:
            ok_nav = False
        if i < len(pages) - 1 and ('page:%d' % (i + 1)) not in ph:
            ok_nav = False
        if pages[i][1] not in ph:
            ok_nav = False
    check(ok_nav, "every page: style + Contents link + prev/next in bounds + "
                  "its own section content")
    check('page:%d' % len(pages) not in help_panel.page_html(len(pages) - 1),
          "the last page has no dangling next link")
    check(help_panel.page_html(999) == toc,
          "an out-of-range page falls back to Contents")

    # ---- UI-text rule: no issue references in the panel content -------------
    check("issue #" not in doc and "github.com" not in doc,
          "no issue references / repo links in the user-facing help")

    _log("\n%s — %d failure(s)" % ("OK" if not FAILS else "FAILURES", len(FAILS)))
    return 1 if FAILS else 0


sys.exit(main())
