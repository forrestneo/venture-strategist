# PM Master v2.0.0 PRD 落地审计

本审计用于确认前期能力升级要求是否真正落地到技能包文件，而不是只停留在说明文字。

| PRD/评估要求 | 落地文件 | 落地形式 | 状态 |
|---|---|---|---|
| 保留原 PM 文档工作流 | `workflows/write-prd.md`、`templates/prd-template.md`、`templates/one-page-prd.md` | 继续支持 PRD、一页纸 PRD、用户故事、测试场景、发布说明等交付 | 已落地 |
| 补齐产品机会探索 | `workflows/opportunity-discovery.md`、`templates/premortem-template.md` | 用假设验证、机会树、预死亡分析和最小验证动作支撑立项前判断 | 已落地 |
| 补齐用户研究和需求洞察 | `workflows/user-research-and-insight.md`、`templates/jtbd-template.md`、`templates/kano-analysis-template.md`、`references/user-research-methods.md` | 支持访谈、JTBD、KANO、老妈测试和需求证据分层 | 已落地 |
| 补齐产品策略与商业分析 | `workflows/product-strategy-analysis.md`、`templates/business-model-canvas.md`、`references/product-strategy-frameworks.md` | 支持 SWOT、PESTLE、五力、商业模式画布和竞争定位判断 | 已落地 |
| 补齐增长、定价和商业化 | `workflows/growth-and-pricing.md`、`references/growth-pricing-playbook.md` | 支持 AARRR、增长实验、定价策略、护栏指标和商业化判断 | 已落地 |
| 补齐干系人沟通和复杂协作 | `workflows/stakeholder-management.md`、`references/communication-phrases.md` | 支持干系人矩阵、冲突处理、评审沟通、风险降级和会后行动收口 | 已落地 |
| 上架触发稳定性 | `SKILL.md` | 增加 `triggers` 字段，覆盖 PRD、需求、策略、研究、增长、定价和干系人场景 | 已落地 |
| 上架前测试覆盖 | `qa/prompt-regression-set.md` | 提供正向、边界、拒答和路由回归 prompt | 已落地 |
| 源材料继承透明度 | `source-map.md` | 以“能力来源—落地文件—转化形式—验收方式”建立映射 | 已落地 |
| 普通用户入口轻量 | `SKILL.md`、`README.md` | 根入口负责路由和使用方式，详细材料沉淀到 workflows/templates/references/qa | 已落地 |

## 审计结论

PM Master v2.0.0 已完成上架前小修：结构层面补齐 triggers，专业能力层面补齐 source-map、prompt 回归测试和沟通话术资产。当前版本可以作为 技能市场 上架候选包进入上传解析和真实任务试运行。