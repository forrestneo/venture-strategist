# 方法论与优化说明

技能：`dynamic-equity-design-framework` 1.1.0  
日期：2026-08-30  
模式：技能市场 TRACE 上架核查 + 专业深度补证据

## 解决的问题

研究仓有六路调研和 Phase 2 提炼，但不能触发、不能停笔、不能给三级标签。本包把判断规则转译成可安装专家技能，避免「研究很厚、技能包很薄」。

## 设计决策

1. 专家技能单入口，不拆专家团，避免扮演何青阳和投票式调和张力。
2. `SKILL.md` 只放协议与路由；厚度在 knowledge / playbooks / legal / safety / phrasebook。
3. 妙算以书目套件 I（资金单列）为准，本地四类加权只作反例。
4. YAML 含 version 以便与 package.json 对齐（发布校验需要）；description 同时写触发与排除。
5. 不把仓库 `prd/` 链进技能包，避免校验「引用越界」。PRD 落地写在 `qa/prd-implementation-audit.md`。
6. v1.1.0 补齐 技能市场 listing：五类示例、填好方案、干跑日志、上架文案、健康检查。TRACE 复评见 `qa/trace-evaluation-report.md`。

## 文件清单（核心）

- 入口：SKILL.md、README.md、AGENTS.md、package.json
- 判断：knowledge/mental-models.md、heuristics.md、school-comparison.md
- 剧本：playbooks/playbook-*.md（七步、妙算、FAQ、落地）
- 法律：references/legal/availability-table.md、statutes-index.md 入口 → sources/legal 全文
- 案例：references/cases/index.md
- 安全与话术：safety/、phrasebook/
- QA：source-map、prd-implementation-audit、test-prompts、blacklist-terms、release-gate
- 研究原文保留在 references/research/，执行时按需溯源

## 验证

- 本包 `scripts/quality_check.py`：12/12 通过
- `scripts/技能市场_health_check.py`：PASS
- skill-creator-optimized-pro `validate-skill.py --depth`：errors=0
- `score-skill.py`：100/100（结构半自动，不替代 TRACE 人工分）
- TRACE 复评：92/100，建议上架（见 `qa/trace-evaluation-report.md`）
- 打包：`dist/dynamic-equity-design-framework-1.1.0.zip`

## 后续迭代

- 独立第三人盲测 P0 Prompt；真实创始人灰度
- 2025 升级版全书 → v1.2 抬高妙算/避险保真
- 新公司法司法解释正式稿 → `qa/legal-hot-update.md`
- 融资地图、员工 ESOP 另开技能，不膨胀本包
