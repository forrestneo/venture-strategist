# PM Master v2.0.0 源材料映射表

本文件用于说明 PM Master v2.0.0 如何继承旧版 PMaster 方法论、v1.1 上架评估结论和当前 技能市场 上架门禁要求。它不是普通用户必读文件，而是发布审计、后续维护和能力追溯依据。

## 1. 映射总览

| 来源能力 / 问题 | 新包落点 | 转化形式 | 覆盖状态 | 验收方式 |
|---|---|---|---|---|
| PRD、用户故事、测试场景、Sprint、发布说明 | `workflows/write-prd.md`、`templates/`、`workflows/plan-sprint.md`、`workflows/launch-review.md` | 保留原 PM Master 的文档工作流和模板 | 已覆盖 | 能输出研发评审版 PRD、用户故事、测试场景和发布说明 |
| 需求判断、伪需求识别、需求证据链 | `workflows/evaluate-demand.md`、`workflows/opportunity-discovery.md` | 将“事实、假设、推断”拆开，并要求给出验证动作 | 已覆盖 | 信息不足时先输出假设版和待验证清单 |
| 假设验证、机会解决方案树、预死亡分析 | `workflows/opportunity-discovery.md`、`templates/premortem-template.md` | 转为机会判断、风险前置、最小验证动作和转 PRD 条件 | 已覆盖 | 输出机会判断表、验证计划、风险清单和下一步路径 |
| 用户访谈、JTBD、KANO、老妈测试、5W1H | `workflows/user-research-and-insight.md`、`templates/jtbd-template.md`、`templates/kano-analysis-template.md`、`references/user-research-methods.md` | 转为用户研究流程、访谈提醒、需求拆解和功能分类模板 | 已覆盖 | 能输出访谈提纲、洞察摘要、JTBD 和 KANO 分析 |
| SWOT、PESTLE、波特五力、商业模式画布、精益画布 | `workflows/product-strategy-analysis.md`、`templates/business-model-canvas.md`、`references/product-strategy-frameworks.md` | 转为策略判断、市场结构分析、商业模式表达和进入建议 | 已覆盖 | 能输出方向判断、商业模式画布和风险假设 |
| 增长模型、AARRR、定价策略、商业化判断 | `workflows/growth-and-pricing.md`、`references/growth-pricing-playbook.md` | 转为增长漏斗、价格锚点、分层定价、护栏指标和实验计划 | 已覆盖 | 能输出增长实验方案、定价选项和护栏指标 |
| 干系人管理、产品铁三角、跨部门沟通 | `workflows/stakeholder-management.md`、`references/communication-phrases.md` | 转为干系人地图、冲突识别、会议推进和沟通话术 | 已覆盖 | 能输出评审策略、沟通话术和会后行动清单 |
| v1.1 上架评估发现：缺少 triggers | `SKILL.md` YAML front matter | 补充平台触发字段，提升 技能市场 解析和召回稳定性 | 已修复 | YAML 可解析，且 `triggers` 字段存在 |
| v1.1 上架评估发现：source-map 偏概括 | `source-map.md` | 扩展为“来源能力 → 新包落点 → 转化形式 → 验收方式” | 已修复 | 可逐项追溯能力继承关系 |
| v1.1 上架评估发现：话术资产偏薄 | `references/communication-phrases.md` | 增加需求澄清、插单、评审、研究、增长、定价和拒绝越界话术 | 已修复 | 能被干系人管理、需求判断和 PRD 评审场景调用 |
| v1.1 上架评估发现：测试覆盖不足 | `qa/prompt-regression-set.md` | 增加多场景 prompt 回归测试集 | 已修复 | 覆盖 PRD、研究、策略、增长、沟通、信息不足和越界场景 |

## 2. 继承原则

1. 不把旧版单文件内容机械搬运回新包。
2. 保留 PM Master 的模块化结构，普通用户只感知一个总入口。
3. 方法论放入 `references/`，执行路径放入 `workflows/`，可直接复用的输出结构放入 `templates/`。
4. 发布审计和测试材料放入 `qa/`，避免增加普通用户认知负担。
5. 涉及策略、研究和增长判断时，必须区分事实、假设、推断和下一步验证。

## 3. 覆盖结论

PM Master v2.0.0 已从“产品文档工作流技能”增强为“产品经理综合工作流技能”。它既保留了原有 PRD、用户故事、测试、Sprint 和发布等高频交付能力，也补齐了旧版 PMaster 中产品策略、用户研究、机会探索、增长定价和干系人管理等综合能力。按上架前评估发现的问题口径，本版已完成 triggers、source-map、话术资产和回归测试集补强。
## 2.0.0 变更映射（本版新增）

| 变更项 | 来源 | 落到本包的位置 |
|---|---|---|
| 十六信息域统一审查模型 | 评审方法论（岗位就绪度、六证据状态、根因去重） | `workflows/review-prd.md` §2、§5–§7 |
| 岗位就绪度三档硬门禁 | 同上 | `workflows/review-prd.md` §7；`SKILL.md` 红线 4 与第九章 |
| 写—审—改闭环 | 评审与写作合并 | `SKILL.md` 第二章步骤 4–5；`workflows/review-prd.md` §10 |
| AI 相关 PRD 专项审查 | AI 文档与 AI 功能两类缺陷清单 | `references/ai-prd-audit.md` |
| 四类 PRD 变体 | 产品类型差异（B 端/C 端/内部/AI） | `templates/prd-variant-*.md`（4 份） |
| 输出样式规范与 HTML 卡片 | 降低扫读成本的设计约定 | `references/output-style-guide.md` |
| 外部系统降级方案 | 连接器不阻塞主流程的原则 | `references/external-sync-degradation.md` |
| 故事拆分八模式 | 避免水平拆分的拆分约定 | `workflows/plan-sprint.md` |
| RICE 校准尺度与敏感性分析 | 防伪精确 | `workflows/prioritize-roadmap.md` |
| 证据链衔接 | 复盘回到假设 | `workflows/launch-review.md` |
| 机会树 ASCII → Mermaid + 表格兜底 | 修复对话界面渲染错乱 | `workflows/opportunity-discovery.md` §2 |
| 包级门禁 5 类 → 12 类 | 版本、署名、孤儿、徽章、脱敏、品牌中立 | `scripts/validate_skill.py` |
| 产出文档扫描 | 交付物质量可验证 | `scripts/scan_doc.py` |
| 发布前清洁（不落 .gitignore） | 网盘同步目录残留 `.DS_Store` 与上传态文件 | `scripts/clean_pack.py` |

## 处理口径记录

- `_meta.json` 为平台生成的发布元数据，其中 `ownerId` 保留平台原值，人工不干预。
- 禁用文件清单本身包含 `.gitignore`，因此防复发机制不落地 `.gitignore` 文件，改由 `scripts/clean_pack.py` 与发布前 checklist 承担。
