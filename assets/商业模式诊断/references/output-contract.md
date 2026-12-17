# 输出契约

## 1. 默认 Markdown 结构

```markdown
# [分析对象]商业模式画布诊断与改进建议

## 证据状态
- 分析截止日期：
- 已核验资料：
- 估算与假设：
- 未核实项：

## 核心判断
[一段结论先行；说明最关键的模式问题和推荐方向]

## 当前商业模式画布
| 模块 | 当前内容 | 证据状态 | 来源/验证动作 |

## 跨模块一致性诊断
| 关系链 | 判断 | 证据 | 断点/风险 |

## 问题清单
| ID | 严重度 | 问题结论 | 涉及模块 | 影响机制 | 证据强度 | 待核实 |

## 改进方案
### 推荐方案
[逐项写完整行动卡]
### 备选方案
[最多两个；每个方案都重复完整字段，不得写“同上”]

## 目标画布变化
| 模块/关系 | 当前 | 目标 | 前提 | 证据/验证动作 |

## 90天验证计划
| 实验 | 假设 | 指标与口径 | 通过条件 | 停止条件 | 责任人 | 时间 |

## 相邻分析与限制
```

以上二级标题均不得合并或省略。即使目标模式尚未获得决策确认，也必须保留 `## 目标画布变化`，把拟议变化标为【假设】并写验证动作。

### 行动卡固定字段

推荐方案和每一个备选方案分别使用以下字段，逐项重复，不得用“同上”、合并字段或纯叙述段替代：

```markdown
#### [方案ID｜方案名称]
- 对应问题：
- 改动模块：
- 从当前到目标：
- 作用机制：
- 成立前提：
- 证据状态与证据/验证动作：
- 预期收益：
- 主要风险：
- 不做代价：
- 责任角色：
- 时间窗：
- 依赖：
- 先导指标：
- 结果指标：
- 最小实验：
- 通过条件：
- 停止条件：
- 复盘日期：
```

每个问题、行动卡和目标画布变化行应使用问题 ID、方案 ID 或模块名称形成追溯关系。

## 2. JSON 契约

顶层字段：

```json
{
  "meta": {},
  "evidence_summary": {},
  "canvas": {},
  "cross_module_checks": [],
  "issues": [],
  "recommendations": [],
  "target_canvas_changes": [],
  "validation_plan": [],
  "limitations": []
}
```

### `meta`

必填：`subject`、`scope`、`as_of_date`、`analysis_goal`、`status`。`status` 使用 `diagnostic` 或 `exploratory`。

### `canvas`

必须包含：

- `customer_segments`
- `value_propositions`
- `channels`
- `customer_relationships`
- `revenue_streams`
- `key_resources`
- `key_activities`
- `key_partners`
- `cost_structure`

每个模块是条目数组。每个条目至少包含：

```json
{
  "statement": "条目内容",
  "evidence_state": "实证|估算|假设|待核实",
  "source": "文件页段、单元格、访谈编号、URL或验证动作"
}
```

### `issues`

每项至少包含：

```json
{
  "id": "BM-P1-01",
  "severity": "P0|P1|P2",
  "title": "结论句",
  "modules": ["channels", "customer_relationships"],
  "evidence_state": "实证|估算|假设|待核实",
  "evidence": ["来源或验证动作"],
  "impact": "影响机制",
  "root_cause_hypothesis": "根因假设",
  "verification_needed": "待核实项"
}
```

### `recommendations`

每项至少包含：

```json
{
  "id": "REC-01",
  "priority": "recommended|alternative",
  "issue_ids": ["BM-P1-01"],
  "module_changes": ["channels", "customer_relationships"],
  "action": "动作",
  "mechanism": "作用机制",
  "prerequisites": ["成立前提"],
  "owner": "责任角色",
  "time_horizon": "时间窗",
  "leading_indicator": "先导指标及口径",
  "outcome_indicator": "结果指标及口径",
  "minimum_test": "最小实验",
  "pass_condition": "通过条件",
  "stop_condition": "停止/回退条件",
  "review_date": "YYYY-MM-DD或待定"
}
```

### `target_canvas_changes`

至少一项。每项至少包含：

```json
{
  "module_or_relation": "channels → customer_relationships",
  "current": "当前状态",
  "target": "目标状态或待验证的目标假设",
  "prerequisite": "成立前提",
  "evidence_or_test": "证据ID或验证动作"
}
```

### `validation_plan`

每项至少包含：`hypothesis`、`method`、`metric`、`pass_condition`、`stop_condition`、`owner`、`due_date`。

## 3. 校验说明

`scripts/validate_analysis.py` 检查必需字段、九模块、枚举值、P0 证据和建议行动卡。它不判断证据真实性、因果是否成立或建议是否优于备选方案；这些必须由顾问和业务负责人复核。
