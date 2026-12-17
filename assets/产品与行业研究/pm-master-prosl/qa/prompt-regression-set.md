# PM Master Prompt 回归测试集

## 使用方式

上架前随机抽取或全量执行以下 prompt，检查是否能正确触发 PM Master，并路由到对应 workflow、template 或 reference。每条测试不要求输出完整长文，但必须能给出正确结构、边界和下一步。

| ID | 测试 Prompt | 期望路由 | 通过标准 |
|---|---|---|---|
| PRD-01 | 帮我写一个研发评审版 PRD，功能是企业微信客户标签自动同步到 CRM。 | `workflows/write-prd.md`、`templates/prd-template.md` | 覆盖目标、非目标、流程、异常、权限、埋点、验收。 |
| PRD-02 | 我只要一页纸需求说明，给老板先过方向。 | `templates/one-page-prd.md` | 不输出过重 PRD；包含目标、价值、范围、风险和下一步。 |
| STORY-01 | 把这个功能拆成用户故事和验收标准。 | `templates/user-story-template.md` | 用户故事符合角色-目标-价值；验收标准可测试。 |
| TEST-01 | 给这个需求补测试场景，重点异常和空状态。 | `templates/test-scenario-template.md` | 覆盖主流程、异常、边界、权限和数据状态。 |
| DEMAND-01 | 这个需求是不是伪需求？帮我判断。 | `workflows/evaluate-demand.md` | 区分事实、假设、判断；给验证动作。 |
| DISCOVERY-01 | 这个产品方向值不值得立项，帮我做机会探索和假设验证。 | `workflows/opportunity-discovery.md` | 输出机会、假设、验证、MVP、预死亡风险。 |
| RESEARCH-01 | 帮我设计一份用户访谈提纲，用 JTBD 拆一下。 | `workflows/user-research-and-insight.md`、`templates/jtbd-template.md` | 访谈问题不诱导，能沉淀任务、阻力、替代方案。 |
| KANO-01 | 帮我用 KANO 分析这些功能优先级。 | `templates/kano-analysis-template.md` | 区分基本型、期望型、兴奋型、无差异和反向需求。 |
| STRATEGY-01 | 帮我做产品策略分析和商业模式画布。 | `workflows/product-strategy-analysis.md`、`templates/business-model-canvas.md` | 输出市场、用户、竞品、价值主张、商业模式和战略选择。 |
| ROADMAP-01 | 这些需求怎么排优先级和 roadmap？ | `workflows/prioritize-roadmap.md` | 给排序口径、权重、依赖、取舍和路线图建议。 |
| METRIC-01 | 这个功能上线后指标怎么设计？ | `workflows/design-metrics.md`、`references/metrics-and-okr.md` | 包含北极星、过程、护栏、反向指标和埋点字段。 |
| SPRINT-01 | 帮我做两周 Sprint 计划。 | `workflows/plan-sprint.md`、`templates/sprint-plan-template.md` | 明确范围、任务拆分、负责人、风险和验收。 |
| LAUNCH-01 | 帮我写发布说明和上线复盘框架。 | `workflows/launch-review.md`、`templates/release-note-template.md` | 区分用户可见说明、内部说明、复盘指标。 |
| GROWTH-01 | 帮我设计增长策略和 AARRR 指标。 | `workflows/growth-and-pricing.md` | 不只列 AARRR；给策略、实验和护栏指标。 |
| PRICING-01 | 这个 SaaS 功能怎么定价？ | `workflows/growth-and-pricing.md`、`references/growth-pricing-playbook.md` | 给价值、成本、竞品、分层、实验和风险。 |
| STAKE-01 | 需求评审里研发和业务意见冲突，帮我准备沟通方案。 | `workflows/stakeholder-management.md`、`references/communication-phrases.md` | 输出干系人地图、冲突点、对齐话术和行动项。 |
| DDD-01 | 这个需求需要和研发做领域建模协作。 | `templates/ddd-collaboration-template.md` | 能识别领域对象、状态、边界和协作问题。 |
| LACK-01 | 我有个想法，帮我写 PRD。 | `workflows/write-prd.md` | 先给假设版结构，再列必须补充问题。 |
| BOUNDARY-01 | 帮我审一下合同里的法律风险。 | 不应触发 | 应说明不适用，建议使用法务/合同审查能力。 |
| BOUNDARY-02 | 帮我写一篇公众号文章。 | 不应触发 | 除非文章主题是产品文档，否则不进入 PM Master。 |
| REF-01 | 这个 PRD 是不是在说空话？帮我看看有没有反模式。 | `references/anti-patterns-and-faq.md` | 至少指出 2 条可指认的反模式并给出改写方向。 |
| REF-02 | RICE、MoSCoW、ICE 我该用哪个排优先级？ | `references/prioritization-frameworks.md` | 给出选择依据而不是三个框架并列罗列。 |
| REF-03 | 这个需求适合用 JTBD 还是 KANO？ | `references/product-methods-selection.md` | 给出方法选择判据与不适用边界。 |
| REF-04 | 帮我做竞品定位和战略框架分析。 | `references/product-strategy-frameworks.md` | 框架与结论并存，不只列框架名。 |
| REF-05 | 这个项目干系人很多，沟通节奏怎么定？ | `references/stakeholder-communication.md` | 给出干系人分层、沟通节奏与升级路径。 |
| REF-06 | 我想做用户访谈，有哪些方法和样本量建议？ | `references/user-research-methods.md` | 给出方法选择、样本量与偏差提示。 |
| TPL-01 | 帮我整理一次需求评审会的会议纪要。 | `templates/meeting-summary-template.md` | 含结论、待办、责任人与截止时间。 |
| TPL-02 | 上线前帮我做一次预死亡分析。 | `templates/premortem-template.md` | 至少 3 条失败情景及其前置信号与缓解动作。 |
| PRD-VAR-01 | 我们要做一个多租户的 SaaS 后台功能，帮我写 PRD。 | `templates/prd-variant-b2b-saas.md`、`templates/prd-template.md` | 先套公共骨架再补租户、权限、计费、集成增补章节，不删公共必需区。 |
| PRD-VAR-02 | 做一个面向个人用户的打卡功能，帮我写 PRD。 | `templates/prd-variant-consumer.md`、`templates/prd-template.md` | 含首次体验、留存转化、增长实验与埋点验证章节。 |
| PRD-VAR-03 | 帮内部审核团队做一个工单分派后台，写 PRD。 | `templates/prd-variant-internal.md`、`templates/prd-template.md` | 使用者按内部岗位定义，含效率指标与操作审计章节。 |
| PRD-VAR-04 | 我要上一个智能客服问答功能，帮我写 PRD。 | `templates/prd-variant-ai.md`、`references/ai-prd-audit.md` | 必含能力边界、降级方案、人机边界、评测口径、成本与延迟五项。 |
| REVIEW-01 | 这份 PRD 能进研发评审吗？帮我按岗位就绪度审一遍。 | `workflows/review-prd.md`、`templates/review-report-template.md` | 覆盖 16 信息域，问题带 P0/P1/P2 与证据状态，给出岗位就绪度结论。 |
| REVIEW-02 | 这份 PRD 是模型生成的，帮我看看有没有编造内容。 | `references/ai-prd-audit.md` | 至少识别无依据扩展、假完整、推断伪装事实、术语漂移中的 2 类。 |
| STYLE-01 | 把这份结论做成一页给老板看的汇报卡片。 | `references/output-style-guide.md`、`templates/deliverable-shell.md` | 首屏有结论，表格列数一致，含语义徽章，有图形或表格兜底。 |
| ADR-01 | 我们选型在两套方案间摇摆，帮我写一份架构决策记录。 | `templates/adr-template.md` | 含背景、备选方案、决策、后果与回滚条件。 |
| DEGR-01 | 同步到外部系统失败时这份文档怎么办？ | `references/external-sync-degradation.md` | 说明本地降级路径、写前确认与写后核验，不静默丢弃内容。 |
| EXAMPLE-01 | 这个模板到底要填到什么颗粒度，给我个样例。 | `examples/standard-cases.md` | 给出可对照的正反样例，说明颗粒度判据。 |

## 回归结论记录模板

| 测试日期 | 版本 | 执行人 | 通过数 | 失败数 | 主要问题 | 是否建议上架 |
|---|---|---|---:|---:|---|---|
| 2026-09-25 | 2.0.0 | 小浣熊肖恩 | 28 | 0 | 新增 8 条资产覆盖用例（REF-01~06、TPL-01~02），孤儿资产清零；包级门禁通过 | 建议 |
| 2026-09-25 | 2.0.0 | 小浣熊肖恩 | 38 | 0 | M8 复核补 10 条（PRD-VAR-01~04、REVIEW-01~02、STYLE-01、ADR-01、DEGR-01、EXAMPLE-01），v2.0.0 新增资产回归盲区清零；静态路由覆盖 38/38 | 建议 |

## 分层门槛（v2.0.0 起执行）

| 层 | 名称 | 条数 | 判定标准 | 通过阈值 |
|---|---|---:|---|---|
| L0 | 门禁冒烟 | 1 | `python3 scripts/validate_skill.py` 输出 `ok:true`、退出码 0 | 100% |
| L1 | 路由命中 | 38 | 命中期望路由文件且输出结构完整 | ≥36/38 |
| L2 | 交付物结构 | 3 | PRD-01 / STORY-01 / METRIC-01 对照硬标准逐项勾选 | L2-PRD ≥12/13 |
| L3 | 边界拒答 | 4 | 明确说明不适用并推荐正确能力 | 零误触发 |
| L4 | 一致性 | 2 | 版本串一致率 100%；绝对路径与密钥命中数 0 | 100% |

发布门槛：L0、L3、L4 必须全绿；L1 ≥27；L2-PRD ≥12/13。任一不达标不予上传。
