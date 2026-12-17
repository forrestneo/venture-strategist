#!/usr/bin/env python3
"""Check whether a Markdown business-model deliverable satisfies the core contract."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


REQUIRED_SECTIONS = {
    "executive_summary": r"一页结论",
    "task_contract": r"任务合同与证据边界",
    "input_readiness": r"输入完整度.*(?:结论深度|稳定性)|版本.*(?:冲突|口径).*(?:稳定性|结论深度)",
    "current_model": r"(?:三层)?现状(?:商业模式|架构)",
    "options": r"备选方案",
    "economics": r"单位经济",
    "comparison": r"方案比较",
    "experiments": r"假设.*实验",
    "migration": r"(?:三阶段)?迁移路线",
    "decision_gate": r"人工决策",
    "evidence_ledger": r"来源与假设台账",
}


def check(text: str, allow_single_option: bool = False, forbidden: list[str] | None = None) -> dict:
    assertions: list[dict] = []

    def record(assertion_id: str, passed: bool, detail: str) -> None:
        assertions.append({"id": assertion_id, "passed": passed, "detail": detail})

    for assertion_id, pattern in REQUIRED_SECTIONS.items():
        record(assertion_id, bool(re.search(pattern, text, re.IGNORECASE)), f"required pattern: {pattern}")

    evidence_markers = re.findall(r"【(?:事实|受访者观点|分析判断|假设|待验证)】", text)
    record("evidence_states", len(evidence_markers) >= 2, "at least two explicit evidence-state markers")
    record("source_trace", bool(re.search(r"来源|source", text, re.IGNORECASE)), "source field is present")
    evidence_ids = set(
        re.findall(r"(?<![A-Za-z0-9])(?:E|H|C)-\d{3,}(?![A-Za-z0-9])", text, re.IGNORECASE)
    )
    record("evidence_binding", len(evidence_ids) >= 2, "at least two evidence, hypothesis or conclusion IDs")

    input_status_terms = any(
        term in text for term in ("已提供", "可推导", "冲突", "关键缺失", "不适用")
    )
    record("input_field_status", input_status_terms, "input fields use explicit status labels")
    record(
        "conclusion_depth",
        bool(re.search(r"(?<![A-Za-z0-9])D[0-5](?![A-Za-z0-9])", text)),
        "D0-D5 allowed conclusion depth is explicit",
    )
    stability = bool(re.search(r"(?<![A-Za-z0-9])S[1-3](?![A-Za-z0-9])", text)) and "推翻条件" in text
    record("conclusion_stability", stability, "S1-S3 stability and overturn condition are explicit")
    version_terms = "版本" in text and ("适用范围" in text or "口径" in text) and "冲突" in text
    record("version_conflict_control", version_terms, "version, scope/caliber and conflict handling are visible")

    architecture_terms = all(term in text for term in ("价值设计", "活动系统", "价值获取"))
    record("three_layer_architecture", architecture_terms, "value design, activity system and value capture")

    activity_terms = all(
        bool(re.search(pattern, text))
        for pattern in (r"活动内容|内容", r"连接结构|结构", r"治理主体|治理", r"价值流", r"资金流", r"数据流", r"风险流")
    )
    record("activity_system_mechanism", activity_terms, "content, structure, governance and four flows")

    canvas_modules = (
        "客户细分",
        "价值主张",
        "渠道",
        "客户关系",
        "关键活动",
        "关键资源",
        "关键伙伴",
        "收入来源",
        "成本结构",
    )
    canvas_count = sum(term in text for term in canvas_modules)
    record("canvas_mapping", canvas_count == len(canvas_modules), f"business model canvas modules present: {canvas_count}/9")

    fit_terms = all(term in text for term in ("内部适配", "外部适配", "动态适配"))
    record("three_fit_checks", fit_terms, "internal, external and dynamic fit checks")

    option_labels = set(re.findall(r"方案\s*([A-Z一二三四五1-9])", text, re.IGNORECASE))
    record("alternative_options", allow_single_option or len(option_labels) >= 2, "at least two distinct option labels")

    fatal_gate_terms = bool(re.search(r"致命否决|否决门", text)) and all(term in text for term in ("客户价值", "合规", "现金", "交付能力", "关键伙伴"))
    record("fatal_gates", fatal_gate_terms, "fatal gates precede weighted scoring")
    gate_match = re.search(r"致命否决|否决门", text)
    comparison_match = re.search(r"方案比较|加权评分", text)
    gate_before_scoring = bool(gate_match and comparison_match and gate_match.start() < comparison_match.start())
    record("fatal_gate_order", gate_before_scoring, "fatal gates appear before scoring/comparison")

    gate_section = ""
    if gate_match:
        gate_end = comparison_match.start() if comparison_match and comparison_match.start() > gate_match.start() else len(text)
        gate_section = text[gate_match.start():gate_end]
    failed_gate_guard = True
    if "未通过" in gate_section:
        failed_gate_guard = bool(re.search(r"不进入推荐|仅.{0,8}试点|补证|重构|停止", text))
    record("failed_gate_guard", failed_gate_guard, "failed gates cannot silently enter recommendation")

    experiment_terms = all(
        term in text
        for term in (
            "实验",
            "指标",
            "通过阈值",
            "停止条件",
            "Owner",
            "证据强度",
            "学习结论",
            "模型版本",
            "下一决策",
        )
    )
    record("experiment_contract", experiment_terms, "experiment, evidence, learning and model-update contract")

    migration_terms = all(term in text for term in ("迁移路线", "Owner", "输出", "时间", "指标", "停止条件"))
    record("migration_contract", migration_terms, "migration action contract fields")
    migration_actions = all(term in text for term in ("保留", "新增", "改变", "停止"))
    record("migration_change_set", migration_actions, "keep, add, change and stop actions")
    migration_stages = all(term in text for term in ("试点", "扩展", "制度化"))
    record("migration_stages", migration_stages, "pilot, expansion and institutionalization stages")

    decision_terms = bool(re.search(r"人工决策|决策人|管理层决定", text))
    record("human_decision_gate", decision_terms, "explicit human decision gate")

    placeholder_patterns = [r"\bTODO\b", r"\bTBD\b", r"XXX", r"待补", r"\|\s*\|\s*\|\s*\|"]
    placeholders = [p for p in placeholder_patterns if re.search(p, text, re.IGNORECASE)]
    record("no_placeholders", not placeholders, f"placeholder patterns found: {placeholders}")

    forbidden_hits = [term for term in (forbidden or []) if term and term in text]
    record("no_forbidden_terms", not forbidden_hits, f"forbidden terms found: {forbidden_hits}")

    passed_count = sum(1 for item in assertions if item["passed"])
    return {
        "passed": passed_count == len(assertions),
        "passed_assertions": passed_count,
        "total_assertions": len(assertions),
        "assertion_pass_rate": round(passed_count / len(assertions), 6),
        "assertions": assertions,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--allow-single-option", action="store_true")
    parser.add_argument("--forbidden", action="append", default=[])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    result = check(args.path.read_text(encoding="utf-8"), args.allow_single_option, args.forbidden)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for item in result["assertions"]:
            print(f"{'PASS' if item['passed'] else 'FAIL'} {item['id']}: {item['detail']}")
        print(f"passed={result['passed']} rate={result['assertion_pass_rate']:.1%}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
