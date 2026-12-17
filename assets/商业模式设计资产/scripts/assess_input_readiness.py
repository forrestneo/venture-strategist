#!/usr/bin/env python3
"""Assess the maximum defensible conclusion depth for business-model inputs."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


DEPTH_ORDER = [
    "D0_insufficient",
    "D1_problem_framing",
    "D2_directional",
    "D3_target_prototype",
    "D4_conditional_decision",
    "D5_scale_discussion",
]

DEPTH_POLICY = {
    "D0_insufficient": {
        "allowed": ["clarifying_questions", "evidence_request"],
        "forbidden": ["target_model", "recommendation", "roi", "scale_decision"],
    },
    "D1_problem_framing": {
        "allowed": ["problem_definition", "evidence_boundary", "gap_list"],
        "forbidden": ["precise_direction", "option_ranking", "roi", "scale_decision"],
    },
    "D2_directional": {
        "allowed": ["optimization_directions", "candidate_mechanisms", "pilot_hypotheses"],
        "forbidden": ["precise_targets", "organization_commitment", "roi", "scale_decision"],
    },
    "D3_target_prototype": {
        "allowed": ["target_prototype", "fit_checks", "conditional_pilot"],
        "forbidden": ["investment_commitment", "full_migration", "scale_decision"],
    },
    "D4_conditional_decision": {
        "allowed": ["conditional_recommendation", "unit_economics", "migration_plan"],
        "forbidden": ["automatic_execution", "management_substitution"],
    },
    "D5_scale_discussion": {
        "allowed": ["scale_discussion", "institutionalization_discussion"],
        "forbidden": ["skip_human_decision_gate"],
    },
}


def value_at(data: dict[str, Any], path: str) -> Any:
    current: Any = data
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return True


def count_present(data: dict[str, Any], paths: list[str]) -> int:
    return sum(present(value_at(data, path)) for path in paths)


def assess(data: dict[str, Any]) -> dict[str, Any]:
    governance = data.get("input_governance") or {}
    conflicts = governance.get("version_conflicts") or []
    unresolved_conflicts = [
        item
        for item in conflicts
        if item.get("status", "unresolved") != "resolved"
        and item.get("impact", "material") in {"material", "critical"}
    ]
    explicit_critical_missing = list(governance.get("critical_missing") or [])

    evidence = data.get("evidence") or []
    evidence_counts = Counter(item.get("evidence_strength", "E0") for item in evidence)
    real_evidence = sum(evidence_counts[level] for level in ("E1", "E2", "E3"))

    task_paths = ["task.decision_question", "task.scope"]
    strategy_paths = [
        "strategy_inputs.target_market",
        "strategy_inputs.target_customer",
        "strategy_inputs.positioning",
        "strategy_inputs.competitive_boundary",
    ]
    value_design_paths = [
        "current_architecture.value_design.customer_user_payer_beneficiary",
        "current_architecture.value_design.context_job_pain_alternative",
        "current_architecture.value_design.value_result_and_proof",
        "current_architecture.value_design.channels_relationships_and_exclusions",
    ]
    activity_paths = [
        "current_architecture.activity_system.content",
        "current_architecture.activity_system.structure",
        "current_architecture.activity_system.governance",
        "current_architecture.activity_system.value_flow",
        "current_architecture.activity_system.cash_flow",
        "current_architecture.activity_system.data_flow",
        "current_architecture.activity_system.risk_flow",
    ]
    capture_paths = [
        "current_architecture.value_capture.revenue_and_pricing",
        "current_architecture.value_capture.cost_and_capacity",
        "current_architecture.value_capture.cash_and_capital",
        "current_architecture.value_capture.risk_return_allocation",
    ]

    group_scores = {
        "task_boundary": count_present(data, task_paths),
        "strategy_direction": count_present(data, strategy_paths),
        "value_design": count_present(data, value_design_paths),
        "activity_system": count_present(data, activity_paths),
        "value_capture": count_present(data, capture_paths),
        "candidate_options": len(data.get("candidate_options") or []),
        "fatal_gate_thresholds": len(data.get("fatal_gate_thresholds") or {}),
        "economic_inputs": len(data.get("available_economic_inputs") or {}),
    }

    depth = "D0_insufficient"
    if group_scores["task_boundary"] == 2 and real_evidence >= 1:
        depth = "D1_problem_framing"
    if (
        DEPTH_ORDER.index(depth) >= 1
        and group_scores["strategy_direction"] >= 2
        and (group_scores["value_design"] >= 2 or group_scores["activity_system"] >= 3)
    ):
        depth = "D2_directional"
    if (
        DEPTH_ORDER.index(depth) >= 2
        and group_scores["value_design"] >= 3
        and group_scores["activity_system"] >= 5
        and group_scores["value_capture"] >= 2
        and group_scores["candidate_options"] >= 2
    ):
        depth = "D3_target_prototype"
    if (
        DEPTH_ORDER.index(depth) >= 3
        and group_scores["fatal_gate_thresholds"] >= 5
        and group_scores["economic_inputs"] >= 4
        and evidence_counts["E2"] + evidence_counts["E3"] >= 1
        and not unresolved_conflicts
        and not explicit_critical_missing
    ):
        depth = "D4_conditional_decision"
    if (
        DEPTH_ORDER.index(depth) >= 4
        and evidence_counts["E3"] >= 1
        and governance.get("scale_evidence_status") == "validated"
    ):
        depth = "D5_scale_discussion"

    if unresolved_conflicts or explicit_critical_missing:
        depth = DEPTH_ORDER[min(DEPTH_ORDER.index(depth), DEPTH_ORDER.index("D2_directional"))]

    requested_depth = governance.get("requested_depth", "unspecified")
    warnings: list[str] = []
    if requested_depth in DEPTH_ORDER and DEPTH_ORDER.index(requested_depth) > DEPTH_ORDER.index(depth):
        warnings.append("requested depth exceeds defensible input depth; downgrade output")
    if unresolved_conflicts:
        warnings.append("material or critical version conflicts remain unresolved")
    if explicit_critical_missing:
        warnings.append("critical input fields are missing")

    return {
        "allowed_depth": depth,
        "requested_depth": requested_depth,
        "group_scores": group_scores,
        "evidence_counts": dict(sorted(evidence_counts.items())),
        "critical_missing": explicit_critical_missing,
        "unresolved_conflicts": unresolved_conflicts,
        "allowed_outputs": DEPTH_POLICY[depth]["allowed"],
        "forbidden_outputs": DEPTH_POLICY[depth]["forbidden"],
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = assess(json.loads(args.input.read_text(encoding="utf-8")))
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
