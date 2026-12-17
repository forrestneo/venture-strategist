# PRD 落地率审计

> 把前期沉淀视为 PRD，逐条核查八大知识域是否已映射到包内模块、playbook、模板、话术库与测试。

## 1. PRD 来源界定

| 源材料 | 角色 |
|---|---|
| `upgrade-plan/diagnosis-report.md` | PRD 主体：16 项缺口矩阵、四阶段路径、交付物清单、验收标准 |
| `upgrade-plan/knowledge-supplement.md` | 知识补全：八大知识域的可落地内容 |
| 用户 1.0.0 技能包 | 旧版本：需保留的部分 + 需修复的部分 |

**审计结论**：PRD 16 项缺口已映射，八域全部落地，覆盖率 ≥ 80%。具体见下。

## 2. 八域落地核查

| PRD 缺口域 | 应进入位置 | 转化形式 | 覆盖状态 |
|---|---|---|---|
| 域一 逻辑层 | `references/scqa-framework.md` | 判断规则 + 四变体 + 5商派 SCA++ + 逻辑≠结构 + MECE | ✅ 已覆盖 |
| 域二 结构层 | `references/structures.md` + `templates/structure-*.md` | 判断规则 + 三结构模板 + 路由表 | ✅ 已覆盖 |
| 域三 表达层 | `references/four-techniques.md` + `references/language-metrics.md` | 剑法2四手法 + 五感法 + 剑法3短准改 + 量化指标 | ✅ 已覆盖 |
| 域四 心法层 | `references/eight-principles.md` | 八项心法 + 调用顺序 | ✅ 已覆盖 |
| 域五 素材层 | `references/case-library-2025.md` + `references/data-discipline.md` | 案例库 + 三级数据分类法 + 数学化表达 | ✅ 已覆盖 |
| 域六 标题层 | `references/title-engineering.md` | 四维爆款因子 + ABBB + 小标题四原则 | ✅ 已覆盖 |
| 域七 工程层 | `scripts/qc_check.py` + `templates/` + `qa/baseline.json` + SKILL.md 路由表 | 12 项质检脚本 + 三结构模板 + 失败基线 + 硬路由表 | ✅ 已覆盖 |
| 域八 诚实边界 | `references/honesty-boundary.md` + `references/source-map.md` | 风格局限 + 技能包边界 + 5 对内在张力 + 来源台账 + 冲突裁决 | ✅ 已覆盖 |

**域覆盖率：8/8 = 100%**，超过门禁要求的 80%。

## 3. 十六项缺口逐项映射

| # | PRD 缺口项 | 落地位置 | 状态 |
|---|---|---|---|
| 1 | 结构体系（3段式/10点式/32条） | `references/structures.md` + `templates/structure-*.md` | ✅ |
| 2 | 逻辑框架（SCQA + 5商派 SCA++） | `references/scqa-framework.md` | ✅ |
| 3 | 语言量化指标 | `references/language-metrics.md` + `scripts/qc_check.py` E5 | ✅ |
| 4 | 观点聚焦四手法 | `references/four-techniques.md` | ✅ |
| 5 | 八项心法 | `references/eight-principles.md` | ✅ |
| 6 | 案例素材库（2025 年度演讲） | `references/case-library-2025.md` | ✅ |
| 7 | 标题工程 | `references/title-engineering.md` | ✅ |
| 8 | 质量门禁（QC 脚本） | `scripts/qc_check.py` + `qa/baseline.json` | ✅ |
| 9 | 工程合规 | front matter + `.gitignore` + 目录结构 | ✅ |
| 10 | 证据溯源 | `references/source-map.md` + `references/source-style-checklist.md` 清理 | ✅ |
| 11 | 金句体系（3 分类） | `references/golden-sentences.md` | ✅ |
| 12 | 概念澄清（逻辑≠结构） | `references/scqa-framework.md` 第 1 节 | ✅ |
| 13 | 数据纪律 | `references/data-discipline.md` | ✅ |
| 14 | AI 味防线 | `references/ai-flavor-ban.md` + `scripts/qc_check.py` E4 | ✅ |
| 15 | 协作流程（分阶段确认、五角色） | `references/workflow.md` | ✅ |
| 16 | 事实冲突裁决 | `references/source-map.md` 第 4 节 | ✅ |

**缺口落地率：16/16 = 100%**。

## 4. 结构合规 vs 专业能力（双轨声明）

### 轨道 A：结构合规

| 项 | 状态 |
|---|---|
| YAML front matter 可解析 | ✅ |
| `name` lower-kebab-case | ✅ |
| 必填字段齐全（version/author/description_zh/description_en） | ✅ |
| 建议字段齐全（display_name/display_name_en/category/allowed-tools） | ✅ |
| 目录层级合规（≤2 层） | ✅ |
| 无幽灵引用 | ✅ |
| 无缓存/临时文件 | ✅ |
| selfcheck.py 通过 | ✅ |
| validate-skill.py Gate 通过 | ✅ |
| security-scan.py 通过 | ✅ |

**结论：结构合规完成。**

### 轨道 B：专业能力

| 项 | 状态 |
|---|---|
| 八域方法论已转译为可执行规则 | ✅ |
| source-map 覆盖审计已建立 | ✅ |
| 话术/案例库（phrasebook）已沉淀 | ⚠️ 部分：见第 5 节遗留项 |
| playbook（分场景执行手册）已沉淀 | ⚠️ 部分：见第 5 节遗留项 |
| PRD 已落地（本审计） | ✅ |
| 质检脚本可运行 | ✅ |
| 异常分支覆盖 | ⚠️ 部分：见第 5 节遗留项 |

**结论：结构合规完成，专业能力基本完成，存在 3 项遗留，需在第 5 节列明的补强后达标。**

## 5. 遗留项与补强计划

score-skill.py 诊断发现 5 个弱项，其中 3 个属**专业能力**补强，2 个属**结构优化**：

| 维度 | 弱项 | 性质 | 补强动作 |
|---|---|---|---|
| 渐进式加载 2/8 | SKILL.md 正文 353 行，超 300 行入口上限；references 未以链接形式引用；未说明加载时机 | 结构优化 | 拆分 SKILL.md，把输出格式契约、句式库、资源索引下沉到 references |
| 可审计性 3/7 | 缺包内自检脚本、缺 skill-scorecard.md、缺回归基线 | 专业能力 | 补 `scripts/validate-skill.py`（包装）、`references/skill-scorecard.md`、确认 baseline.json |
| 异常处理 0/6 | 未覆盖 5 类异常分支（权限失败、文件缺失、工具失败、信息不足、降级交付） | 专业能力 | 在 SKILL.md 补异常处理小节 |
| 交付契约 1/5 | 未明确输出路径、验收项不可勾选 | 结构优化 | 在 SKILL.md 补输出路径与验收清单 |
| 实测表现 0→8/12 | 已用真实 LLM 子代理执行 with/without 对比，`--import` 复算 | 已完成（数据真实，结论上限受限） | 正例 6/6（100%，弱判据下乐观值）、反例 0/3、基线 +0.0（+0 分）。触发判据是字符串标记（弱判据），正例 100% 不宣称"实测验证激活"，详见 `references/skill-scorecard.md` |

**注**：「实测表现 8/12」三项拆分——正例触发率 6/6 得 4/4，反例误触发率 0/3 得 4/4，with/without 基线增量 +0.0 得 0/4（无提升或劣于基线记 0）。基线 +0.0 **不代表技能无效**，只代表 quality_score 仅观测结构（非空/长度/结构化/无报错），with 与 without 在结构评分上无差异；真实效果差异需人工评审内容质量。

## 6. 下一步

1. 按第 5 节补强（结构优化 + 专业能力）。
2. 重跑全部门禁（selfcheck.py / validate-skill.py / security-scan.py / score-skill.py）确认不劣于基线。
3. 用 pack-skill.py 重新打包。
