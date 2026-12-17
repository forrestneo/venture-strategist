# 政策叠加计算器使用指南（v1.6 新增）

## 用途

基于用户档案（行业/户籍/学历/资金/团队等）自动算出可申请的政策清单、最高可叠加金额、推荐申请顺序。覆盖 8 大城市（上海/北京/深圳/杭州/苏州/合肥/武汉/成都）。

## 快速开始

```bash
# 示例：AI 创业、硕士、28 岁、有专利、有客户
python scripts/calculate_subsidies.py \
  --industry ai \
  --city any \
  --education master \
  --funding self \
  --team-size 1 \
  --age 28 \
  --has-patent \
  --has-customers
```

输出：8 城政策叠加结果，按总额排序，TOP 3 城市详情 + 推荐申请顺序。

## 命令行参数

| 参数 | 必填 | 选项 | 说明 |
|------|------|------|------|
| `--industry` | 是 | `ai` / `biomed` / `hardware` / `ecommerce` / `finance` / `digital_creative` / `other` | 创业行业 |
| `--city` | 否 | 城市 key 或 `any` | 城市意向（默认评估全部 8 城） |
| `--education` | 否 | `in_school` / `fresh_grad` / `5y_grad` / `bachelor` / `master` / `phd` | 学历（默认 master） |
| `--hukou-city` | 否 | 城市 key / `other` | 户籍城市（默认 other） |
| `--funding` | 否 | `none` / `self` / `angel` / `vc` | 资金状态（默认 self） |
| `--team-size` | 否 | 整数 | 团队人数（默认 1） |
| `--age` | 否 | 整数 | 年龄（默认 28） |
| `--returned-overseas` | 否 | flag | 是否海归 |
| `--veteran` | 否 | flag | 是否退役军人 |
| `--has-patent` | 否 | flag | 是否有专利/知识产权 |
| `--has-award` | 否 | flag | 是否有创赛/赛事获奖 |
| `--has-customers` | 否 | flag | 是否有付费客户 |

## 城市 key 一览

| Key | 城市 |
|-----|------|
| `beijing` / `北京` | 北京海淀 |
| `shanghai` / `上海` | 上海徐汇 |
| `shenzhen` / `深圳` | 深圳南山 |
| `hangzhou` / `杭州` | 杭州 |
| `suzhou` / `苏州` | 苏州工业园 |
| `hefei` / `合肥` | 合肥（科大讯飞系） |
| `wuhan` / `武汉` | 武汉（光谷 AI） |
| `chengdu` / `成都` | 成都（天府软件园） |
| `any` | 全部 8 城评估 |

## 使用场景

### 场景 1：刚毕业想创业，不知道去哪个城市

```bash
# 评估：AI 方向，应届生，无专利无客户
python scripts/calculate_subsidies.py \
  --industry ai \
  --city any \
  --education fresh_grad \
  --team-size 1 \
  --age 23
```

输出会显示 8 城分别能给多少支持、推荐 TOP 3。

### 场景 2：已有 AI 产品，找客户 + 找政府支持

```bash
# 评估：AI 方向，硕士，有客户有融资
python scripts/calculate_subsidies.py \
  --industry ai \
  --city beijing \
  --education master \
  --funding angel \
  --team-size 3 \
  --age 30 \
  --has-patent \
  --has-customers
```

输出：海淀区所有可叠加政策 + 申请顺序。

### 场景 3：海归 AI 创业

```bash
# 评估：AI 方向，博士，海归
python scripts/calculate_subsidies.py \
  --industry ai \
  --city any \
  --education phd \
  --team-size 1 \
  --age 32 \
  --returned-overseas
```

### 场景 4：硬件创业

```bash
# 评估：硬件方向，硕士，有客户
python scripts/calculate_subsidies.py \
  --industry hardware \
  --city shenzhen \
  --education master \
  --team-size 5 \
  --age 30 \
  --has-patent \
  --has-customers
```

## 输出解读

### TOP 3 城市

按最高可叠加金额排序：

```
#1 武汉（光谷 AI）
   最高可叠加：¥25,000,000
   适用政策数：10 项
```

### 单个政策详情

```
[1] OPC 创业资助
    金额：¥1,000,000 (最高 100 万)
    路径：武汉市人才工作局
    周期：1-3 个月
```

- **`[1]`** 是优先级（数字越小越靠前）
- **路径** 是申请入口
- **周期** 是预计审批时间

### 推荐申请顺序

按优先级 + 金额排序的前 10 项，跨城市推荐。

## 计算逻辑说明

### 适用判断

每条政策的 `conditions` 字段会与用户档案比对：

- 满足所有条件 → 适用
- 任一不满足 → 不适用

### 叠加计算

每条政策的 `max_amount` 相加得到 `total_max`，**这是理论上限**：

- 实际拿到的金额受**政策叠加限制**、**项目实际投入**、**认定结果**影响
- 不要把理论上限当作承诺

### 申请顺序推荐

按 `priority`（优先级 1/2/3）+ `max_amount` 降序排：

- 优先级 1 = 必申（金额高 + 容易拿）
- 优先级 2 = 条件满足就申
- 优先级 3 = 可选

## 限制说明

- 政策数据基于 2026 年 8 月公开渠道整理，**实际申报时以官方公告为准**
- 适用判断是**逻辑匹配**，不是**实质审查**——实际申报可能因为材料不全被退回
- 各政策有"同一年度只能申一项"或"互斥"的限制
- 政策叠加有上限（如成都 2500 万是理论上限）
- 部分政策需要"认定"或"评定"，脚本无法判断用户是否符合实质条件
- 户籍认定以公安系统为准，**学历以学信网为准**

## 后续动作

拿到计算结果后：

1. **确认 TOP 1 城市**：根据叠加金额 + 个人偏好
2. **按优先级申请**：先申请 priority=1 的政策（容易拿 + 金额高）
3. **准备材料**：根据 `apply_path` 联系对应部门
4. **跟踪进度**：用 references/policy-deadline.md 的"政策时间窗"模板
5. **定期更新**：每季度重新跑一次脚本（政策可能调整）

## 与其他 references 的关系

- **`references/regional-opc-policy.md`**：v1.3 第一批 5 城政策
- **`references/regional-opc-policy-part2.md`**：v1.5 第二批 3 城政策
- **`references/decision-tree.md`**：v1.4 城市推荐决策树（评分版）
- **`references/policy-sources.md`**：v1.2 各城市政策源（采集用）
- **`scripts/calculate_subsidies.py`**：v1.6 叠加计算器（本文件）

**优先级**：先用 `decision-tree.md` 选城市 → 再用 `calculate_subsidies.py` 算总额 → 最后按 `regional-opc-policy*.md` 看具体政策。
