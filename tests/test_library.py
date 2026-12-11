#!/usr/bin/env python3
"""Automated verification for the clinical methodology library.

Run with:
    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import gzip
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITEMAP = set()
with gzip.open(ROOT / "data" / "sitemap_paths.txt.gz", "rt", encoding="utf-8") as fh:
    for line in fh:
        if line.strip():
            SITEMAP.add(line.strip())

EXPECTED_CHECKLISTS = {"CONSORT": 37, "STROBE": 33, "PRISMA": 39, "TRIPOD": 35, "CARE": 27, "STARD": 33}

PUBLISHED_SUFFIXES = {".md", ".json", ".cff", ".yml", ".yaml"}
URL_RE = re.compile(r"https://(?:global\.)?jikeyan\.cn[^\s<>)\]\"']*")

BANNED = [
    (r"\bimpact factor(s)?\b", "impact factor value"),
    (r"\bJCR\b", "JCR"),
    (r"\bQ[1-4]\b", "journal quartile"),
    (r"quartile ranking", "quartile ranking"),
    (r"中科院", "CAS partition"),
    (r"\bZotero\b", "Zotero endorsement"),
    (r"Sci-?Hub", "paywall bypass"),
    (r"paywall bypass", "paywall bypass"),
    (r"\bsalary\b|\bwages?\b|工资|薪资", "salary computation"),
    (r"医院背书|hospital endorsement", "hospital endorsement"),
    (r"medical diagnosis and treatment advice", "medical advice"),
    (r"\bPHI\b|protected health information", "patient PHI"),
]
NEGATIONS = ("no ", "not ", "never", "without", "none", "不", "无", "未", "严禁", "禁止", "零", "非", "不构成", "不包括")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def walk_text_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        if path.suffix == ".gz":
            continue
        if path.suffix in PUBLISHED_SUFFIXES or path.name in {"LICENSE", "NOTICE"}:
            files.append(path)
    return sorted(files)


def normalise(url: str) -> str:
    path = urlsplit(url).path
    stripped = path.strip("/")
    return "/" if not stripped else "/" + stripped + "/"


def compliance_hits(name: str, text: str) -> list[str]:
    hits = []
    for pattern, label in BANNED:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            window_start = max(0, match.start() - 200)
            prefix = text[window_start:match.start()].lower()
            for boundary in ("。", "；", "\n"):
                if boundary in prefix:
                    prefix = prefix.rsplit(boundary, 1)[1]
            if any(neg in prefix for neg in NEGATIONS):
                continue
            line_no = text.count("\n", 0, match.start()) + 1
            hits.append(f"{name}:{line_no}: {label} -> {match.group(0)!r}")
    return hits


class TestCounts(unittest.TestCase):
    def test_checklist_counts(self):
        data = json.loads(read(ROOT / "checklists" / "checklists_204.json"))
        self.assertEqual(data["standard_count"], 6)
        self.assertEqual(data["item_count"], 204)
        self.assertEqual(len(data["standards"]), 6)
        seen = {}
        total = 0
        for standard in data["standards"]:
            seen[standard["id"]] = standard["item_count"]
            total += standard["item_count"]
            self.assertEqual(sum(section["item_count"] for section in standard["sections"]), standard["item_count"])
            self.assertEqual(len(standard["sections"]), len({section["name"] for section in standard["sections"]}))
            self.assertGreater(standard["item_count"], 0)
        self.assertEqual(seen, EXPECTED_CHECKLISTS)
        self.assertEqual(total, 204)

    def test_checklist_markdown_files(self):
        for sid, count in EXPECTED_CHECKLISTS.items():
            slug = sid.lower()
            for lang in ("en", "zh"):
                path = ROOT / "checklists" / lang / f"{slug}.md"
                self.assertTrue(path.exists(), path)
                text = read(path)
                self.assertEqual(text.count("- [ ]"), count, f"{path} checkbox count")
                self.assertIn("jikeyan.cn", text)

    def test_biostatistics_rules(self):
        data = json.loads(read(ROOT / "biostatistics" / "decision_rules_49.json"))
        self.assertEqual(data["rule_count"], 49)
        self.assertEqual(len(data["rules"]), 49)
        ids = [r["id"] for r in data["rules"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids[0], "R001")
        for rule in data["rules"]:
            for key in ("when", "primary_test", "nonparametric_alternative", "effect_size", "assumptions", "r_code", "python_code", "notes", "links"):
                self.assertIn(key, rule)
            self.assertIn("/biostatistics/", rule["links"]["zh"])
            self.assertIn("/biostatistics/", rule["links"]["en"])
        md = read(ROOT / "biostatistics" / "decision_rules_49.md")
        for rule_id in ids:
            self.assertIn(rule_id, md)

    def test_glossary(self):
        data = json.loads(read(ROOT / "glossary" / "glossary_120.json"))
        self.assertEqual(data["term_count"], 120)
        self.assertEqual(len(data["terms"]), 120)
        self.assertEqual(len(data["categories"]), 15)
        self.assertEqual(len({t["slug"] for t in data["terms"]}), 120)
        for term in data["terms"]:
            for key in ("slug", "category", "names", "definition", "pitfall", "sentence", "links"):
                self.assertIn(key, term)
            self.assertIn("zh-CN", term["definition"])
            self.assertIn("zh", term["links"])
            self.assertIn("en", term["links"])
            self.assertEqual(len(term["names"]), 8)

    def test_phrasebank(self):
        data = json.loads(read(ROOT / "phrasebank" / "sci_phrasebank_128.json"))
        self.assertEqual(data["phrase_count"], 128)
        self.assertEqual(len(data["phrases"]), 128)
        self.assertEqual(len(data["sections"]), 8)
        self.assertEqual(len({p["id"] for p in data["phrases"]}), 128)
        for phrase in data["phrases"]:
            self.assertTrue(phrase["en"].strip())
            self.assertTrue(phrase["zh"].strip())
            self.assertIn("/phrases/", phrase["links"]["zh"])

    def test_protocols(self):
        data = json.loads(read(ROOT / "protocols" / "blueprints_8.json"))
        self.assertEqual(data["blueprint_count"], 8)
        self.assertEqual(len(data["blueprints"]), 8)
        expected = {
            "rct", "cohort", "case_control", "cross_sectional",
            "diagnostic", "meta_analysis", "case_report", "prediction_model",
        }
        self.assertEqual({b["id"] for b in data["blueprints"]}, expected)
        for bid in expected:
            path = ROOT / "protocols" / f"{bid}.md"
            self.assertTrue(path.exists(), path)
            text = read(path)
            self.assertIn("PICO" if "PECO" not in text else "PECO", text)
            self.assertIn("- [ ]", text)


class TestUrls(unittest.TestCase):
    def test_every_jikeyan_url_is_in_sitemap(self):
        checked = 0
        offenders = []
        unique_paths = set()
        for path in walk_text_files():
            text = read(path)
            for url in URL_RE.findall(text):
                # Strip sentence punctuation that the regex may have captured.
                url = url.rstrip(".,;:!?")
                path_only = normalise(url)
                unique_paths.add(path_only)
                checked += 1
                if path_only not in SITEMAP:
                    offenders.append(f"{path.relative_to(ROOT)} -> {url} (path {path_only})")
        self.assertGreater(checked, 400, "expected many validated links")
        self.assertGreater(len(unique_paths), 30, "expected many distinct site pages")
        self.assertEqual(offenders, [], "fabricated or stale links:\n" + "\n".join(offenders[:20]))

    def test_mirror_paths_match(self):
        # global.jikeyan.cn is a path-identical mirror: every mirror path used
        # must also be present as a jikeyan.cn sitemap path.
        for path in walk_text_files():
            for url in URL_RE.findall(read(path)):
                if "global.jikeyan.cn" in url:
                    self.assertIn(normalise(url.rstrip(".,;:!?")), SITEMAP)


class TestCli(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_recommend_stat_human(self):
        result = self.run_cli("examples/recommend_stat.py", "--outcome", "continuous", "--groups", "2", "--design", "independent", "--distribution", "normal", "--covariates", "false")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("R004", result.stdout)
        self.assertIn("t-test", result.stdout)

    def test_recommend_stat_json(self):
        result = self.run_cli("examples/recommend_stat.py", "--outcome", "binary", "--groups", "2", "--design", "paired", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["matched"])
        self.assertEqual(payload["rule"]["id"], "R021")
        self.assertIn("primary_test", payload["rule"])

    def test_recommend_stat_list(self):
        result = self.run_cli("examples/recommend_stat.py", "--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len([line for line in result.stdout.splitlines() if line.strip()]), 49)

    def test_recommend_stat_query(self):
        result = self.run_cli("examples/recommend_stat.py", "--query", "paired non-normal", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["matched"])

    def test_lookup_glossary_human(self):
        result = self.run_cli("examples/lookup_glossary.py", "hazard-ratio")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Hazard ratio", result.stdout)
        self.assertIn("风险比", result.stdout)
        self.assertIn("HR = h", result.stdout)

    def test_lookup_glossary_json(self):
        result = self.run_cli("examples/lookup_glossary.py", "number needed to treat", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertGreaterEqual(payload["count"], 1)
        self.assertEqual(payload["results"][0]["slug"], "number-needed-to-treat")

    def test_lookup_glossary_list(self):
        result = self.run_cli("examples/lookup_glossary.py", "--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 120)

    def test_unknown_term_exit_code(self):
        result = self.run_cli("examples/lookup_glossary.py", "definitely-not-a-term")
        self.assertEqual(result.returncode, 2)


class TestCompliance(unittest.TestCase):
    def test_no_positive_red_line_terms(self):
        violations = []
        for path in walk_text_files():
            violations.extend(compliance_hits(str(path.relative_to(ROOT)), read(path)))
        self.assertEqual(violations, [], "compliance violations:\n" + "\n".join(violations[:20]))

    def test_no_patient_level_markers(self):
        forbidden = ["patient name:", "date of birth:", "medical record number", "MRN:", "身份证号"]
        for path in walk_text_files():
            text = read(path).lower()
            for marker in forbidden:
                self.assertNotIn(marker, text, f"{path} contains {marker}")


class TestDeterminism(unittest.TestCase):
    def test_builder_output_is_current(self):
        result = subprocess.run(
            [sys.executable, "scripts/build_library.py", "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_required_repository_files(self):
        required = [
            "README.md", "DATASET_CARD.md", "CITATION.cff", "LICENSE",
            "scripts/build_library.py", "scripts/zh_checklist_items.py",
            "examples/recommend_stat.py", "examples/lookup_glossary.py",
            ".github/workflows/ci.yml", "data/SNAPSHOT.json",
            "data/sitemap_paths.txt.gz",
        ]
        for rel in required:
            self.assertTrue((ROOT / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
