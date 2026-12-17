# PRD 落地审计

规格：仓库 `prd/dynamic-equity-design-framework-skill-pack.md`（包外文件，此处不放越界链接）。

| PRD 条目 | 类型 | 应落入的包内位置 | 落地状态 | 证据路径 | 缺口与计划 |
|---|---|---|---|---|---|
| 用户角色 U1–U4 | 触发场景 | `SKILL.md` description、README | 已落地 | SKILL.md、README.md | |
| 非目标（法律意见/扮演/ESOP/上市） | 边界 | SKILL 禁止；safety | 已落地 | SKILL.md、refuse-and-escalate.md | |
| 北极星：三级标签 | 核心功能 | 输出契约 + 可用性表 | 已落地 | SKILL.md、availability-table.md | |
| S1 从零分股 | playbook | seven-steps + 停笔规则 | 已落地 | playbook-seven-steps.md | |
| S2 已分完补救 | playbook | FAQ Q12 + 维护 | 已落地 | playbook-faq-router.md | |
| S3 资源方 | playbook | 结义+PB-008 | 已落地 | phrasebook.md | |
| S4 退出回购 | 法律 | 可用性表+避险 | 已落地 | availability-table.md | |
| S5 控制权 | playbook | 七步第 5 + PB-003 | 已落地 | playbook-seven-steps.md | |
| S6 融资前动态 | 启发式 8 | school + PB-004 | 已落地 | phrasebook.md | |
| S7 离婚代持对赌 | 案例+法 | cases + statutes 入口 | 已落地 | cases/index.md | |
| S8 流派 | knowledge | school-comparison | 已落地 | knowledge/school-comparison.md | |
| 5 事实槽 | 输入检查 | SKILL.md | 已落地 | SKILL.md | |
| Agentic Protocol 3 Step | 工作流 | SKILL.md | 已落地 | SKILL.md | |
| 组件 C-006 三级标签 | 话术 | phrasebook | 已落地 | phrasebook.md | |
| 状态机 refuse/degraded | 异常 | SKILL 异常 + safety | 已落地 | refuse-and-escalate.md | |
| 妙算套件 I 非四类加权 | 方法 | calculate-split | 已落地 | playbook-calculate-split.md | |
| 落地只出清单 | 范围 | document-checklist | 已落地 | playbook-document-checklist.md | |
| 验收 AC-001–017 | QA | test-prompts | 已落地 | qa/test-prompts.md | |
| 数字黑名单 | 反指标 | blacklist-terms | 已落地 | qa/blacklist-terms.md | |
| L4 README/package/AGENTS | 发布 | 根目录 | 已落地 | README.md package.json AGENTS.md | |
| 技能市场 listing | P1（用户本轮要求上架核查） | listing-copy、review-pack、五类示例、干跑、健康检查 | 已落地 | `references/listing-copy.md` 等 | 蓝图曾默认 P2，本轮按用户指令升级 |
| ChatPRD 云端 | 工具 | — | 未落地 | — | 需 Pro，非阻断 |

## 汇总

- PRD 条目总数（本期应落地）：21（含本轮 listing）
- 已落地：21
- 部分落地：0
- 未落地（明确非阻断）：1（ChatPRD 云端）
- 技能市场 listing：本轮已落地
- 干跑：评审 Agent 情景执行见 `qa/dry-run-log.md`；非真实创始人灰度、非女娲 Phase 4 双 Agent
- 是否允许声称专业完成：源材料覆盖与 PRD 应落地项已达标；结构以脚本为准
