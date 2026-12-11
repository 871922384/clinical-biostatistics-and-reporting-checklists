# Clinical Biostatistics & Reporting Checklists

An open, clone-and-use methodology kit for clinical researchers, graduate students, peer reviewers and AI agents: **6 reporting checklists (204 tickable items)**, **49 biostatistics decision rules with R/Python snippets**, **120 bilingual glossary terms**, **128 bilingual SCI writing patterns**, and **8 study-protocol blueprints**.

Everything here is plain Markdown or JSON. Copy a checklist into Obsidian or Notion, open a file in a GitHub issue, or query the JSON from a shell. No account, no build dependency, no tracking.

[![CI](https://github.com/871922384/clinical-biostatistics-and-reporting-checklists/actions/workflows/ci.yml/badge.svg)](https://github.com/871922384/clinical-biostatistics-and-reporting-checklists/actions/workflows/ci.yml)
[![License: CC BY 4.0](https://img.shields.io/badge/data%20%26%20docs-CC%20BY%204.0-lightgrey.svg)](LICENSE)
[![License: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

## Read this in your language

| Language | Site entry point | Local entry |
| --- | --- | --- |
| English | [global.jikeyan.cn/en](https://global.jikeyan.cn/en/) | [README](README.md) |
| 简体中文 | [jikeyan.cn](https://jikeyan.cn/) | [中文清单](checklists/zh/) |
| 日本語 | [jikeyan.cn/ja/glossary](https://jikeyan.cn/ja/glossary/) | [glossary](glossary/glossary_120.md) |
| Español | [jikeyan.cn/es/glossary](https://jikeyan.cn/es/glossary/) | [glossary](glossary/glossary_120.md) |
| Deutsch | [jikeyan.cn/de/glossary](https://jikeyan.cn/de/glossary/) | [glossary](glossary/glossary_120.md) |
| 한국어 | [jikeyan.cn/ko/glossary](https://jikeyan.cn/ko/glossary/) | [glossary](glossary/glossary_120.md) |
| Français | [jikeyan.cn/fr/glossary](https://jikeyan.cn/fr/glossary/) | [glossary](glossary/glossary_120.md) |
| Português | [jikeyan.cn/pt/glossary](https://jikeyan.cn/pt/glossary/) | [glossary](glossary/glossary_120.md) |

The eight site locales share one URL path structure. Chinese and English checklist files are maintained in this repository; the glossary carries term names in all eight locales.

## 中文速览

- **报告规范清单**：CONSORT（37）、STROBE（33）、PRISMA（39）、TRIPOD（35）、CARE（27）、STARD（33），共 204 条，每条含中文条目、英文原文、审稿注意点与在线清单直链，可直接复制到 Obsidian / Notion / GitHub Issue 勾选。
- **统计决策规则**：49 条，按结局类型与研究设计分组，附 R 与 Python 代码、效应量与假设，可用 `--outcome / --design / --groups / --query` 查询。
- **术语词典**：120 条、15 类，含中英定义、公式、常见误区与论文表述。
- **SCI 句型库**：128 条，按摘要、引言、方法、伦理与统计、结果、讨论、投稿信、回复审稿人分组。
- **研究方案蓝图**：RCT、队列、病例对照、横断面、诊断准确性、系统综述/Meta 分析、病例报告、预测模型 8 类。
- **边界**：仅用于科研方法学规划与写作规范，不构成医疗诊断、治疗或处方建议；不含患者个人数据、期刊影响指标或任何机构背书。

## What is inside

| Module | Content | Files | Online |
| --- | --- | --- | --- |
| Reporting checklists | 6 standards, 204 items, bilingual EN/ZH, reviewer focus | [`checklists/`](checklists/) · [JSON](checklists/checklists_204.json) | [Interactive checklists](https://jikeyan.cn/checklists/) |
| Biostatistics rules | 49 rules grouped by outcome and design, R + Python, effect sizes | [`biostatistics/`](biostatistics/decision_rules_49.md) · [JSON](biostatistics/decision_rules_49.json) | [Decision pages](https://jikeyan.cn/biostatistics/) |
| Glossary | 120 terms, 15 categories, definitions, formulas, pitfalls, sentences | [`glossary/`](glossary/glossary_120.md) · [JSON](glossary/glossary_120.json) | [Term pages](https://jikeyan.cn/glossary/) |
| SCI phrasebank | 128 bilingual patterns across 8 IMRaD/submission sections | [`phrasebank/`](phrasebank/sci_phrasebank_128.md) · [JSON](phrasebank/sci_phrasebank_128.json) | [Phrase pages](https://jikeyan.cn/phrases/) |
| Protocol blueprints | 8 designs with PICO/PECO, methods, sample-size entry, bias controls, timeline | [`protocols/`](protocols/) · [JSON](protocols/blueprints_8.json) | [Tools](https://jikeyan.cn/tools/) |

### Reporting checklists (204 items)

| Standard | Design | Items | English | 中文 |
| --- | --- | --- | --- | --- |
| CONSORT 2010 | Randomised trials | 37 | [EN](checklists/en/consort.md) | [中文](checklists/zh/consort.md) |
| STROBE | Cohort, case-control, cross-sectional | 33 | [EN](checklists/en/strobe.md) | [中文](checklists/zh/strobe.md) |
| PRISMA 2020 | Systematic reviews and meta-analyses | 39 | [EN](checklists/en/prisma.md) | [中文](checklists/zh/prisma.md) |
| TRIPOD | Prediction model development/validation | 35 | [EN](checklists/en/tripod.md) | [中文](checklists/zh/tripod.md) |
| CARE | Case reports | 27 | [EN](checklists/en/care.md) | [中文](checklists/zh/care.md) |
| STARD 2015 | Diagnostic accuracy | 33 | [EN](checklists/en/stard.md) | [中文](checklists/zh/stard.md) |
| **Total** | | **204** | | |

Each item is a GitHub/Obsidian checkbox with the requirement, a reviewer-focus note, and links to the interactive Chinese and English checklist pages.

### Biostatistics rules (49)

Rules are grouped by outcome (continuous, binary, ordinal, count, survival) and by design (independent, paired, any). Each rule states when it applies, the primary test, a nonparametric alternative, the effect measure, assumptions, ready-to-adapt R and Python code, reporting notes, and the online rule page.

### Glossary (120 terms / 15 categories)

Survival, causal inference, trial design, diagnostic testing, hypothesis testing, regression, reliability, meta-analysis, reporting standards, prediction, effect measures, missing data, observational designs, bias and open science. Every entry has an English and Chinese definition, formula where relevant, a typical use, a common pitfall, a manuscript-ready sentence and a term-page link.

### SCI phrasebank (128 patterns)

Sixteen patterns each for Abstract, Introduction, Methods, Ethics & Statistics, Results, Discussion & Limitations, Cover Letter and Response to Reviewers. Placeholders are bracketed so they are easy to replace with verified study content.

### Protocol blueprints (8)

RCT, cohort, case-control, cross-sectional, diagnostic accuracy, systematic review/meta-analysis, case report and clinical prediction model. Each blueprint contains the research-question skeleton, the matching reporting standard, recommended methods by outcome type, a sample-size entry point, bias-control checkpoints, a planning timeline and a readiness checklist.

## Quick start

```bash
git clone https://github.com/871922384/clinical-biostatistics-and-reporting-checklists.git
cd clinical-biostatistics-and-reporting-checklists

# Pick the statistical method for a two-arm trial with a binary outcome
python3 examples/recommend_stat.py --outcome binary --groups 2 --design independent --covariates false

# Keyword search when the design is not yet fixed
python3 examples/recommend_stat.py --query "paired non-normal"

# Look up a term (slug, English name, Chinese name or abbreviation)
python3 examples/lookup_glossary.py hazard-ratio
python3 examples/lookup_glossary.py --search "number needed to treat"
python3 examples/lookup_glossary.py --category survival --list
```

Both CLIs are standard-library only and print human-readable text by default; add `--json` for machine-readable output. Run `--help` on either tool for all flags.

### Use in Obsidian, Notion or GitHub

1. Copy `checklists/en/*.md` or `checklists/zh/*.md` into your vault or workspace.
2. Tick items while drafting the manuscript. The reviewer-focus line tells you what a methods reviewer will inspect.
3. Attach the same checklist as a submission appendix, or paste it into a GitHub issue as a pre-submission audit.
4. Keep the protocol blueprint next to the checklist so protocol and manuscript use the same definitions.

## MCP integration

The companion MCP server exposes the same methodology datasets to AI agents:

```bash
npx -y github:871922384/jikeyan-research-mcp
```

Example client configuration:

```json
{
  "mcpServers": {
    "jikeyan-research": {
      "command": "npx",
      "args": ["-y", "github:871922384/jikeyan-research-mcp"]
    }
  }
}
```

Agents can use the MCP tools for search and retrieval, and this repository for offline checklists, diffs and code review. The JSON files are stable interfaces: `checklists_204.json`, `decision_rules_49.json`, `glossary_120.json`, `sci_phrasebank_128.json`, `blueprints_8.json`.

## Reproducible build

The generated Markdown and JSON are committed. Rebuild and verify them with:

```bash
python3 scripts/build_library.py          # regenerate all 28 outputs
python3 scripts/build_library.py --check  # fail if committed output is stale
python3 -m unittest discover -s tests -v  # full test suite
```

Sources are snapshotted under `data/source/` with SHA-256 hashes in `data/SNAPSHOT.json`. The sitemap path index in `data/sitemap_paths.txt.gz` contains the 62,340 normalised paths published by `jikeyan.cn`; `global.jikeyan.cn` is a path-identical mirror. The builder refuses to emit any link whose path is absent from that index, so every online reference in this repository resolves to a published page.

## Methodology boundaries

- This is a **research-methodology and writing-reference kit**. It does not provide medical diagnosis, treatment recommendations or prescribing advice, and it must not be used as a clinical decision system.
- No patient-level data, protected health information or hospital records are included. Case-report templates describe de-identification requirements; they do not contain patient data.
- No journal metrics, commercial impact values, ranking claims or publisher endorsements are included. No paywall bypass, credential sharing or unofficial document access is described or supported.
- Checklist wording paraphrases the published EQUATOR statements for practical use. The official statement remains authoritative; links are provided in every checklist header.
- The rules and phrase patterns are educational aids. Statistical analysis and manuscript claims remain the responsibility of the study team and its qualified statistician.
- No institutional, hospital or vendor endorsement is claimed or implied.

## Data, licence and citation

- **Code** (`scripts/`, `examples/`, tests): MIT.
- **Data and documents** (checklists, rules, glossary, phrasebank, protocols, JSON): CC BY 4.0.
- Attribution: *Investigo (极科研), Clinical Biostatistics & Reporting Checklists, v1.0.0*, <https://global.jikeyan.cn/en/>.

See [LICENSE](LICENSE), [CITATION.cff](CITATION.cff) and [DATASET_CARD.md](DATASET_CARD.md).

## Contributing

Issues and pull requests are welcome for factual corrections, clearer reviewer notes and additional verified links. Please do not add patient data, journal metrics, ranking claims or links that are not present in the published sitemap. Run `python3 scripts/build_library.py --check` and the test suite before opening a pull request.

## Acknowledgements

Checklist structures follow the CONSORT, STROBE, PRISMA, TRIPOD, CARE and STARD statements indexed by the [EQUATOR Network](https://www.equator-network.org/). This repository is an independent educational compilation and is not affiliated with EQUATOR or the guideline authors.
