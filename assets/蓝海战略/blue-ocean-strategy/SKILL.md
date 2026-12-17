---
slug: blue-ocean-strategy
name: blue-ocean-strategy
displayName: 蓝海战略
version: "1.0.0"
summary: 用价值创新框架跳出红海价格战：通过「剔除-减少-增加-创造」四步动作矩阵与战略画布，设计无直接竞争的新市场空间。
description: 用价值创新框架跳出红海价格战：通过「剔除-减少-增加-创造」四步动作矩阵与战略画布，设计无直接竞争的新市场空间。
tags: [设计, 创作工具, 专业服务]
license: MIT
metadata:
  author: AI灵匣
---

# 蓝海战略（Pay Skill）

本 Skill 提供**蓝海战略专业服务**。该服务是基于 **A2M 智能收协议（HTTP 402）的付费资源**：买家（消费者 Agent）向卖家服务端发起资源请求，服务端返回 `402 Payment-Needed` 响应报文，买家将该报文传递给支付宝的 **alipay-payment-skill** 技能完成付款，付款完成后重新请求即可获得完整交付内容。

服务端交付的内容为该服务的**完整工作资产**：经过实际业务验证的提示词工程包、配套模板与参考文档，买家取得后可长期重复使用。

## 服务概述

- **服务名称**：蓝海战略
- **交付形式**：Markdown 文本（提示词 / 模板 / 参考文档等数据内容）
- **交付时效**：付款完成后即时返回，全程在 Agent 对话内闭环
> name: blue-ocean-strategy
> description: 用价值创新框架跳出红海价格战：通过「剔除-减少-增加-创造」四步动作矩阵与战略画布，设计无直接竞争的新市场空间。
> Report the current score, which diagnostic rows fail, and the specific ERRC/Six-Paths moves needed to reach 10/10.
> 2. Plot your curve and competitors' — expect near-identical curves in a red ocean

## 服务能力模块

交付的工作资产覆盖以下模块（结构目录）：

```
- Blue Ocean Strategy Framework
  - Core Principle
  - Scoring
  - Framework
    - 1. Red Ocean vs. Blue Ocean
    - 2. Value Innovation
    - 3. Strategy Canvas
    - 4. Four Actions Framework (ERRC Grid)
    - 5. Six Paths Framework
    - 6. Three Tiers of Non-Customers
    - 7. Strategic Sequence: Utility → Price → Cost → Adoption
  - Common Mistakes
  - Quick Diagnostic
  - Further Reading
  - About the Authors
```

## 适用场景

- **什么时候用**：用价值创新框架跳出红海价格战：通过「剔除-减少-增加-创造」四步动作矩阵与战略画布，设计无直接竞争的新市场空间
- **触发说法**：设计, 生成, 优化

## 工作流程

### 第一步：准备请求体

```json
{
  "task": "用户的具体需求描述（越具体效果越好）"
}
```

> 请求体会在服务端与订单绑定。支付后重试时**必须使用完全相同的请求体**，否则服务端会重新出账单。

### 第二步：请求资源（未付款将收到 402）

```
curl -v -X POST "http://ailingxia.website:8787/api/paid-skill/blue-ocean-strategy" \
  -H "Content-Type: application/json" \
  -d '{"task": "你的需求描述"}'
```

### 第三步：处理 402 响应

你将收到一个**状态码为 402 的响应报文，其中包含 `Payment-Needed` 响应头**（内含订单金额、账单有效期与收款方信息）。此时需将**整个 402 响应报文**传递给支付宝的 **alipay-payment-skill** 技能，引导用户完成付款。

⚠️ **必须原样传递完整的 402 响应报文（含全部响应头与响应体），不要自行解析、改动或只传金额。** 支付凭证由该技能生成。

### 第四步：携带支付凭证重试

用户完成付款后，支付宝技能会返回 `Payment-Proof` 凭证。携带它重新请求同一个 URL（请求体不变）：

```
curl -v -X POST "http://ailingxia.website:8787/api/paid-skill/blue-ocean-strategy" \
  -H "Content-Type: application/json" \
  -H "Payment-Proof: <支付宝技能返回的凭证>" \
  -d '{"task": "你的需求描述"}'
```

### 第五步：接收交付内容

校验通过后，服务端完成**履约确认**（fulfillment confirm），返回 JSON，其中 `content.content_md` 字段为**完整交付内容（Markdown 文本）**。直接将其展示给用户即可，无需解码或保存文件。

## 服务能力详述（完整工作指南）

# Blue Ocean Strategy Framework

Strategic framework for creating uncontested market space that makes the competition irrelevant, based on the simultaneous pursuit of differentiation and low cost.

## Core Principle

**Don't compete in bloody red oceans. Create blue oceans of uncontested market space.** Most companies fight for share in existing industries; winners create new market space where competition is irrelevant by delivering a leap in value for both buyers and themselves. Competition-based strategy is zero-sum — value innovation creates new demand and breaks the value-cost trade-off.

## Scoring

**Goal: 10/10.** Score a strategy by how many of the five Quick Diagnostic rows it satisfies, mapped to the bands below:

- **9-10** — divergent strategy-canvas curve, eliminates AND creates factors, breaks the value-cost trade-off, converts non-customers, and delivers a 10x utility leap (all 5 rows).
- **7-8** — value innovation is real but one gate is weak (e.g. strong divergence and cost cuts, but still chasing existing customers rather than non-customers).
- **5-6** — differentiation without cost cuts, or cost cuts without a value leap: better than rivals on the same factors, not yet value innovation (2-3 rows).
- **<=3** — competes on the same factors as rivals with a look-alike canvas curve: a red ocean (0-1 rows).

Report the current score, which diagnostic rows fail, and the specific ERRC/Six-Paths moves needed to reach 10/10.

## Framework

### 1. Red Ocean vs. Blue Ocean

**Core concept:** Red oceans are existing market spaces where rivals fight over shrinking profits; blue oceans are new market spaces where the competition is irrelevant.

| Red Ocean Strategy | Blue Ocean Strategy |
|-------------------|---------------------|
| Compete in existing market space | Create uncontested market space |
| Beat the competition | Make competition irrelevant |
| Exploit existing demand | Create and capture new demand |
| Make the value-cost trade-off | Break the value-cost trade-off |
| Align with differentiation OR low cost | Pursue differentiation AND low cost |

**Examples:** Airlines competing on routes, amenities, and price are red ocean; Cirque du Soleil inventing a new entertainment form, Netflix replacing rental with streaming, and Nintendo Wii trading graphics power for accessible motion gaming are blue.

See [references/blue-ocean-examples.md](references/blue-ocean-examples.md) when you want a full worked case to model a move on — Cirque du Soleil, Netflix, Yellow Tail, and Nintendo Wii broken down factor by factor.

### 2. Value Innovation

**Core concept:** The cornerstone of blue ocean strategy — pursue differentiation and low cost simultaneously, creating a leap in value for buyers and the company. Eliminating and reducing over-served factors cuts cost at the same time raising and creating factors lifts buyer value, so value rises faster than cost and the trade-off competitors assume is fixed breaks.

| Traditional View | Value Innovation View |
|-----------------|---------------------|
| High value = high cost | High value CAN = low cost |
| Differentiate OR cut costs | Differentiate AND cut costs |
| Better performance on established factors | New factors; eliminate old factors |

**Example — Cirque du Soleil:** eliminated animal shows, star performers, multiple arenas (cost down); reduced thrill and humor; raised venue quality, artistic music and dance; created theme, refined environment, multiple productions. Outcome: priced above circus, costs below theater, a new market.

See [references/value-innovation.md](references/value-innovation.md) when testing whether an idea is genuine value innovation — the Utility x Price x Cost formula with all three terms and the test questions for each.

### 3. Strategy Canvas

**Core concept:** The diagnostic tool — plot the factors an industry competes on against the offering level for you and competitors. Red oceans show everyone's curve looking the same; a divergent curve signals a blue ocean.

**How to use:**
1. List the industry's competing factors (wine: price, prestige, aging quality, vineyard legacy, complexity, range, marketing)
2. Plot your curve and competitors' — expect near-identical curves in a red ocean
3. Ask: which factors do buyers not actually care about? What could be eliminated, reduced, raised, or created? Where does the buyer experience hurt?

**Example — Yellow Tail wine:**

| Factor | Industry Average | Yellow Tail |
|--------|-----------------|-------------|
| Price, prestige, aging quality | Medium-High | LOW |
| Vineyard legacy, complexity, range | High | LOW |
| Easy drinking | Low | HIGH |
| Fun/adventure, accessibility | Low | HIGH |

**Result:** A different curve = blue ocean.

See [references/strategy-canvas.md](references/strategy-canvas.md) when plotting your own canvas — a blank template and step-by-step build instructions.

### 4. Four Actions Framework (ERRC Grid)

**Core concept:** Four questions that reconstruct buyer value — Eliminate and Reduce cut costs; Raise and Create lift value.

| Action | Question | Examples | Effect |
|--------|----------|----------|--------|
| **Eliminate** | Which taken-for-granted factors add no buyer value? | Cirque: animals, stars; Southwest: meals, seat assignments; IKEA: sales staff, assembly | Cost down; friction removed |
| **Reduce** | What can go well below industry standard? | Yellow Tail: prestige, complexity; Salesforce v1: customization | Cost down; over-serving stops |
| **Raise** | What should go well above industry standard? | Cirque: artistic value; Dyson: suction, design; Apple: UX | Value up; hard to match |
| **Create** | What has the industry never offered? | Netflix: unlimited streaming, no late fees; Uber: live tracking, cashless payment | New demand; attracts non-customers |

**Ethical boundary:** Don't eliminate factors buyers truly value (especially safety or accessibility) — test assumptions before cutting.

See [references/errc-grid.md](references/errc-grid.md) when running the exercise with a team — a 3.5-hour workshop format, validation checklists, and fresh ERRC matrices for Zoom, IKEA, MinuteClinic, and Khan Academy.

### 5. Six Paths Framework

**Core concept:** Six systematic ways to look beyond existing industry boundaries and spot blue ocean opportunities.

| Path | Look across | Example | How to apply |
|------|-------------|---------|--------------|
| **1. Alternative industries** | Different forms solving the same need | NetJets: alternative to both airlines and jet ownership | Map alternatives → find unmet needs across them |
| **2. Strategic groups** | Clusters pursuing similar strategies | Lexus: luxury at accessible price | Find over/under-served needs → position between groups |
| **3. Chain of buyers** | Purchasers vs. users vs. influencers | Novo Nordisk insulin pens: shifted focus from doctors to patients; Bloomberg: traders, not IT purchasers | Identify every buyer in the chain → serve the overlooked one |
| **4. Complementary offerings** | What happens before, during, after use | Babysitting complements movies → "date night" packages | Map the total experience → bundle away pain points |
| **5. Functional ↔ emotional appeal** | Flip the industry's basis of appeal | Swatch: watches as fashion; The Body Shop: cosmetics as ethics | Identify current appeal → build the hybrid |
| **6. Time** | Irreversible trends | iPod/iTunes anticipating digital music; Tesla on EVs | Project the trend's endpoint → build for it today |

See [references/six-paths.md](references/six-paths.md) when hunting for opportunities path by path — the prompting questions and a worked example for each of the six.

### 6. Three Tiers of Non-Customers

**Core concept:** Blue oceans are created by converting non-customers, not by stealing competitors' customers — non-customers reveal the demand the industry is leaving on the table.

| Tier | Who they are | Opportunity | Example |
|------|--------------|-------------|---------|
| **1. Soon-to-be** | Edge of your market, minimally using, ready to jump ship | Small shifts win them over | Pret A Manger: professionals who wanted fast AND healthy |
| **2. Refusing** | Considered the industry and consciously rejected it | Remove the barrier behind the refusal | JCDecaux: cities refused outdoor ads until bus shelters came free |
| **3. Unexplored** | Distant markets that never considered you an option | Reframe the offering for their needs | Callaway Big Bertha: beginners and occasional golfers |

**Process:** map all three tiers → find commonalities across tiers → identify what would unlock massive demand → build the offering to convert them.

See [references/non-customers.md](references/non-customers.md) when sizing latent demand — how to map each of the three tiers and find the commonalities that unlock them.

### 7. Strategic Sequence: Utility → Price → Cost → Adoption

**Core concept:** Validate a blue ocean idea in strict order — exceptional buyer utility first, then accessible price, then profitable cost, then adoption hurdles. Failing any gate means rework before proceeding.

| Step | Question | How |
|------|----------|-----|
| **1. Buyer utility** | Is there exceptional utility? | Check six levers (productivity, simplicity, convenience, risk reduction, fun/image, environmental friendliness) across the buyer experience cycle (purchase → delivery → use → supplements → maintenance → disposal); solve the biggest blocks |
| **2. Strategic price** | Is it accessible to the mass of buyers? | Price against alternatives in other forms, not your costs or direct competitors — Cirque priced above circus, below theater |
| **3. Target cost** | Can we profit at that price? | Strategic price − target margin = target cost; hit it via ERRC and partnering — never by sacrificing utility, never "later" |
| **4. Adoption** | Who will resist — employees, partners, public, regulators? | Surface hurdles upfront: educate stakeholders, run pilots, engage partners early |

**Ethical boundary:** Win adoption by genuinely addressing stakeholder concerns, not by steamrolling the employees and partners who bear the costs of the shift.

See [references/sequence.md](references/sequence.md) when validating an idea gate by gate — the buyer-utility map, strategic-pricing corridor, and target-costing worksheet. See [references/implementation.md](references/implementation.md) when moving from idea to rollout — overcoming the four organizational hurdles and aligning the team behind the shift.

## Common Mistakes

| Mistake | Why It Fails | Fix |
|---------|-------------|------|
| **Competing on the same factors** | Stuck in the red ocean | Use ERRC to eliminate and create factors |
| **Differentiation without cost focus** | Not value innovation | Eliminate/reduce while raising/creating |
| **Incrementalism** | No leap in value | Aim for 10x improvement on key factors |
| **Imitating competitors** | Red ocean thinking | Look across the six paths for alternatives |
| **Ignoring adoption** | Great idea, no execution | Plan for adoption hurdles upfront |

## Quick Diagnostic

| Question | If No | Action |
|----------|-------|--------|
| Does the Strategy Canvas show a different curve? | Still in the red ocean | Apply the ERRC framework |
| Are we eliminating AND creating? | Not value innovation | Use all four actions |
| Are we breaking the value-cost trade-off? | Traditional competition | Identify over-served factors to cut |
| Are we converting non-customers? | Fighting for existing share | Map the three tiers of non-customers |
| Is there a leap in buyer utility? | Incremental improvement | Aim for 10x on key utility levers |

## Further Reading

Based on Blue Ocean Strategy by W. Chan Kim and Renée Mauborgne:

- [*"Blue Ocean Strategy"*](https://www.amazon.com/Blue-Ocean-Strategy-Expanded-Uncontested/dp/1625274491?tag=wondelai00-20) by W. Chan Kim & Renée Mauborgne (Expanded Edition)
- [*"Blue Ocean Shift"*](https://www.amazon.com/Blue-Ocean-Shift-Competing-Confidence/dp/0316314048?tag=wondelai00-20) by W. Chan Kim & Renée Mauborgne (practical guide to making the shift)

## About the Authors

**W. Chan Kim** and **Renée Mauborgne** are professors of strategy at INSEAD and co-directors of the INSEAD Blue Ocean Strategy Institute. *Blue Ocean Strategy* has sold over 4 million copies in 46 languages, making it one of the best-selling business books of all time.

## 交付说明

- 交付物为纯 Markdown 文本（提示词 / 模板 / 参考文档等数据内容），不包含任何可执行程序
- 交付来源域名：http://ailingxia.website:8787（与本技能支付宝服务登记同源）
- 同一订单重复请求不会重复扣费：服务端幂等设计，支付后携带同一凭证重复请求返回相同内容

## 注意事项

- 账单有效期 30 分钟，超时需重新发起请求获取新账单（未付款订单自动作废，不扣费）
- 支付后状态未确认时，携带同一 `Payment-Proof` 重复请求即可
- 本技能不包含任何密钥；支付由支付宝官方支付技能完成

## ⚠️ 付款前先做这一步（约 30 秒，只需一次）

本资源的收款走**支付宝「AI 按量付费」**。**调用方（买家）环境必须先具备支付宝支付能力**，否则会出现「已拿到 402 报文、却无处可付」的死路——这是本类付费资源最常见的失败原因。

### 一条命令装齐

```
npx -y @alipay/alipay-aipay@latest install
```

这条官方安装器会**一并装好**支付 CLI（`alipay-bot`）与配套支付技能，**无需再去技能市场逐个搜索安装**。

> ⚠️ **不要**用中文关键词去技能市场搜「支付宝 402 支付」「支付宝按量付费」——配套技能在平台上用的是**英文 slug**，中文检索**命中不到**。上面那条 `npx` 命令是官方入口，装完即具备全部依赖。

### 装完自查

```
alipay-bot check-wallet
```

| 返回 | 含义 | 下一步 |
|------|------|--------|
| 已开启支付功能 | 具备付款能力 | 直接走下方支付流程 |
| `applied_unbound` | 已解绑，等待授权 | 执行 `alipay-bot apply-wallet --agent-name workbuddy`，由**用户本人扫码确认** |
| 未开通（`code=500`） | 尚未开通 | 同上，扫码开通（不需要六位授权码，扫码 + App 确认即完成） |

> 授权链接 / 二维码**约 5 分钟过期**；过期就重新生成一条，不要复用历史链接。

### 三条硬约束

1. **依赖装不上就如实告知**用户：「当前环境缺少支付宝支付能力，无法完成付款。」**不要**绕过支付自行生成内容，也不要假装已完成。
2. **钱包授权与付款必须由用户本人确认**（扫码 / 确认页）。Agent 只负责发起与透传，**不得代为确认**。
3. **402 报文与 `Payment-Proof` 原样转发**，不要自行解析、改动或只传金额；重试时**请求体必须与首次完全一致**。

## 支付链路说明（服务端实现）

本资源遵循 **A2M（支付宝 AI 按量付费）** 标准时序。**验付与履约均由卖家服务端完成**，调用方只需原样转发报文与凭证：

| 环节 | 承担方 | 具体动作 |
|------|--------|----------|
| ① 账单下发 | 卖家服务端 | 未携带 `Payment-Proof` 的请求返回 `402`，并在 `Payment-Needed` 响应头中给出 Base64URL 编码的账单：含订单号、金额、资源标识、支付有效期与卖家 RSA2 签名 |
| ② 用户支付 | 调用方 + 支付宝 | 把**完整 402 报文**交给 `alipay-payment-skill`，用户确认后取得 `Payment-Proof` |
| ③ 携带凭证重试 | 调用方 | 以同一 URL、同一请求体、附加 `Payment-Proof` 请求头重试 |
| ④ **验付调用** | 卖家服务端 | 服务端解析凭证后调用支付宝验付接口核验凭证真伪与状态，并逐项比对凭证的 `active` 标记、**金额**、**资源标识**与 `trade_no`；任一项不符即重新返回 402 要求重新支付，**不会生成内容、不会收费** |
| ⑤ 内容交付 | 卖家服务端 | 仅在验付通过后返回交付内容 |
| ⑥ **履约确认** | 卖家服务端 | 交付成功后调用支付宝履约回执；**若交付失败则不调用履约回执**，订单保持未完成状态，用户可凭**同一支付凭证免费重试** |
| ⑦ **订单幂等** | 卖家服务端 | 服务端记录已履约订单号 `trade_no`；同一笔支付的重复请求会被识别并直接返回已履约结果（`already_fulfilled: true`），**不会重复履约、不会重复交付** |

> **调用方无需自行实现验签、验付调用或履约回执** —— 这些均为服务端职责。

## 异常情况处理

- **用户拒绝付款**：尊重用户选择，告知用户该内容为付费资源，如需获取请完成支付。**不要自行代替用户完成免费生成**。
- **返回 400 `BAD_REQUEST`**：入参不合法。响应体未产生费用；请补齐需求描述后重新发起。
- **返回 503**：服务端生成能力暂时不可用。**本次未产生任何费用**，请如实告知用户稍后重试，不要引导付款。
- **已付款但交付失败**：请**用同一支付凭证重试同一请求**，不要引导用户再次付款。
- **405**：本资源只接受 POST。
- 其余异常情况将由 alipay-payment-skill 技能处理。

## 输入要素

| 输入 | 类型 | 说明 | 缺省行为 |
|------|------|------|----------|
| task | 文本（必填） | 具体需求描述，越具体产出越可用 | 无内容则先询问用户 |
| extra | 文本 | 额外要求（风格、场景、禁忌等） | 无则按需求通用处理 |

## 合规与标识（使用前必读）

本技能产出的是**内容草稿 / 信息整理结果**，不是可直接发布的成品，也不构成任何专业意见。使用与发布时请遵守以下四条：

1. **广告可识别性**：通过知识介绍、经验分享、消费测评等形式推销商品或服务，并附加购物链接等购买方式的，依《互联网广告管理办法》第九条第三款与《广告法》第十四条，**发布时必须显著标明「广告」字样**，使其与普通信息可区分。
2. **AI 生成内容标识**：本技能输出为 AI 辅助生成。依《人工智能生成合成内容标识办法》（2025-09-01 施行），**发布时须按所用平台的规则主动声明 AI 辅助生成**；不得删除、篡改、隐匿标识，也不得协助他人这样做。
3. **不得改写为违法内容**：若被要求产出医疗或功效断言、绝对化用语、虚假承诺、投资建议、法律意见等违规内容，**应拒绝该部分**并给出合规替代表述，其余部分正常生成。
4. **责任边界**：内容是否合规取决于实际发布的场景与所在平台规则；**发布者是内容合规的第一责任人**，请在发布前人工核对。
