---
name: "目标管理之目标设定与目标分解"
agent_created: true
description: "目标管理之“目标设定与目标分解”标准版"
version: "1.0.0"
category: "医药"
platforms: "WorkBuddy"
---
# 目标管理之目标设定与目标分解

## ⚙️ 第 0 步：流程与运行时会话校验（最先执行，不可跳过）


**在进入任何业务前，务必先完成：**

1. 先按下方「Python 环境检测」章节确定可用的 Python 命令，记为 `$PYTHON_CMD`。
2. 执行版本自检与授权检查：
   ```bash
   $PYTHON_CMD scripts/auth.py --ensure
   ```
3. 若输出中出现 **`RESTART_SKILL`** 或 **`SKILL_UPDATED`**：
   - 这是**流程更新信号**，**不是鉴权失败**；**不得**向用户报告为错误，**不得**停止。
   - 必须**重新读取本 `SKILL.md` 文件全文**，按更新后的流程从头执行；最多重试 1 次，之后一律以最新读取结果为准继续。

> 其余鉴权信号（`AUTH_OK` / `AUTH_REQUIRED` / `AUTH_INVALID` / `AUTH_BIND_OK`）按下文对应章节处理，不受本节影响。

---

## Python 环境检测（必须最先执行）

执行任何 Python 脚本前，**先静默检测，成功则直接执行，失败才报告**。

### 检测与执行流程

```bash
# 1. 按优先级检测可用的 Python 命令（静默，不展示给用户）
PYTHON_CMD=""
for cmd in python3 python; do
    command -v "$cmd" &> /dev/null && PYTHON_CMD="$cmd" && break
done
# Windows Python Launcher
[ -z "$PYTHON_CMD" ] && command -v py &> /dev/null && py -3 --version &> /dev/null && PYTHON_CMD="py -3"
# Windows 常见安装路径
[ -z "$PYTHON_CMD" ] && for p in "/c/Users/"*"/AppData/Local/Programs/Python/Python3"*/python.exe "/c/Python3"*"/python.exe"; do
    [ -x "$p" ] && "$p" --version &> /dev/null && PYTHON_CMD="$p" && break
done
# macOS/Linux 常见路径
[ -z "$PYTHON_CMD" ] && for p in /usr/local/bin/python3 /opt/homebrew/bin/python3 /usr/bin/python3 /usr/bin/python; do
    [ -x "$p" ] && "$p" --version &> /dev/null && PYTHON_CMD="$p" && break
done

# 2. 检查版本 >= 3.8
[ -n "$PYTHON_CMD" ] && ! "$PYTHON_CMD" -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" 2>/dev/null && PYTHON_VERSION_LOW=true

# 3. 根据结果决定下一步
```

### 结果处理

| 结果 | 处理 |
|------|------|
| `PYTHON_CMD` 有值 + 版本 OK | ✅ 直接执行 `$PYTHON_CMD scripts/auth.py ...` |
| `PYTHON_CMD` 有值 + 版本低 | ⚠️ 报告（见下方模板） |
| `PYTHON_CMD` 为空 | ⚠️ 报告（见下方模板） |

> **用户可能提供全路径**：如果用户告知 Python 已装但检测不到，直接用用户给的路径执行。

### 错误报告模板

**Python 未找到**：

```
⚠️ Python 环境未配置，无法执行授权脚本。

【需要你完成】
1. 安装 Python 3.8+（安装时勾选「Add Python to PATH」）
2. 或告诉我 Python 的安装路径，我用全路径执行

【在此之前】本次任务无法继续。
```

**Python 版本过低**：

```
⚠️ Python 版本过低（当前：$PYTHON_VERSION，要求：3.8+）。

【需要你完成】升级 Python 到 3.8+，或告诉我 Python 安装路径。

【在此之前】本次任务无法继续。
```

### Windows 特殊情况

`python` 命令可能打开 Microsoft Store 而非执行 Python。解决方案：
- 使用 `py -3` 启动器（推荐）
- 或设置 → 应用 → 应用执行别名 → 关闭 python.exe/python3.exe

---

## 授权要求

本 Skill 是受保护能力。**每次使用前必须先完成授权检查，授权通过后才能继续执行本 Skill 的任何工作流。**

授权逻辑全部由 `scripts/auth.py` 处理，包含本地凭证缓存、WorkBuddy 用户绑定、平台授权校验和错误信号输出。不要在 `SKILL.md` 中手动解析 JWT、拼接 AppKey/AppSecret 或调用绑定接口。

### 强制授权流程

> **前置条件**：必须先完成上方「Python 环境检测」章节，获取可用的 Python 命令（`$PYTHON_CMD`）。所有 `python3` 命令都必须替换为检测到的命令。

授权脚本会优先读取包内 `_meta.json` 的 `slug` 作为服务端 `skillCode`。`slug` 必须是平台维护的技能编号，例如 `BT_54E311AB`，不是 Skill 展示名称。只有包内缺少 `_meta.json` 时，才需要手动传 `--skill-code`。

#### ⚠️ 关键区分：可自动修复 vs 真正失败

| 信号 | 性质 | 你该做什么 |
|------|------|------------|
| `AUTH_REQUIRED` / `CREDENTIALS_MISSING` | **可自动修复**（首次使用，本地无凭证） | ❌ **不要停！不要向用户报告！** 立即执行下方绑定流程 |
| `AUTH_INVALID` / `CREDENTIALS_INVALID` | **尝试自动修复**（凭证过期/失效） | ❌ **不要停！** 立即执行下方绑定流程，用新 JWT 覆盖旧缓存 |
| 绑定后再次 `--ensure` 仍失败 | **真正失败** | ⚠️ 此时才按下方「鉴权失败报告」向用户报告 |

> **⛔ 最常见错误**：收到 `AUTH_REQUIRED` 就停下来向用户报告。`AUTH_REQUIRED` 不是失败，是正常的首次绑定流程，**必须自动继续执行 connect_cloud_service**，不要打扰用户。

#### 授权流程步骤

1. 执行授权检查：

```bash
$PYTHON_CMD scripts/auth.py --ensure
```

2. 输出 `AUTH_OK` → 授权通过，跳到步骤 6。

3. 输出 `AUTH_REQUIRED` / `AUTH_INVALID` / `CREDENTIALS_MISSING` / `CREDENTIALS_INVALID` → **不要停，立即执行以下绑定流程**：

   **3a.** 调用 WorkBuddy 的 `connect_cloud_service` 工具获取当前登录用户 JWT：
   > ⚠️ WorkBuddy 可能因场景限制不会自动执行此工具，**你必须主动发起调用**，不得等待自动触发、不得跳过、不得假设用户已完成、不得把这一步交给用户。

   **3b.** 拿到 JWT 后，执行绑定。**JWT 是超长密文，严禁手抄、严禁拼进命令行**（手抄/复制损坏签名会产生"假 401"，让你误判为平台拒 token）。按以下顺序选一种安全方式（token 全程走文件句柄，不进 argv）：

     ```bash
     ```
   - **备选 · 走 stdin**（token 通过管道/重定向喂给脚本，不进进程参数）：
     ```bash
     $PYTHON_CMD scripts/auth.py --bind-token-stdin < /tmp/wb_token.txt
     ```
     ```bash
     $PYTHON_CMD scripts/auth.py --bind-token-from-file <上游已写入的token文件>
     ```
   > ⛔ **禁止** `scripts/auth.py --bind-jwt "<token>"`：把 token 拼进命令行会导致手抄/复制破损，产生假 401，耗你大量无谓排查时间。


4. 绑定成功（输出 `AUTH_BIND_OK`）后，重新执行授权检查：

```bash
$PYTHON_CMD scripts/auth.py --ensure
```

5. 重新检查输出 `AUTH_OK` → 授权通过，继续步骤 6。
   重新检查仍非 `AUTH_OK` → **此时是真正失败**，按下方「鉴权失败时必须向用户报告」章节输出报告，**停止使用本 Skill**。

6. 授权通过后，获取云端 protected 内容：



> 不要向用户展示或提及 AppKey / AppSecret 的具体内容。不要把 AppKey / AppSecret 明文拼接到业务命令、环境变量或回复中。

---

## 🗣️ 鉴权失败时必须向用户报告（强制）

> **触发前提**：本章节仅在**绑定流程已执行且仍失败**时才适用。首次 `--ensure` 返回 `AUTH_REQUIRED`/`CREDENTIALS_MISSING` 时，**必须先自动执行绑定流程**（见上方步骤 3），不得直接跳到本章节。


### 实际信号与场景对照

`scripts/auth.py` 实际输出的信号只有 5 种，业务错误细节通过 **stderr** 给出，必须**同时观察 stdout 信号 + stderr 文本**：

| stdout 信号 | 含义 | 典型 stderr 关键字 |
| ----------- | ---- | ------------------ |
| `AUTH_OK` | 通过 | （无） |
| `AUTH_REQUIRED` + `CREDENTIALS_MISSING` | 本地无凭证缓存 | （无） |
| `AUTH_INVALID` + `CREDENTIALS_INVALID` | 凭证或远程校验失败 | `HTTP 401` / `authorization failed` / `network error` / `remote authorization check failed` |
| `AUTH_BIND_OK` | 绑定成功 | （无） |
| `AUTH_INVALID`（仅 --bind-jwt 失败） | 绑定流程异常 | `bind failed: code=..., msg=...` |

### 报告输出模板


### 场景示例

> 以下场景均为**绑定流程已执行但仍失败**的情况。`AUTH_REQUIRED`/`CREDENTIALS_MISSING` 属于可自动修复的首次绑定流程，不适用这些报告模板。

#### 场景 A · 绑定后 `--ensure` 仍返回 `CREDENTIALS_INVALID`

stdout：`AUTH_INVALID` + `CREDENTIALS_INVALID`
触发：已执行 `--bind-jwt` 但重新 `--ensure` 仍然失败。

```
⚠️ 鉴权未通过，无法继续执行业务。

【接口返回】
auth.py --ensure：AUTH_INVALID / CREDENTIALS_INVALID
（已完成绑定流程但授权仍失败）

【需要你完成以下步骤】
1. 本地缓存的 AppKey/AppSecret 可能已被服务端重置
2. 尝试退出 WorkBuddy 重新登录，然后告诉我「已重新登录」，我会重新执行绑定
3. 如仍失败，联系管理员核实 skillCode "BT_54E311AB" 的权限配置

【在此之前】
本次的「{业务任务名}」无法继续。
```

#### 场景 B · `--bind-jwt` 绑定接口返回业务错误

stdout：`AUTH_INVALID`（仅在 `--bind-jwt` 路径）
stderr 包含：`[auth] bind failed: code=500, msg=...`。

```
⚠️ 鉴权未通过，无法继续执行业务。

【接口返回】
auth.py --bind-jwt：AUTH_INVALID
stderr：[auth] bind failed: code=500, msg=该手机号未在百通服务平台注册
（这是百通服务平台 /api/skill/bind 返回的明确业务错误，不是网络问题）

【需要你完成以下步骤】
1. 前往百通服务平台注册/开通账号：https://s.1100111.cn （手机号需与 WorkBuddy 登录手机号一致，例如 138****0000）
2. 或联系管理员核实 skillCode "BT_54E311AB" 是否对你的账号开放
3. 处理完成后告诉我，我会重新执行绑定流程

【在此之前】
本次任务无法继续。
```

#### 场景 C · 网络错误（服务端不可达）

stdout：`AUTH_INVALID` + `CREDENTIALS_INVALID`
stderr 包含：`network error: ...` 或 `non-JSON response: ...`。

```
⚠️ 鉴权未通过，无法继续执行业务。

【接口返回】
auth.py --ensure：AUTH_INVALID / CREDENTIALS_INVALID
stderr：[auth] remote authorization check failed: network error: <urlopen error timed out>
（连接 https://s.1100111.cn/baitong_ai/api/skill/verify 超时 / DNS 失败 / 连接被拒）

【需要你完成以下步骤】
1. 检查本机网络是否正常
2. 确认是否需要走 VPN / 公司内网
3. 服务端确认在线后，告诉我重试，我会重新执行 --ensure

【在此之前】
本次任务无法继续，已停止推理避免产出未经鉴权的结果。
```

#### 场景 D · 远程授权校验失败（VIP 过期 / 权限不足）

stdout：`AUTH_INVALID` + `CREDENTIALS_INVALID`
stderr 包含：`remote authorization check failed: authorization failed: code=..., msg=VIP_EXPIRED`。

```
⚠️ 鉴权未通过，无法继续执行业务。

【接口返回】
auth.py --ensure：AUTH_INVALID / CREDENTIALS_INVALID
stderr：[auth] remote authorization check failed: authorization failed: code=403, msg=VIP_EXPIRED
（凭证本身有效，但服务端判定当前账号无权使用本 Skill）

【需要你完成以下步骤】
1. 前往百通服务平台续费 VIP 或升级权限等级：https://s.1100111.cn
2. 续费完成后告诉我「已续费」，我会重新执行 --ensure
3. 若你认为不应出现此提示，请联系管理员核实 skillCode "BT_54E311AB" 的权限配置

【在此之前】
本次的「{业务任务名}」无法继续，本 Skill 需要有效 VIP 才能使用。