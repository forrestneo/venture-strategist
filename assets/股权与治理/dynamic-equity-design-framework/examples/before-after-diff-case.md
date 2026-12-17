# 改造前后 diff 案例

> 被评测技能：`dynamic-equity-design-framework`。改造前 = 仅有女娲研究树、无入口协议（评估报告结构分约 38/100）。改造后 = v1.1.0 可安装主题专家包。本文件证明：**改造可见**。

## 1. 背景

- 原始状态：`references/research/01–08` 可审计，但不能触发、不能停笔、不能打三级标签。
- 初评（上架前核查，补材料前）：TRACE 约 80/100，可试运行；缺五类示例、填好方案、listing、干跑证据。
- 复评：见 `qa/trace-evaluation-report.md`。

## 2. 总览

| 维度 | 改造前 | 改造后 | 证据 |
|---|---|---|---|
| Trust | 书摘数字可能未核；无引用纪律 | 可用性表 + statutes-index + 黑名单 | `references/legal/`、`qa/blacklist-terms.md` |
| Reliability | 无工作流 | 三步协议 + 状态机 + 校验脚本 | `SKILL.md`、`scripts/quality_check.py` |
| Adaptability | 只有研究笔记 | S1–S8 + 五类输入 + 行业要素改写 | `examples/scenario-pack.md` |
| Conversion | 无法交付方案 | 输出契约 + 条款清单 + 下一步 | `templates/output-scheme.md` |
| Effectiveness | 研究厚、产品薄 | 填好样例 + AC 干跑 | `examples/worked-scheme-s1.md`、`qa/dry-run-log.md` |

## 3. 关键 diff 摘要

```diff
--- before（无 SKILL 入口）
+++ after/SKILL.md
@@
+ name: dynamic-equity-design-framework
+ display_name: 创业公司动态股权设计框架
+ 缺战略 → 停笔；法律建议必须可以/需改造/不要
+ 禁止扮演何青阳；禁止四类一次加权冒充作者算法
```

```diff
--- before（本地书摘三人百分比）
+++ after/playbooks/playbook-calculate-split.md
@@
- （未验证）四类一次加权 + 31.7/24.1/29.2
+ 套件 I：先不考虑出资，再单列资金；31.7 例弃用
```

```diff
--- before/package.json
+++ after/package.json
@@
- （无）
+ name/displayName/version 1.1.0 + listing-ready keywords
```

## 4. 仍不覆盖（诚实）

2025 升级版全书；新公司法司法解释正式文本；书中 79 匿名案；真实创始人灰度 20 次。
