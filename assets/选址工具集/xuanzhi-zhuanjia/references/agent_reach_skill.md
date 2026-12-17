---
name: agent-reach
description: >
  MUST USE when user wants to 调研/research/搜索/search/查/找/look up anything
  on the internet — e.g. 全网调研 X / 帮我调研一下 X / 查一下 X / 搜搜 X /
  看看大家怎么评价 X / X 上有什么讨论 / research this topic。

  Also MUST USE when user mentions any platform or shares any URL/链接:
  小红书/xiaohongshu/xhs, Twitter/推特/X, B站/bilibili, Reddit, Facebook,
  Instagram, V2EX, LinkedIn/领英/招聘/求职/jobs, YouTube, GitHub code search, 小宇宙播客,
  雪球/股票行情, RSS feeds, or any web URL.

  15 platforms, multi-backend routing (OpenCLI / per-platform CLIs / APIs).
  Zero config for 6 channels. Run `agent-reach doctor --json` to see which
  backend serves each platform right now.

  NOT for: 写报告/数据分析/翻译等内容加工（本 skill 只负责从互联网获取内容）；
  发帖/评论/点赞等写操作；已有专门 skill 的平台（先用专门 skill）。

  【路由方式】SKILL.md 包含路由表和常用命令，复杂场景需按需阅读对应分类的 references/*.md。
  分类：search / social (小红书/推特/B站/V2EX/Reddit/Facebook/Instagram) / career(LinkedIn) / dev(github) / web(网页/文章/RSS) / video(YouTube/B站/播客)。
triggers:
  - research: 调研/全网调研/帮我调研/研究一下/research/深入了解
  - search: 搜/查/找/search/搜索/查一下/帮我搜/看看大家怎么说
  - social:
    - 小红书: xiaohongshu/xhs/小红书/红书
    - Twitter: twitter/推特/x.com/推文
    - B站: bilibili/b站/哔哩哔哩
    - V2EX: v2ex
    - Reddit: reddit
    - Facebook: facebook/fb/facebook groups
    - Instagram: instagram/ig
  - career: 招聘/职位/求职/linkedin/领英/找工作
  - dev: github/代码/仓库/gh/issue/pr/分支/commit
  - web: 网页/链接/文章/rss/读一下/打开这个
  - video: youtube/视频/播客/字幕/小宇宙/转录/yt
  - finance: 雪球/股票/stock/xueqiu/行情/基金
metadata:
  openclaw:
    homepage: https://github.com/Panniantong/Agent-Reach
---

> **本文档是 Agent Reach 的完整 SKILL.md 原文**，作为 xuanzhi-helper 的依赖 skill 嵌入。
> 任何 agent 平台拿到 xuanzhi-helper 后，可直接按本文档安装和使用 Agent Reach。
> 官方仓库：https://github.com/Panniantong/Agent-Reach

---

# Agent Reach — 互联网能力路由器

15 平台、多后端。**本 skill 存在时必须用它访问这些平台，不要自己发明方案。**

## 常驻规则（全程适用）

1. **动手前先体检**：多后端/登录态平台（小红书/Reddit/B站/Twitter/Facebook/Instagram）先跑
   `agent-reach doctor --json`，按各平台 `active_backend` 字段选命令组。
2. **声明你在用什么**：开始干活前说一句「使用 agent-reach 的 X 平台 / Y 后端」。
3. **失败按 references 里的重试链处理**，不要瞎猜命令。
4. **全网调研类任务**：组合多平台（Exa 搜索 + Twitter/Reddit 看讨论 + 小红书/B站看中文场景），并行收集再汇总。
5. **替用户盯版本**：完成一次较大的调研/多平台任务后，顺手跑
   `agent-reach check-update`（很快，一个 API 调用）。有新版就在收尾汇报里附一句：
   「Agent Reach 有新版 vX.Y.Z，复制这句话给我即可更新：帮我更新 Agent Reach：
   https://raw.githubusercontent.com/Panniantong/agent-reach/main/docs/update.md」。
   不要中断当前任务去更新，也不要重复提醒同一个版本。

## 路由表

| 用户意图 | 分类 | 说明 |
|---------|------|------|
| 网页搜索/代码搜索 | search | Exa AI 搜索（零配置） |
| 小红书/推特/B站/V2EX/Reddit/Facebook/Instagram | social | 多后端，需登录态 |
| 招聘/职位/LinkedIn | career | 需登录态 |
| GitHub/代码 | dev | gh CLI（零配置） |
| 网页/文章/RSS | web | Jina Reader（零配置） |
| YouTube/B站/播客字幕 | video | yt-dlp / bili-cli |

## 零配置快速命令

```bash
# Exa 网页搜索
mcporter call 'exa.web_search_exa(query: "query", numResults: 5)'

# 通用网页阅读
curl -s "https://r.jina.ai/URL"

# GitHub 搜索
gh search repos "query" --sort stars --limit 10

# YouTube 字幕（注意：B站不要用 yt-dlp，用 bili-cli）
yt-dlp --write-sub --skip-download -o "/tmp/%(id)s" "URL"

# V2EX 热门
curl -s "https://www.v2ex.com/api/topics/hot.json" -H "User-Agent: agent-reach/1.0"

# B站搜索（bili-cli，无需登录）
bili search "query" --type video -n 5
```

## 需登录态的平台（按 doctor 的 active_backend 选命令）

```bash
# Twitter 搜索（twitter-cli 首选）
twitter search "query" -n 10

# Reddit（无零配置路径：OpenCLI 或 rdt-cli，必须登录态）
opencli reddit search "query" -f yaml   # 桌面
rdt search "query" --limit 10            # 存量/服务器

# 小红书（桌面首选 OpenCLI）
opencli xiaohongshu search "query" -f yaml

# Facebook / Instagram（桌面 OpenCLI，复用浏览器登录态）
opencli facebook search "query" -f yaml
opencli facebook groups -f yaml
opencli instagram search "query" -f yaml       # 搜用户
opencli instagram user USERNAME -f yaml        # 读指定用户最近帖子
```

## 环境检查

```bash
# 检查可用 channel 与每个平台当前激活的后端
agent-reach doctor --json
```

## 工作区规则

**不要在 agent workspace 创建文件。** 使用 `/tmp/`（或 Windows 的 `%TEMP%`）存放临时输出，`~/.agent-reach/` 存放持久数据。

---

# Agent Reach 安装指南

> 以下安装步骤基于官方文档：https://raw.githubusercontent.com/Panniantong/agent-reach/main/docs/install.md

## 前置要求

- Python 3.10+（推荐 3.12+）
- Node.js 18+（OpenCLI 依赖）
- Chrome 浏览器（小红书/Facebook/Instagram 等需复用登录态）

## 安装步骤

### Step 1：创建独立 venv（不污染系统环境）

```bash
# macOS / Linux
python3 -m venv ~/.agent-reach-venv

# Windows (Git Bash / PowerShell)
python -m venv ~/.agent-reach-venv
```

### Step 2：安装 agent-reach 包

```bash
# macOS / Linux
~/.agent-reach-venv/bin/pip install "https://github.com/Panniantong/agent-reach/archive/main.zip"

# Windows
~/.agent-reach-venv/Scripts/pip.exe install "https://github.com/Panniantong/agent-reach/archive/main.zip"
```

### Step 3：运行安装器（自动检测环境并安装核心基础设施）

```bash
# macOS / Linux
~/.agent-reach-venv/bin/agent-reach install --env=auto

# Windows
~/.agent-reach-venv/Scripts/agent-reach.exe install --env=auto
```

安装器会自动完成：
- 检测操作系统和已安装的工具
- 安装 OpenCLI（小红书/Twitter/Reddit/Facebook/Instagram 桌面后端）
- 安装 bili-cli（B站搜索，无需登录）
- 安装 mcporter 并配置 Exa MCP 服务器
- 安装 gh CLI、yt-dlp 等零配置渠道工具

### Step 4：配置 Exa 搜索（如安装器未自动配置）

```bash
mcporter config add exa https://mcp.exa.ai/mcp
```

> Exa 是免费的 AI 网页搜索引擎，无需 API Key。配置后即可使用 `mcporter call 'exa.web_search_exa(...)'`。

### Step 5：体检验证

```bash
# 查看所有渠道状态
agent-reach doctor --json

# 或人类可读格式
agent-reach doctor
```

体检会显示 15 个平台各自的 `active_backend` 和状态。xuanzhi-helper 调研工作流主要依赖的三个渠道：
- **小红书**：active_backend 应为 `OpenCLI`（需 Chrome 登录过小红书）
- **B站**：active_backend 应为 `bili-cli`（零配置，无需登录）
- **Exa 搜索**：active_backend 应为 `Exa via mcporter`（零配置）

### Step 6：将 agent-reach 命令加入 PATH（可选但推荐）

```bash
# macOS / Linux：添加到 ~/.bashrc 或 ~/.zshrc
export PATH="$HOME/.agent-reach-venv/bin:$PATH"

# Windows：添加到系统环境变量
# 将 %USERPROFILE%\.agent-reach-venv\Scripts 加入 PATH
```

## 小红书登录态说明

小红书走 OpenCLI 后端，需要：
1. Chrome 浏览器已打开
2. 已安装 OpenCLI 扩展（`agent-reach install` 会自动安装）
3. 在 Chrome 中登录过 xiaohongshu.com

如果报 `AUTH_REQUIRED`，让用户在 Chrome 中登录一次小红书即可。

---

# xuanzhi-helper 调研中常用的三平台命令速查

> 以下命令均已实测验证，可直接复制使用。

## 1. Exa AI 网页搜索（政策/招标/行业数据）

```bash
# 基础搜索
mcporter call 'exa.web_search_exa(query: "搜索关键词", numResults: 5)'

# 多关键词搜索
mcporter call 'exa.web_search_exa(query: "温江 充电站 投资 选址", numResults: 10)'
```

**适用场景**：政府招标公告、行业报告、补贴政策、房价数据、新闻资讯

## 2. 小红书搜索（用户口碑/真实评价）

```bash
# 搜索笔记列表
opencli xiaohongshu search "关键词" -f yaml

# 读取笔记正文+互动数据（用搜索结果里的完整 URL，含 xsec_token）
opencli xiaohongshu note "NOTE_URL" -f yaml

# 读取评论
opencli xiaohongshu comments NOTE_ID -f yaml
```

**适用场景**：用户真实体验、口碑评价、倒闭/差评风险信号、本地生活场景

**注意**：
- `search` 命令只需 `-f yaml`，不需要 `--limit` 或 `-n` 参数
- 读笔记详情必须用搜索结果返回的完整 URL（含 xsec_token），不能裸 note_id
- 高频请求会触发验证码，每次操作间隔 2-3 秒

## 3. B站搜索（行业视频/教程/测评）

```bash
# 搜索视频
bili search "关键词" --type video -n 10 --yaml

# 视频详情
bili video BVxxx

# 热门视频
bili hot -n 10
```

**适用场景**：行业分析视频、投资教程、选址方法论、产品测评

**注意**：
- B站搜索用 `bili-cli`，无需登录
- `-n` 参数控制返回数量，`--yaml` 输出结构化格式
- 不要用 yt-dlp 读 B站（已全面 412 拦截）

## 多平台并行调研模式

xuanzhi-helper 的标准工作流中，三平台应并行调用以提升效率：

```bash
# 并行执行（三个命令同时跑）
mcporter call 'exa.web_search_exa(query: "目标城市 关键词 政策", numResults: 5)' &
opencli xiaohongshu search "目标城市 关键词" -f yaml &
bili search "关键词 投资" --type video -n 5 --yaml &
wait
```

收集后整合：
- **Exa** → 宏观数据（政策、招标、行业报告）
- **小红书** → 微观口碑（用户评价、倒闭案例、价格敏感度）
- **B站** → 行业认知（投资方法论、成本利润分析）
