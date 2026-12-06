#!/usr/bin/env python3
"""Apply Kevin's paragraph-break rules (2026-11-30) to the AIV USX files.

Rules (insert a <para style="b" /> blank line):
  1. After every `d` para.
  2. Before every `qd` para.
  3. After the last poetry para of a poetry block, when the next para is
     not itself a poetry para. (Kevin's wording is "if it is followed by
     `p`"; this generalises to "followed by non-poetry" so that the
     Genesis 9:25 example works -- there the next para after the 9:25
     poetry is the s1 heading "Shem's Blessing and Noah's Death", not a
     `p`, and Kevin still wants a break after 9:25.) The "next para" is
     found by reading past any sN/msN headings (Kevin 6 Dec): headings
     can be hidden in the reader, so the break is decided by the next
     content line the reader will actually show, and the break itself
     goes immediately after the poetry (before any headings) so it
     survives heading-hiding.
  4. After the final `li...` para of a list sequence, when the next para
     is not itself an `li...` para.

Dedup: no break is inserted where one already stands (next/prev para is
already a `b`), and at most one break is inserted in any one gap. No break
is inserted across a chapter boundary.

The `d` rule EXCLUDES Psalms by default (flag --include-psa-d to include
it): PR #35 removed the blank line between the Psalms superscripts (d)
and verse 1, and re-adding it would reverse that ruling. The 16 non-Psalms
`d` (GEN 9, 2SA 3, HAB 2, ISA 1, ZEC 1) are still covered.

Line-based (one <para> per line in these files), so the XML formatting of
the rest of each file is preserved exactly. Run with --dry-run to report
counts without writing, or --apply to write. Verifies afterwards with the
reader rebuild (run tools/build_reader.py && tools/verify_reader.py).
"""
import argparse
import glob
import os
import re
import sys

POETRY = {"q", "q1", "q2", "q3", "q4", "qr", "qc", "qm", "qs"}
HEADING = {"s1", "s2", "s3", "s4", "ms1", "ms2", "ms3", "ms4"}
LI_RE = re.compile(r"^li\d?$")
PARA_RE = re.compile(r'^<para style="([^"]+)"')
CH_RE = re.compile(r'^<chapter number="(\d+)"')

B_LINE = '<para style="b" />\n'


def analyse(path, book, include_psa_d):
    """Return (insert_after, counts) for one file.

    insert_after: set of 0-based line indices after which a <b> line goes.
    counts: dict rule -> number of breaks this file would gain.
    """
    with open(path, encoding="utf-8") as fh:
        lines = fh.readlines()
    # para entries: (line_idx, style, chapter)
    paras = []
    chapter = None
    for i, line in enumerate(lines):
        m = CH_RE.match(line)
        if m:
            chapter = m.group(1)
            continue
        m = PARA_RE.match(line)
        if m:
            paras.append((i, m.group(1), chapter))
    insert_after = set()
    counts = {"after_d": 0, "before_qd": 0, "after_poetry": 0, "after_li": 0}
    for j, (li, style, ch) in enumerate(paras):
        prev = paras[j - 1] if j > 0 else None
        nxt = paras[j + 1] if j + 1 < len(paras) else None
        same_next = nxt is not None and nxt[2] == ch
        same_prev = prev is not None and prev[2] == ch
        # 1. after every d (Psalms excluded unless --include-psa-d)
        if style == "d" and (include_psa_d or book != "PSA"):
            if same_next and nxt[1] != "b" and li not in insert_after:
                insert_after.add(li)
                counts["after_d"] += 1
        # 2. before every qd (insert after the previous para)
        if style == "qd":
            if same_prev and prev[1] != "b" and prev[0] not in insert_after:
                insert_after.add(prev[0])
                counts["before_qd"] += 1
        # 3. after a poetry block. Read past sN/msN headings to the next
        #    content line (Kevin 6 Dec): headings can be hidden in the
        #    reader, so the break must be decided by what the reader will
        #    actually show next, not by a heading that may not display.
        #    The break itself still goes immediately after the poetry
        #    (before any headings) so it survives heading-hiding.
        if style in POETRY:
            k = j + 1
            while k < len(paras) and paras[k][1] in HEADING and paras[k][2] == ch:
                k += 1
            eff = paras[k] if k < len(paras) else None
            if (eff is not None and eff[2] == ch and eff[1] not in POETRY
                    and eff[1] != "b" and li not in insert_after):
                insert_after.add(li)
                counts["after_poetry"] += 1
        # 4. after the final li of a sequence
        if LI_RE.match(style):
            if same_next and not LI_RE.match(nxt[1]) and nxt[1] != "b" and li not in insert_after:
                insert_after.add(li)
                counts["after_li"] += 1
    return lines, insert_after, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--include-psa-d", action="store_true",
                    help="also put a break after the Psalms superscripts (d)")
    ap.add_argument("--book", default=None, help="only this book, e.g. GEN")
    args = ap.parse_args()
    if not (args.dry_run or args.apply):
        ap.error("pass --dry-run or --apply")
    files = sorted(glob.glob(os.path.join("usx", "*.usx")))
    total = {"after_d": 0, "before_qd": 0, "after_poetry": 0, "after_li": 0}
    changed = []
    for path in files:
        book = os.path.basename(path).replace(".usx", "")
        if args.book and book != args.book:
            continue
        lines, insert_after, counts = analyse(path, book, args.include_psa_d)
        for k in total:
            total[k] += counts[k]
        if not insert_after:
            continue
        changed.append((book, len(insert_after), counts))
        if args.apply:
            out = []
            for i, line in enumerate(lines):
                out.append(line)
                if i in insert_after:
                    out.append(B_LINE)
            with open(path, "w", encoding="utf-8") as fh:
                fh.writelines(out)
    print("breaks by rule:", total, " TOTAL:", sum(total.values()))
    print("files changed:", len(changed))
    for book, n, counts in changed:
        print(f"  {book}: +{n}  {counts}")
    if args.dry_run:
        print("(dry run -- nothing written)")


if __name__ == "__main__":
    main()
