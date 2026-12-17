# 蓝海战略四步动作（bm-blue-ocean）

> Skillhub / Clawhub 技能包 · v1.0.0 · 内容自包含，不依赖其他技能或专家包。

## 这是什么

商业模式设计方法库之一，覆盖「价值创新与竞争跳出」。用剔除、减少、增加、创造四步动作重构价值曲线，跳出同质竞争，做价值创新。
内容包括介绍、核心模型、分析维度、案例、实践步骤、落地建议、常见误区、衡量指标与 FAQ，
基于公开著述与通用商业框架整理，供商业模式学习与内部研讨参考。

## 目录

| 文件 | 内容 |
|---|---|
| `SKILL.md` | 技能入口：frontmatter、触发词、本质、导航、边界 |
| `manifest.json` | Clawhub 元数据 |
| `references/core.md` | 介绍/模型/分析/案例/实践/建议/误区/指标完整内容 |
| `references/faq-and-boundaries.md` | 常见问答与边界声明 |
| `assets/one-pager.md` | 一页纸速查 |
| `assets/template.md` | 可直接填写的模板 |
| `scripts/guide.py` | 确定性输出工具，含自检 |

## 本地测试

```bash
cd ./bm-blue-ocean
python3 scripts/guide.py --selftest
python3 scripts/guide.py --intro
python3 scripts/guide.py --models
python3 scripts/guide.py --faq
```

## 打包

```bash
python3 C:/Users/admin/.workbuddy/skills/skill-creater__技能市场/package_skill.py ./bm-blue-ocean .
```
产出 `bm-blue-ocean-v1.0.0.zip`，可直接上传。

## 上传

1. 访问 `https://技能市场.com/upload`，选择上述 zip。
2. 名称填 `bm-blue-ocean`，描述复制 `manifest.json` 的 `description`。

本地安装：`openclaw skill install ./bm-blue-ocean`

## 同系列

本技能属于「商业模式设计方法库」系列之一，8 个技能相互独立、不互相引用、不共享文件，可单独安装使用，也可按需组合：

建模与描述：商业模式画布（BMC）、精益画布（Lean Canvas）、价值主张画布（VPC）；
重塑与创新：蓝海战略四步动作（价值曲线）；
增长与变现：飞轮模型、平台与双边市场、变现与增长模型、经济护城河。

## 边界

本技能基于公开资料与通用商业框架整理，用于理解商业模式的构成、设计与验证方法。相关框架、模型与案例名称归各自权利人所有，本技能与其无关联、未获授权、无背书。产出仅供经营管理与内部研讨参考，不作为商业决策依据；涉及具体经营、财务、合规或法律事项，请以现行法规、专业机构意见与企业内部制度为准。

NOTICE：本技能整理的是公开管理知识与通用商业框架，供商业模式学习与内部研讨参考，不构成商业决策依据，不产出结论性判断，不编造数据、来源或预测；案例仅用于方法迁移，不构成经营或财务方面的决策建议。
