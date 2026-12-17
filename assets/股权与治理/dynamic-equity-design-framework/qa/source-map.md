# 源材料覆盖矩阵

> Depth 门禁。研究笔记不算已覆盖，必须转译进可执行文件。

| 源材料 | 路径或标识 | 应进入的位置 | 转化形式 | 覆盖状态 | 未覆盖原因 |
|---|---|---|---|---|---|
| 08 心智模型/启发式/DNA/协议 | `references/research/08-phase2-synthesis.md` | `SKILL.md` `knowledge/mental-models.md` `knowledge/heuristics.md` | 判断规则 | 已覆盖 | |
| 17+ 诚实边界 | 08 §2.7、04 §6、07 | `safety/honest-boundaries.md` | 拒答边界 | 已覆盖 | |
| 华商七步 + 01 §4 | `01-writings.md` | `playbooks/playbook-seven-steps.md` | 逐步剧本 | 已覆盖 | |
| 书目算法套件 I | `01` §5.6 | `playbooks/playbook-calculate-split.md` | 两表 | 已覆盖 | |
| 03 四类一次加权六步 | `03` §1.2 | 妙算 playbook 的禁止节 | 反例 | 已覆盖（有意不进主路径） | 与书目冲突 |
| 02 FAQ Q1–Q17 | `02-conversations.md` | `playbooks/playbook-faq-router.md` | 场景路由 | 已覆盖 | |
| 04 共识/六派/三张力 | `04-external-views.md` | `knowledge/school-comparison.md` | 分歧表 | 已覆盖 | |
| 05 案例与失败模式 | `05-decisions.md` | `references/cases/index.md` | 案例卡 | 已覆盖 | |
| 06 §4 可用性表 | `06-timeline.md` | `references/legal/availability-table.md` | 三级标签 | 已覆盖 | |
| 07 八条设计结论 | `07-legal-gapfill.md` | 可用性表 + safety | 规则 | 已覆盖 | |
| statutes-index | `references/sources/legal/statutes-index.md` | `references/legal/statutes-index.md` 入口 | 引用纪律 | 已覆盖 | |
| 03 文件三件套/锦囊 | `03` §5 §7 | `playbooks/playbook-document-checklist.md` | 条款清单 | 已覆盖 | |
| PRD 用户场景 S1–S8 | `prd/…skill-pack.md` | SKILL 工作流 + playbooks | 路由 | 已覆盖 | PRD 在包外，不链出包 |
| PRD 验收 AC | 同上 | `qa/test-prompts.md` | 测试 | 已覆盖 | |
| 评估报告黑名单 | evaluation-report | `qa/blacklist-terms.md` | 拦截 | 已覆盖 | |
| 蓝图 YAML/目录 | skill-blueprint | 本包结构 | 架构落地 | 已覆盖 | |
| 话术正反例 | 蓝图 C-006 | `phrasebook/phrasebook.md` | 正/反/灰区 | 已覆盖 | |
| 本地书摘数字 | 知识库 / he-qingyang-book-core-summary | 仅降权规则 | 禁止直出 | 已覆盖（有意不进主路径） | 算不通/未核 |
| 人物 skill-template | `references/skill-template.md` | 不进入产物 | 反面教材 | 未覆盖（有意） | 主题包禁止扮演 |
| 2025 升级版全书法律章 | 无全文 | — | — | 未覆盖 | 无 PDF；诚实边界 17 |
| 抖音逐字稿 | 02 | — | — | 未覆盖 | 无法核原文 |
| 书中 79 匿名案 | 05 缺口 | — | — | 未覆盖 | 不可公开核验 |
| 新公司法司法解释正式稿 | statutes K 节 | 预留替换 | — | 未覆盖 | 截至 2026-08-30 未施行 |
| 技能市场 listing 精修 | 蓝图原 P2；本轮用户要求上架核查 | listing-copy / review-pack / 五类示例 | 文案与证据 | 已覆盖 | |

## 覆盖率计算

相关且应当落地的条目（去掉「有意不覆盖」与「材料不存在」）：前 18 行已覆盖 18。  
有意不覆盖 1（人物模板）。材料不存在 3（全书、抖音、79 案；司法解释正式稿仍不存在）。

**应覆盖已覆盖：18 / 18 = 100%**（仅计本期可落地项）。  
若把材料不存在算入分母：18 / 21 ≈ 86%，仍 ≥ 80%。

通过线：≥ 80%。

## 结论

- 结构合规：`validate-skill.py --depth` errors=0；`quality_check.py` 12/12
- 专业深度：应覆盖项 18/18；含材料缺口分母仍 ≥80%；PRD 应落地含 listing
- 下一步补齐项：司法解释出台后按 `qa/legal-hot-update.md` 替换 K 节；可选 2025 全书做 v1.2
