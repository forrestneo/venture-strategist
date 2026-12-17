#!/usr/bin/env python3
"""Deterministic arithmetic helper for store-feasibility-analyzer.

Usage:
    python calc_store.py input.json

No third-party dependencies.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path


def require_number(data, key, *, positive=False, nonnegative=False):
    if key not in data:
        raise ValueError(f"missing required field: {key}")
    value = data[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} must be a number")
    value = float(value)
    if positive and value <= 0:
        raise ValueError(f"{key} must be > 0")
    if nonnegative and value < 0:
        raise ValueError(f"{key} must be >= 0")
    return value


def optional_nonnegative(data, key):
    value = data.get(key, 0)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} must be a number")
    value = float(value)
    if value < 0:
        raise ValueError(f"{key} must be >= 0")
    return value


def round_or_none(value, digits=2):
    return None if value is None else round(value, digits)


def calculate(data):
    operating_days = require_number(data, "operating_days", positive=True)
    average_ticket = require_number(data, "average_ticket", positive=True)

    monthly_fixed_cost = sum(
        optional_nonnegative(data, key)
        for key in (
            "monthly_rent",
            "monthly_labor",
            "monthly_property",
            "monthly_fixed_utilities",
            "monthly_marketing",
            "monthly_other_fixed",
        )
    )
    if monthly_fixed_cost <= 0:
        raise ValueError("monthly fixed cost must be > 0")

    if "variable_cost_per_order" in data:
        variable_cost = require_number(data, "variable_cost_per_order", nonnegative=True)
        if variable_cost >= average_ticket:
            raise ValueError("variable_cost_per_order must be lower than average_ticket")
        contribution_per_order = average_ticket - variable_cost
        contribution_margin_rate = contribution_per_order / average_ticket
    elif "contribution_margin_rate" in data:
        contribution_margin_rate = require_number(data, "contribution_margin_rate", positive=True)
        if contribution_margin_rate > 1:
            raise ValueError("contribution_margin_rate must be <= 1")
        contribution_per_order = average_ticket * contribution_margin_rate
        variable_cost = average_ticket - contribution_per_order
    else:
        raise ValueError("provide variable_cost_per_order or contribution_margin_rate")

    daily_fixed_cost = monthly_fixed_cost / operating_days
    break_even_orders_exact = daily_fixed_cost / contribution_per_order
    break_even_orders_ceil = math.ceil(break_even_orders_exact)
    break_even_daily_sales = break_even_orders_exact * average_ticket

    scenarios = data.get("scenarios")
    if not isinstance(scenarios, dict) or not scenarios:
        raise ValueError("scenarios must be a non-empty object")

    scenario_results = {}
    for name in ("pessimistic", "neutral", "optimistic"):
        if name not in scenarios:
            raise ValueError(f"scenarios missing: {name}")
        orders = scenarios[name]
        if isinstance(orders, bool) or not isinstance(orders, (int, float)) or orders < 0:
            raise ValueError(f"scenario {name} must be a nonnegative number")
        orders = float(orders)
        daily_revenue = orders * average_ticket
        monthly_revenue = daily_revenue * operating_days
        monthly_variable_cost = orders * variable_cost * operating_days
        monthly_operating_profit = monthly_revenue - monthly_variable_cost - monthly_fixed_cost
        initial_investment = optional_nonnegative(data, "initial_investment")
        payback_months = (
            initial_investment / monthly_operating_profit
            if initial_investment > 0 and monthly_operating_profit > 0
            else None
        )
        scenario_results[name] = {
            "daily_orders": round(orders, 2),
            "daily_revenue": round(daily_revenue, 2),
            "monthly_revenue": round(monthly_revenue, 2),
            "monthly_operating_profit": round(monthly_operating_profit, 2),
            "simple_payback_months": round_or_none(payback_months),
        }

    neutral_orders = float(scenarios["neutral"])
    safety_factor = neutral_orders / break_even_orders_exact

    return {
        "monthly_fixed_cost": round(monthly_fixed_cost, 2),
        "daily_fixed_cost": round(daily_fixed_cost, 2),
        "average_ticket": round(average_ticket, 2),
        "variable_cost_per_order": round(variable_cost, 2),
        "contribution_per_order": round(contribution_per_order, 2),
        "contribution_margin_rate": round(contribution_margin_rate, 4),
        "break_even_orders_exact": round(break_even_orders_exact, 2),
        "break_even_orders_ceil": break_even_orders_ceil,
        "break_even_daily_sales": round(break_even_daily_sales, 2),
        "neutral_safety_factor": round(safety_factor, 3),
        "scenarios": scenario_results,
    }


def main():
    if len(sys.argv) != 2:
        print("Usage: python calc_store.py input.json", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        result = calculate(data)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
