#!/usr/bin/env python3
"""Apply the Obsidian AIV Section Breaks Habakkuk outline to HAB.usx (Kevin 28 Nov 2026).
1. Remove the 7 s1-derived ms1 + mr paras (keep the s1 headings, d, qd).
2. Insert the Obsidian structure: ms1 Part I / Part II, ms2 cycles,
   ms3 complaints/answers/taunt-song, ms4 woes — each with an mr range.
3. Change HAB 1:1 from `p` to `d` (the superscription "The burden/oracle
   that Habakkuk the prophet saw").
NOT changed: HAB 2:20 stays poetry (the Obsidian `b` + `cls` closing is a
structural note, not a separate para); the 3:19 qd text stays as-is
(verse text is not changed).
Run with --apply to write; otherwise dry-run.
"""
import sys, xml.etree.ElementTree as ET

PATH = "/home/hatch/workspace/aiv-text/usx/HAB.usx"
APPLY = "--apply" in sys.argv

# (style, title, mr_range, start_ch, start_v)
INSERTS = [
    ("ms1", "Part I: The Oracle Concerning the Chaldeans", "1:1\u20132:20", 1, 1),
    ("ms2", "First Cycle: Judah\u2019s Sin and the Chaldean Judgment", "1:2\u201311", 1, 2),
    ("ms3", "Prophet\u2019s First Complaint: Unchecked Violence in Judah", "1:2\u20134", 1, 2),
    ("ms3", "The LORD\u2019s First Answer: Raising Up the Chaldeans", "1:5\u201311", 1, 5),
    ("ms2", "Second Cycle: The Chaldean Problem and the Vision of Faith", "1:12\u20132:20", 1, 12),
    ("ms3", "Prophet\u2019s Second Complaint & Watchtower Stance", "1:12\u20132:1", 1, 12),
    ("ms3", "The LORD\u2019s Second Answer: The Appointed Vision & The Righteous by Faith", "2:2\u20135", 2, 2),
    ("ms3", "The Fivefold Taunt-Song (Five Woes Against Babylon)", "2:6\u201319", 2, 6),
    ("ms4", "First Woe: Plunder and Extortion", "2:6\u20138", 2, 6),
    ("ms4", "Second Woe: Unjust Gain and Covetousness", "2:9\u201311", 2, 9),
    ("ms4", "Third Woe: Building Cities with Bloodshed", "2:12\u201314", 2, 12),
    ("ms4", "Fourth Woe: Debauchery and Shaming Neighbors", "2:15\u201317", 2, 15),
    ("ms4", "Fifth Woe: The Folly of Idolatry", "2:18\u201319", 2, 18),
    ("ms1", "Part II: The Prayer of Habakkuk", "3:1\u201319", 3, 1),
]


def para_text(p):
    return "".join(p.itertext())


def find_verse_para(root, ch, v):
    """Return the para containing the verse sid HAB ch:v."""
    sid = f"HAB {ch}:{v}"
    for p in root.iter("para"):
        for ver in p.iter("verse"):
            if ver.get("sid") == sid:
                return p
    return None


def main():
    tree = ET.parse(PATH)
    root = tree.getroot()
    parent = {c: par for par in root.iter() for c in par}
    changes = []

    # 1. Remove existing ms1/ms2/ms3/ms4 + their following mr paras.
    #    Keep s1, d, qd, and all verse paras.
    removed = 0
    for par in list(root.iter()):
        for child in list(par):
            if child.tag != "para":
                continue
            if child.get("style") in ("ms1", "ms2", "ms3", "ms4"):
                # Remove the ms para and the mr para that follows it (if any).
                idx = list(par).index(child)
                par.remove(child)
                removed += 1
                nxt = list(par)[idx] if idx < len(list(par)) else None
                if nxt is not None and nxt.tag == "para" and nxt.get("style") == "mr":
                    par.remove(nxt)
                    removed += 1
    changes.append(f"removed {removed} existing ms/mr paras")

    # Rebuild parent map after removals.
    parent = {c: par for par in root.iter() for c in par}

    # 2. Insert the new ms headings in FORWARD document order. Each ms heading
    #    goes immediately before the para containing its start verse; headings
    #    sharing a start verse land in order (the ms2 before its ms3, etc.)
    #    because each insert goes before the verse para, after any heading
    #    already placed there.
    for style, title, rng, ch, v in INSERTS:
        vp = find_verse_para(root, ch, v)
        if vp is None:
            print(f"WARNING: start verse not found: HAB {ch}:{v} for {title!r}")
            continue
        par = parent[vp]
        idx = list(par).index(vp)
        changes.append(f"insert {style} {title!r} + mr ({rng}) before HAB {ch}:{v}")
        if APPLY:
            ms = ET.Element("para", {"style": style})
            ms.text = title
            mr = ET.Element("para", {"style": "mr"})
            mr.text = f"({rng})"
            par.insert(idx, mr)
            par.insert(idx, ms)

    # 3. HAB 1:1 `p` -> `d` (superscription).
    vp = find_verse_para(root, 1, 1)
    if vp is not None and vp.get("style") == "p":
        changes.append("HAB 1:1 `p` -> `d` (superscription)")
        if APPLY:
            vp.set("style", "d")
    elif vp is not None:
        print(f"NOTE: HAB 1:1 para is already style={vp.get('style')!r}, not changed")

    print(f"{len(changes)} change(s){' — APPLIED' if APPLY else ' (dry run)'}:")
    for c in changes:
        print("  ", c)
    if APPLY:
        tree.write(PATH, encoding="utf-8", xml_declaration=True)
        print("wrote", PATH)


if __name__ == "__main__":
    main()
