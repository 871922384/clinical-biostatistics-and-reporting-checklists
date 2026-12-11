#!/usr/bin/env python3
"""Deterministically build the clinical biostatistics & reporting library.

Inputs (committed snapshot, read-only):
    data/source/clinical-reporting-checklists.json
    data/source/clinical-biostatistics-decision-tree.json
    data/source/clinical-research-glossary-120.json
    data/source/sci-medical-phrasebank-bilingual.jsonl
    data/source/study-protocol-blueprints.json
    data/sitemap_paths.txt.gz          # normalised paths from jikeyan.cn sitemaps

Outputs:
    checklists/en/*.md, checklists/zh/*.md, checklists/checklists_204.json
    biostatistics/decision_rules_49.md, biostatistics/decision_rules_49.json
    glossary/glossary_120.md, glossary/glossary_120.json
    phrasebank/sci_phrasebank_128.md, phrasebank/sci_phrasebank_128.json
    protocols/*.md, protocols/blueprints_8.json

Every jikeyan.cn / global.jikeyan.cn link is checked against the sitemap path
set before it is written; an unknown path aborts the build.  There are no
network calls and no timestamps, so two runs produce byte-identical output.

Usage:
    python3 scripts/build_library.py            # write outputs
    python3 scripts/build_library.py --check    # verify tree is up to date
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "source"
SITEMAP_FILE = ROOT / "data" / "sitemap_paths.txt.gz"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from zh_checklist_items import ITEM_ZH, SECTION_ZH  # noqa: E402

SITE = "jikeyan.cn"
MIRROR = "global.jikeyan.cn"


# --------------------------------------------------------------------------- #
# Source loading and URL validation
# --------------------------------------------------------------------------- #
def load_json(name: str) -> dict:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def load_jsonl(name: str) -> list[dict]:
    rows = []
    for line in (DATA_DIR / name).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def load_sitemap() -> set[str]:
    with gzip.open(SITEMAP_FILE, "rt", encoding="utf-8") as fh:
        return {line.strip() for line in fh if line.strip()}


SITEMAP_PATHS = load_sitemap()


def site_url(host: str, path: str) -> str:
    """Return a site URL only when its normalised path exists in the sitemap."""
    clean = "/" + path.strip("/") + "/"
    if clean not in SITEMAP_PATHS:
        raise SystemExit(f"FATAL: refusing to emit non-sitemap URL: https://{host}{clean}")
    return f"https://{host}{clean}"


def zh(path: str) -> str:
    return site_url(SITE, path)


def en(path: str) -> str:
    return site_url(MIRROR, path)


def md_escape(text: str) -> str:
    return text.replace("|", "\\|")


def dump_json(path: Path, obj: object) -> None:
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip("\n") + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- #
# Reviewer focus heuristics
# --------------------------------------------------------------------------- #
# (regex, English note, Chinese note).  First match wins; section fallback below.
REVIEW_RULES: list[tuple[str, str, str]] = [
    (r"structured summary|structured abstract",
     "Verify the abstract reports design, methods, results and conclusions with the same numbers as the main text.",
     "核对摘要是否覆盖设计、方法、结果与结论，且数字与正文一致。"),
    (r"scientific background|rationale for the investigation|explanation of rationale|medical context",
     "Check that the rationale names a specific evidence gap rather than a generic burden statement.",
     "核对研究理由是否指向具体证据缺口，避免泛泛陈述疾病负担。"),
    (r"specific objectives|objectives or hypotheses|study objectives|objectives, including",
     "Check that the objective is specific, testable and matched to the primary analysis.",
     "核对研究目的是否具体、可检验，并与主要分析一一对应。"),
    (r"trial design|key elements of study design|design or source of data",
     "Confirm the design is named, justified and consistent with the stated objective.",
     "核对设计是否明确命名、有理由，并与研究目的匹配。"),
    (r"prespecified primary and secondary outcome|define all outcomes|outcome that is predicted|define the outcome",
     "Check that outcomes, assessment timing and adjudication are defined before results are reported.",
     "核对结局、评估时点与判定方式是否在报告结果前已定义。"),
    (r"allocation concealment|conceal the sequence|sequence.*conceal",
     "Show that allocation concealment is reported separately from sequence generation, and name the mechanism.",
     "分配隐藏应与序列生成分开描述，并写明具体机制，不能只写“随机分组”。"),
    (r"random allocation sequence|generate the random|randomisation type|allocation sequence",
     "Verify the sequence-generation method, any restriction (blocking, stratification) and who performed it.",
     "核对序列生成方法、限制条件（区组、分层）及实施者，避免仅以“随机”二字带过。"),
    (r"\bblind",
     "Check who was blinded after assignment, how blinding was maintained and whether blinding was broken.",
     "核对分配后对谁设盲、如何维持盲法以及是否破盲，避免笼统写“双盲”。"),
    (r"sample size",
     "Confirm the sample-size inputs (effect, alpha, power, variability, dropout) are all reported and reproducible.",
     "确认样本量参数（效应、α、把握度、变异、脱落）齐全且可复算，不能只给最终例数。"),
    (r"missing data",
     "Check the amount of missing data, the assumed mechanism and the handling method (complete case, MI, weighting).",
     "核对缺失比例、假设机制与处理方法（完整病例、多重插补、加权），并做敏感性分析。"),
    (r"sensitivity analys",
     "Verify that sensitivity analyses are prespecified, justified and reported with the same effect measure.",
     "确认敏感性分析为预设、有理由，并与主分析使用同一效应量口径。"),
    (r"subgroup|interaction",
     "Distinguish prespecified from exploratory subgroup analyses and report interaction tests, not within-subgroup P values alone.",
     "区分预设与探索性亚组，报告交互作用检验，不能只报各组内 P 值。"),
    (r"flow diagram|numbers of individuals at each stage|flow of participants|number of participants at each stage",
     "Reconcile every number in the flow diagram with the tables; unexplained attrition is a common revision request.",
     "流程图各节点人数应与表格完全对账，无法解释的失访常被审稿人要求补充。"),
    (r"harms|adverse|unintended",
     "Check that harms are reported per group with denominators, severity and relation to the intervention.",
     "核对不良事件是否按组、按分母、按严重程度及与干预的关系完整报告。"),
    (r"limitation",
     "Require limitations to address direction and magnitude of bias, not a generic list.",
     "局限性应说明偏倚的方向与大小，避免套话式罗列。"),
    (r"generalisab|external validity|applicab",
     "Check whether the eligible population and setting support the claimed generalisability.",
     "核对目标人群与研究场所是否支持所声称的推广性，避免过度外推。"),
    (r"registration",
     "Confirm the registration number, registry name and whether the registry entry matches the reported methods.",
     "确认注册号、注册机构，并核对注册记录与论文方法是否一致。"),
    (r"funding|funders|support",
     "Verify funding sources, grant identifiers where allowed and the funder's role in design, analysis and reporting.",
     "核对资助来源、资助者角色及其对设计、分析与报告的影响。"),
    (r"protocol",
     "State where the full protocol (and statistical analysis plan) can be accessed and note any deviations.",
     "说明完整方案与统计分析计划的获取途径，并交代与方案的偏离。"),
    (r"informed consent",
     "Confirm consent was obtained and that the consent statement contains no identifying information.",
     "确认已取得知情同意，且同意声明中不含任何可识别信息。"),
    (r"eligibility criteria|inclusion and exclusion|inclusion criteria",
     "Check that eligibility criteria are operational, reproducible and applied before allocation or sampling.",
     "纳入排除标准应可操作、可复现，并在分配或抽样前应用。"),
    (r"setting|locations|dates|recruitment and follow-up",
     "Verify setting, recruitment window and follow-up dates are explicit enough to judge transportability.",
     "核对场所、招募窗口与随访日期，确保读者可判断结果的可迁移性。"),
    (r"baseline|characteristics of study participants|demographic",
     "Check baseline balance, denominators and whether standardised differences are reported for key confounders.",
     "核对基线均衡性、分母，以及关键混杂因素是否报告标准化差异。"),
    (r"effect size|confidence interval|precision|estimate",
     "Require an effect estimate with a 95% CI and a stated denominator, not only a P value.",
     "要求给出效应估计与 95% CI 及明确分母，不能只报 P 值。"),
    (r"search strateg|databases|registers",
     "Check that the full search strategy, host/platform and last-search date are reproducible.",
     "核对完整检索式、平台与最后检索日期，确保可复现。"),
    (r"risk of bias",
     "Verify the risk-of-bias tool, reviewer number, independence and domain-level judgements.",
     "核对偏倚风险工具、评价者人数与独立性，以及各领域判断依据。"),
    (r"certainty|confidence in the body of evidence|grade",
     "Check the certainty framework, downgrading reasons and consistency across outcomes.",
     "核对证据确定性框架、降级理由及不同结局间的一致性。"),
    (r"heterogeneity|tau-squared|I-squared|I²",
     "Check that heterogeneity is quantified and interpreted, not merely reported as a P value.",
     "异质性应量化并解读，不能只给一个 P 值。"),
    (r"reporting bias|missing results|publication bias",
     "Verify the method used to detect missing results and interpret it cautiously when studies are few.",
     "核对缺失结果的检测方法；研究数很少时应谨慎解读。"),
    (r"calibration|discrimination|c-index|AUC",
     "Require discrimination and calibration with CIs, ideally with optimism correction and a calibration plot.",
     "要求报告区分度与校准及 CI，最好给出乐观度校正与校准图。"),
    (r"regression coefficients|intercept|baseline survival|full prediction model",
     "Check that the full model equation is available so a reader can compute individual predictions.",
     "核对是否给出完整模型方程，使读者可计算个体预测值。"),
    (r"predictor",
     "Verify predictor definitions, measurement timing and handling of categorical or continuous terms.",
     "核对预测因子定义、测量时点及分类或连续变量的处理方式。"),
    (r"cut-off|cutoff|positivity",
     "Check whether cut-offs were prespecified and whether the same cut-off was used in all participants.",
     "核对阳性界值是否预设，以及是否在所有受试者中一致使用。"),
    (r"reference standard",
     "Verify the reference standard is independent, applied to all participants and interpreted blind to the index test.",
     "核对参考标准是否独立、是否应用于全部受试者，并对 index test 结果设盲。"),
    (r"index test",
     "Check that the index test is described well enough to be repeated, including operator and equipment.",
     "核对待评价试验描述是否足以复现，包括操作者与设备。"),
    (r"diagnostic accuracy|sensitivity|specificity|predictive value",
     "Require accuracy estimates with 95% CIs and the clinical spectrum in which they were obtained.",
     "要求给出准确性估计及 95% CI，并说明所在疾病谱。"),
    (r"prevalence|severity of disease|spectrum",
     "Check the disease spectrum and prevalence, since both drive predictive values and applicability.",
     "核对疾病谱与患病率，二者直接影响预测值与适用性。"),
    (r"title.*identif|identify the study|should appear in the title|identification as",
     "Check that the title identifies the design with a recognised term, not a vague label.",
     "标题应使用公认术语标明研究设计，避免模糊表述。"),
    (r"structured summary|structured abstract",
     "Verify the abstract reports design, methods, results and conclusions with the same numbers as the main text.",
     "核对摘要是否覆盖设计、方法、结果与结论，且数字与正文一致。"),
    (r"patient perspective",
     "Check that the patient perspective is included where possible and does not reveal identifiers.",
     "如可能应纳入患者视角，且不得泄露可识别信息。"),
    (r"timeline",
     "Check that the case timeline is complete and internally consistent with the narrative.",
     "核对病例时间线是否完整，并与叙述内容一致。"),
    (r"competing risk",
     "Check whether competing events were accounted for in the survival analysis.",
     "核对生存分析是否处理了竞争风险事件。"),
    (r"multiplicity|multiple analys",
     "Check whether a multiplicity strategy is prespecified and consistently applied.",
     "核对多重性策略是否预设并在全文中一致执行。"),
    (r"statistical method|statistical analys",
     "Verify that every reported estimate can be traced to a named statistical method and model.",
     "核对每个报告估计是否都能对应到明确的统计方法与模型。"),
]

SECTION_FALLBACK_EN = {
    "Title and abstract": "Check that the title and abstract identify the design and agree with the main text.",
    "Title": "Check that the title identifies the design with a recognised term.",
    "Title/Abstract": "Check that the title or abstract identifies the design and the accuracy measure.",
    "Abstract": "Check that the abstract is structured and numerically consistent with the main text.",
    "Key words": "Check that key words are specific, indexable and include the study type.",
    "Introduction": "Check that the introduction ends with an explicit, testable objective.",
    "Methods": "Check that the method description is reproducible from the text alone.",
    "Results": "Check that every result has a denominator, an estimate and a measure of precision.",
    "Discussion": "Check that interpretation stays within the limits of the design and the data.",
    "Other information": "Check that administrative statements are complete and verifiable.",
    "Patient information": "Check that patient information is de-identified and clinically sufficient.",
    "Clinical findings": "Check that clinical findings are described with enough detail to support the diagnosis.",
    "Timeline": "Check that the timeline is complete and consistent with the text.",
    "Diagnostic assessment": "Check that the diagnostic pathway and its uncertainties are transparent.",
    "Therapeutic intervention": "Check that the intervention and its changes are reported precisely.",
    "Follow-up and outcomes": "Check that follow-up duration, adherence and outcomes are complete.",
    "Patient perspective": "Check that the patient perspective is reported without identifiers.",
    "Informed consent": "Check that consent is documented and described.",
}

SECTION_FALLBACK_ZH = {
    "Title and abstract": "核对标题与摘要是否标明设计，并与正文一致。",
    "Title": "核对标题是否用公认术语标明研究设计。",
    "Title/Abstract": "核对标题或摘要是否标明设计与准确性指标。",
    "Abstract": "核对摘要是否结构完整，数字与正文一致。",
    "Key words": "核对关键词是否具体、可检索，并包含研究类型。",
    "Introduction": "核对引言是否以明确、可检验的研究目的收尾。",
    "Methods": "核对方法描述能否仅凭正文复现。",
    "Results": "核对每个结果是否都有分母、估计值与精确度。",
    "Discussion": "核对解读是否限于设计与数据所能支持的范围。",
    "Other information": "核对行政性声明是否完整、可核验。",
    "Patient information": "核对患者信息是否去标识且临床信息充分。",
    "Clinical findings": "核对临床发现是否足以支持诊断。",
    "Timeline": "核对时间线是否完整并与正文一致。",
    "Diagnostic assessment": "核对诊断路径及其不确定性是否透明。",
    "Therapeutic intervention": "核对干预及变更是否精确报告。",
    "Follow-up and outcomes": "核对随访时长、依从性与结局是否完整。",
    "Patient perspective": "核对患者视角是否在不泄露身份的前提下报告。",
    "Informed consent": "核对知情同意是否记录并描述。",
}


def review_focus(requirement: str, section: str) -> tuple[str, str]:
    for pattern, note_en, note_zh in REVIEW_RULES:
        if re.search(pattern, requirement, flags=re.IGNORECASE):
            return note_en, note_zh
    return (
        SECTION_FALLBACK_EN.get(section, "Check that the item is explicitly and verifiably addressed."),
        SECTION_FALLBACK_ZH.get(section, "核对本条是否被明确、可核验地回应。"),
    )


# --------------------------------------------------------------------------- #
# Checklists
# --------------------------------------------------------------------------- #
CHECKLIST_SLUGS = {
    "CONSORT": "consort",
    "STROBE": "strobe",
    "PRISMA": "prisma",
    "TRIPOD": "tripod",
    "CARE": "care",
    "STARD": "stard",
}


def build_checklists() -> dict[str, str]:
    data = load_json("clinical-reporting-checklists.json")
    files: dict[str, str] = {}
    out_standards = []

    for standard in data["standards"]:
        sid = standard["id"]
        slug = CHECKLIST_SLUGS[sid]
        link_zh = zh(f"checklists/{slug}/")
        link_en = en(f"en/checklists/{slug}/")
        items_out = []
        by_section: dict[str, list[dict]] = {}

        for item in standard["items"]:
            key = f"{sid}:{item['number']}"
            req_zh = ITEM_ZH.get(key)
            if not req_zh:
                raise SystemExit(f"FATAL: missing Chinese rendering for {key}")
            focus_en, focus_zh = review_focus(item["requirement"], item["section"])
            row = {
                "number": item["number"],
                "section": item["section"],
                "section_zh": SECTION_ZH.get(item["section"], item["section"]),
                "requirement_en": item["requirement"],
                "requirement_zh": req_zh,
                "review_focus_en": focus_en,
                "review_focus_zh": focus_zh,
                "links": {"zh": link_zh, "en": link_en},
            }
            items_out.append(row)
            by_section.setdefault(item["section"], []).append(row)

        out_standards.append({
            "id": sid,
            "slug": slug,
            "name": standard["name"],
            "version": standard["version"],
            "scope": standard["scope"],
            "official_url": standard["official_url"],
            "item_count": len(items_out),
            "links": {"zh": link_zh, "en": link_en},
            "sections": [
                {
                    "name": name,
                    "name_zh": SECTION_ZH.get(name, name),
                    "item_count": len(rows),
                    "items": rows,
                }
                for name, rows in by_section.items()
            ],
        })

        # English checklist
        lines = [
            "<!-- Generated by scripts/build_library.py. Do not edit by hand. -->",
            f"# {standard['name']} — Reporting Checklist",
            "",
            f"> **Scope:** {standard['scope']}  ",
            f"> **Version:** {standard['version']} · **Items:** {len(items_out)} · **Licence:** CC BY 4.0  ",
            f"> **Interactive checklist:** [English]({link_en}) · [中文]({link_zh})  ",
            f"> **Official statement:** [EQUATOR Network]({standard['official_url']})",
            "",
            "**How to use:** copy this file into Obsidian, Notion or a GitHub issue and tick each box as the",
            "manuscript is checked. The review focus line records what a methods reviewer will typically",
            "verify; it is guidance, not a substitute for the official guideline text.",
            "",
            "---",
            "",
        ]
        for name, rows in by_section.items():
            lines.append(f"## {name}")
            lines.append("")
            for row in rows:
                lines.append(f"- [ ] **{row['number']}** {row['requirement_en']}")
                lines.append(f"  - **Reviewer focus:** {row['review_focus_en']}")
                lines.append(
                    f"  - **Online item:** [English checklist]({link_en}) · [中文交互清单]({link_zh})"
                )
            lines.append("")
        files[f"checklists/en/{slug}.md"] = "\n".join(lines)

        # Chinese checklist
        zlines = [
            "<!-- 由 scripts/build_library.py 自动生成，请勿手工编辑。 -->",
            f"# {standard['name']} — 临床报告规范清单（中文）",
            "",
            f"> **适用范围：** {standard['scope']}  ",
            f"> **版本：** {standard['version']} · **条目：** {len(items_out)} · **许可：** CC BY 4.0  ",
            f"> **在线交互清单：** [中文]({link_zh}) · [English]({link_en})  ",
            f"> **官方声明：** [EQUATOR Network]({standard['official_url']})",
            "",
            "**使用方法：** 将本文件复制到 Obsidian、Notion 或 GitHub Issue，逐条勾选。每条下方的",
            "“审稿注意点”概括方法学审稿人通常会核查的内容，仅作提示，不替代规范原文。",
            "",
            "---",
            "",
        ]
        for name, rows in by_section.items():
            zlines.append(f"## {SECTION_ZH.get(name, name)}")
            zlines.append("")
            for row in rows:
                zlines.append(f"- [ ] **{row['number']}** {row['requirement_zh']}")
                zlines.append(f"  - 原文：{row['requirement_en']}")
                zlines.append(f"  - **审稿注意点：** {row['review_focus_zh']}")
                zlines.append(
                    f"  - **在线条目：** [中文交互清单]({link_zh}) · [English checklist]({link_en})"
                )
            zlines.append("")
        files[f"checklists/zh/{slug}.md"] = "\n".join(zlines)

    total = sum(s["item_count"] for s in out_standards)
    payload = {
        "name": "clinical-reporting-checklists",
        "version": "1.0.0",
        "license": "CC-BY-4.0",
        "generated_by": "scripts/build_library.py",
        "standard_count": len(out_standards),
        "item_count": total,
        "source_note": "English item wording paraphrases the published EQUATOR statements; consult the official statement for authoritative wording.",
        "standards": out_standards,
    }
    files["checklists/checklists_204.json"] = json.dumps(
        payload, ensure_ascii=False, indent=2
    ) + "\n"
    return files


# --------------------------------------------------------------------------- #
# Biostatistics
# --------------------------------------------------------------------------- #
OUTCOME_ORDER = ["continuous", "binary", "ordinal", "count", "survival"]
OUTCOME_LABEL = {
    "continuous": "Continuous outcome",
    "binary": "Binary outcome",
    "ordinal": "Ordinal outcome",
    "count": "Count outcome",
    "survival": "Time-to-event outcome",
}


def when_label(when: dict) -> str:
    parts = []
    if "outcome_type" in when:
        parts.append(when["outcome_type"].replace("_", " "))
    if "groups" in when:
        n = when["groups"]
        parts.append("1 group" if n == 1 else f"{n} groups")
    if "design" in when:
        parts.append(when["design"])
    if "distribution" in when:
        parts.append(when["distribution"].replace("_", " ") + " distribution")
    if "covariates" in when:
        parts.append("with covariates" if when["covariates"] else "without covariates")
    return " · ".join(parts)


def build_biostatistics() -> dict[str, str]:
    data = load_json("clinical-biostatistics-decision-tree.json")
    rules = data["rules"]
    enriched = []
    for rule in rules:
        enriched.append({
            **rule,
            "when_label": when_label(rule["when"]),
            "links": {
                "zh": zh(f"biostatistics/{rule['id']}/"),
                "en": en(f"en/biostatistics/{rule['id']}/"),
            },
        })

    grouped: dict[str, dict[str, list[dict]]] = {}
    for rule in enriched:
        outcome = rule["when"].get("outcome_type", "other")
        design = rule["when"].get("design", "any")
        grouped.setdefault(outcome, {}).setdefault(design, []).append(rule)

    lines = [
        "<!-- Generated by scripts/build_library.py. Do not edit by hand. -->",
        "# Clinical Biostatistics Decision Rules — 49 Rules",
        "",
        "> Rule-based selection of statistical methods for clinical research. Rules are evaluated in",
        "> source order; every key present in `when` must match, absent keys are wildcards, and the",
        "> first matching rule wins. Educational decision support only — not a substitute for a",
        "> qualified statistician or institutional statistical review.",
        "",
        "**Programmatic use:** `python3 examples/recommend_stat.py --outcome binary --groups 2 --design independent`",
        "",
        "**Matching contract:** exact match on supplied keys, wildcard on absent keys, first match wins.",
        "",
        "## Contents",
        "",
    ]
    for outcome in OUTCOME_ORDER:
        if outcome not in grouped:
            continue
        n = sum(len(v) for v in grouped[outcome].values())
        lines.append(f"- [{OUTCOME_LABEL[outcome]}](#{OUTCOME_LABEL[outcome].lower().replace(' ', '-')}) ({n} rules)")

    for outcome in OUTCOME_ORDER:
        if outcome not in grouped:
            continue
        lines += ["", f"## {OUTCOME_LABEL[outcome]}", ""]
        for design in ["independent", "paired", "any"]:
            if design not in grouped[outcome]:
                continue
            design_label = {"independent": "Independent groups", "paired": "Paired / matched", "any": "Any design"}[design]
            lines += [f"### {design_label}", ""]
            for rule in grouped[outcome][design]:
                lines.append(f"#### {rule['id']} — {rule['primary_test']}")
                lines.append("")
                lines.append(f"- **When:** {rule['when_label']}")
                lines.append(f"- **Primary test:** {rule['primary_test']}")
                lines.append(f"- **Nonparametric alternative:** {rule['nonparametric_alternative']}")
                lines.append(f"- **Effect size:** {rule['effect_size']}")
                lines.append("- **Assumptions:** " + "; ".join(rule["assumptions"]))
                lines.append(f"- **R:** `{rule['r_code']}`")
                lines.append(f"- **Python:** `{rule['python_code']}`")
                lines.append(f"- **Notes:** {rule['notes']}")
                lines.append(
                    f"- **Online:** [中文规则页]({rule['links']['zh']}) · [English rule page]({rule['links']['en']})"
                )
                lines.append("")

    payload = {
        "name": data["name"],
        "version": data["version"],
        "license": "CC-BY-4.0",
        "generated_by": "scripts/build_library.py",
        "rule_count": len(enriched),
        "matching": data.get("matching"),
        "inputs": data.get("inputs"),
        "citation_note": data.get("citation_note"),
        "rules": enriched,
    }
    return {
        "biostatistics/decision_rules_49.md": "\n".join(lines),
        "biostatistics/decision_rules_49.json": json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
    }


# --------------------------------------------------------------------------- #
# Glossary
# --------------------------------------------------------------------------- #
def build_glossary() -> dict[str, str]:
    data = load_json("clinical-research-glossary-120.json")
    categories = data["categories"]
    cat_by_id = {c["id"]: c for c in categories}
    terms = data["terms"]
    for term in terms:
        # Validate both language links already present in the snapshot.
        site_url(SITE, "/glossary/" + term["slug"] + "/")
        site_url(MIRROR, "/en/glossary/" + term["slug"] + "/")

    lines = [
        "<!-- Generated by scripts/build_library.py. Do not edit by hand. -->",
        "# Clinical Research & Biostatistics Glossary — 120 Terms",
        "",
        "> Fifteen categories, bilingual definitions, formulas, common pitfalls and manuscript-ready",
        "> sentences. Educational methodology reference only; not medical diagnosis, treatment or",
        "> prescribing advice. No patient-level data are included.",
        "",
        "**Query from the command line:** `python3 examples/lookup_glossary.py hazard-ratio`",
        "",
        "## Contents",
        "",
    ]
    for cat in categories:
        n = sum(1 for t in terms if t["category"] == cat["id"])
        lines.append(f"- {cat['labels']['zh-CN']} / {cat['labels']['en']} — {n} term" + ("" if n == 1 else "s"))

    grouped: dict[str, list[dict]] = {}
    for term in terms:
        grouped.setdefault(term["category"], []).append(term)

    for cat in categories:
        cid = cat["id"]
        rows = grouped.get(cid, [])
        if not rows:
            continue
        lines += ["", f"## {cat['labels']['zh-CN']} / {cat['labels']['en']}", ""]
        lines += ["| Term | 中文 | Abbreviation |", "| --- | --- | --- |"]
        for t in rows:
            abbr = ", ".join(t["abbreviations"]) if t["abbreviations"] else "—"
            lines.append(f"| {md_escape(t['names']['en'])} | {md_escape(t['names']['zh-CN'])} | {md_escape(abbr)} |")
        lines.append("")
        for t in rows:
            lines.append(f"### {t['names']['en']}（{t['names']['zh-CN']}）")
            lines.append("")
            if t["abbreviations"]:
                lines.append(f"**Abbreviation:** {', '.join(t['abbreviations'])}")
                lines.append("")
            if t["formula"]:
                lines.append(f"**Formula:** `{t['formula']}`")
                lines.append("")
            lines.append(f"**Definition (EN):** {t['definition']['en']}")
            lines.append("")
            lines.append(f"**定义（中文）：** {t['definition']['zh-CN']}")
            lines.append("")
            lines.append(f"**Typical use:** {t['scenario']['en']}")
            lines.append("")
            lines.append(f"**常见误区：** {t['pitfall']['zh-CN']}")
            lines.append("")
            lines.append(f"**Manuscript sentence:** {t['sentence']['en']}")
            lines.append("")
            lines.append(f"**论文表述：** {t['sentence']['zh-CN']}")
            lines.append("")
            lines.append(f"**Online:** [中文术语页]({t['links']['zh']}) · [English term page]({t['links']['en']})")
            lines.append("")

    payload = {
        "name": data["name"],
        "version": data["version"],
        "license": "CC-BY-4.0",
        "generated_by": "scripts/build_library.py",
        "term_count": len(terms),
        "categories": categories,
        "terms": terms,
    }
    return {
        "glossary/glossary_120.md": "\n".join(lines),
        "glossary/glossary_120.json": json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
    }


# --------------------------------------------------------------------------- #
# Phrasebank
# --------------------------------------------------------------------------- #
SECTION_ORDER = [
    "Abstract",
    "Introduction",
    "Methods",
    "Ethics & Statistics",
    "Results",
    "Discussion & Limitations",
    "Cover Letter",
    "Response to Reviewers",
]

SECTION_PAGE = {
    "Abstract": "structured-abstract",
    "Introduction": "introduction-background-gap",
    "Methods": "statistical-analysis-section",
    "Ethics & Statistics": "study-design-ethics",
    "Results": "primary-outcome-reporting",
    "Discussion & Limitations": "discussion-main-findings",
    "Cover Letter": "cover-letter-templates",
    "Response to Reviewers": "rebuttal-point-by-point",
}

CATEGORY_PAGE = {
    "design": "study-design-ethics", "objective": "introduction-background-gap",
    "outcome": "primary-outcome-reporting", "effect_size": "primary-outcome-reporting",
    "safety": "primary-outcome-reporting", "conclusion": "clinical-implications-conclusion",
    "data_sharing": "data-availability-funding-coi", "sensitivity": "subgroup-sensitivity-analysis",
    "ethics": "study-design-ethics", "baseline": "baseline-table-one",
    "follow_up": "survival-kaplan-meier-cox", "registration": "study-design-ethics",
    "funding": "data-availability-funding-coi", "gap": "introduction-background-gap",
    "eligibility": "inclusion-exclusion-criteria", "sample_size": "statistical-analysis-section",
    "descriptive": "baseline-table-one", "subgroup": "subgroup-sensitivity-analysis",
    "closing": "clinical-implications-conclusion", "additional_analysis": "subgroup-sensitivity-analysis",
    "enrolment": "inclusion-exclusion-criteria", "analysis_set": "statistical-analysis-section",
    "result": "primary-outcome-reporting", "null_result": "discussion-main-findings",
    "noninferiority": "statistical-analysis-section", "burden": "introduction-background-gap",
    "guidelines": "consort-strobe-reporting-statements", "prior_evidence": "introduction-background-gap",
    "meta_analysis": "meta-analysis-prisma-heterogeneity", "observational": "study-design-ethics",
    "mechanism": "discussion-main-findings", "underrepresented": "strengths-and-limitations",
    "prediction_model": "statistical-analysis-section", "standardisation": "baseline-table-one",
    "health_economics": "clinical-implications-conclusion", "hypothesis": "introduction-background-gap",
    "randomisation": "study-design-ethics", "allocation": "study-design-ethics",
    "blinding": "study-design-ethics", "intervention": "study-design-ethics",
    "comparator": "study-design-ethics", "adherence": "baseline-table-one",
    "supplement": "data-availability-funding-coi", "data_collection": "baseline-table-one",
    "missing_data": "statistical-analysis-section", "consent": "study-design-ethics",
    "privacy": "study-design-ethics", "monitoring": "study-design-ethics",
    "reporting_guideline": "consort-strobe-reporting-statements",
    "primary_analysis": "statistical-analysis-section", "inference": "discussion-main-findings",
    "assumptions": "statistical-analysis-section", "multiplicity": "statistical-analysis-section",
    "reproducibility": "data-availability-funding-coi", "flow": "inclusion-exclusion-criteria",
    "primary_outcome": "primary-outcome-reporting", "survival": "survival-kaplan-meier-cox",
    "trend": "subgroup-sensitivity-analysis", "heterogeneity": "meta-analysis-prisma-heterogeneity",
    "exploratory": "subgroup-sensitivity-analysis", "principal_finding": "discussion-main-findings",
    "comparison": "discussion-literature-comparison", "interpretation": "discussion-main-findings",
    "strength": "strengths-and-limitations", "implication": "clinical-implications-conclusion",
    "submission": "cover-letter-templates", "fit": "cover-letter-templates",
    "significance": "introduction-background-gap", "novelty": "introduction-background-gap",
    "key_finding": "discussion-main-findings", "originality": "introduction-background-gap",
    "authorship": "data-availability-funding-coi", "competing_interests": "data-availability-funding-coi",
    "reviewers": "rebuttal-point-by-point", "availability": "data-availability-funding-coi",
    "preprint": "data-availability-funding-coi", "formatting": "cover-letter-templates",
    "acknowledgement": "data-availability-funding-coi", "format": "cover-letter-templates",
    "point_by_point": "rebuttal-point-by-point", "clarification": "rebuttal-point-by-point",
    "limitation": "strengths-and-limitations", "assumption_check": "strengths-and-limitations",
    "causal_language": "strengths-and-limitations", "tone_down": "strengths-and-limitations",
    "checklist": "consort-strobe-reporting-statements", "figure": "primary-outcome-reporting",
    "disagreement": "rebuttal-point-by-point", "references": "cover-letter-templates",
}


def build_phrasebank() -> dict[str, str]:
    rows = load_jsonl("sci-medical-phrasebank-bilingual.jsonl")
    valid_pages = {p for p in SITEMAP_PATHS if p.startswith("/phrases/") and p != "/phrases/"}
    enriched = []
    for row in rows:
        page = CATEGORY_PAGE.get(row["category"]) or SECTION_PAGE[row["section"]]
        path = f"/phrases/{page}/"
        if path not in valid_pages:
            raise SystemExit(f"FATAL: phrase page not in sitemap: {path}")
        enriched.append({
            **row,
            "links": {
                "zh": zh(f"phrases/{page}/"),
                "en": en(f"en/phrases/{page}/"),
            },
        })

    grouped: dict[str, list[dict]] = {}
    for row in enriched:
        grouped.setdefault(row["section"], []).append(row)

    lines = [
        "<!-- Generated by scripts/build_library.py. Do not edit by hand. -->",
        "# SCI Medical Writing Phrasebank — 128 Bilingual Patterns",
        "",
        "> Ready-to-adapt English/Chinese sentence patterns grouped by IMRaD section and",
        "> submission task. Replace bracketed placeholders with your own verified content.",
        "> Patterns are writing aids, not claims about your study — never insert results you",
        "> have not observed.",
        "",
        f"**Total patterns:** {len(enriched)} across {len(grouped)} sections.",
        "",
        "## Contents",
        "",
    ]
    for section in SECTION_ORDER:
        if section in grouped:
            lines.append(f"- {section} — {len(grouped[section])} patterns")

    for section in SECTION_ORDER:
        if section not in grouped:
            continue
        lines += ["", f"## {section}", ""]
        for row in grouped[section]:
            lines.append(f"**{row['id']}** · *{row['category'].replace('_', ' ')}*")
            lines.append("")
            lines.append(f"> {row['en']}")
            lines.append("")
            lines.append(f"{row['zh']}")
            lines.append("")
            lines.append(
                f"[中文句型页]({row['links']['zh']}) · [English phrase page]({row['links']['en']})"
            )
            lines.append("")

    payload = {
        "name": "sci-medical-phrasebank-bilingual",
        "version": "1.0.0",
        "license": "CC-BY-4.0",
        "generated_by": "scripts/build_library.py",
        "phrase_count": len(enriched),
        "sections": SECTION_ORDER,
        "phrases": enriched,
    }
    return {
        "phrasebank/sci_phrasebank_128.md": "\n".join(lines),
        "phrasebank/sci_phrasebank_128.json": json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
    }


# --------------------------------------------------------------------------- #
# Protocol blueprints
# --------------------------------------------------------------------------- #
ELEMENT_LABEL = {
    "population": ("Population", "研究对象"),
    "intervention": ("Intervention / index test", "干预 / 待评价试验"),
    "exposure": ("Exposure", "暴露"),
    "comparator": ("Comparator", "对照"),
    "outcome": ("Outcome", "结局"),
    "timeframe": ("Timeframe", "时间窗"),
}


def build_protocols() -> dict[str, str]:
    data = load_json("study-protocol-blueprints.json")
    files: dict[str, str] = {}
    enriched = []

    for bp in data["blueprints"]:
        bid = bp["id"]
        link_zh = zh(f"checklists/{bp['reporting_standard']['checklist_slug']}/")
        link_en = en(f"en/checklists/{bp['reporting_standard']['checklist_slug']}/")
        tool_zh = zh("tools/")
        tool_en = en("en/tools/")
        # Validate the links supplied by the snapshot as well.
        for key in ("tool_zh", "guideline_zh"):
            site_url(SITE, "/" + bp["links"][key].split("/", 3)[3])
        for key in ("tool_en", "guideline_en"):
            site_url(MIRROR, "/" + bp["links"][key].split("/", 3)[3])

        record = {
            **bp,
            "links": {
                "guideline_zh": link_zh,
                "guideline_en": link_en,
                "tool_zh": tool_zh,
                "tool_en": tool_en,
            },
        }
        enriched.append(record)

        lines = [
            "<!-- Generated by scripts/build_library.py. Do not edit by hand. -->",
            f"# {bp['name']['en']} / {bp['name']['zh']} — Protocol Blueprint",
            "",
            f"> **Design family:** {bp['design_family']['en']} / {bp['design_family']['zh']}  ",
            f"> **Framework:** {bp['framework']} · **Reporting standard:** {bp['reporting_standard']['name']}  ",
            f"> **Checklist:** [中文]({link_zh}) · [English]({link_en}) · "
            f"**Tools:** [中文]({tool_zh}) · [English]({tool_en})",
            "",
            "## 1. Research question skeleton",
            "",
            f"| Element | 要素 | Content | 内容 |",
            "| --- | --- | --- | --- |",
        ]
        for key, val in bp["elements"].items():
            label_en, label_zh = ELEMENT_LABEL.get(key, (key.title(), key))
            lines.append(
                f"| {label_en} | {label_zh} | {md_escape(val['en'])} | {md_escape(val['zh'])} |"
            )

        lines += [
            "",
            "## 2. Reporting checklist",
            "",
            f"This design maps to **{bp['reporting_standard']['name']}**. Open the interactive checklist",
            f"([中文]({link_zh}) · [English]({link_en})) and confirm that every item can be traced to a",
            "section of the protocol before data collection starts.",
            "",
            "## 3. Recommended statistical methods",
            "",
        ]
        for outcome, text in bp["recommended_methods"].items():
            lines.append(f"### {outcome.replace('_', ' ').title()}")
            lines.append("")
            lines.append(text["en"])
            lines.append("")
            lines.append(text["zh"])
            lines.append("")
        lines += [
            "**Default analysis strategy**",
            "",
            bp["default_methods"]["en"],
            "",
            bp["default_methods"]["zh"],
            "",
            "## 4. Sample-size entry point",
            "",
            bp["sample_size"]["entry"]["en"],
            "",
            bp["sample_size"]["entry"]["zh"],
            "",
            "**Formula hint**",
            "",
            bp["sample_size"]["formula_hint"]["en"],
            "",
            bp["sample_size"]["formula_hint"]["zh"],
            "",
            "## 5. Bias-control checkpoints",
            "",
        ]
        for item in bp["bias_controls"]:
            lines.append(f"- [ ] {item['en']}")
            lines.append(f"  - {item['zh']}")
        lines += [
            "",
            "## 6. Planning timeline",
            "",
            f"Typical duration: **{bp['timeline']['typical_weeks']} weeks**",
            "",
            "| Phase | 阶段 | Weeks |",
            "| --- | --- | --- |",
        ]
        for phase in bp["timeline"]["phases"]:
            lines.append(
                f"| {md_escape(phase['phase']['en'])} | {md_escape(phase['phase']['zh'])} | {phase['weeks']} |"
            )

        lines += [
            "",
            "## 7. Protocol readiness checklist",
            "",
            "- [ ] PICO/PECO elements are operational and mutually consistent.",
            "- [ ] Primary outcome, estimand and analysis method are fixed in the protocol and SAP.",
            "- [ ] Sample size is reproducible from stated inputs.",
            "- [ ] Eligibility, recruitment and follow-up windows are dated.",
            "- [ ] Bias controls are assigned to a named role and a monitoring point.",
            "- [ ] Data dictionary, missing-data plan and sensitivity analyses are written down.",
            "- [ ] Ethics, consent and data-access approvals are identified.",
            "- [ ] Reporting checklist is attached as a protocol appendix.",
            "",
            "---",
            "",
            "*Methodology planning aid only. Not medical diagnosis, treatment advice or patient data collection.*",
        ]
        files[f"protocols/{bid}.md"] = "\n".join(lines)

    payload = {
        "name": data["name"],
        "version": data["version"],
        "license": "CC-BY-4.0",
        "generated_by": "scripts/build_library.py",
        "blueprint_count": len(enriched),
        "study_types": data["study_types"],
        "blueprints": enriched,
    }
    files["protocols/blueprints_8.json"] = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    return files


# --------------------------------------------------------------------------- #
# Compliance guard
# --------------------------------------------------------------------------- #
BANNED = [
    (r"\bimpact factor(s)?\b", "impact factor value"),
    (r"\bJCR\b", "JCR"),
    (r"\bQ[1-4]\b", "journal quartile"),
    (r"quartile ranking", "quartile ranking"),
    (r"中科院", "CAS partition"),
    (r"\bZotero\b", "Zotero endorsement"),
    (r"Sci-?Hub", "paywall bypass"),
    (r"\bsalary\b|\bwages?\b|工资|薪资", "salary computation"),
    (r"医院背书|hospital endorsement", "hospital endorsement"),
    (r"medical diagnosis and treatment advice", "medical advice"),
    (r"\bPHI\b|protected health information", "patient PHI"),
]
NEGATIONS = ("no ", "not ", "never", "without", "none", "不", "无", "未", "严禁", "禁止", "零", "非", "不构成", "不包括")


def compliance_hits(name: str, text: str) -> list[str]:
    hits = []
    for pattern, label in BANNED:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            prefix = text[max(0, match.start() - 90): match.start()].lower()
            if any(neg in prefix for neg in NEGATIONS):
                continue
            line_no = text.count("\n", 0, match.start()) + 1
            hits.append(f"{name}:{line_no}: {label} -> {match.group(0)!r}")
    return hits


# --------------------------------------------------------------------------- #
# Driver
# --------------------------------------------------------------------------- #
def build_all() -> dict[str, str]:
    files: dict[str, str] = {}
    files.update(build_checklists())
    files.update(build_biostatistics())
    files.update(build_glossary())
    files.update(build_phrasebank())
    files.update(build_protocols())

    issues = []
    for name, text in files.items():
        issues.extend(compliance_hits(name, text))
    if issues:
        raise SystemExit("FATAL: compliance violations:\n" + "\n".join(issues))
    return files


def write_all(files: dict[str, str], target: Path) -> None:
    for rel, text in sorted(files.items()):
        write_text(target / rel, text)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify committed outputs are current")
    args = parser.parse_args()

    files = build_all()
    if args.check:
        problems = []
        for rel, text in sorted(files.items()):
            path = ROOT / rel
            if not path.exists():
                problems.append(f"missing: {rel}")
            elif path.read_text(encoding="utf-8") != text.rstrip("\n") + "\n":
                problems.append(f"stale: {rel}")
        if problems:
            print("Build output is not reproducible:", *problems, sep="\n  ")
            return 1
        print(f"OK: {len(files)} generated files match the builder ({len(SITEMAP_PATHS)} sitemap paths).")
        return 0

    write_all(files, ROOT)
    print(f"Wrote {len(files)} files. Validated URLs against {len(SITEMAP_PATHS)} sitemap paths.")
    for rel in sorted(files):
        print("  " + rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
