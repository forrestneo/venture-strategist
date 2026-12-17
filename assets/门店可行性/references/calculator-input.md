# 计算器输入格式

`scripts/calc_store.py` 接收一个 JSON 文件。

最小示例：

```json
{
  "monthly_rent": 20000,
  "monthly_labor": 18000,
  "monthly_property": 2000,
  "monthly_fixed_utilities": 3000,
  "monthly_marketing": 2000,
  "monthly_other_fixed": 1000,
  "operating_days": 30,
  "average_ticket": 30,
  "variable_cost_per_order": 12,
  "initial_investment": 300000,
  "scenarios": {
    "pessimistic": 85,
    "neutral": 110,
    "optimistic": 145
  }
}
```

也可以不用 `variable_cost_per_order`，改用：

```json
"contribution_margin_rate": 0.60
```

二者同时提供时，脚本优先采用 `variable_cost_per_order`。

运行：

```bash
python scripts/calc_store.py input.json
```

输出为 JSON，包含保本线、安全系数和三情景经营结果。
