#!/usr/bin/env python3
"""Add an ms2 heading "Psalm N" to the start of every Psalm (Kevin 30 Nov).

For each chapter N (1-150) of PSA.usx, insert a single line
  <para style="ms2">Psalm N</para>
with NO following mr para (Kevin: "There is no msr for ms2 in the Book of
Psalms").

Placement: immediately after the chapter marker, except when the chapter
opens with an ms1 (Book) heading -- then after that ms1 and its following
mr, before the next para. So the ms2 sits after any ms1+mr and before any
ms3, s1, d, or verse. In particular Psalm 150's ms3 "Benediction" follows
the ms2, not the other way round.

Line-based (one <para> per line), so the rest of the file is byte-identical.
Idempotent: chapters that already carry an ms2 "Psalm N" are left alone.
Run with --dry-run to report without writing, or --apply to write.
"""
import argparse
import re

CH_RE = re.compile(r'^<chapter number="(\d+)"')
PARA_RE = re.compile(r'^<para style="([^"]+)"')
MS_HEAD = {"ms1", "ms2", "ms3", "ms4", "mr"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if not (args.dry_run or args.apply):
        ap.error("pass --dry-run or --apply")
    path = "usx/PSA.usx"
    with open(path, encoding="utf-8") as fh:
        lines = fh.readlines()
    # Find, per chapter, the line index where the ms2 goes: the first para
    # that is not an ms1/ms2/ms3/ms4/mr heading, except that an ms1+mr at
    # the very start is kept before the ms2. In practice: scan the chapter's
    # paras in order; skip a leading run of ms1/mr (Book heading + range);
    # the ms2 goes immediately before the next para after that run. If the
    # chapter does not start with ms1, the run is empty and the ms2 goes
    # before the first para of the chapter.
    inserts = {}  # chapter number -> line index before which to insert
    i = 0
    while i < len(lines):
        m = CH_RE.match(lines[i])
        if not m:
            i += 1
            continue
        ch = int(m.group(1))
        # Collect the chapter's para lines (until the next chapter marker).
        j = i + 1
        paras = []  # (line_idx, style, text)
        while j < len(lines) and not CH_RE.match(lines[j]):
            pm = PARA_RE.match(lines[j])
            if pm:
                paras.append((j, pm.group(1), lines[j]))
            j += 1
        # Skip a leading ms1, then its mr (Book heading + range).
        k = 0
        if k < len(paras) and paras[k][1] == "ms1":
            k += 1
            if k < len(paras) and paras[k][1] == "mr":
                k += 1
        if k < len(paras):
            target = paras[k][0]
            # Skip if an ms2 "Psalm N" is already there.
            already = any(
                s == "ms2" and f"Psalm {ch}" in t for (_, s, t) in paras
            )
            if not already:
                inserts[ch] = target
        i = j
    print("chapters to gain an ms2:", len(inserts))
    missing = [n for n in range(1, 151) if n not in inserts]
    print("chapters without an insertion (already have one or empty):", missing)
    if args.apply:
        out = []
        insert_at = set(inserts.values())
        # Map line index -> chapter, to write the right "Psalm N".
        idx_to_ch = {v: k for k, v in inserts.items()}
        for li, line in enumerate(lines):
            if li in insert_at:
                out.append(f'<para style="ms2">Psalm {idx_to_ch[li]}</para>\n')
            out.append(line)
        with open(path, "w", encoding="utf-8") as fh:
            fh.writelines(out)
        print("wrote", path)


if __name__ == "__main__":
    main()
