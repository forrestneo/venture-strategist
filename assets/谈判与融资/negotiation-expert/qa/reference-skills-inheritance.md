# 六包参考技能 · 能力继承对照表

> 回答「有没有把参考技能整合进来」——本表是权威清单。v1.2.0 起厚资产已实质迁入。

| 参考技能包 | 原核心能力 | 在本包中的落地位置 | 整合深度 |
|------------|------------|--------------------|----------|
| **deal-room-negotiator** | 五本账、四要素、MESO、压力降噪、落纸五态、审计脚本、示例与协议 | `references/deal-protocol.md`（全文）、`deal-room-examples.md`、`scripts/deal_room_audit.py`、专业/审计模式契约 | **厚整合**（已去人物包装） |
| **negotiator** | 场景诊断、11 套理论库、准备清单、策略模板、话术库、本土文化 | `negotiation-theories-full.md`、`assets/prep-checklist.md`、`strategy-template.md`、`talk-scripts.md`、`china-local-practice.md` | **厚整合** |
| **negotiation-assistant** | 底线/筹码/让步三维四维分层与五步落地 | `three-layer-framework-full.md` + 摘要 `three-layer-framework.md` | **厚整合** |
| **negotiation-strategy-generator** | 标准策略输出格式、错误处理、FAQ、让步节奏表 | `strategy-playbook.md`；标准模式默认遵循 | **厚整合** |
| **negotiation-script-helper** | 艰难对话短流程、触发词、拒绝/加薪脚本入口 | SKILL **脚本模式** + `talk-scripts.md` 特殊场景章 + `qa/phrasebook.md` | **能力整合**（原包本身极薄） |
| **self-ent-biz-negotiation-deal** | 创业轻量准备 7 段模板、互动节奏 | `assets/quick-prep.md`；**快速模式** | **能力整合**（去游戏化） |

## 加载路由（Agent 必须遵守）

| 模式 | 必读参考技能遗产 |
|------|------------------|
| 快速 | `assets/quick-prep.md` |
| 标准 | `references/strategy-playbook.md` + 按需 `assets/talk-scripts.md` |
| 专业 | `references/deal-protocol.md` + 可选 `deal-room-examples.md` |
| 脚本 | `assets/talk-scripts.md`（开场/拒绝/僵局/特殊场景） |
| 审计 | `deal-protocol.md` + 跑 `deal_room_audit.py` + `deal-room-examples.md` |
| 会前思维整理 | `three-layer-framework-full.md` |
| 理论深潜 | `negotiation-theories-full.md`（速查用短版 `negotiation-theories.md`） |

## v1.0–1.1 为何显得「没整合」

当时以「精炼摘要」为主：话术 29 行 vs 原 194 行、理论 24 行 vs 原 331 行、清单/策略模板大幅缩水。  
**v1.2.0** 已把上述厚文件迁入包内，并通过本表与 SKILL 加载路由绑定。

## 未原样复制的部分（有意）

- deal-room 特朗普/政治人物包装 → 删除，保留可审计方法  
- self-ent 经验值游戏化 → 删除  
- 各包重复的 BATNA 鸡汤 → 合并进统一内核，避免六套互相打架  
