#!/usr/bin/env python3
"""Compare the AIV reader TOC (read/toc-data.js, from the USX) against the
AIV Section Breaks note in Obsidian. Reports, per book, which ms/d/qd headings
match, which are only in Obsidian (not yet applied to the USX), which are only
in the TOC/USX, and where titles or ranges differ.

ms1 is the only bold level in the report (Kevin 28 Nov).
"""
import json, re, sys

OBSIDIAN = "/home/hatch/uploads/471C0F08-D4A9-4D18-AA47-CC9D5E9DB6EA/AIV Section Breaks.md"
TOC = "/home/hatch/workspace/aiv-text/read/toc-data.js"

BOOKS = {
    "Genesis": "GEN", "Exodus": "EXO", "Leviticus": "LEV", "Numbers": "NUM",
    "Deuteronomy": "DEU", "Joshua": "JOS", "Judges": "JDG",
    "1 Samuel": "1SA", "2 Samuel": "2SA",
    "Isaiah": "ISA", "Jeremiah": "JER", "Ezekiel": "EZK",
    "Hosea": "HOS", "Joel": "JOL", "Amos": "AMO", "Obadiah": "OBA",
    "Jonah": "JON", "Micah": "MIC", "Nahum": "NAM", "Habakkuk": "HAB",
    "Zephaniah": "ZEP", "Haggai": "HAG", "Zechariah": "ZEC", "Malachi": "MAL",
    "Psalms": "PSA", "Proverbs": "PRO", "Job": "JOB", "Song of Songs": "SNG",
    "Ruth": "RUT", "Lamentations": "LAM", "Ecclesiastes": "ECC",
    "Esther": "EST", "Daniel": "DAN", "Ezra": "EZR", "Nehemiah": "NEH",
    "1 Chronicles": "1CH", "2 Chronicles": "2CH",
    "Matthew": "MAT", "Mark": "MRK", "Luke": "LUK", "John": "JHN",
    "Acts": "ACT", "Romans": "ROM", "1 Corinthians": "1CO",
    "2 Corinthians": "2CO", "Galatians": "GAL", "Ephesians": "EPH",
    "Philippians": "PHP", "Colossians": "COL", "1 Thessalonians": "1TH",
    "2 Thessalonians": "2TH", "1 Timothy": "1TI", "2 Timothy": "2TI",
    "Titus": "TIT", "Philemon": "PHM", "Hebrew": "HEB", "James": "JAS",
    "1 Peter": "1PE", "2 Peter": "2PE", "1 John": "1JN", "2 John": "2JN",
    "3 John": "3JN", "Jude": "JUD", "Revelation": "REV",
}

def norm_title(s):
    """Strip markdown bold/italics, collapse whitespace, drop a trailing period.
    Curly apostrophes become straight ones (Obsidian uses ’, the USX uses ')."""
    s = re.sub(r"\*+", "", s or "")
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.rstrip(".")
    return s

def norm_range(s):
    """Normalize a range for comparison: strip a leading book name, drop a
    trailing parenthetical annotation, no spaces, en-dash only."""
    s = s or ""
    s = re.sub(r"^\s*(?:1|2|3)\s*[A-Za-z]+\s+", "", s)
    s = re.sub(r"\s*_\([^)]*\)_\s*$", "", s)
    s = re.sub(r"\s+", "", s)
    s = s.replace("\u2013", "-").replace("\u2014", "-")
    return s

def norm_ref(s):
    """Normalize a d/qd reference to its starting chapter:verse: strip a
    trailing verse-part letter ('23:1a' -> '23:1') and take the start of a
    range ('9:56-57' -> '9:56')."""
    s = norm_range(s)
    s = s.split("-")[0]
    s = re.sub(r"[a-z]$", "", s)
    return s

def parse_obsidian(path):
    """Return {book_code: [(type, title, range_str), ...]} in document order.
    Only lines carrying a `ms1`/`ms2`/`ms3`/`ms4`/`d`/`qd` marker are entries.
    Unmarked sub-headings (e.g. Lamentations' Laments, Esther's Episodes,
    'Deborah's Victory Song') are collected separately and reported as notes."""
    text = open(path, encoding="utf-8").read()
    obs = {}
    unmarked = {}
    cur = None
    for line in text.splitlines():
        # Book headings: ### Genesis, #### 1 Samuel, ##### Ezra, ## Revelation, etc.
        m = re.match(r"^#{2,5}\s+(.+?)\s*$", line)
        if m:
            name = m.group(1).strip()
            # Strip any trailing parenthetical/colon
            name = re.sub(r"\s*[:(\[].*$", "", name).strip()
            if name in BOOKS:
                cur = BOOKS[name]
                obs.setdefault(cur, [])
                unmarked.setdefault(cur, [])
            elif name == "Kings":
                cur = "KINGS"  # spans 1KI/2KI; resolved by the range's book name
                obs.setdefault(cur, [])
                unmarked.setdefault(cur, [])
            elif name in ("Samuel", "The Twelve", "Poetic Books", "Megilloth",
                          "Ezra/Nehemiah", "Chronicles"):
                cur = None  # a grouping header, not a book
            continue
        if cur is None:
            continue
        # Entry lines: - `ms1` **Title** -> range  |  - `ms1` Title (range)
        m = re.match(r"^\s*[-*]\s+`?(ms[1-4]|d|qd)`?\s+(.*)$", line)
        if not m:
            # Unmarked sub-heading with a range (Lamentations, Esther, etc.)
            m2 = re.match(r"^\s*[-*]\s+(.+?)\s*(?:->|→)\s*([\d:–—\-a-zA-Z ]+)\s*$", line)
            if m2 and re.search(r"\d", m2.group(2)):
                unmarked[cur].append((m2.group(1).strip(), m2.group(2).strip()))
            continue
        typ, rest = m.group(1), m.group(2).strip()
        # Split title and range on "->" / "→" or a trailing parenthesised range.
        title, rng = rest, ""
        m2 = re.search(r"\s*(?:->|→)\s*(.+?)\s*$", rest)
        if m2:
            title, rng = rest[:m2.start()].strip(), m2.group(1).strip()
        else:
            m3 = re.search(r"\s*\(([^()]*)\)\s*$", rest)
            if m3 and re.search(r"\d", m3.group(1)):
                title, rng = rest[:m3.start()].strip(), m3.group(1).strip()
        # A parenthesised reference inside the title (e.g. `d` Superscript (10:1))
        if not rng:
            m4 = re.search(r"\(([^()]*)\)\s*$", title)
            if m4 and re.search(r"\d", m4.group(1)):
                rng = m4.group(1).strip()
                title = title[:m4.start()].strip()
        # Bare-reference d/qd (e.g. `d` 23:1a, `d` 22:1–2:1a): the "title"
        # IS the reference, so it becomes the range.
        if not rng and re.match(r"^\d+:\d+", title):
            rng = title
            title = ""
        title = norm_title(title)
        obs[cur].append((typ, title, rng))
    return obs, unmarked

def load_toc(path):
    t = open(path, encoding="utf-8").read()
    return json.loads(t.split("window.AIV_TOC=", 1)[1].rstrip().rstrip(";"))

def main():
    obs, unmarked = parse_obsidian(OBSIDIAN)
    toc = load_toc(TOC)
    # Resolve the Kings section into 1KI/2KI by the book named in each range.
    if "KINGS" in obs:
        kings = obs.pop("KINGS")
        for typ, title, rng in kings:
            if rng.startswith("1 Kings"):
                obs.setdefault("1KI", []).append((typ, title, rng[len("1 Kings"):].strip()))
            elif rng.startswith("2 Kings"):
                obs.setdefault("2KI", []).append((typ, title, rng[len("2 Kings"):].strip()))
            elif "1 Kings" in rng and "2 Kings" in rng:
                # Cross-book span (Epoch II): list under both, flagged.
                obs.setdefault("1KI", []).append((typ, title + " [spans 1KI–2KI]", rng))
                obs.setdefault("2KI", []).append((typ, title + " [spans 1KI–2KI]", rng))
            else:
                obs.setdefault("1KI", []).append((typ, title, rng))
    print("=" * 78)
    print("TOC CHECK — AIV Section Breaks (Obsidian) vs reader TOC (USX)")
    print("ms1 is the only bold level. d/qd are compared by reference only")
    print("(Obsidian uses generic labels — Superscript / Postscript / Colophon —")
    print("while the TOC carries the actual words).")
    print("=" * 78)
    all_books = sorted(set(list(obs.keys()) + list(toc.keys())))
    tot_match = tot_obs_only = tot_toc_only = tot_range_diff = 0
    for b in all_books:
        o_entries = obs.get(b, [])
        t_entries = toc.get(b, [])
        if not o_entries and not t_entries:
            continue
        # Index TOC ms entries by normalized (title) and by range; d/qd by (type, ref).
        t_ms = {}
        t_dq = {}
        for e in t_entries:
            if e[0] in ("ms1", "ms2", "ms3", "ms4"):
                t_ms.setdefault(norm_title(e[1]), []).append(e)
            else:
                t_dq[(e[0], e[4])] = e
        o_ms = [e for e in o_entries if e[0].startswith("ms")]
        o_dq = [e for e in o_entries if e[0] in ("d", "qd")]
        matched, obs_only, toc_only, range_diff = [], [], [], []
        used_t = set()
        for typ, title, rng in o_ms:
            cands = t_ms.get(norm_title(title), [])
            hit = None
            for c in cands:
                if id(c) in used_t:
                    continue
                if norm_range(c[4]) == norm_range(rng):
                    hit = c
                    break
            if hit:
                matched.append((typ, title, rng))
                used_t.add(id(hit))
            else:
                # Same title, different range?
                alt = [c for c in cands if id(c) not in used_t]
                if alt:
                    range_diff.append((typ, title, rng, alt[0][4]))
                    used_t.add(id(alt[0]))
                else:
                    obs_only.append((typ, title, rng))
        for e in t_entries:
            if e[0] in ("ms1", "ms2", "ms3", "ms4") and id(e) not in used_t:
                toc_only.append(e)
        # d/qd by (type, ref) — references normalized to starting ch:v.
        dq_match = dq_obs_only = dq_toc_only = 0
        used_dq = set()
        for typ, title, rng in o_dq:
            found = None
            for k, e in t_dq.items():
                if k[0] == typ and norm_ref(k[1]) == norm_ref(rng) and k not in used_dq:
                    found = k
                    break
            if found:
                dq_match += 1
                used_dq.add(found)
            else:
                dq_obs_only += 1
        for k in t_dq:
            if k not in used_dq:
                dq_toc_only += 1
        tot_match += len(matched)
        tot_obs_only += len(obs_only)
        tot_toc_only += len(toc_only)
        tot_range_diff += len(range_diff)
        status = []
        if obs_only or range_diff or toc_only or dq_obs_only or dq_toc_only:
            status.append("DIFFERS")
        print(f"\n## {b} — Obsidian ms {len(o_ms)} / TOC ms {len([e for e in t_entries if e[0].startswith('ms')])} | "
              f"d/qd Obsidian {len(o_dq)} / TOC {len(t_dq)} {' '.join(status)}")
        for typ, title, rng in matched:
            print(f"  = {typ} {title} — {rng}")
        for typ, title, rng, trng in range_diff:
            print(f"  ! {typ} {title} — Obsidian {rng} vs TOC {trng}")
        for typ, title, rng in obs_only:
            print(f"  - OBSIDIAN ONLY {typ} {title} — {rng}")
        for e in toc_only:
            print(f"  + TOC ONLY {e[0]} {e[1]} — {e[4]}")
        if dq_match or dq_obs_only or dq_toc_only:
            print(f"  d/qd by reference: match {dq_match}, Obsidian-only {dq_obs_only}, TOC-only {dq_toc_only}")
        if unmarked.get(b):
            print(f"  (unmarked sub-headings in Obsidian, no ms/d/qd marker: {len(unmarked[b])})")
            for t2, r2 in unmarked[b][:12]:
                print(f"    ~ {t2} — {r2}")
            if len(unmarked[b]) > 12:
                print(f"    ... and {len(unmarked[b]) - 12} more")
    print("\n" + "=" * 78)
    print(f"TOTALS (ms headings): match {tot_match}, Obsidian-only {tot_obs_only}, "
          f"TOC-only {tot_toc_only}, range differs {tot_range_diff}")
    print("=" * 78)

if __name__ == "__main__":
    main()
