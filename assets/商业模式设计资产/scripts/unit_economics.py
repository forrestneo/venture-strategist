#!/usr/bin/env python3
"""Deterministic unit-economics calculator for early business-model screening."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


REQUIRED = ("price_per_unit", "variable_cost_per_unit", "fixed_costs", "expected_volume")
OPTIONAL_NUMERIC = (
    "cac",
    "gross_profit_per_customer_per_period",
    "retention_periods",
    "cash_collection_days",
    "inventory_days",
    "payable_days",
)


def number(data: dict[str, Any], key: str, required: bool = False) -> float | None:
    if key not in data or data[key] is None:
        if required:
            raise ValueError(f"missing required field: {key}")
        return None
    value = data[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} must be a number")
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{key} must be a finite non-negative number")
    return value


def rounded(value: float | None) -> float | None:
    return None if value is None else round(value, 6)


def calculate(data: dict[str, Any]) -> dict[str, Any]:
    values = {key: number(data, key, required=True) for key in REQUIRED}
    values.update({key: number(data, key) for key in OPTIONAL_NUMERIC})

    price = values["price_per_unit"]
    variable = values["variable_cost_per_unit"]
    fixed = values["fixed_costs"]
    volume = values["expected_volume"]
    assert price is not None and variable is not None and fixed is not None and volume is not None

    revenue = price * volume
    variable_costs = variable * volume
    contribution_per_unit = price - variable
    operating_result = revenue - variable_costs - fixed
    warnings: list[str] = []

    contribution_margin_ratio = contribution_per_unit / price if price > 0 else None
    if price <= 0:
        warnings.append("contribution_margin_ratio unavailable because price_per_unit <= 0")

    break_even_volume = fixed / contribution_per_unit if contribution_per_unit > 0 else None
    if contribution_per_unit <= 0:
        warnings.append("break_even_volume unavailable because contribution_per_unit <= 0")

    cac = values["cac"]
    gp = values["gross_profit_per_customer_per_period"]
    retention = values["retention_periods"]
    cac_payback = cac / gp if cac is not None and gp is not None and gp > 0 else None
    if cac is not None and (gp is None or gp <= 0):
        warnings.append("cac_payback_periods unavailable without positive gross_profit_per_customer_per_period")
    simple_ltv = gp * retention if gp is not None and retention is not None else None

    collection = values["cash_collection_days"]
    inventory = values["inventory_days"]
    payable = values["payable_days"]
    ccc = None
    if collection is not None or inventory is not None or payable is not None:
        ccc = (collection or 0) + (inventory or 0) - (payable or 0)

    return {
        "metadata": {
            "currency": data.get("currency"),
            "period": data.get("period"),
            "unit": data.get("unit"),
            "model_type": data.get("model_type"),
            "calculation_scope": "common static screening only; add model-specific metrics before recommendation",
        },
        "inputs": {key: data.get(key) for key in (*REQUIRED, *OPTIONAL_NUMERIC)},
        "results": {
            "revenue": rounded(revenue),
            "variable_costs": rounded(variable_costs),
            "contribution_per_unit": rounded(contribution_per_unit),
            "contribution_margin_ratio": rounded(contribution_margin_ratio),
            "operating_result": rounded(operating_result),
            "break_even_volume": rounded(break_even_volume),
            "cac_payback_periods": rounded(cac_payback),
            "simple_ltv": rounded(simple_ltv),
            "cash_conversion_cycle_days": rounded(ccc),
        },
        "warnings": warnings,
        "source_notes": data.get("source_notes", {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    result = calculate(payload)
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
