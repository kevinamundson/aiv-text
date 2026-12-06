#!/usr/bin/env python3
"""Refresh manifest.json hashes and counts from the current usx/*.usx files.

Keeps the existing manifest schema and per-book metadata (names, short names,
file paths) exactly. Updates each book's sha256, chapter count and verse count,
the top-level counts, and exportDate (today, America/Chicago).

Chapter and verse counts use USX <chapter sid> and <verse sid> markers, the
same method as tools/verify_reader.py.

Usage: python3 tools/build_manifest.py
"""
import datetime, hashlib, json, pathlib, sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "manifest.json"


def usx_counts(path):
    root = ET.parse(path).getroot()
    return (
        len(root.findall(".//chapter[@sid]")),
        len(root.findall(".//verse[@sid]")),
    )


def expected_manifest(manifest=None, today=None):
    """Return a refreshed copy of the manifest dict (does not write)."""
    manifest = json.loads((manifest or MANIFEST).read_text(encoding="utf-8"))
    today = today or datetime.date.today().isoformat()
    books_out = []
    total_c = total_v = 0
    for book in manifest["books"]:
        path = ROOT / book["file"]
        if not path.is_file():
            raise SystemExit(f"missing {path}")
        chapters, verses = usx_counts(path)
        entry = dict(book)
        entry["chapters"] = chapters
        entry["verses"] = verses
        entry["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        books_out.append(entry)
        total_c += chapters
        total_v += verses
    out = dict(manifest)
    out["exportDate"] = today
    out["counts"] = {
        "books": len(books_out),
        "chapters": total_c,
        "verses": total_v,
    }
    out["books"] = books_out
    return out


def main():
    out = expected_manifest()
    MANIFEST.write_text(json.dumps(out, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    c = out["counts"]
    print(f"wrote {MANIFEST}: books={c['books']} chapters={c['chapters']} "
          f"verses={c['verses']} exportDate={out['exportDate']}")


if __name__ == "__main__":
    main()
