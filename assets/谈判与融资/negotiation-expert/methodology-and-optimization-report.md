# 方法论与优化说明 · negotiation-expert 1.0.0

## 解决的问题
碎片化谈判 Skill 无法同时提供策略深度、成交审计与合规红线；本包统一为单入口专家技能。

## 设计决策
- 架构：单入口专家 + 轻量脚本（非专家团）  
- 差异化：五本账思维、让步四要素、承诺分级、离线审计  
- 知识：渐进加载 references，避免 research 全文塞入 SKILL  
- 上架：qa Depth + listing TRACE 同步交付  

## 文件清单
见包内目录；核心为 SKILL.md、references/、assets/、scripts/deal_room_audit.py、qa/、listing/。

## 验证
以 `validate-skill.py --depth` 与脚本 smoke、人工红线抽检为准（见打包报告）。

## 后续
P2：timeline-refresh、垂类钩子加深、真实脱敏会话日志替换样例。
