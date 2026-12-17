# Layer 2：深度验证（11步）

只有通过Layer 1（≥4绿灯）的idea才进入本流程。每轮几天到几周。

```
Step 1  — Idea Decomposition（想法拆解）
Step 2  — Riskiest Assumption Test（最危险假设测试）★
Step 3  — JTBD 分析
Step 4  — Assumption Map（假设地图）
Step 5  — VOC + Evidence Mining（证据挖掘）
Step 6  — Customer Discovery（Mom Test 用户访谈）
Step 7  — Trend Timing（趋势时机）
Step 8  — Competition + 反身性检验
Step 9  — Distribution Validation（分发验证）
Step 10 — Scorecard + 自嗨风险 + Kill Criteria
Step 11 — Decision Gate（决策门，见SKILL.md）
```

顺序有含义：**RAT必须排第2步，不是第9步。** 先找到"错了就全塌"的那个假设并设计实验，其余分析都围绕它展开。旧流程（分析师）：9步分析+2步实验→错；新流程（交易员）：2步分析+7步实验+2步决策→对。

---

## Step 1: Idea Decomposition

八个字段全部填写，任何一项写不具体即为红灯：

```
● 目标用户：（具体画像，不是"所有人"）
● 使用场景：（何时/何地/什么触发）
● 核心痛点：（用户原话或行为证据，不是你的归纳）
● 现有替代方案：（用户现在怎么解决）
● 核心承诺：（一句话产品价值）
● 付费对象：（谁出钱）
● 分发渠道：（第一批用户从哪来）
● 关键风险：（最可能失败的原因）
```

## Step 2: Riskiest Assumption Test ★

找出**"错了就全塌 × 最不确定"**的那个假设。两个维度取交集：致命性排序 × 不确定性排序。

**RAT设计模板**：

| 要素 | 内容 |
|------|------|
| 最危险假设 | 一句话 |
| 证伪标准 | 什么数据出现 = 假设不成立 |
| 实验设计 | 最小实验是什么 |
| 时间 | 多久出结果 |
| 成本 | 花多少钱/精力 |
| 成功阈值 | 什么数值算通过 |

**实验梯度（从轻到重，能用轻的绝不用重的）**：

1. 访谈测试 — 找5-10个目标用户深聊（读 mom-test.md）
2. Fake Door / Landing Page — 看点击/注册率（读 fake-door.md）
3. Waitlist — 收集邮箱
4. 预售 — 让人付定金
5. Concierge MVP — 手动帮用户完成服务
6. Wizard of Oz MVP — 用户以为在用产品，实际人在后台操作
7. 小范围 Demo

**原则：先测需求，不先做产品。**

## Step 3: JTBD 分析

```
当 [触发场景]
我想要 [完成的任务]
这样我可以 [得到的进步]
```

三个维度都要问：功能性任务 / 情感性任务 / 社会性任务。用户雇佣产品完成的任务常常不是产品说明书上写的那个。

## Step 4: Assumption Map

把idea的全部隐含假设列成清单，按 致命性×不确定性 排成四象限。右上角（致命+不确定）的假设排队进RAT，左下角的不花时间验证。

## Step 5: VOC + Evidence Mining

**搜索来源**：Reddit、X、Product Hunt、App Store评论、小红书/知乎/抖音/B站、竞品差评、Google Trends、行业报告、招聘需求、社群讨论。用可用的web搜索工具执行。

**案例研究铁律**：引用任何创业案例作证据，必须确认最终结局。媒体报道"裁员/迁址/收缩/融资困难"**不是结局**（见SKILL.md硬约束4与case-library.md中的Manus复盘）。

## Step 6: Customer Discovery

按 mom-test.md 执行。最少5个真实目标用户。零访谈直接给判决是无效判决。

## Step 7: Trend Timing

"为什么是现在"必须具体到可指认的事件：某项成本在何时降到什么水平、某个平台在何时开放了什么接口、某个法规在何时生效。"AI来了"不是答案。同时检查Too-Early（R18）：依赖的基础设施是否都已存在。

## Step 8: Competition + 反身性检验

**竞争四层扫描**：直接竞品 / 间接竞品 / 替代方案（用户的土办法）/ 最大竞品——**用户继续忍着不解决**。

**反身性检验**：如果我做了这个产品并开始获得用户，最大的平台/巨头会怎么做？
- 忽视我？→ 窗口存在
- 收购我？→ 可能是好的退出（但见R17 Acqui-hire陷阱）
- 自己做一个替代我？→ 最大风险，评估我方十倍差异

## Step 9: Distribution Validation

```
● 用户在哪里聚集？
● 他们用什么关键词搜索？
● 我能不能在7天内找到20个目标用户？
● 有没有天然渠道？
● SEO / App Store / 小红书 / Reddit / 冷邮件哪个可行？
● 获客成本预估多少？
● 是否有免费分发杠杆？
```

**找不到分发路径 → 即使产品对，也是错的**（SKILL.md硬约束6）。

## Step 10-11

用 `assets/scorecard-template.md` 打分 + 自嗨检测 + 设定Kill Criteria，然后按SKILL.md决策门与强制输出格式给判决。
