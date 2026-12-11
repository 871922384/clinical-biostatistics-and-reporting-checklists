#!/usr/bin/env python3
"""Zero-dependency CLI for the 49 clinical biostatistics decision rules.

Examples:
    python3 examples/recommend_stat.py --outcome binary --groups 2 --design independent
    python3 examples/recommend_stat.py --query "paired non-normal" --json
    python3 examples/recommend_stat.py --list
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RULES_PATH = Path(__file__).resolve().parents[1] / "biostatistics" / "decision_rules_49.json"


def load_rules() -> list[dict]:
    with RULES_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)["rules"]


def matches(rule: dict, criteria: dict) -> bool:
    """A rule matches when every key in `when` is supplied and equal.

    Keys absent from `when` are wildcards.  Keys present in `when` but absent
    from the query do not match, which keeps the choice auditable: the CLI
    never silently assumes a design or distribution the user did not state.
    """
    for key, value in rule["when"].items():
        if criteria.get(key) is None or criteria[key] != value:
            return False
    return True


def score(rule: dict, tokens: list[str]) -> int:
    haystack = " ".join(
        [
            rule.get("id", ""),
            rule.get("primary_test", ""),
            rule.get("nonparametric_alternative", ""),
            rule.get("effect_size", ""),
            rule.get("notes", ""),
            " ".join(rule.get("assumptions", [])),
            " ".join(f"{k}={v}" for k, v in rule.get("when", {}).items()),
        ]
    ).lower()
    return sum(1 for token in tokens if token in haystack)


def choose(rules: list[dict], criteria: dict, query: str | None) -> dict | None:
    candidates = [r for r in rules if matches(r, criteria)]
    if query and not candidates:
        # Keyword-only search: rank the whole rule set, not an empty filter.
        candidates = list(rules)
    if not candidates:
        return None
    if query:
        tokens = [t for t in re.split(r"[^a-z0-9]+", query.lower()) if len(t) > 2]
        if tokens:
            best = max(candidates, key=lambda r: (score(r, tokens), -rules.index(r)))
            if score(best, tokens) == 0:
                return None
            return best
    return candidates[0]


def print_rule(rule: dict) -> None:
    when = " · ".join(f"{k}={v}" for k, v in rule["when"].items())
    print(f"{rule['id']} — {rule['primary_test']}")
    print(f"  When:        {when}")
    print(f"  Alternative: {rule['nonparametric_alternative']}")
    print(f"  Effect size: {rule['effect_size']}")
    print(f"  Assumptions: {'; '.join(rule['assumptions'])}")
    print(f"  R:           {rule['r_code']}")
    print(f"  Python:      {rule['python_code']}")
    print(f"  Notes:       {rule['notes']}")
    print(f"  Online:      {rule['links']['zh']}")
    print(f"               {rule['links']['en']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Recommend a statistical method from 49 rules.")
    parser.add_argument("--query", help="free-text keywords, e.g. 'paired non-normal ranks'")
    parser.add_argument("--outcome", choices=["continuous", "binary", "ordinal", "count", "survival"])
    parser.add_argument("--design", choices=["independent", "paired"])
    parser.add_argument("--groups", type=int, choices=[1, 2, 3])
    parser.add_argument("--distribution", choices=["normal", "non_normal", "unknown"])
    parser.add_argument("--covariates", choices=["true", "false"], help="whether covariates are adjusted for")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--list", action="store_true", help="list all 49 rules")
    args = parser.parse_args()

    rules = load_rules()
    if args.list:
        for rule in rules:
            print(f"{rule['id']}\t{rule['when_label']}\t{rule['primary_test']}")
        return 0

    criteria = {
        "outcome_type": args.outcome,
        "design": args.design,
        "groups": args.groups,
        "distribution": args.distribution,
        "covariates": None if args.covariates is None else args.covariates == "true",
    }
    criteria = {k: v for k, v in criteria.items() if v is not None}

    if not criteria and not args.query:
        parser.error("provide at least one of --query, --outcome, --design, --groups, --distribution")

    rule = choose(rules, criteria, args.query)
    if rule is None:
        if args.json:
            print(json.dumps({"matched": False, "criteria": criteria, "query": args.query}, indent=2))
        else:
            print("No rule matched. Try --list or relax a filter.", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"matched": True, "criteria": criteria, "rule": rule}, ensure_ascii=False, indent=2))
    else:
        print_rule(rule)
        if args.covariates is None and not args.query and any(
            k in rule["when"] for k in ("outcome_type", "groups", "design")
        ):
            print("\nTip: add --covariates true|false to distinguish adjusted from unadjusted rules.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
