#!/usr/bin/env python3
"""Zero-dependency CLI for the 120-term clinical research glossary.

Examples:
    python3 examples/lookup_glossary.py hazard-ratio
    python3 examples/lookup_glossary.py --search "number needed to treat"
    python3 examples/lookup_glossary.py --category survival --list
    python3 examples/lookup_glossary.py hazard-ratio --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

GLOSSARY_PATH = Path(__file__).resolve().parents[1] / "glossary" / "glossary_120.json"
LOCALES = ["zh-CN", "en", "ja", "es", "de", "ko", "fr", "pt"]


def load_glossary() -> tuple[list[dict], dict]:
    with GLOSSARY_PATH.open(encoding="utf-8") as fh:
        data = json.load(fh)
    return data["terms"], data


def find(terms: list[dict], query: str, category: str | None) -> list[dict]:
    q = query.strip().lower()
    hits = []
    for term in terms:
        if category and term["category"] != category:
            continue
        names = [v for v in term.get("names", {}).values() if v]
        abbrs = term.get("abbreviations") or []
        if (
            q == term["slug"].lower()
            or q in (term.get("term", "").lower(),)
            or any(q == n.lower() for n in names)
            or any(q == a.lower() for a in abbrs)
        ):
            hits.insert(0, term)
        elif any(q in n.lower() for n in names) or q in term["definition"]["en"].lower() or q in term["definition"]["zh-CN"]:
            hits.append(term)
    return hits


def print_term(term: dict) -> None:
    print(f"{term['names']['en']}（{term['names']['zh-CN']}）")
    if term.get("abbreviations"):
        print(f"Abbreviation: {', '.join(term['abbreviations'])}")
    print(f"Category:     {term['category']}")
    if term.get("formula"):
        print(f"Formula:      {term['formula']}")
    print()
    print(f"EN: {term['definition']['en']}")
    print(f"中文: {term['definition']['zh-CN']}")
    print()
    print(f"Typical use: {term['scenario']['en']}")
    print(f"常见误区:   {term['pitfall']['zh-CN']}")
    print()
    print(f"Manuscript:  {term['sentence']['en']}")
    print(f"论文表述:   {term['sentence']['zh-CN']}")
    print()
    print(f"Online:      {term['links']['zh']}")
    print(f"             {term['links']['en']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Look up a term in the 120-term glossary.")
    parser.add_argument("term", nargs="?", help="slug, English/Chinese term or abbreviation")
    parser.add_argument("--search", help="substring search across names and definitions")
    parser.add_argument("--category", help="restrict to a category id (e.g. survival)")
    parser.add_argument("--list", action="store_true", help="list terms, optionally within --category")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()

    terms, data = load_glossary()
    categories = {c["id"]: c["labels"]["zh-CN"] for c in data["categories"]}

    if args.list:
        rows = [t for t in terms if not args.category or t["category"] == args.category]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            for t in rows:
                print(f"{t['slug']}\t{t['names']['en']} / {t['names']['zh-CN']}\t[{categories.get(t['category'], t['category'])}]")
        return 0

    query = args.search or args.term
    if not query:
        parser.error("provide a term, --search or --list")

    hits = find(terms, query, args.category)
    if not hits:
        print(f"No term matched {query!r}.", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"query": query, "count": len(hits), "results": hits[:10]}, ensure_ascii=False, indent=2))
    else:
        if len(hits) > 1:
            print(f"{len(hits)} matches; showing the first.\n")
        print_term(hits[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
