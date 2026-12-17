# 技能市场 正式上架版说明

## 1. 上架名称

- 英文名称：`dynamic-equity-design-framework`
- 中文名称：`创业公司动态股权设计框架`
- 当前版本：`1.1.0`

## 2. 一句话介绍

面向中国初创有限公司合伙人的动态股权顾问技能：七步顺序 + 流派对照 + 公司法可用性表（可以/需改造/不要），拒绝越权法律意见与人物扮演。

## 3. 适用用户

- 创始人/合伙人；内部顾问/BP；执行 Agent；法规维护者。

## 4. 解决的问题

| 常见问题 | 本技能提供的能力 |
|---|---|
| 一上来要百分比 | 5 事实槽 + 停笔 |
| 硅谷 vesting、Slicing Pie、AB 股混用 | 可用性表三级标签 |
| 四类加权当何氏算法 | 书目套件 I 资金单列 |
| Agent 扮演律师/何青阳 | 拒答码 + 诚实边界 |
| 研究很厚、技能很薄 | knowledge/playbook/safety 转译 |

## 5. TRACE 评测标准（自检映射）

| 维度 | 本包高分证据 |
|---|---|
| Trust | AGENTS 引用纪律、可用性表、黑名单、信息不足案例 G1 |
| Reliability | 三步协议、状态机、quality_check、干跑日志 |
| Adaptability | S1–S8、五类示例、行业要素改写、协议摘录格式 |
| Conversion | 输出契约、条款清单、两表、下一步动作 |
| Effectiveness | 填好方案样例、PRD AC 干跑、改造前后 diff |

## 6. 上架检查清单

- [x] `SKILL.md` 有可解析 YAML（name / display_name / description / version）
- [x] `package.json` 名称、显示名、版本一致
- [x] README 含适用人群、典型输入输出、边界
- [x] AGENTS 明确法条引用与黑名单
- [x] 模板、示例、playbook、法律表齐全
- [x] 改造前后 diff 案例
- [x] 评测运行日志
- [x] 本上架评审说明 + listing 文案
- [x] 自动化健康检查脚本
- [x] ZIP 由 pack-skill 生成，排除临时文件与嵌套 zip

## 7. 推荐上架文案

见 `references/listing-copy.md`。

## 8. 评审建议

建议以「上架准备通过」进入 技能市场 评审。冲刺更高分：独立第三人盲测 P0 Prompt；2025 全书与新公司法司法解释正式稿到位后升 v1.2。

本文件证明：**上架价值可展示**（用户、问题、证据、文案齐）。
