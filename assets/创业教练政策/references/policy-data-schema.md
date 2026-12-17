# 政策数据 Schema（v1.2 新增）

## 用途

为 v1.2 的"政策更新工作流"定义统一的数据格式。每条政策用 YAML 格式存储，便于：
- 跨城市、跨部门统一
- 校验数据完整性
- 自动合并 + 生成 changelog

## 字段定义

| 字段 | 类型 | 必填 | 说明 | 示例 |
|------|------|------|------|------|
| `policy_id` | string | 是 | 唯一标识，3-64 字符，小写字母数字连字符 | `sh-2026-09-yingchuang` |
| `title` | string | 是 | 政策名称 | `上海市青年就业创业专项` |
| `city` | string | 是 | 城市代码 | `sh` / `bj` / `sz` / `hz` / `suzhou` / `hf` / `wh` / `cd` / `other` |
| `level` | string | 是 | 政策级别 | `国家级` / `省级` / `市级` / `区级` |
| `department` | string | 是 | 发文单位 | `上海市人社局` |
| `publish_date` | string | 是 | 发文日期 YYYY-MM-DD | `2026-08-15` |
| `deadline` | string | 是 | 申报截止 YYYY-MM-DD 或 `rolling` | `2026-09-30` |
| `target` | list | 是 | 适用对象标签 | `[应届生, 毕业2年内, 上海户籍]` |
| `amount` | string | 是 | 金额 | `8000 元` / `30-50 万免息` / `以官方公告为准` |
| `amount_type` | string | 是 | 金额类型 | `一次性` / `按月` / `按年` / `免息贷款` / `贴息` |
| `url` | string | 是 | 官方公告 URL | `https://rsj.sh.gov.cn/xxx` |
| `tags` | list | 否 | 业务标签 | `[创业, 补贴, AI]` |
| `summary` | string | 否 | 一句话摘要 | `应届生首次创业可领 8000 元` |
| `status` | string | 否 | 状态 | `open` / `closing-soon` / `closed` |

## 校验规则

`scripts/update_policy_data.py` 会自动校验：

- 必填字段不能缺
- 类型必须匹配
- `policy_id` 格式：3-64 字符，只允许小写字母/数字/连字符，不能以连字符开头/结尾
- `city` 必须是已知城市代码
- `publish_date` / `deadline` 必须是 YYYY-MM-DD 或 `rolling`
- `deadline` 为 `rolling` 表示常年受理

## 使用流程

### 1. 创建新的政策数据文件

复制 `references/policy-data-template.yaml`，填入数据：

```bash
cp references/policy-data-template.yaml data/policy-2026-q3.yaml
vim data/policy-2026-q3.yaml
```

### 2. 校验

```bash
python scripts/update_policy_data.py validate data/policy-2026-q3.yaml
```

看到 `✓ 校验通过` 即 OK。

### 3. 合并到主数据文件

```bash
python scripts/update_policy_data.py merge data/*.yaml -o data/policy-master.yaml
```

### 4. 生成 changelog

```bash
python scripts/update_policy_data.py changelog \
  data/policy-2026-q2.yaml \
  data/policy-2026-q3.yaml \
  -o CHANGELOG.md
```

### 5. 集成到 Skill

把 `policy-master.yaml` 中的数据**人工整理**为 `references/policy-deadline.md` 的"政策时间窗"段（因为 LLM 读 Markdown 比读 YAML 友好）。

## 文件结构建议

```
data/
├── policy-2026-q3.yaml       # 本季度新增
├── policy-2026-q2.yaml       # 上季度数据
├── policy-archive-2025.yaml  # 历史归档
└── policy-master.yaml        # 合并后的主文件

references/
├── policy-data-schema.md     # 本文件
├── policy-data-template.yaml # 空模板
├── policy-sources.md         # 各城市官方源
└── policy-deadline.md        # 整合到 Skill 的呈现（LLM 友好）
```

## 与 references/policy-deadline.md 的关系

- `policy-data-schema.md` + `policy-data-template.yaml`：**机器可读**的标准化数据（校验、合并、changelog）
- `references/policy-deadline.md`：**人类/LLM 友好**的呈现（含输出模板、工作流）

数据流向：`YAML 数据源` → `人工整理` → `Markdown 呈现` → `LLM 调用`

## 限制说明

- 政策数据**不会**自动同步到 Skill，需要人工整理
- 建议每月发布一次政策更新包，附 changelog
- 严格按 schema 填写，否则校验不通过
- 数据仅供参考，具体以官方公告为准
