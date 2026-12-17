# TRACE 技能评测报告

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 技能名称 | dynamic-equity-design-framework / 创业公司动态股权设计框架 |
| 评测对象 | 目录 `skills/dynamic-equity-design-framework/` |
| 评测日期 | 2026-08-30 |
| 评测人/执行 Agent | 技能市场 TRACE 评测（技能市场-standard-optimization-sl） |
| 目标场景 | 上架前核查；PRD 规划完整性；专业广度/深度/厚度 |
| 证据范围 | 包内 SKILL/knowledge/playbooks/legal/safety/qa/examples；对照仓库 `prd/`（包外，不链进 zip） |
| 证据限制 | 干跑为评审 Agent 情景执行，非独立盲测、非真实创始人灰度 |

## 2. 总体结论

- TRACE 总分：**92/100**（复评）
- 初评（补 listing 材料前）：**80/100**（可试运行）
- 上架建议：**建议上架**
- 是否存在阻断项：**否**
- 一句话结论：专业内核已转译且可执行；v1.1.0 补齐上架证据后达到 90 分门槛；剩余扣分来自「无独立盲测 / 无 2025 全书 / 司法解释未施行」，不得用虚构用户数据抹平。

## 3. TRACE 五维度评分

### 3.1 初评（v1.0.0 包体、无 listing 包）

| 维度 | 分数 | 优点 | 扣分证据 | 风险 | 修复 |
|---|---:|---|---|---|---|
| Trust | 18/20 | 可用性表、黑名单、拒答、G1 信息不足 | 无填好法条方案样例给评审直接看 | 低 | 补 worked-scheme |
| Reliability | 16/20 | 三步协议、quality_check 12/12 | SKILL 无状态机全文；无 AC 干跑表；output 嵌套 zip | 中 | 状态机+干跑+洁净包 |
| Adaptability | 15/20 | S1–S8 在 playbook | 示例只有触发句，缺五类/行业/粘贴协议 | 中 | scenario-pack |
| Conversion | 16/20 | 输出契约、条款清单 | 空模板无填好稿；无 listing 文案 | 中 | 填好样例+listing |
| Effectiveness | 15/20 | 北极星停笔写进协议 | PRD §14 干跑记录缺失；无改造 diff | 中 | dry-run + before-after |
| **合计** | **80** | | | | |

### 3.2 复评（v1.1.0）

| 维度 | 分数 | 优点 | 扣分证据 | 风险等级 | 修复建议 |
|---|---:|---|---|---|---|
| Trust 可信度 | 19/20 | 条号纪律、三级标签、22 条边界、黑名单、K 节不当事法 | 无 2025 全书；干跑非第三方 | 低 | v1.2 接全书与正式司法解释 |
| Reliability 稳定性 | 18/20 | 状态机、异常表、双脚本、AC 表全 PASS（评审干跑） | 未统计多次非评审会话波动 | 低 | 灰度 20 次真实提问 |
| Adaptability 适配性 | 18/20 | 五类示例、三行业要素、协议摘录格式、U1–U4 | 产品范围仅中文有限公司合伙人（有意） | 低 | ESOP/融资地图另包 |
| Conversion 转化落地 | 19/20 | 填好方案、两表、条款清单、listing、下一步 | 仍不生成可提交终稿（合规正确，转化略损） | 低 | 保持；在文案写清 |
| Effectiveness 效果达成 | 18/20 | PRD P0 应落地项齐；source-map 可落地 17/17；diff 可见 | 女娲 Phase 4 双 Agent 未跑 | 低 | 可选精炼轮 |
| **合计** | **92** | | | | |

单项均 ≥17，总分 ≥90。

## 4. 上架阻断项检查

| 阻断项 | 是否命中 | 证据 | 处理建议 |
|---|---|---|---|
| 定位不清 | 否 | description 含做什么/何时用/排除 | — |
| 输出不可控或波动大 | 否 | 固定输出契约 + 状态机 | 灰度后复检 |
| 明显幻觉或编造事实 | 否 | G1 信息不足；31.7 弃用；不编 79 案 | 保持 |
| 违规/隐私/侵权风险 | 否 | 不写用户公司进库；非正式法律意见 | 保持 |
| 输出格式混乱不可用 | 否 | 填好样例可复制结构 | — |
| 缺少实际业务价值 | 否 | 停笔+标签+七步可开会 | — |
| 关键元数据或 YAML 不合格 | 否 | name kebab-case；version 与 package 对齐 | 以脚本为准 |

## 5. PRD / 知识厚度抽检（非 TRACE 分，但是否「空壳」）

| 规划 | 状态 | 证据 |
|---|---|---|
| 6 心智模型含局限 | 已覆盖 | `knowledge/mental-models.md` |
| 10 启发式 | 已覆盖 | `knowledge/heuristics.md` |
| 22 诚实边界 | 已覆盖 | `safety/honest-boundaries.md` |
| 七步每步失败/产出 | 已覆盖 | `playbooks/playbook-seven-steps.md` |
| 妙算套件 I 非四类加权 | 已覆盖 | `playbooks/playbook-calculate-split.md` |
| FAQ Q1–Q17 | 已覆盖 | `playbooks/playbook-faq-router.md` |
| 可用性表 ≥20 工具 | 已覆盖 | `references/legal/availability-table.md` |
| 公开案例卡 + 失败模式 | 已覆盖 | `references/cases/index.md` |
| 话术正反灰区 | 已覆盖 | `phrasebook/phrasebook.md` |
| AC-001–017 测试集 | 已覆盖 | `qa/test-prompts.md` + 干跑表 |
| 技能市场 listing（PRD P1/蓝图曾默认 P2） | **本轮落地** | listing-copy + review-pack |
| 2025 全书 / 司法解释正式稿 | 未覆盖（材料不存在） | 诚实边界 16–17 |

## 6. 改造优先级

| 优先级 | 问题 | TRACE | 修复文件 | 验收 |
|---|---|---|---|---|
| P0 本轮已做 | listing/示例/干跑/元数据 | A/C/E | examples/*、references/listing*、qa/dry-run-log.md | 健康检查 PASS |
| P1 上架后 | 独立盲测 P0 Prompt | R/E | 新日志 | 第三人 PASS |
| P2 | 全书与司法解释 | T | statutes-index K | 热更新清单 |

## 7. 最终建议

- 是否建议进入 技能市场 上架流程：**是**（建议上架）
- 上架前必须完成：本包脚本 PASS；ZIP 无嵌套包与 `.DS_Store`（见验证节）
- 可后续优化：真实灰度、2025 全书、正式司法解释
- 复评触发：法条变更；P0 安全用例失败；用户报告越权输出

## 8. 验证（本轮脚本）

- `scripts/quality_check.py`：12/12 PASS
- `scripts/技能市场_health_check.py`：PASS
- `validate-skill.py --depth`：errors=0, warnings=0
- `score-skill.py`：100/100（结构半自动，不等于 TRACE 人工 92）
- 打包：`dist/dynamic-equity-design-framework-1.1.0.zip`
