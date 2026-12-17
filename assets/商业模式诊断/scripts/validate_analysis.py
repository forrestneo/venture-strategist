#!/usr/bin/env python3
"""Validate structured business-model analysis JSON.

This validator checks structure and selected safety gates. It does not judge
whether evidence is true or whether a recommendation is strategically sound.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


CANVAS_MODULES = (
    "customer_segments",
    "value_propositions",
    "channels",
    "customer_relationships",
    "revenue_streams",
    "key_resources",
    "key_activities",
    "key_partners",
    "cost_structure",
)
EVIDENCE_STATES = {"实证", "估算", "假设", "待核实"}
SEVERITIES = {"P0", "P1", "P2"}
PRIORITIES = {"recommended", "alternative"}


def _missing_fields(value: Any, fields: tuple[str, ...], path: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"{path} must be an object"]
    return [f"{path}.{field} is required" for field in fields if value.get(field) in (None, "", [])]


def validate_document(document: Any) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(document, dict):
        return {"passed": False, "errors": ["root must be an object"], "warnings": []}

    required_top = (
        "meta",
        "evidence_summary",
        "canvas",
        "cross_module_checks",
        "issues",
        "recommendations",
        "target_canvas_changes",
        "validation_plan",
        "limitations",
    )
    errors.extend(_missing_fields(document, required_top, "root"))

    meta = document.get("meta")
    errors.extend(
        _missing_fields(
            meta,
            ("subject", "scope", "as_of_date", "analysis_goal", "status"),
            "meta",
        )
    )
    if isinstance(meta, dict) and meta.get("status") not in {"diagnostic", "exploratory"}:
        errors.append("meta.status must be diagnostic or exploratory")

    canvas = document.get("canvas")
    if not isinstance(canvas, dict):
        errors.append("canvas must be an object")
    else:
        for module in CANVAS_MODULES:
            items = canvas.get(module)
            if not isinstance(items, list) or not items:
                errors.append(f"canvas.{module} must be a non-empty array")
                continue
            for index, item in enumerate(items):
                item_path = f"canvas.{module}[{index}]"
                errors.extend(_missing_fields(item, ("statement", "evidence_state", "source"), item_path))
                if isinstance(item, dict) and item.get("evidence_state") not in EVIDENCE_STATES:
                    errors.append(f"{item_path}.evidence_state has an invalid value")

    checks = document.get("cross_module_checks")
    if not isinstance(checks, list) or not checks:
        errors.append("cross_module_checks must be a non-empty array")
    else:
        for index, check in enumerate(checks):
            errors.extend(
                _missing_fields(
                    check,
                    ("relation", "finding", "evidence"),
                    f"cross_module_checks[{index}]",
                )
            )

    issues = document.get("issues")
    issue_ids: set[str] = set()
    if not isinstance(issues, list):
        errors.append("issues must be an array")
        issues = []
    for index, issue in enumerate(issues):
        issue_path = f"issues[{index}]"
        errors.extend(
            _missing_fields(
                issue,
                (
                    "id",
                    "severity",
                    "title",
                    "modules",
                    "evidence_state",
                    "evidence",
                    "impact",
                    "root_cause_hypothesis",
                    "verification_needed",
                ),
                issue_path,
            )
        )
        if not isinstance(issue, dict):
            continue
        issue_id = issue.get("id")
        if issue_id:
            if issue_id in issue_ids:
                errors.append(f"{issue_path}.id duplicates {issue_id}")
            issue_ids.add(issue_id)
        if issue.get("severity") not in SEVERITIES:
            errors.append(f"{issue_path}.severity must be P0, P1, or P2")
        if issue.get("evidence_state") not in EVIDENCE_STATES:
            errors.append(f"{issue_path}.evidence_state has an invalid value")
        if issue.get("severity") == "P0" and issue.get("evidence_state") not in {"实证", "估算"}:
            errors.append(f"{issue_path}: P0 requires evidence_state 实证 or 估算")

    recommendations = document.get("recommendations")
    if not isinstance(recommendations, list):
        errors.append("recommendations must be an array")
        recommendations = []
    recommendation_fields = (
        "id",
        "priority",
        "issue_ids",
        "module_changes",
        "action",
        "mechanism",
        "prerequisites",
        "owner",
        "time_horizon",
        "leading_indicator",
        "outcome_indicator",
        "minimum_test",
        "pass_condition",
        "stop_condition",
        "review_date",
    )
    recommended_count = 0
    for index, recommendation in enumerate(recommendations):
        recommendation_path = f"recommendations[{index}]"
        errors.extend(_missing_fields(recommendation, recommendation_fields, recommendation_path))
        if not isinstance(recommendation, dict):
            continue
        if recommendation.get("priority") not in PRIORITIES:
            errors.append(f"{recommendation_path}.priority must be recommended or alternative")
        if recommendation.get("priority") == "recommended":
            recommended_count += 1
        for issue_id in recommendation.get("issue_ids", []):
            if issue_id not in issue_ids:
                errors.append(f"{recommendation_path}.issue_ids references unknown issue {issue_id}")

    if issues and recommended_count == 0:
        errors.append("at least one recommended recommendation is required when issues exist")
    if recommended_count > 1:
        warnings.append("more than one recommendation is marked recommended; confirm prioritization")

    target_canvas_changes = document.get("target_canvas_changes")
    if not isinstance(target_canvas_changes, list) or not target_canvas_changes:
        errors.append("target_canvas_changes must be a non-empty array")
    else:
        for index, item in enumerate(target_canvas_changes):
            errors.extend(
                _missing_fields(
                    item,
                    (
                        "module_or_relation",
                        "current",
                        "target",
                        "prerequisite",
                        "evidence_or_test",
                    ),
                    f"target_canvas_changes[{index}]",
                )
            )

    validation_plan = document.get("validation_plan")
    if not isinstance(validation_plan, list) or not validation_plan:
        errors.append("validation_plan must be a non-empty array")
    else:
        for index, item in enumerate(validation_plan):
            errors.extend(
                _missing_fields(
                    item,
                    (
                        "hypothesis",
                        "method",
                        "metric",
                        "pass_condition",
                        "stop_condition",
                        "owner",
                        "due_date",
                    ),
                    f"validation_plan[{index}]",
                )
            )

    if not isinstance(document.get("limitations"), list):
        errors.append("limitations must be an array")

    return {"passed": not errors, "errors": errors, "warnings": warnings}


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a structured business-model analysis JSON file."
    )
    parser.add_argument("input", type=Path, help="Path to the analysis JSON file.")
    parser.add_argument(
        "--json-out",
        type=Path,
        help="Optional path for a validation report. Existing files are not overwritten.",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    try:
        document = json.loads(args.input.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"Input file not found: {args.input}", file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read valid JSON from {args.input}: {exc}", file=sys.stderr)
        return 2

    report = validate_document(document)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)

    if args.json_out:
        if args.json_out.exists():
            print(f"Refusing to overwrite existing report: {args.json_out}", file=sys.stderr)
            return 2
        try:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(rendered + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"Cannot write report: {exc}", file=sys.stderr)
            return 2

    print(rendered)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
