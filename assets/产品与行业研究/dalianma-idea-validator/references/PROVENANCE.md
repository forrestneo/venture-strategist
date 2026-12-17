# 出处与版本历史

本文件是可信度凭证与变更记录，运行时无需读取。

## 数据基础

- 蒸馏自《打脸吗 — 完整方法论手册 v0.4》（2026-07-18）
- 案例库：136案例 / 576+来源（大公司30案/353源、小公司50案/173源、RUN-003 50案/408源、RUN-005 43案）
- 盲评校准：91次判决 / 78 HIT / 0 方向错误；RUN-003命中率92.3%（48/52，4 PARTIAL_HIT）
- 已知系统性盲点：增长崇拜（Groupon PARTIAL_HIT）——已在R23中做过度警惕补偿

## 方法论谱系

- 证据分级/访谈：Rob Fitzpatrick《The Mom Test》、Steve Blank（Customer Development）
- 实验设计：Alberto Savoia《The Right It》（Pretotyping/Fake Door）、David Bland《Testing Business Ideas》
- 止损/退出：Annie Duke《Quit》（事前Kill Criteria）
- 判断校准：Philip Tetlock《Superforecasting》（盲评、判决结算、基础比率）
- 反身性检验：索罗斯反身性理论；"交易员不是分析师"取向参考Taleb（skin in the game）
- 数据卫生：量化回测的point-in-time原则（对应原管道A2泄漏扫描、Manus终局确认规则）

## 相对原手册的变更

1. **拆分**：原手册混合了前瞻判断（本skill）与回溯校准管道（A1-A8、盲评简报、裁判系统），后者不在本skill范围内，建议另建 `judge-calibration` skill，其产出的新规则回灌本skill的 `references/rules.md`
2. **规则去重重编号**：原v0.3与v0.4存在R15-R22编号冲突（两套不同规则共用编号）。已合并近似规则（小即美→R29；金融科技增长崇拜→并入R03/R23），连续重编号为R01-R30，以 `references/rules.md` 为准
3. **环境解耦**：删除anysearch/Jina Reader/`~/.hermes`路径等环境特定工具引用，改为通用web搜索指引
4. **统计外移**：所有战绩统计从运行路径移入本文件
5. **输出强制化**：新增强制判决输出格式与六条硬约束门（原手册中为分散的"原则"，无强制力）

## 待办

- [ ] 建立 `judge-calibration` skill 承接A1-A8管道
- [ ] 新一轮RUN产出规则后，按"触发→动作→锚案例"格式追加至rules.md并在此记录版本
