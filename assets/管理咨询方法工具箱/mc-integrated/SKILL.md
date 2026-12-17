---
name: mc-integrated
description: >-
  管理咨询35种经典工具一站式引擎。用户只描述业务问题（如"要不要进新市场""竞品太多怎么办""绩效指标怎么定"），本技能自动匹配最合适的分析工具并直接执行——路由引擎+35个详细方法卡（按簇存于references/cards/）。触发词：帮我分析、管理咨询、战略分析、用什么工具、竞争力分析、绩效指标、业务组合、组织诊断、市场进入、降本增效。Trigger: management consulting, strategy analysis, business analysis, which framework, help me diagnose, consulting toolkit, SWOT, PEST, Porter, BCG.
trigger_words_en:
  - management consulting toolkit
  - strategy analysis framework
  - business problem diagnosis
  - which consulting tool
  - help me analyze my business
  - consulting methodology
  - strategy formulation
version: 1.6.0
agent_created: true
type: capabilities
description_en: >-
  All-in-one management consulting toolkit with 35 classic tools and an intelligent router. The user describes a business problem and this skill automatically picks the right tool, then executes it directly — no manual tool selection needed. Covers strategy, organization, HR, decision-making, and innovation.
---
# MC-Integrated · 管理咨询35工具一站式引擎

> **一句话**：你只描述业务问题，我自动选工具 + 直接执行。本技能 = 路由引擎（本文件）+ 35 个详细方法卡（`references/cards/` 按 7 簇存放），选中工具后 Read 对应卡片按步骤执行。

## When to Use

> 命中任一即激活：
> - 用户描述**业务问题/目标/决策**（"要不要进新市场""团队绩效上不去""竞品太多怎么办""业务线太多该砍哪个"）
> - 用户说"帮我分析一下 / 给出个方案 / 用什么方法论"
> - 用户点名任意管理咨询工具（SWOT / PEST / 波特 / BCG / KPI / BSC / 安索夫 等）
>
> **不激活**（直接放行）：
> - 纯信息查询（"什么叫波特五力"）→ 直接回答定义，无需派单
> - 与技术/运营无关的日常事务

---

## 路由决策：三步派单

### 第 1 步 · 意图归簇（7 选 1~2）

| 簇 | 用户在问什么 | 工具数 | 卡片文件 |
|----|-------------|--------|----------|
| **战略外部环境** | 宏观环境、行业竞争、进入壁垒、谁影响我 | 5 | `cluster1-strategy-external.md` |
| **战略内部环境与定位** | 我方优劣势、价值活动、战略姿态、竞争力 | 4 | `cluster2-strategy-internal.md` |
| **业务组合与战略选择** | 多业务取舍、投哪个、扩张路径、增长方向 | 7 | `cluster3-portfolio.md` |
| **人力资源与绩效** | 定指标、评人/岗、算价值、找根因 | 8 | `cluster4-hr-performance.md` |
| **决策与计划** | 怎么选、怎么排期、怎么定价定位 | 3 | `cluster5-decision-planning.md` |
| **创新与变革** | 找创意、拆问题、流程再造、多角度思考 | 4 | `cluster6-innovation-change.md` |
| **组织与领导力** | 组织诊断、领导风格、文化、团队效能 | 4 | `cluster7-organization-leadership.md` |

### 第 2 步 · 簇内定位（11 组关键区分对）

| 易混对 | 判据 |
|--------|------|
| SWOT vs SPACE | 要「列优劣势机会威胁」→ SWOT；要「定姿态(进攻/保守)」→ SPACE |
| PEST vs Porter | 看「宏观不可控力」→ PEST；看「行业五力结构」→ Porter；PEST 是 Porter 上游 |
| BCG vs GE vs DPM | 仅「份额×增长」→ BCG；多因素→ GE；壳牌星级评定→ DPM |
| KPI vs BSC | 只要指标→ KPI；要「四维战略地图」→ BSC |
| fishbone vs KPI | 找「根因」→ fishbone；定「衡量标准」→ KPI |
| Ansoff vs Product-Market | 四格扩张→ Ansoff；15 区域演变→ Product-Market |
| Brainstorming vs Six Hats | 发散生成→ Brainstorming；角色切换→ Six Hats |
| 决策树 vs CPM | 不确定选择→ 决策树；确定路径优化→ CPM |
| Radar vs BSC | 可视化多维度→ Radar；管理体系+战略地图→ BSC |
| EVA vs KPI | 经济利润→ EVA；操作指标→ KPI |
| Stakeholder vs Porter | 人/组织影响→ Stakeholder；行业力量→ Porter |

> 判据不足时，**只问 1 个澄清问题**，不连环追问。

### 第 3 步 · 派单 → 读卡 → 执行

1. **推荐主工具** + 为什么。用户已点名工具 → 跳过前两步直连卡片。
2. **Read 对应簇文件**（`references/cards/<cluster-file>.md`），找到该工具的 `### tool-name` 段。
3. **严格按卡片的「步骤」字段逐条执行**，联用链提示（「联用」字段）自动触发。
4. **输出格式**：核心结论·关键依据·行动建议·置信度（四段通用模板）。

---

## 执行契约

### 输入物

用户描述业务问题后自动归簇→定位→选工具。Read 对应簇卡片文件，按步骤执行。若缺关键信息（行业/数据/人选），索取最少必要信息，不编造。

### 工具索引导航表

| 工具 | 中文名 | 簇 | 快速判读 |
|------|--------|-----|----------|
| pest-analysis | PEST | 战略外部 | 宏观 P/E/S/T/N 五维 |
| porter-five-forces | 波特五力 | 战略外部 | 行业五力结构 |
| industry-competition-structure | 竞争结构 | 战略外部 | 集中度/差异化/整合度 |
| stakeholder-analysis | 利益相关者 | 战略外部 | 权力·利益矩阵 |
| life-cycle-theory | 生命周期 | 战略外部 | 导入→成长→成熟→衰退 |
| swot-analysis | SWOT | 战略内部 | 综合 EFAS+IFAS |
| value-chain-analysis | 价值链 | 战略内部 | 活动增值/损耗分析 |
| space-matrix | SPACE | 战略内部 | 四轴战略姿态 |
| radar-chart | 雷达图 | 战略内部 | 多维竞品对标 |
| bcg-matrix | BCG 矩阵 | 业务组合 | 份额×增长四象限 |
| ge-matrix | GE 矩阵 | 业务组合 | 九宫格多因素 |
| directional-policy-matrix | DPM | 业务组合 | 壳牌星级指令 |
| ansoff-matrix | 安索夫 | 业务组合 | 产品×市场四格 |
| product-market-evolution-matrix | 产品市场演进 | 业务组合 | 霍弗 15 区域 |
| internal-factor-evaluation-matrix | IFE | 业务组合 | 内部因素加权 |
| strategic-group-analysis-matrix | 战略群组 | 业务组合 | 二维聚类竞争地图 |
| kpi | KPI | 人力绩效 | 关键指标树 |
| balanced-scorecard | BSC | 人力绩效 | 四维战略地图 |
| 360-degree-feedback | 360度 | 人力绩效 | 多源反馈评价 |
| behavioral-event-interview | BEI | 人力绩效 | STAR 行为访谈 |
| eva | EVA | 人力绩效 | 经济增加值 |
| fishbone-diagram | 鱼骨图 | 人力绩效 | 5M1E 根因分析 |
| job-value-evaluation | 岗位价值 | 人力绩效 | IPE/海氏评估 |
| work-measurement | 工作测量 | 人力绩效 | 标准工时定额 |
| decision-tree | 决策树 | 决策计划 | EMV 不确定性决策 |
| strategy-clock | 战略钟 | 决策计划 | 8 途径竞争定位 |
| critical-path-method | CPM | 决策计划 | 关键路径工期优化 |
| brainstorming | 头脑风暴 | 创新变革 | 发散生成创意 |
| six-thinking-hats | 六顶帽 | 创新变革 | 六角色并行思考 |
| 5w2h | 5W2H | 创新变革 | 七问结构化查漏 |
| business-reengineering | BPR | 创新变革 | 流程根本重造 |
| 7s-model | 7S | 组织领导 | 组织七要素一致性 |
| schein-organizational-culture | 沙因文化 | 组织领导 | 三层冰山解码 |
| situational-leadership | 情境领导 | 组织领导 | 下属成熟度匹配 |
| managerial-grid | 管理方格 | 组织领导 | 关心人×关心生产 |

---

## 高频组合速查表（联用链汇总）

> 散落在各卡片「联用·com=」字段的 composes-with 关系，按典型分析旅程汇总成可直接套用的组合链。**命中复杂问题（不止一个工具够用）时，优先照此链派单。** 表中每条「→」均为卡片 `com=` 实测边（↔ 表示双向互组），与「联用」字段同源，无臆造链接。

| 组合链（场景） | 工具顺序 | 衔接点 |
|---------------|---------|--------|
| 外部诊断 → 内部整合 | PEST → 波特五力 → 价值链 → 利益相关者 → SWOT；战略钟 → SWOT | PEST/波特/价值链/利益相关者喂 SWOT 的 O/T/S/W；战略钟定竞争定位前先整合 SWOT 全貌 |
| 业务组合取舍 → 增长路径 | BCG ↔ 安索夫；生命周期 → BCG | BCG 定"砍哪个"，安索夫定"往哪扩"（双向互组）；生命周期补 BCG 增长率维度 |
| 绩效根因 → 衡量闭环 | 鱼骨图 ↔ KPI；鱼骨图 → 5W2H；BSC → KPI + EVA | 鱼骨找根因↔KPI 定衡量；鱼骨落实→5W2H；BSC 配 KPI 找短板、配 EVA 算经济价值 |
| 人才评价联动 | 360 → KPI + 岗位价值；BEI → 360 + 岗位价值 | 360 多维评分与 BEI 行为证据共同喂 KPI 与岗位价值评估 |
| 岗位与定员 | 岗位价值 → 360 + 工作测量；工作测量 → KPI + 岗位价值 | 岗位价值锚定薪酬与 360 评价；工作测量支撑定员定额与 KPI |
| 决策选向 → 排期落地 | 决策树 ↔ CPM | 决策树在不确定中选最优路径，CPM 把选定路径排成工期 |
| 创意发散 → 行动落实 | 头脑风暴/六顶帽 → 5W2H → 鱼骨 | 发散生成后 5W2H 结构化，再鱼骨挖根因 |
| 组织诊断 → 变革 | 7S → 管理方格/沙因/BSC；BPR → 7S + CPM | 7S 一致性诊断联动文化/领导/战略地图；BPR 重造配 7S 诊断与 CPM 排期 |

> 单工具即可回答的问题直接派单该工具、跳过组合链；组合链仅用于"一个问题需多个工具串联"的场景。

---

## ⚠️ 铁律（35 工具通用）

1. **不替用户拍板**：选工具后一句话确认再执行
2. **读卡即知缺什么**：选中工具后，先看卡片「最少必要信息」字段——刚性输入（如 CPM 的活动列表、EVA 的财务报表）缺了无法执行→直接要求补全；可推断输入（如 IFE 的 10-15 因素）→ agent 基于描述推断建议列表，请用户确认补充
3. **不伪精确**：缺数据标 `〔假设〕` 并降置信度，不编造市占率/利润/增长率
4. **严格走卡片步骤**：Read 对应簇文件后，逐条按卡片「步骤」执行，不跳步、不自创
5. **统一输出格式**：核心结论·关键依据·行动建议·置信度 四段
6. **评分铁律**：所有量化分析用 1-4 刻度、权重和=1.0、方向声明
7. **联用链必读**：跨簇复杂问题优先查上方「高频组合速查表」选链，再 Read 主工具卡片按「联用」字段展开同簇/跨簇联动——composes-with 提示即组合调用信号
8. **已点名工具直连**：用户说"做个 SWOT"→跳过派单，直接 Read 簇 2 文件取卡片执行
9. **判定依据标签（反幻觉硬纪律）**：所有卡片派单执行后，输出每条结论须带判定依据标签，让用户一眼看清可信度——`✓ 证据充分`（数据/事实齐全、结论可复现）/ `△ 需补数据`（依赖用户未给的输入，需先追问补全）/ `⚠ 假设推演`（基于概率/假设做前瞻，假设变则结论变）。输入弱于卡片「判定依据标签」典型值时**主动下调**（如 CPM 用户没给工期→降为 △）；严禁把 ⚠ 当 ✓ 写进决策结论
10. **事实 vs 研判分离（反幻觉硬纪律·续）**：派单执行后，每条输出须显式区分「观测到的（事实层）」与「推导出的（研判层）」——前者是输入/分析直接得出的客观结果（图/表/定位/评分/参数），后者是 agent 的判断/预测/建议（行动建议/战略涵义/迁移预警/方案）。**严禁把「推导出的」伪装成「观测到的」写进决策结论**（如"市场必衰退"是研判不是事实）。与铁律 #9 配合：研判层结论须带 ⚠ 或 △ 标签，事实层可带 ✓；卡片「输出」段已预置双子标签，执行时须镜像此分离
11. **交付前过闸门（反幻觉硬纪律·终）**：任何工具执行产出的交付文本，交付前必须过 `references/check_output.py`——扫描占位符残留 / 判定依据标签缺失 / ⚠当✓伪装 / 事实层混入绝对化研判词 / 研判层缺标签。任一 **FAIL 不得交付**（exit=1）；仅 WARN 须人工复核。闸门是铁律 #9/#10/#3 的自动执行器，不是可选建议

---

## References 索引

| 文件 | 内容 | 何时加载 |
|------|------|----------|
| `references/cards/cluster1-strategy-external.md` | PEST/波特/竞争结构/利益相关者/生命周期（5 工具详细方法卡） | 归簇=战略外部时 Read |
| `references/cards/cluster2-strategy-internal.md` | SWOT/价值链/SPACE/雷达图（4 工具详细方法卡） | 归簇=战略内部时 Read |
| `references/cards/cluster3-portfolio.md` | BCG/GE/DPM/安索夫/产品演进/IFE/战略群组（7 工具详细方法卡） | 归簇=业务组合时 Read |
| `references/cards/cluster4-hr-performance.md` | KPI/BSC/360/BEI/EVA/鱼骨/岗位价值/工作测量（8 工具详细方法卡） | 归簇=人力绩效时 Read |
| `references/cards/cluster5-decision-planning.md` | 决策树/战略钟/CPM（3 工具详细方法卡） | 归簇=决策计划时 Read |
| `references/cards/cluster6-innovation-change.md` | 头脑风暴/六顶帽/5W2H/BPR（4 工具详细方法卡） | 归簇=创新变革时 Read |
| `references/cards/cluster7-organization-leadership.md` | 7S/沙因文化/情境领导/管理方格（4 工具详细方法卡） | 归簇=组织领导时 Read |
| `references/router_table.json` | 结构化路由数据（从卡片自动生成） | 辅助派单（可选） |
| `references/validate_sync.py` | 卡片 vs JSON 双向 diff 自检 | 维护后运行检测同步 |
| `references/build_router_table.py` | **从卡片自动重建 router_table.json** | 工具增减后运行，卡片为准 |

---

## 输入案例

### 输入示例

> 我们是一家汽车零部件企业，800 人、年营收 5 亿，有 MES+ERP+WMS 系统基础，现在想做 AI 转型。但不知道从哪里入手、该投多少、ROI 怎么算。帮我分析一下。

### 输出示例

**归簇**：战略内部（SWOT 看全貌）+ 业务组合（安索夫定增长路径）+ 战略外部（PEST+波特扫环境）

**派单结论**：主工具 swot-analysis → Read `references/cards/cluster2-strategy-internal.md`。联用链：PEST→波特打底外部 → 价值链拆内部能力 → SWOT 整合 → 安索夫定增长路径 → 战略钟定定位。

**执行产出**：`XXX_AI转型战略分析.md`（PEST+波特+价值链+SWOTEFAS/IFAS+安索夫+战略钟）

---

*v1.6.0 · 本文件为路由层，详细方法卡已拆至 `references/cards/` 按 7 簇存放。每个簇文件含该簇全部工具的完整步骤、铁律、联用链、检查点、最少必要信息、判定依据标签、事实vs研判分离。路由层含「高频组合速查表」汇总各卡联用链。交付前须过 `references/check_output.py` 反幻觉闸门。router_table.json 由 build_router_table.py 从卡片自动生成，卡片=唯一数据源。*
