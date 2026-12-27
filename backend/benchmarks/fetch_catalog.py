"""Download the current CSE catalog from OSU's public class-search API.

Usage: python benchmarks/fetch_catalog.py
Writes data/raw/osu_cse_catalog.json (one record per course, newest term wins).
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

URL = "https://content.osu.edu/v2/classes/search"
# An explicit sort is required: with the default relevance order, paging is
# unstable and courses are silently skipped or repeated between pages.
PARAMS = {"q": "cse", "client": "class-search-ui", "campus": "col", "subject": "cse", "sort": "catalogNumber"}
OUT = Path(__file__).resolve().parents[2] / "data" / "raw" / "osu_cse_catalog.json"
SEASON = {"Spring": 0, "Summer": 1, "Autumn": 2}


def term_key(term: str) -> tuple[int, int]:
    season, year = term.split()
    return int(year), SEASON[season]


def main() -> None:
    with httpx.Client(timeout=30) as client:
        def page(n: int) -> dict:
            resp = client.get(URL, params={**PARAMS, "p": n})
            resp.raise_for_status()
            return resp.json()["data"]

        first = page(1)
        with ThreadPoolExecutor(4) as pool:
            pages = [first, *pool.map(page, range(2, first["totalPages"] + 1))]

    seen = sum(len(p["courses"]) for p in pages)
    print(f"API reports {first['totalItems']} sections; pages: {len(pages)}; course entries: {seen}")

    by_code: dict[str, dict[str, dict]] = {}
    for p in pages:
        for item in p["courses"]:
            c = item["course"]
            by_code.setdefault(f"{c['subject']} {c['catalogNumber']}", {})[c["term"]] = c

    catalog = []
    for code, terms in sorted(by_code.items()):
        ordered = sorted(terms, key=term_key)
        c = terms[ordered[-1]]
        # OSU appends prerequisites to the description as free text.
        match = re.search(r"\s*\b(Prereq|Concur)\b", c["description"])
        split = match.start() if match else len(c["description"])
        catalog.append({
            "code": code,
            "title": c["title"],
            "credit_hours": c["maxUnits"],
            "description": c["description"][:split].strip(),
            "prereq_text": c["description"][split:].strip(),
            "terms_listed": ordered,
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(catalog, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(catalog)} courses -> {OUT}")


if __name__ == "__main__":
    main()
