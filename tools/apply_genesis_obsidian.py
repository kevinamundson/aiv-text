#!/usr/bin/env python3
"""Apply the Obsidian AIV Section Breaks to GEN.usx (Kevin 28 Nov 2026):
1. ms1 'The Written Record of X' -> 'Record of X' (8 headings).
2. The 8 Genesis colophons (toledoth formulas + colophon verses) -> `cls`.
   Joseph's 50:22a is narrative prose (a `p` para), not a colophon para,
   so it is left alone.
3. Insert the three ms3 Genealogy-and-Settlement headings for Gen 10
   (Japheth 10:2-5, Ham 10:6-20, Shem 10:21-31) with mr ranges, before the
   corresponding s1 headings. The s1 headings stay.
Run with --apply to write; otherwise dry-run.
"""
import sys, xml.etree.ElementTree as ET

PATH = "/home/hatch/workspace/aiv-text/usx/GEN.usx"
APPLY = "--apply" in sys.argv

RENAMES = {
    "The Written Record of God": "Record of God",
    "The Written Record of Adam": "Record of Adam",
    "The Written Record of Noah": "Record of Noah",
    "The Written Record of Shem": "Record of Shem",
    "The Written Record of Terah": "Record of Terah",
    "The Written Record of Isaac, Abraham\u2019s Son": "Record of Isaac, Abraham\u2019s Son",
    "The Written Record of Jacob": "Record of Jacob",
    "The Written Record of Joseph": "Record of Joseph",
}

# (style, identifier) -> new style. Identifier is the verse sid for `d` paras,
# or the opening text for `qd` paras.
COLOPHONS = [
    ("d", "GEN 2:4"),
    ("qd", "This is the book of the generations of Adam."),
    ("d", "GEN 6:9"),
    ("d", "GEN 11:10"),
    ("d", "GEN 11:27"),
    ("d", "GEN 25:19"),
    ("qd", "He is Esau, the father of Edom."),
    ("d", "GEN 37:2"),
]

# ms3 insertions: (anchor s1 title, ms3 title, mr range)
MS3 = [
    ("The Japhethites", "The Genealogy and Settlement of Japheth", "10:2\u20135"),
    ("The Hamites", "The Genealogy and Settlement of Ham", "10:6\u201320"),
    ("The Semites", "The Genealogy and Settlement of Shem", "10:21\u201331"),
]

NS = ""  # USX has no namespace


def para_text(p):
    return "".join(p.itertext())


def main():
    tree = ET.parse(PATH)
    root = tree.getroot()
    changes = []

    # 1. Rename ms1 headings.
    for p in root.iter("para"):
        if p.get("style") == "ms1":
            t = para_text(p).strip()
            if t in RENAMES:
                changes.append(f"ms1 {t!r} -> {RENAMES[t]!r}")
                if APPLY:
                    # Replace the text node (ms1 paras hold plain text).
                    for child in list(p):
                        p.remove(child)
                    p.text = RENAMES[t]

    # 2. Colophons -> cls.
    for style, ident in COLOPHONS:
        found = None
        for p in root.iter("para"):
            if p.get("style") != style:
                continue
            if style == "d":
                sid = next((v.get("sid") for v in p.iter("verse") if v.get("sid")), None)
                if sid == ident:
                    found = p
                    break
            else:  # qd: match by contained text (the 5:1a para begins with a `va` "5:1a")
                if ident in para_text(p):
                    found = p
                    break
        if found is None:
            print(f"WARNING: colophon not found: {style} {ident!r}")
            continue
        changes.append(f"{style} -> cls: {ident!r} ({para_text(found)[:50]!r})")
        if APPLY:
            found.set("style", "cls")

    # 3. Insert ms3 + mr before the Gen 10 s1 headings.
    # Build a parent map (ElementTree has no getparent).
    parent = {c: par for par in root.iter() for c in par}
    for anchor, title, rng in MS3:
        target = None
        for p in root.iter("para"):
            if p.get("style") == "s1" and para_text(p).strip() == anchor:
                target = p
                break
        if target is None:
            print(f"WARNING: s1 anchor not found: {anchor!r}")
            continue
        # Skip if an ms3 with this title already precedes it.
        par = parent[target]
        idx = list(par).index(target)
        already = any(
            list(par)[i].get("style") == "ms3"
            and para_text(list(par)[i]).strip() == title
            for i in range(max(0, idx - 3), idx)
        )
        if already:
            print(f"skip (already present): ms3 {title!r}")
            continue
        changes.append(f"insert ms3 {title!r} + mr ({rng}) before s1 {anchor!r}")
        if APPLY:
            ms3 = ET.Element("para", {"style": "ms3"})
            ms3.text = title
            mr = ET.Element("para", {"style": "mr"})
            mr.text = f"({rng})"
            par.insert(idx, mr)
            par.insert(idx, ms3)

    print(f"{len(changes)} change(s){' — APPLIED' if APPLY else ' (dry run)'}:")
    for c in changes:
        print("  ", c)
    if APPLY:
        tree.write(PATH, encoding="utf-8", xml_declaration=True)
        print("wrote", PATH)


if __name__ == "__main__":
    main()
