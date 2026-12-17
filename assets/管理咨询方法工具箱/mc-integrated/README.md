# mc-integrated · 管理咨询35工具一站式引擎

> 你只描述业务问题，我自动选工具 + 直接执行。无外部文件依赖。

## 一键用法

```
用户："要不要进新市场？"          → 自动派 ansoff-matrix（联用 PEST+波特）
用户："竞品太多了怎么突围？"      → 自动派 porter-five-forces 或 strategy-clock
用户："业务线太多该砍哪个？"      → 自动派 bcg-matrix
用户："做个 SWOT 分析"            → 直连 swot-analysis 卡片执行
```

## 能力矩阵

| 簇 | 工具数 | 典型场景 |
|----|--------|----------|
| 战略外部环境 | 5 | 宏观扫描、行业竞争、相关方 |
| 战略内部与定位 | 4 | SWOT、价值链、SPACE、雷达 |
| 业务组合与选择 | 7 | BCG、GE、DPM、安索夫 |
| 人力资源与绩效 | 8 | KPI、BSC、360、EVA、鱼骨 |
| 决策与计划 | 3 | 决策树、战略钟、CPM |
| 创新与变革 | 4 | 头脑风暴、六帽、5W2H、BPR |
| 组织与领导力 | 4 | 7S、文化、情境领导、管理方格 |

## 目录结构

```
mc-integrated/
├── SKILL.md                         # 路由层（169行）：三步派单+7簇索引+11区分对+35工具导航表+铁律
├── README.md                        # 本文件
└── references/
    ├── cards/                       # 35工具详细方法卡·按簇存放（666行/7文件）
    │   ├── cluster1-strategy-external.md     # 5工具
    │   ├── cluster2-strategy-internal.md     # 4工具
    │   ├── cluster3-portfolio.md             # 7工具
    │   ├── cluster4-hr-performance.md        # 8工具
    │   ├── cluster5-decision-planning.md     # 3工具
    │   ├── cluster6-innovation-change.md     # 4工具
    │   └── cluster7-organization-leadership.md # 4工具
    ├── router_table.json            # 结构化路由数据（由 build_router_table.py 从卡片自动生成）
    ├── build_router_table.py        # 以卡片为准自动重建 JSON
    ├── validate_sync.py             # 卡片↔JSON 同步自检脚本（一致性）
    └── check_output.py             # 交付闸门：反幻觉纪律校验（占位符/标签缺失/⚠伪装，exit=1 拒交付）
```

## 与 mc35-advisor / mc-35-tools 的关系

- **mc-integrated = mc35-advisor（路由） + mc-35-tools（35 工具方法卡）的整合版**
- mc35-advisor：仅派单，需跳转到 books/mc-35-tools/<tool>/SKILL.md 执行
- mc-integrated：派单 + 方法卡都在同一个 SKILL.md 里，无需跳转外部文件
- 适用于：想"一句话激活所有 35 个工具"的场景

## 维护

- 工具方法论更新 → 直接编辑 SKILL.md 对应卡片
- 新增工具 → 在对应簇下添加 `#### tool-name · 中文名` 卡片 **同时更新** `references/router_table.json`
- 路由知识变化 → 编辑「路由决策」三大步骤 + 关键区分对
- **同步自检**：改完后运行 `python3 references/build_router_table.py && python3 references/validate_sync.py`——先以卡片为准重建 JSON，再双向 diff 确认一致
- **交付闸门**：工具执行产出交付文本后，运行 `python3 references/check_output.py <交付.md>`——扫描占位符残留 / 判定依据标签缺失 / ⚠当✓伪装 / 事实层绝对词 / 研判层缺标签；**FAIL 不得交付（exit=1），仅 WARN 须人工复核**。对应 SKILL.md 铁律 #9/#10/#3 的自动执行器

## 工程要点

- **分层加载**：SKILL.md 169 行（~3.5K 词）仅为路由层，选中工具后才 Read 对应簇文件（~70-150 行/文件）
- 7 卡文件共 666 行，每工具约 19 行（触发+步骤+检查点+铁律+联用），比 v1.0（688 行全内联）瘦身 75%
- 统一输出格式：核心结论·关键依据·行动建议·置信度 四段
- 所有量化用 1-4 刻度、权重和=1.0、禁伪精确
- 路由判据不足时只问 1 个澄清问题，不连环追问
- **交付前过 check_output.py 闸门**：任何工具产出进入交付前必须过反幻觉纪律校验，FAIL 不得交付（铁律 #11）
