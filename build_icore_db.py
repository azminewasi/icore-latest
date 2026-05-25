#!/usr/bin/env python3
"""
build_icore_db.py
-----------------
Scrapes all pages of the ICORE conference ranking portal and produces
a clean JSON database for use in CS Conference PubStats.

Output: icore_db.json
Format: list of { "acronym": "AAAI", "title": "...", "rank": "A*" }

Usage:
    pip install requests
    python build_icore_db.py

Then commit icore_db.json to your GitHub repo.
"""

import json
import time
import sys
import re
import requests

BASE_URL = (
    "https://portal.core.edu.au/conf-ranks/?search=&by=all&source=ICORE2026&sort=atitle&page={page}&do=Export"
)

EXTRA_VENUES = [
    {"acronym": "COLM",  "title": "Conference on Language Modeling",                            "rank": "N"},
    {"acronym": "LOG",   "title": "Learning on Graphs Conference",                               "rank": "New"},
    {"acronym": "FAccT", "title": "ACM Conference on Fairness Accountability and Transparency",  "rank": "New"},
]

VALID_RANKS = {"A*", "A", "B", "C", "New", "National"}


def split_csv_line(line: str) -> list[str]:
    """Handles quoted fields that may contain commas."""
    fields, current, in_quote = [], [], False
    for ch in line:
        if ch == '"':
            in_quote = not in_quote
        elif ch == ',' and not in_quote:
            fields.append(''.join(current).strip())
            current = []
        else:
            current.append(ch)
    fields.append(''.join(current).strip())
    return fields


def parse_csv(text: str) -> list[dict]:
    entries = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = split_csv_line(line)
        if len(parts) < 5:
            continue
        # CSV columns: ID, Title, Acronym, Source, Rank, ...
        title   = parts[1].strip()
        acronym = parts[2].strip()
        rank    = parts[4].strip()
        if rank not in VALID_RANKS:
            continue
        if not title and not acronym:
            continue
        entries.append({"acronym": acronym, "title": title, "rank": rank})
    return entries


def fetch_page(session: requests.Session, page: int) -> list[dict]:
    url = BASE_URL.format(page=page)
    resp = session.get(url, timeout=15)
    resp.raise_for_status()
    return parse_csv(resp.text)


def build_db(total_pages: int = 20, delay: float = 0.5) -> list[dict]:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (CS-PubStats-DB-Builder/1.0; academic use)"
    })

    all_entries: list[dict] = []
    seen_acronyms: set[str] = set()

    for page in range(1, total_pages + 1):
        try:
            entries = fetch_page(session, page)
            added = 0
            for e in entries:
                key = e["acronym"].upper()
                if key and key not in seen_acronyms:
                    seen_acronyms.add(key)
                    all_entries.append(e)
                    added += 1
            print(f"  Page {page:>2}: {added} new entries  (total so far: {len(all_entries)})")
        except requests.RequestException as exc:
            print(f"  Page {page:>2}: FAILED — {exc}", file=sys.stderr)

        if page < total_pages:
            time.sleep(delay)

    # Append extra venues (skip if already present)
    for extra in EXTRA_VENUES:
        if extra["acronym"].upper() not in seen_acronyms:
            all_entries.append(extra)
            seen_acronyms.add(extra["acronym"].upper())
            print(f"  Extra: {extra['acronym']} added")
        else:
            print(f"  Extra: {extra['acronym']} already in DB, skipping")

    return all_entries


def main():
    print("Building ICORE database...")
    print(f"Source: ICORE2026 via portal.core.edu.au\n")

    entries = build_db(total_pages=20, delay=0.5)

    # Sort: A* first, then A, B, C; within rank alphabetically by acronym
    rank_order = {"A*": 0, "A": 1, "B": 2, "C": 3}
    entries.sort(key=lambda e: (rank_order.get(e["rank"], 9), e.get("acronym", "").upper()))

    output = {
        "_meta": {
            "source":      "ICORE2026 — portal.core.edu.au",
            "extra":       [e["acronym"] for e in EXTRA_VENUES],
            "total":       len(entries),
            "description": "ICORE conference rankings database for CS Conference PubStats",
            "license":     "Data from CORE (Computing Research and Education Association). "
                           "See https://www.core.edu.au/conference-portal"
        },
        "venues": entries
    }

    out_path = "icore_db.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\nDone. {len(entries)} venues written to {out_path}")
    print(f"Rank breakdown:")
    for rank in ["A*", "A", "B", "C"]:
        count = sum(1 for e in entries if e["rank"] == rank)
        print(f"  {rank:>2}: {count}")


if __name__ == "__main__":
    main()
