# Latest ICORE DB Scraping

Python script that downloads the current [ICORE conference rankings](https://portal.core.edu.au/conf-ranks/) (ICORE2026) and produces a clean JSON file ready to push to GitHub. Run it with:

```bash
pip install requests
python build_icore_db.py
```

It will produce `icore_db.json` with this structure:

```json
{
  "_meta": { "source": "ICORE2026 — portal.core.edu.au", "updated": "YYYY-MM-DD", "total": 974, ... },
  "venues": [
    { "acronym": "AAAI", "title": "National Conference of the American Association...", "rank": "A*" },
    ...
  ],
  "duplicates": [
    { "acronym": "FSE", "title": "International Workshop on Fast Software Encryption", "rank": "B" },
    ...
  ]
}
```

- `venues` has one entry per acronym. When several venues share an acronym, the best-ranked one is kept here and the others go to `duplicates`.
- `rank` is copied from the portal as is. Besides `A*`, `A`, `B` and `C`, it can be `Australasian B`, `National: USA`, `Journal Published`, `Unranked` and similar.
- A few venues that ICORE does not list are added by hand (`EXTRA_VENUES` in the script, listed in `_meta.extra`).
