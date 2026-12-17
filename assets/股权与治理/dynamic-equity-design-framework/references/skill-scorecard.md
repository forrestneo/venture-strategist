# 技能评分表（本包等价）

对照 skill-creator-optimized-pro 100 分制。人工评审仍有效。

| 维度 | 本包落点 |
|---|---|
| 触发与边界 | `SKILL.md` description + 禁止 + examples/trigger-examples.md |
| 结构 | YAML name/description/version；package.json 一致 |
| 渐进加载 | 资源索引；research 仅溯源 |
| 可执行性 | 三步工作流 + playbooks |
| 可审计性 | `scripts/quality_check.py`、`qa/source-map.md`、本表 |
| 异常 | SKILL 异常表 + safety/refuse-and-escalate.md |
| 交付契约 | 输出契约 + quality_check 退出码 |

发布前运行：

```bash
python3 scripts/quality_check.py .
python3 scripts/validate-skill.py --depth .
```
