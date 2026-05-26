# Latest iCORE DB Scraping

Python script that scrapes all ICORE pages and produces a clean JSON file ready to push to GitHub.Run it with:

```bash
pip install requests
python build_icore_db.py
```

It will produce `icore_db.json` with this structure:

```json
{
  "_meta": { "source": "CORE2023", "total": 804, ... },
  "venues": [
    { "acronym": "AAAI", "title": "National Conference of the American Association...", "rank": "A*" },
    { "acronym": "FAccT", "title": "ACM Conference on Fairness...", "rank": "A" },
    ...
  ]
}
```
