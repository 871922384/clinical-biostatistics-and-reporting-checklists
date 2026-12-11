---
license: cc-by-4.0
language:
  - en
  - zh
  - ja
  - es
  - de
  - ko
  - fr
  - pt
pretty_name: Clinical Biostatistics & Reporting Checklists
size_categories:
  - n<1K
task_categories:
  - text-generation
  - question-answering
  - text-classification
tags:
  - clinical-research
  - biostatistics
  - reporting-guidelines
  - consort
  - strobe
  - prisma
  - tripod
  - care
  - stard
  - medical-writing
  - open-science
  - methodology
configs:
  - config_name: reporting_checklists
    data_files: checklists/checklists_204.json
  - config_name: biostatistics_rules
    data_files: biostatistics/decision_rules_49.json
  - config_name: glossary
    data_files: glossary/glossary_120.json
  - config_name: phrasebank
    data_files: phrasebank/sci_phrasebank_128.json
  - config_name: protocol_blueprints
    data_files: protocols/blueprints_8.json
---

# Dataset Card: Clinical Biostatistics & Reporting Checklists

## Summary

A structured, human- and machine-readable methodology collection for clinical research: six reporting checklists with 204 item-level records, 49 statistical decision rules with executable R/Python snippets, 120 bilingual glossary terms, 128 bilingual SCI writing patterns and eight study-protocol blueprints. The repository is designed for direct reading, Obsidian/Notion import, GitHub-issue checklists, shell queries and retrieval-augmented generation.

## Composition

| Config | Records | Format | Description |
| --- | --- | --- | --- |
| `reporting_checklists` | 6 standards / 204 items | JSON | CONSORT, STROBE, PRISMA, TRIPOD, CARE, STARD; section, requirement, Chinese rendering, reviewer focus, online links |
| `biostatistics_rules` | 49 | JSON | Matching conditions, primary and nonparametric tests, effect measures, assumptions, R and Python code, notes, links |
| `glossary` | 120 terms / 15 categories | JSON | Names in eight locales, formula, bilingual definition, scenario, pitfall, manuscript sentence, links |
| `phrasebank` | 128 | JSON | Section, category, English pattern, Chinese pattern, phrase-page links |
| `protocol_blueprints` | 8 designs | JSON | PICO/PECO elements, reporting standard, methods by outcome, sample-size entry, bias controls, timeline, links |

Markdown renderings of every config live beside the JSON. Checklist files use GitHub/Obsidian task-list syntax (`- [ ]`).

## Provenance

- Checklist item wording paraphrases the published CONSORT 2010, STROBE, PRISMA 2020, TRIPOD, CARE and STARD 2015 statements indexed by the EQUATOR Network. The official statement is authoritative.
- Statistical rules and glossary entries are original educational compilations, not copied tables from a single textbook.
- Online links were reconciled against the published sitemap set of `jikeyan.cn` (62,340 paths). `global.jikeyan.cn` is a path-identical mirror. The builder aborts on any path absent from the index.
- Source snapshots and SHA-256 hashes: `data/SNAPSHOT.json`.

## Intended use

- Pre-submission auditing of a manuscript against a reporting standard.
- Protocol and statistical-analysis-planning support.
- Teaching and journal-club material for reporting quality and study design.
- Retrieval and tool grounding for AI research agents through JSON and MCP.

## Out-of-scope use

- Medical diagnosis, treatment selection, prescribing or patient management.
- Collection or processing of identifiable patient records.
- Journal selection based on commercial metrics, ranking claims or publisher endorsement.
- Any use that requires bypassing access controls or licensing.

## Quality controls

- Deterministic builder: identical output on every run; CI verifies no drift.
- Every emitted site URL must exist in the sitemap path index.
- Unit tests assert exact counts (204 / 49 / 120 / 128 / 8), URL integrity, CLI behaviour and a compliance scan for journal metrics, ranking claims, endorsement claims, access-control bypass, compensation-related content and patient-data markers.
- Checklist Chinese renderings are curated; the English snapshot remains the reference wording.

## Languages

Checklists: English and Simplified Chinese. Glossary: term names in English, Simplified Chinese, Japanese, Spanish, German, Korean, French and Portuguese, with English and Chinese definitions. Other modules: English with Chinese where noted.

## Licence and attribution

Data and documents: CC BY 4.0. Code: MIT. Attribution: *Investigo (极科研), Clinical Biostatistics & Reporting Checklists, v1.0.0*, <https://global.jikeyan.cn/en/>.

## Maintenance

Corrections are accepted through GitHub issues and pull requests. Changes to generated files must be made in `scripts/build_library.py` or `scripts/zh_checklist_items.py`, then rebuilt and tested.
