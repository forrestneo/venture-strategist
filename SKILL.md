---
name: venture-strategist
description: Venture Strategist（创业军师）——创业点子/商机/产品的"先生成后评判"决策工具。让多个成熟 skill 按各自标准先产出画像/打分/画布/六引擎/财务/竞品证据，再汇总成终审裁决。用于：判断创业点子能不能做、从热点行业挖商机并打分、给商业计划做压力测试、模拟创业评委团。内置波士顿矩阵(BCG)定位：把生意判为明星/现金牛/问号/瘦狗。搜索词：创业评委、商机分析、点子评估、能不能做、商业计划、创业教练、开店评估、波士顿矩阵、BCG矩阵、明星现金牛问号瘦狗。触发词：venture-strategist、Venture Strategist、创业军师、先生成再评判、判这个点子能不能做、创业终审、产品可行性评判、用skill跑一遍再判断。
version: 5.0.0
author: workbuddy
---

# Venture Strategist（创业军师 · 商机终审决策流水线）

> 核心铁律：**先生成，后评判。** 绝不能先有结论再倒推证据。所有分数、画像、判据必须由各 skill 按它自己的标准算出，verdict 只负责汇总。

## 什么时候用

- 用户给一个想法/热点/行业，问"能不能做、值不值得做"
- 要从一批热点里挖商机并逐个判
- 要给一份商业计划做评委式压力测试
- 用户明确要求"用那些 skill 跑一遍再判断"

## 不可违反的三条纪律

1. **证据先行**：没有跑出 skill 产出之前，禁止给出任何"可做/不可做"的判断。
2. **结论来自产出**：verdict 的每一条理由必须能指回某个 skill 的具体产出；指不回的，删掉。
3. **失败率先验**：从"这件事大概率会死"出发，成功案例当幸存者偏差；必产 kill line + 18 个月现金流测试 + "凭什么是那 1%"。

## 完整工作流（8 步）

### 阶段一 · 生成（产出证据）

**Step 1 — 锁定评估对象**
把用户输入收敛成一款**具体产品**：名字、卖给谁、怎么卖、怎么交付、怎么定价。信息不足时按合理假设补齐并标 `【待核】`，不要空着。

**Step 2 — 调用各 skill 产出**
按 `references/01-orchestration.md` 逐一调用，每个 skill 用**它自己的模板和评分标准**，产出原样落盘到一个产出包文件（模板见 `templates/output-pack.md`）：

| 产出 | 用哪个 skill | 落盘内容 |
|---|---|---|
| 用户画像 + 定价策略 | `one-person-company-plus`（商业运营模块） | 画像表 + 定价模型 + 价格区间 |
| 五维量化评分 + 精益画布 | `startup-idea-evaluator` | 五维各 1–20 分 + 总分档位 + 九格画布 |
| 六大引擎量化 | `business-model-expert` | E1–E6 判据 + 交叉咬合红标数 |
| 财务双向验算 | `caizhitong-reverse-pricing-calc` 或本包 `scripts/verify_finance.py` | 毛利/UE/LTV-CAC/回本/跑道/悲观情形 |
| 竞品与制度尽调 | `competitor-research` + `market-research` + 联网 | 竞品分层表 + 价格带 + 制度红线 |
| 波士顿矩阵定位 | 本包 `references/05-bcg-matrix.md` + 上面 5 类产出 | 象限卡（明星/现金牛/问号/瘦狗）+ 两轴依据 |

如果某个 skill 不可用，用 `references/02-scoring-standards.md` 里的内置标准手算，但必须标注"内置标准替代"。

**本包自带的资产库（务必调用，让结论有锚点和弹药）**：

| 资产 | 文件 | 什么时候用 |
|---|---|---|
| 行业基准值 | `references/06-benchmark-library.md` | 定价、评指标时找对照系；实体店六维权重 |
| 失败案例与死亡信号 | `references/07-failure-cases.md` | 红队评委找攻击角度；给"凭什么是那 1%"找反面 |
| 财务算式库 | `references/08-financial-formulas.md` | Step 2 财务验算的公式依据；租售比/保本/回本/压力测试 |
| 追问题库 | `references/09-interrogation-bank.md` | Step 3.5 和红队的追问弹药；45 问 + 20 问 |
| 商业模式库 | `references/10-business-patterns.md` | 画布/模式设计；八大模式+108 元素+互斥 |
| PMF 信号 | `references/11-pmf-signals.md` | 判断需求真伪；PMF 三重信号+阶段对齐 |
| 竞品六维洞察 | `references/12-competitor-six-dim.md` | Step 2 竞品尽调；五层识别+六维拆解+对比矩阵+切换动机（强制不可跳过） |
| 失败率决策引擎 | `references/13-kill-line-engine.md` | Step 6/7 量化底座；18月跑道+UE生死线+三情形压力测试+kill line 写法 |
| 创始人心理尽调 | `references/14-founder-psych-due-diligence.md` | Step 4 反贪婪 + Step 5 评委"创始人状态"维度；六大偏差+兴奋度检查 |
| 执行 24 步清单 | `references/15-execution-checklist-24.md` | 用户问"具体怎么做"时；从点子到落地的分步清单+时间盒纪律 |
| 投资人直觉与生存法则 | `references/16-investor-wisdom.md` | Step 4 反共识/Step 5 评委/Step 7 kill line；单伟建更坏假设法+不看赛道看门槛、创业导师死亡三角+姚欣现金流刻度+第一性原理+组合创新 |
| **七导师逆向生存法则** | `references/17-investor-survival-laws.md` | Step 4 反共识/Step 5 红队；芒格必败清单+逆向、段永平不为清单、张磊动态护城河+人货场组织、朱啸虎3S+现金流(标年份)、江南春定位五路径、傅盛战略公式+破局点、刘润救命治病养生+18月——每人一条否决线+一条加分线 |
| **第一性原理与组合创新** | `references/18-combinatorial-innovation.md` | Step 3 破局方案生成/Step 4 反共识/Step 5 红队；第一性原理四步拆解法+组合创新矩阵+十倍速转折点+单一要素最大化+案例库（用户点名必纳） |

**大型素材库 `assets/`（45 库 — 吞并 131 个公开 skill 后去重去品牌重组，约 8.7MB）**：

> 先读 `assets/INDEX.md` 总索引定位，再读目标库的 `00-来源与口径卡.md`，按需加载，**不要一次全读**。素材是"素材库"不是"结论库"，所有结论按失败率先验重算。

| 调用场景 | 加载哪个库 |
|---|---|
| 需求真伪/访谈设计/PMF | `assets/沙盘验证法/`（Layer0→Phase6 全流程、四层五维访谈、证据链） |
| 模式设计/红队弹药/108元素 | `assets/商业模式专家/`（713条红队问题、九大思维、六引擎） |
| 五维评分细则 | `assets/创意评估五维/`（评分标准+SWOT+市场评估+精益画布） |
| 定价/AI成本/PMF量化 | `assets/商业模式设计v2/`（人民币定价benchmark、AI成本结构、11行业案例） |
| 画布对标/巨头案例 | `assets/商业模式案例/`（苹果/亚马逊/Netflix等十案例九格画布） |
| 创始人心理/偏差去偏 | `assets/创业心理学/`（25案例+决策偏差清单+韧性量表） |
| 首批客户/政策补贴 | `assets/创业教练政策/`（首100客户+OPC政策+补贴计算脚本） |
| 实体店运营/选址/算账 | `assets/开店运营/`、`assets/选址评估/`、`assets/门店可行性/`、`assets/餐饮评估/` |
| 一人公司/副业快筛 | `assets/一人公司/`、`assets/副业验证/` |
| 顶级评委压力测试 | `assets/YC创业教练/`（YC式增长与PMF拷问，仅作压力测试） |
| 招投标/政企商机 | `assets/商机情报/` |
| 执行清单/UE测算/诊断 | `assets/从点子到创业24步/`、`assets/商业模式设计资产/`、`assets/商业模式诊断/` |
| **第一性原理/组合创新/TRIZ** | `assets/第一性原理/`、`assets/TRIZ创新方法/`（破认知边界、要素重组、矛盾矩阵） |
| **MBA框架/咨询工具** | `assets/MBA课程体系/`、`assets/管理咨询方法工具箱/`、`assets/商业分析工具/` |
| **财务分析/估值/财务模型** | `assets/财务分析工具/`、`assets/投资估值建模/`、`assets/财务模型/`（杜邦/DCF/三表/公式校验） |
| **战略矩阵/竞争战略** | `assets/波士顿矩阵工具/`、`assets/战略矩阵工具/`、`assets/竞争战略/`（BCG/SWOT/安索夫/波特五力/孙子兵法） |
| **选址工具** | `assets/选址工具集/`（商圈分析+客流测算+评分卡） |
| **精益创业/BP/路演/大赛** | `assets/精益创业/`、`assets/创业大赛辅导/`（90天验证+挑战杯/互联网++路演PPT） |
| **尽调/创业导师** | `assets/尽职调查工具/`、`assets/创业导师/` |
| **定价/增长黑客/渠道ROI/增长飞轮** | `assets/定价与增长/`（定价策略+增长黑客+用户增长+渠道算账+飞轮） |
| **谈判/融资/BP路演** | `assets/谈判与融资/`（谈判专家+融资辅导+融资演讲） |
| **股权设计/合伙人机制/团队架构** | `assets/股权与治理/`（动态股权+治理+合伙人机制+团队架构） |
| **法律合规/公司注册/知识产权** | `assets/法律合规与知产/`（法律顾问+注册+知产；风险识别清单，非法律意见） |
| **产品经理/行业研究/需求验证** | `assets/产品与行业研究/`（PM+PRD+行业研究框架+需求真伪验证） |
| **供应链/电商运营/私域** | `assets/供应链与电商/`（供应链诊断+电商运营+私域战术库） |
| **创始人IP/商业写作/BP写作** | `assets/个人IP与内容/`（IP定位+IP策划+刘润式商业写作+BP写作） |
| **OKR/目标分解/团队管理** | `assets/组织目标管理/`（OKR+目标分解+团队管理三线+资产库） |
| **现金流质量/成本控制的红线圈** | `assets/现金流与成本/`（现金流质量+缺口预测+成本控制；接 kill line 引擎） |
| **竞品分析/用户访谈提纲/洞察编码** | `assets/竞品与用户访谈/`（接 12-竞品六维法；负向反馈优先） |
| **蓝海战略/差异化定位** | `assets/蓝海战略/`（四步动作框架；接江南春定位五路径） |

> **投资人/导师言论精华**：`references/16-investor-wisdom.md`（单伟建"更坏假设法/不看赛道看门槛/71%价值来自改造"、卫哲"钱多撑死"、姚欣现金流六档、杨镭死亡三角）＋ `references/17-investor-survival-laws.md`（芒格/段永平/张磊/朱啸虎/江南春/傅盛/刘润七人否决线+加分线，年份敏感已标）＋ `references/18-combinatorial-innovation.md`（第一性原理+组合创新+十倍速，李善友/熊彼特/格鲁夫）——评委判断的真人锚点与创新方法论。

**Step 3 — 汇总证据**
把 6 类产出列成一张"证据汇总表"：每行的结论要能一句话说清，且能指回来源 skill。

**Step 3.5 — 波士顿矩阵定位**（生成阶段最后一环）
按 `references/05-bcg-matrix.md`，用已产出的市场增长率与相对份额，把这门生意判进一个象限，产出固定格式的「定位卡」。每个被评产品**必须给出明确象限**，不许跳过；估算值标 `【待核】`。这张卡既是证据，也是 Step 6 硬否决和 Step 4 反共识的独立输入。

### 阶段二 · 评判（产出 verdict）

**Step 4 — 反共识复核**
按 `references/03-credo.md` + `references/16-investor-wisdom.md` + `references/17-investor-survival-laws.md` + `references/18-combinatorial-innovation.md`：这条是不是反共识？是不是 10 倍速？别人是不是都在贪婪？谁在接盘？用单伟建"不看赛道看门槛"检验——热门赛道减分，冷门但有真实现金流和门槛加分；用芒格必败清单+段永平不为清单逐条比对；用江南春"与主流相反走"、傅盛破局点、刘润飞轮检验；用第一性原理四步拆行业"理所当然"，用组合创新矩阵看能否重组出击穿阈值的方案。任何一条触发"别人贪婪"警告，标红。结合 Step 3.5 的矩阵卡：若项目落"问号"格而玩家扎堆高增长赛道，加一条"份额争夺战"警告；若能找到被忽视的现金牛或可重生瘦狗，记为反共识加分。

**Step 5 — 红队评委团**
按 `references/04-redteam.md`，6 类评委按"如果 X 不成立，那么 Y 会塌，因为 Z"的句式逐条攻击，逐个标 SURVIVE / WOUNDED / KILLED，过半 KILLED 即否决。攻击弹药取自 `references/09-interrogation-bank.md`（追问库）与 `references/07-failure-cases.md`（死亡信号清单）——评委必须引用具体案例或具体追问，不许空泛质疑。

**Step 6 — 硬否决扫描**
依次过 6 条硬红线：① 现金跑道 <18 月；② 交叉红标 ≥3；③ 五维评分 <40；④ 精益画布"不公平优势"为空且无解；⑤ 制度/牌照红线；⑥ **波士顿矩阵落"瘦狗"格（低增长+低份额）**。命中任一即否决。落"问号"格不直接否决，但必须过 Step 3.5 的"份额从哪来 / 钱从哪来"两问，答不出标 WOUNDED。

**Step 7 — 终审裁决**
给出四档之一：可行 / 有条件通过 / 需重验 / 否决。每一条理由必须指回 Step 3 的具体证据。同时给出**翻案条件**（缺一不可的具体条款）和 **kill line**（数字化的止损线）。

**Step 8 — 三段式交付**
按 `templates/report-outline.md` 输出 HTML 报告，结构固定：
- 第一部分：skill 产出（证据）— 原样呈现，标来源
- 第二部分：verdict 推理 — 证据怎么汇总、红队怎么打
- 第三部分：终审裁决 — 结论 + 翻案条件 + kill line

结论放最前面（顶部 strip），但不展开推理。

## 口径与诚实性

- 所有评分输入假设标 `【待核】`，集中列在产出包末尾。
- 竞品价格多为厂商自报，标注"未经独立审计"。
- 宏观比例注明来源与样本口径差异。
- 不替用户编造公司、部门、职务、书名、客户名。

## 依赖

- 软依赖（有则调用，无则用内置标准）：`one-person-company-plus`、`startup-idea-evaluator`、`business-model-expert`、`caizhitong-reverse-pricing-calc`、`competitor-research`、`market-research`
- 强依赖：本包 `references/`（内置了全部评分标准与红队规则，脱离外部 skill 也能跑）

## 文件清单

- `SKILL.md` — 主控
- `references/01-orchestration.md` — 各 skill 怎么调、传什么、产出什么格式
- `references/02-scoring-standards.md` — 五维评分/六引擎/档位的完整内置标准
- `references/03-credo.md` — 失败率先验、反共识、反贪婪
- `references/04-redteam.md` — 六类评委、句式、裁决规则
- `references/05-bcg-matrix.md` — 波士顿矩阵定位判据（象限定义/创业映射/判定规则/输出格式）
- `references/06-benchmark-library.md` — 行业基准值库（人民币定价/经营指标/业态权重）
- `references/07-failure-cases.md` — 失败案例库与死亡信号（四大死亡模式+智能体验尸+信号清单）
- `references/08-financial-formulas.md` — 财务算式库（营收/UE/租售比/保本/LTV-CAC/AI成本/压力测试）
- `references/09-interrogation-bank.md` — 追问题库（45问+20问+红队句式+前置验尸）
- `references/10-business-patterns.md` — 商业模式库（八大模式+108元素+互斥+五种收入）
- `references/11-pmf-signals.md` — PMF信号与阶段框架（三重信号+六大框架+保龄球道）
- `references/12-competitor-six-dim.md` — 竞品六维洞察法（五层识别+六维拆解+对比矩阵+切换动机+元认知自检）
- `references/13-kill-line-engine.md` — 失败率决策引擎（18月跑道+UE生死线+三情形压力测试+kill line写法+凭什么是那1%）
- `references/14-founder-psych-due-diligence.md` — 创始人心理尽调（兴奋度反贪婪+六大偏差+承诺升级+倦怠预警）
- `references/15-execution-checklist-24.md` — 执行24步清单（看清楚→验需求→落地+时间盒纪律）
- `references/16-investor-wisdom.md` — 投资人直觉与生存法则（单伟建/卫哲/杨镭/姚欣/刘二海言论研究+第一性原理+组合创新）
- `references/17-investor-survival-laws.md` — 七导师逆向生存法则（芒格/段永平/张磊/朱啸虎/江南春/傅盛/刘润，每人否决线+加分线+跨人对照表）
- `references/18-combinatorial-innovation.md` — 第一性原理与组合创新（四步拆解法+组合矩阵+十倍速转折点+单一要素最大化+案例库）
- `assets/INDEX.md` — 大型素材库总索引（45库/约8.7MB）
- `assets/<库名>/00-来源与口径卡.md` — 每库的来源、调用时机、失败率适配纪律
- `templates/output-pack.md` — 产出包落盘模板
- `templates/report-outline.md` — 三段式 HTML 报告骨架
- `scripts/verify_finance.py` — 纯 stdlib 财务双向验算脚本
