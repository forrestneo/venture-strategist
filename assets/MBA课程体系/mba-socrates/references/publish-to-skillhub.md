# 发布 MBA 苏格拉底到 技能市场

> 技能市场 (技能市场.cn) 是腾讯系 AI Skills 社区。发布前需清理隐私、规范结构。

## 发布前检查清单

### 1️⃣ 隐私清理
| 检查项 | 示例敏感内容 | 处理方式 |
|--------|-------------|---------|
| 用户名/昵称 | "云哥"、"李世云专属偏好" | 删除或改为通用表述 |
| 本地绝对路径 | `~/.hermes/`、`/Users/lisy/`、`/root/.openclaw/` | 改为相对路径 |
| 内部迁移历史 | "原系统来自 OpenClaw 迁移" | 删除 |
| 内部 cron 配置 | 具体 cron 时间表、内部脚本路径 | 简化为通用说明 |

### 2️⃣ 文件结构
```
mba-socrates/
├── SKILL.md                  # 已去敏的主文件
├── socrates_engine.py        # 核心引擎
├── socrates_cli.py           # CLI 接口
├── scripts/
│   ├── mba_mark_done.py      # 进度标记（路径改为相对）
│   └── setup_db.py           # 首次使用建库脚本
├── references/               # 出题模式库
└── data/
    ├── seed.json              # 260道题数据（替代 .db）
    └── knowledge_base/       # 知识库
```

### ⚠️ 关键：不要包含 .db 文件
**技能市场 平台拒绝 .db 文件上传。** 发布包中必须排除 `.db` 文件，改用 JSON 数据文件：

| 操作 | 说明 |
|------|------|
| 导出为 JSON | `sqlite3 data/mba_question_bank.db ".mode json" "SELECT * FROM questions" > data/seed.json` |
| 添加建库脚本 | `scripts/setup_db.py` — 从 seed.json 创建 SQLite 数据库 |
| 引擎自动初始化 | 在 `socrates_engine.py` 的 `__init__` 中检测 `.db` 不存在时自动调用 `_init_from_seed()` |
| 完整封装 | data/ 目录下放 `seed.json` + `knowledge_base/`，不放 `.db` |

### 🌿 双版本工作流（重要）

本地开发用 `.db`，发布用 `seed.json`，两者互不干扰：

| 版本 | 数据文件 | 用途 |
|------|---------|------|
| **本地版** | `data/mba_question_bank.db` | 日常增删题目，直接通过 SQLite 操作 |
| **发布版** | `data/seed.json` | 发布到 技能市场 的基础数据，由本地 .db 导出生成 |

**新增题目后的发布流程：**
1. 本地往 `.db` 插题
2. 重新导出：`sqlite3 data/mba_question_bank.db ".mode json" "SELECT * FROM questions" > data/seed.json`
3. 打包 `mba-socrates/` 目录（排除 `.db`）→ 发布

自检命令：
```bash
# 确认发布包中没有 .db
find mba-socrates/ -name "*.db"  # 应该无输出

# 确认 seed.json 存在且是最新
ls -lh mba-socrates/data/seed.json

# 验证题数一致
sqlite3 data/mba_question_bank.db "SELECT COUNT(*) FROM questions"
python3 -c "import json; print(len(json.load(open('data/seed.json'))))"
```

### 3️⃣ 版本管理

发布包按版本号存入 `~/project/mba-socrates/` 目录：

```bash
~/project/mba-socrates/
├── v1.0.0.zip     # 发布版
├── v1.0.1.zip     # 修复bug后的新版
└── ...            # 后续版本
```

**打版流程：**
1. 从 `~/Desktop/mba-socrates.zip` 复制到 `~/project/mba-socrates/vX.Y.Z.zip`
2. 版本号建议语义化：修复bug→v1.0.x，加功能→v1.x.0，大改→vX.0.0
3. 每次发新版先确认旧版已存档

### 4️⃣ 修复引擎bug后的更新流程

如果本地引擎代码有 bug，修复后必须同步到发布包：

**步骤：**
1. 本地修好 `socrates_engine.py`（或其它引擎文件）
2. **语法校验**（必做）：
   ```bash
   python3 -c "import ast; ast.parse(open('socrates_engine.py').read()); print('✅ 语法正确')"
   ```
3. **功能验证**：
   ```bash
   python3 socrates_engine.py diagnose
   python3 socrates_engine.py stats
   ```
4. **如果修正了 DB 中的题目答案**，必须重新导出 seed.json：
   ```bash
   sqlite3 data/mba_question_bank.db ".mode json" "SELECT * FROM questions" > data/seed.json
   ```
5. **替换发布包的同名文件** + **重新打包** → **按版本号存档** → **上传 技能市场**

### ⚠️ Python缩进陷阱（多行SQL字符串）

`socrates_engine.py` 中有多处大段 SQL 写在 f-string 三引号内。多人编辑时容易引发**缩进不匹配**，表现为：

| 症状 | 常见原因 | 修复 |
|------|---------|------|
| `IndentationError: unindent does not match` | 某行少/多一个空格 | 检查该方法的整体缩进层级，对齐到最近的 4 空格倍数 |
| `unexpected indent` | 尾随空格或缩进层级突变 | 用 `ast.parse()` 定位行号，检查上下文的空格数 |

**规律：** 方法体内部缩进必须是 4 空格的倍数（8/12/16...）。三引号字符串的内容缩进不影响执行，但**三引号闭合 `'''` 和之后的代码行**必须与所在块的缩进层级一致。

### 5️⃣ 飞书传输注意事项
- 打包为 `.zip` 格式（`.tar.gz` 不在飞书 MEDIA 支持列表中）
- 文件放 `~/.hermes/cache/documents/`（安全根目录之一）
- 支持的 MEDIA 扩展名：png, jpg, gif, webp, mp4, mov, avi, pdf, zip, doc/docx, xls/xlsx, ppt/pptx, txt, csv 等

### 6️⃣ 技能市场 上传步骤

**方式一：CLI（推荐，适合频繁迭代）**

```bash
# 1. 安装 CLI（仅首次）
curl -fsSL https://技能市场.cn/install/install.sh | bash -s -- --cli-only
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

# 2. 登录（仅首次，Token 从 技能市场.cn → 设置 → API Token 获取）
技能市场 login --key skh_xxx --host https://api.技能市场.cn

# 3. 确保 SKILL.md frontmatter 含 技能市场 必填字段：
#    slug, displayName, version, summary, license

# 4. 准备发布目录 + 发布
mkdir -p /tmp/mba-socrates-vX.Y.Z
# ...复制文件到发布目录（排除 .db）...
cd /tmp && 技能市场 publish mba-socrates-vX.Y.Z
```

**CLI 常见错误：**
| 错误 | 原因 | 解决 |
|------|------|------|
| `slug 冲突: 版本 X.Y.Z 已存在` | 该版本号已发布过 | 升级版本号重试 |
| `command not found: 技能市场` | PATH 未生效 | `source ~/.zshrc` 或新开终端 |
| 安装脚本超时 | 网络慢 | 先 `curl -fsSL URL -o script.sh` 再 `bash script.sh --cli-only` |

**方式二：网页手动（适合一次性发布）**
1. 登录 技能市场.cn → 点「发布 Skill」
2. 复制 SKILL.md 内容到表单
3. 其他文件按目录结构上传
4. 平台自动三线安全审查（内容合规 + 漏洞扫描 + AI 安全）

### 7️⃣ 发布后监控

技能市场 提供公开 API 查询下载量等统计数据，详见 `references/技能市场-api.md`。

已配置每周五 9:00 自动检查（cron `316e46c39fbd`），脚本 `~/.hermes/scripts/check_mba_downloads.py`，变化时推送报告，无变化静默。
