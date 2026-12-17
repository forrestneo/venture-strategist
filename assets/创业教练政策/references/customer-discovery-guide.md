# 第一批 100 个客户 · API 自动发现指南（v1.1 新增）

## 适用场景

用户问"我想找一批客户名单"、"能不能给我列出 [行业] 在 [城市] 的公司"、"我要做 toB 销售，怎么高效找到目标客户"、"按规模筛客户"。

## API 选型对比

| Provider | 个人能用？ | 免费额度 | 单价 | 数据维度 | 推荐度 |
|----------|-----------|---------|------|---------|-------|
| **鲸海数据** | ✅ | 1000 次（新用户） | 0.05 元/次（量大 0.01 元） | 工商+司法+知产+招投标 | ⭐⭐⭐⭐⭐ |
| **天眼查** | ✅ | 试用 | 0.10-2 元/次 | 工商+司法+知产+关系 | ⭐⭐⭐ |
| **启信宝** | ✅ | 试用 | 0.015 元/次起 | 工商+股权穿透（12 层） | ⭐⭐⭐ |
| **企查查** | ❌ 仅企业实名 | 20 次（试用） | 1000 元/500 次 | 工商+招投标（强项） | ⭐⭐（企业用户） |

**个人开发者首选鲸海数据**——1000 次免费额度足够冷启动。

## API 申请路径

### 路径 1：鲸海数据（推荐个人）

1. 打开 https://www.kqdaas.com 注册账号
2. 实名认证（手机号 + 身份证）
3. 进入控制台 → 创建应用
4. 获得 AppID + ApiKey
5. 设置环境变量：
   ```bash
   export JINGHAI_APP_ID=your_app_id
   export JINGHAI_API_KEY=your_api_key
   ```
6. 享受 1000 次免费调用（足够做 10 批冷启动）

### 路径 2：天眼查（适合长期用）

1. 打开 https://open.tianyancha.com 注册
2. 个人实名 + 个人 VIP（360 元/年，可选）
3. 创建应用 → 获得 Token
4. 设置：
   ```bash
   export TIANYANCHA_TOKEN=your_token
   ```
5. 按接口计费（0.10-2 元/次）

### 路径 3：企查查（仅企业用户）

1. 打开 https://mapi.qcc.com 企业实名
2. 提交应用场景审核（需说明用途）
3. 获得 AppKey + SecretKey
4. 设置：
   ```bash
   export QICHACHA_APP_KEY=your_app_key
   export QICHACHA_SECRET_KEY=your_secret_key
   ```
5. 充值使用（1000 元/500 次起）

## 使用工作流

### 工作流 1：找第一批 100 个客户

```bash
# 1. 装依赖
pip install requests

# 2. 设置环境变量（任选一个 provider）
export JINGHAI_APP_ID=xxx
export JINGHAI_API_KEY=xxx

# 3. 跑脚本（按关键词找 20 家 AI 公司）
python scripts/build_customer_list.py \
  --provider jinghai \
  --keyword "人工智能" \
  --city "上海" \
  --min-staff 10 \
  --output customers-sh-ai.csv

# 4. 看输出
cat customers-sh-ai.csv
```

### 工作流 2：分行业 + 分城市批量找

```bash
# 找上海 toB SaaS 公司
python scripts/build_customer_list.py \
  --keyword "SaaS" \
  --city "上海" \
  --min-capital 100 \
  --min-staff 20 \
  --output sh-saas.csv

# 找北京 AI 大模型公司
python scripts/build_customer_list.py \
  --keyword "大模型" \
  --city "北京" \
  --min-capital 500 \
  --output bj-llm.csv

# 找杭州电商代运营
python scripts/build_customer_list.py \
  --keyword "电商代运营" \
  --city "杭州" \
  --output hz-ecom.csv
```

### 工作流 3：过滤优质客户

```bash
# 只保留：注册资本 ≥ 500 万 + 参保 ≥ 50 人 + 在营
python scripts/build_customer_list.py \
  --keyword "智能制造" \
  --city "苏州" \
  --min-capital 500 \
  --min-staff 50 \
  --industry "智能制造,装备,工业" \
  --output sz-quality-leads.csv
```

## 输出 CSV 字段说明

| 字段 | 含义 | 用途 |
|------|------|------|
| name | 公司名 | 触达用 |
| credit_code | 统一社会信用代码 | 二级核查 |
| legal_person | 法定代表人 | 找关键人 |
| registered_capital | 注册资本 | 规模判断 |
| address | 注册地址 | 线下拜访 |
| industry | 行业 | 画像 |
| status | 经营状态 | 过滤注销 |
| establish_time | 成立时间 | 早期/成熟期判断 |
| social_security_num | 参保人数 | 真实规模 |

## 成本估算

### 个人开发者 1 年成本（用鲸海数据）

| 场景 | 调用次数 | 成本 |
|------|---------|------|
| 冷启动 10 批 | 200 次 | ¥0（用免费额度） |
| 每月找客户 5 次 | 60 次/月 | ¥3/月 |
| 深度客户调研 10 次/月 | 100 次/月 | ¥5/月 |
| **1 年总计** | ~1700 次 | **¥96-100** |

### 企业团队 1 年成本（用企查查）

| 场景 | 调用次数 | 成本 |
|------|---------|------|
| 月均 5000 次 | 6 万次/年 | ¥120,000（套餐价） |
| 月均 1000 次 | 1.2 万次/年 | ¥24,000（套餐价） |

## 后续动作

拿到 CSV 名单后，按以下顺序触达：

1. **第 1-30 天**：从名单里挑 30 家，1v1 发邮件/微信（参考 references/first-100-customers.md 的触达话术）
2. **第 31-60 天**：让前 30 家里 5-10 个帮你转介绍（名单 +50 家）
3. **第 61-90 天**：用筛选条件再跑一次脚本，扩展到 100 家

## 替代方案（无 API 时）

如果暂时无法申请 API，可以用以下免费方式：

1. **企查查/天眼查 网页版**手动搜索（每天限 5-10 次免费查看）
2. **天眼查小程序**导出（每天限 10 条）
3. **国家企业信用信息公示系统**（gsxt.gov.cn）免费查工商基础信息
4. **企查查行业报告**（部分免费）
5. **垂直行业网站**（如 36 氪、IT 桔子、亿邦动力）免费看公司列表

## 限制说明

- API 返回的是"工商注册数据"，**不代表目标客户**。需要人工判断"是否真的是潜在客户"
- 个人 API 调用受限于免费额度，建议先验证脚本能跑通，再大批量调用
- 联系人/电话/邮箱等深度信息通常需要额外接口或更高权限
- 本脚本不存储用户数据，每次调用都需要重新跑
- 批量抓取数据时需遵守各 provider 的 robots.txt 和 ToS
