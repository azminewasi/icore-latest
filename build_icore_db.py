#!/usr/bin/env python3
"""
build_icore_db.py
-----------------
Downloads the ICORE conference rankings from the portal and produces
a clean JSON database for use in CS Conference PubStats.

Output: icore_db.json
  venues:     list of { "acronym": "AAAI", "title": "...", "rank": "A*" },
              one entry per acronym (the best-ranked venue wins)
  duplicates: same format, the other venues that share one of those acronyms

Usage:
    pip install requests
    python build_icore_db.py

Then commit icore_db.json to your GitHub repo.
"""

import csv
import io
import json
from datetime import date

import requests

SOURCE = "ICORE2026"

# The CSV export always returns the full list, so there is no paging.
EXPORT_URL = (
    "https://portal.core.edu.au/conf-ranks/"
    f"?search=&by=all&source={SOURCE}&sort=atitle&page=1&do=Export"
)

EXTRA_VENUES = [
    {"acronym": "COLM",  "title": "Conference on Language Modeling",                            "rank": "N"},
    {"acronym": "LOG",   "title": "Learning on Graphs Conference",                               "rank": "New"},
    {"acronym": "FAccT", "title": "ACM Conference on Fairness Accountability and Transparency",  "rank": "New"},
]

RANK_ORDER = {"A*": 0, "A": 1, "B": 2, "C": 3}


def sort_key(entry: dict) -> tuple[int, str]:
    """A* first, then A, B, C, then everything else; alphabetical within each."""
    return RANK_ORDER.get(entry["rank"], 9), entry["acronym"].upper()


def parse_csv(text: str) -> list[dict]:
    """CSV columns: ID, Title, Acronym, Source, Rank, ... (no header row)."""
    entries = []
    for row in csv.reader(io.StringIO(text)):
        if not row:
            continue
        if len(row) < 5 or row[3].strip() != SOURCE:
            raise ValueError(f"Unexpected row in portal export: {row}")
        entries.append({
            "acronym": row[2].strip(),
            "title": row[1].strip(),
            "rank": row[4].strip(),
        })
    if not entries:
        raise ValueError("Portal export is empty")
    return entries


def fetch_entries() -> list[dict]:
    resp = requests.get(
        EXPORT_URL,
        headers={"User-Agent": "Mozilla/5.0 (CS-PubStats-DB-Builder/1.0; academic use)"},
        timeout=60,
    )
    resp.raise_for_status()
    # The portal sends UTF-8 without declaring it; requests would guess Latin-1.
    return parse_csv(resp.content.decode("utf-8"))


def split_duplicates(entries: list[dict]) -> tuple[list[dict], list[dict]]:
    """Keep the best-ranked venue per acronym; return the rest separately."""
    venues, duplicates, seen = [], [], set()
    for entry in sorted(entries, key=sort_key):
        key = entry["acronym"].upper()
        if key in seen:
            duplicates.append(entry)
        else:
            seen.add(key)
            venues.append(entry)
    return venues, duplicates


def main():
    print(f"Downloading {SOURCE} from portal.core.edu.au ...")
    portal = fetch_entries()
    venues, duplicates = split_duplicates(portal)

    # Add extra venues, unless the portal now lists them
    known = {v["acronym"].upper() for v in venues}
    extras = [e for e in EXTRA_VENUES if e["acronym"].upper() not in known]
    venues = sorted(venues + extras, key=sort_key)

    output = {
        "_meta": {
            "source":      f"{SOURCE} — portal.core.edu.au",
            "updated":     date.today().isoformat(),
            "extra":       [e["acronym"] for e in extras],
            "total":       len(venues),
            "description": "ICORE conference rankings database for CS Conference PubStats",
            "license":     "Data from CORE (Computing Research and Education Association). "
                           "See https://www.core.edu.au/conference-portal"
        },
        "venues": venues,
        "duplicates": duplicates,
    }

    out_path = "icore_db.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Portal rows: {len(portal)}, extras: {len(extras)}")
    print(f"{len(venues)} venues and {len(duplicates)} duplicates written to {out_path}")
    for rank in RANK_ORDER:
        print(f"  {rank:>2}: {sum(e['rank'] == rank for e in venues)}")
    print(f"  other: {sum(e['rank'] not in RANK_ORDER for e in venues)}")


if __name__ == "__main__":
    main()
