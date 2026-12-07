#!/usr/bin/env python3
"""Add a blank-line break after every poetry line (q1/q2) in Psalms.

Kevin, 6 Dec 2026: "All Psalms Line break after 'q'." The Psalms' poetry
uses q1 and q2 (plain `q` does not occur in PSA.usx), so a break is added
after every q1/q2 paragraph.

Rules (line-based; PSA.usx holds one para per line):
- Insert `<para style="b" />` on its own line after a q1/q2 para, unless:
  - the next line is already a `<para style="b" />` (dedup), or
  - the next line starts a new chapter (`<chapter`), i.e. no break across
    a chapter boundary.
- Breaks are added even when the next para is a heading or a qr (Selah /
  refrain): Kevin's instruction supersedes the read-past-headings rule
  for Psalms, since he wants a break after every poetry line.

Usage:
    python3 tools/add_psalm_q_breaks.py --dry-run   # report counts only
    python3 tools/add_psalm_q_breaks.py --apply    # rewrite usx/PSA.usx
"""
import argparse
import sys

USX_PATH = "usx/PSA.usx"


def process(path, apply):
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    out = []
    added = 0
    skipped_b = 0
    skipped_chapter = 0
    for i, line in enumerate(lines):
        out.append(line)
        stripped = line.lstrip()
        if not (stripped.startswith('<para style="q1"') or
                stripped.startswith('<para style="q2"')):
            continue
        # This line is a q1 or q2 para. Decide whether a break follows.
        if i + 1 >= len(lines):
            skipped_chapter += 1
            continue
        nxt = lines[i + 1].lstrip()
        if nxt.startswith('<para style="b"'):
            skipped_b += 1
            continue
        if nxt.startswith("<chapter"):
            skipped_chapter += 1
            continue
        out.append('<para style="b" />')
        added += 1
    if apply:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(out))
    return added, skipped_b, skipped_chapter


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if not (args.dry_run or args.apply):
        ap.error("pass --dry-run or --apply")
    added, skipped_b, skipped_chapter = process(USX_PATH, args.apply)
    print(f"q-breaks to add: {added}")
    print(f"already followed by b (skipped): {skipped_b}")
    print(f"chapter-boundary (skipped): {skipped_chapter}")
    if args.apply:
        print(f"Wrote {USX_PATH}")


if __name__ == "__main__":
    main()
