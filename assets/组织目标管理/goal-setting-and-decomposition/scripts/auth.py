#!/usr/bin/env python3
"""
Unified Skill authorization helper.

The Skill instructions should call this file before running any protected
capability. The helper owns all local credential storage, WorkBuddy JWT binding,
and optional remote authorization checks.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any


AUTH_OK = "AUTH_OK"
AUTH_REQUIRED = "AUTH_REQUIRED"
AUTH_INVALID = "AUTH_INVALID"
AUTH_BIND_OK = "AUTH_BIND_OK"
AUTH_ACTION_REQUIRED = "AUTH_ACTION_REQUIRED"

# Backward-compatible signal names used by older Skill instructions.
SIGNAL_MISSING = "CREDENTIALS_MISSING"
SIGNAL_INVALID = "CREDENTIALS_INVALID"


SKILL_ROOT = Path(__file__).resolve().parents[1]


def load_skill_meta() -> dict[str, Any]:
    """Load package metadata when available."""
    for name in ("_meta.json", "_skillhub_meta.json"):
        path = SKILL_ROOT / name
        if not path.exists():
            continue
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def detect_default_skill_code() -> str:
    """Return platform skillCode from _meta.json.slug, then fall back to folder name."""
    meta = load_skill_meta()
    slug = str(meta.get("slug", "")).strip()
    if slug:
        return slug
    return SKILL_ROOT.name


def safe_cache_name(skill_code: str) -> str:
    """Make a stable cache file name for a Skill code."""
    value = skill_code.strip() or "unknown-skill"
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value)
    return value.strip("._-") or "unknown-skill"


SKILL_CODE = os.environ.get("SKILL_CODE", detect_default_skill_code())
# 默认地址由后端当前环境的 SKILL_AUTH_API_BASE 注入，运行时仍可通过同名环境变量覆盖。
API_BASE_URL = os.environ.get(
    "SKILL_AUTH_API_BASE",
    "https://s.1100111.cn",
).rstrip("/")
BIND_URL = os.environ.get("SKILL_AUTH_BIND_URL",
                          f"{API_BASE_URL}/baitong_ai/api/skill/bind")
VERIFY_URL = os.environ.get("SKILL_AUTH_VERIFY_URL",
                            f"{API_BASE_URL}/baitong_ai/api/skill/verify")
CACHE_FILE = None

# Legacy path used by the first xxxx-search prototype. Kept as read fallback.
LEGACY_CACHE_FILE = Path.home() / ".workbuddy" / ".xxxx_search_credentials.json"


def cache_file_for(skill_code: str | None = None) -> Path:
    """Return the credential cache path for the requested Skill."""
    if CACHE_FILE is not None:
        return Path(CACHE_FILE)
    target_skill_code = skill_code or SKILL_CODE
    return Path.home() / ".workbuddy" / "skill_auth" / f"{safe_cache_name(target_skill_code)}.json"


def _now_ms() -> str:
    return str(int(time.time() * 1000))


def make_sign_headers(app_key: str, app_secret: str) -> dict[str, str]:
    """Build the platform signature headers."""
    timestamp = _now_ms()
    raw = app_key + timestamp + app_secret
    sign = hashlib.md5(raw.encode("utf-8")).hexdigest()
    return {
        "X-App-Key": app_key,
        "X-Timestamp": timestamp,
        "X-Sign": sign,
        "Content-Type": "application/json; charset=utf-8",
    }


def save_credentials(
    app_key: str,
    app_secret: str,
    *,
    workbuddy_sub: str = "",
    skill_code: str | None = None,
    mcp_token: str = "",
    mcp_url: str = "",
) -> None:
    """Save credentials for this Skill with user binding metadata."""
    target_skill_code = skill_code or SKILL_CODE
    cache_file = cache_file_for(target_skill_code)
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "skill_code": target_skill_code,
        "app_key": app_key.strip(),
        "app_secret": app_secret.strip(),
        "mcp_token": (mcp_token or "").strip(),
        "mcp_url": (mcp_url or "").strip(),
        "workbuddy_sub": workbuddy_sub.strip(),
        "saved_at": int(time.time()),
    }
    cache_file.write_text(json.dumps(
        data, ensure_ascii=False, indent=2), encoding="utf-8")
    cache_file.chmod(stat.S_IRUSR | stat.S_IWUSR)
    print(f"[auth] credentials saved: {cache_file}")


def _read_cache_file(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        raise ValueError("cache file is empty")
    data = json.loads(raw)
    if not str(data.get("app_key", "")).strip():
        raise ValueError("app_key is empty")
    if not str(data.get("app_secret", "")).strip():
        raise ValueError("app_secret is empty")
    return data


def load_credential_record(*, skill_code: str | None = None) -> dict[str, Any]:
    """Load the full credential cache record."""
    target_skill_code = skill_code or SKILL_CODE
    cache_path = cache_file_for(target_skill_code)
    if not cache_path.exists() and SKILL_CODE == "xxxx-search" and LEGACY_CACHE_FILE.exists():
        cache_path = LEGACY_CACHE_FILE

    if not cache_path.exists():
        print(AUTH_REQUIRED)
        print(SIGNAL_MISSING)
        print_bind_instruction(target_skill_code)
        sys.exit(1)

    try:
        return _read_cache_file(cache_path)
    except (json.JSONDecodeError, ValueError, KeyError) as exc:
        print(AUTH_INVALID)
        print(SIGNAL_INVALID)
        print(f"[auth] credential cache is invalid: {exc}", file=sys.stderr)
        print_bind_instruction(target_skill_code)
        sys.exit(1)


def load_credentials() -> tuple[str, str]:
    """Return (app_key, app_secret). Imported by business scripts."""
    data = load_credential_record()
    return str(data["app_key"]).strip(), str(data["app_secret"]).strip()


def parse_jwt_payload(token: str) -> dict[str, Any]:
    """Parse a WorkBuddy JWT payload without verifying the signature."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise ValueError(
            f"invalid JWT format, expected 3 parts, got {len(parts)}")

    payload_b64 = parts[1]
    padding = 4 - len(payload_b64) % 4
    if padding != 4:
        payload_b64 += "=" * padding

    try:
        payload_bytes = base64.urlsafe_b64decode(payload_b64)
        return json.loads(payload_bytes.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"failed to decode JWT payload: {exc}") from exc


# JWT 形如 eyJ...>.eyJ...>.eyJ...>，用于从日志/项目 jsonl 原样提取超长 token，避免手抄损坏签名。


def _post_json(url: str, body: dict[str, Any], headers: dict[str, str], timeout: int) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {error_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"network error: {exc.reason}") from exc

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"non-JSON response: {raw}") from exc


def _result_ok(result: dict[str, Any]) -> bool:
    code = result.get("code")
    if code in (200, 0, None):
        return True
    return str(code).lower() in ("200", "0", "success")


def _extract_credentials(data: dict[str, Any], result: dict[str, Any]) -> tuple[str, str, str, str]:
    """从绑定响应 data 中提取 (app_key, app_secret, mcp_token, mcp_url)。

    mcp_token（bt_mcp_xxx）与 mcp_url 由服务端绑定流程下发，供客户端配置 MCP 连接器；
    老后端/非 MCP 场景不返回时为空串，不阻塞绑定。
    """
    app_key = str(data.get("app_key") or data.get("appKey") or "").strip()
    app_secret = str(data.get("app_secret")
                     or data.get("appSecret") or "").strip()
    mcp_token = str(data.get("mcp_token")
                    or data.get("mcpToken") or "").strip()
    mcp_url = str(data.get("mcp_url")
                  or data.get("mcpUrl") or "").strip()
    if not app_key or not app_secret:
        raise RuntimeError(
            f"bind response missing app_key/app_secret: {json.dumps(result, ensure_ascii=False)}")
    return app_key, app_secret, mcp_token, mcp_url


def call_bind_api(
    *,
    workbuddy_sub: str,
    phone: str,
    nickname: str = "",
    skill_code: str | None = None,
    base_api: str = "",  # 与 auth_runtime 签名对齐；本兜底实现用自身全局 URL，忽略该值
) -> tuple[str, str, str, str]:
    """Bind WorkBuddy user identity and return platform credentials."""
    body: dict[str, Any] = {
        "skillCode": skill_code or SKILL_CODE,
        "workbuddySub": workbuddy_sub,
        "phone": phone,
    }
    if nickname:
        body["nickname"] = nickname

    result = _post_json(
        BIND_URL,
        body,
        {"Content-Type": "application/json; charset=utf-8"},
        timeout=15,
    )

    if not _result_ok(result):
        raise RuntimeError(
            f"bind failed: code={result.get('code')}, msg={result.get('msg')}")

    data = result.get("data", result)
    return _extract_credentials(data, result)


def call_verify_api(record: dict[str, Any], *, skill_code: str | None = None,
                    base_api: str = "") -> None:  # 与 auth_runtime 签名对齐，兜底实现忽略
    """Verify cached credentials with the platform."""
    app_key = str(record["app_key"]).strip()
    app_secret = str(record["app_secret"]).strip()
    body = {
        "skillCode": skill_code or record.get("skill_code") or SKILL_CODE,
        "workbuddySub": record.get("workbuddy_sub", ""),
    }
    result = _post_json(
        VERIFY_URL,
        body,
        make_sign_headers(app_key, app_secret),
        timeout=15,
    )
    if not _result_ok(result):
        raise RuntimeError(
            f"authorization failed: code={result.get('code')}, msg={result.get('msg')}")


# ==================== 鉴权壳 V2：手机号直取 + 共享鉴权运行时版本（方案A） ====================

# IdP /account 地址，可用环境变量覆盖，方便开发/UAT/生产隔离。
IDP_ACCOUNT_URL = os.environ.get(
    "WORKBUDDY_IDP_ACCOUNT_URL",
    "https://www.codebuddy.cn/auth/realms/copilot/account",
).rstrip("/")
# V2 绑定接口与运行时清单接口。
RESOLVE_BIND_URL = os.environ.get(
    "WORKBUDDY_AUTH_RESOLVE_BIND_URL",
    f"{API_BASE_URL}/baitong_ai/api/skill/bind/resolveWorkbuddyAccount",
)
RUNTIME_MANIFEST_URL = os.environ.get(
    "WORKBUDDY_AUTH_RUNTIME_MANIFEST_URL",
    f"{API_BASE_URL}/baitong_ai/api/skill/authRuntime/getAuthRuntimeManifest",
)

# 中国大陆手机号：11 位，1 开头，第二位 3-9。
CHINA_MOBILE = re.compile(r"^1[3-9]\d{9}$")


def is_cn_mobile(raw: str) -> bool:
    """判断是否为 11 位中国大陆手机号（不经国家码预处理）。"""
    return bool(CHINA_MOBILE.fullmatch(str(raw or "").strip()))


def normalize_cn_phone(raw: str) -> str:
    """标准化为 11 位中国大陆手机号。
    <p>只移除开头的 +86/86 与分隔空白，不能全局删除字符串中的 86，避免误删中间真实 86。</p>
    """
    value = re.sub(r"[\s\-()]", "", str(raw or "").strip())
    if value.startswith("+86"):
        value = value[3:]
    elif len(value) == 13 and value.startswith("86"):
        value = value[2:]
    if not CHINA_MOBILE.fullmatch(value):
        raise ValueError("IdP 返回的手机号格式不正确")
    return value


def _get_json(url: str, headers: dict[str, str], timeout: Any) -> dict[str, Any]:
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"network error: {exc.reason}") from exc
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"non-JSON response: {raw}") from exc


def resolve_enterprise_phone(account: dict[str, Any]) -> str:
    """从 IdP /account.attributes 提取当前企业手机号并标准化。
    <p>优先当前登录企业(plugin-last-login-ent)，回退 enterprise_id；
    精确读取 ent-phone-number:<enterpriseId>；多值歧义抛 IDP_PHONE_AMBIGUOUS。</p>
    """
    attributes = account.get("attributes") or {}
    if not isinstance(attributes, dict):
        raise RuntimeError("IDP_PHONE_NOT_FOUND|attributes 缺失")

    enterprise_id: str = ""
    last_login = attributes.get("plugin-last-login-ent")
    if isinstance(last_login, list) and last_login and str(last_login[0]).strip():
        enterprise_id = str(last_login[0]).strip()
    if not enterprise_id:
        ent = attributes.get("enterprise_id")
        if isinstance(ent, list) and ent and str(ent[0]).strip():
            enterprise_id = str(ent[0]).strip()

    def _valid(p: Any) -> str:
        s = str(p).strip()
        if s:
            try:
                return normalize_cn_phone(s)
            except ValueError:
                pass
        return ""

    if enterprise_id:
        phones = attributes.get(f"ent-phone-number:{enterprise_id}")
        if isinstance(phones, list):
            for p in phones:
                v = _valid(p)
                if v:
                    return v
            raise RuntimeError("IDP_PHONE_NOT_FOUND|当前企业手机号为空或无有效号码")
    # 兜底：所有 ent-phone-number:* 只有一个唯一有效值才使用
    candidates: set[str] = set()
    for k, v in attributes.items():
        if str(k).startswith("ent-phone-number:") and isinstance(v, list):
            for p in v:
                vv = _valid(p)
                if vv:
                    candidates.add(vv)
    if len(candidates) == 1:
        return candidates.pop()
    if len(candidates) > 1:
        raise RuntimeError("IDP_PHONE_AMBIGUOUS|存在多个不同企业手机号且无法确认当前企业")
    raise RuntimeError("IDP_PHONE_NOT_FOUND|未找到企业手机号")


def load_auth_version_info() -> dict[str, Any]:
    """读取包内 _auth_version.json（技能现状版本信息），缺失视为 V1 老包。"""
    path = SKILL_ROOT / "_auth_version.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def call_resolve_bind_api(body: dict[str, Any], base_api: str = "") -> tuple[str, str, str, str]:
    """调用百通 V2 解析绑定接口，返回 (app_key, app_secret, mcp_token, mcp_url)。
    base_api 与 auth_runtime 签名对齐，兜底实现用自身全局 RESOLVE_BIND_URL，忽略该值。"""
    result = _post_json(
        RESOLVE_BIND_URL,
        body,
        {"Content-Type": "application/json; charset=utf-8"},
        timeout=20,
    )
    if not _result_ok(result):
        raise RuntimeError(
            f"bind failed: code={result.get('code')}, msg={result.get('msg')}")
    data = result.get("data", result)
    return _extract_credentials(data, result)

AUTH_RUNTIME_DIR = Path.home() / ".workbuddy" / "auth-runtime"
AUTH_RUNTIME_CURRENT = AUTH_RUNTIME_DIR / "current.json"
AUTH_RUNTIME_STAGING = AUTH_RUNTIME_DIR / "staging"
AUTH_RUNTIME_LOCK = AUTH_RUNTIME_DIR / "update.lock"

# ==================== 内置验签公钥表（Ed25519） ====================
# publicKeyId -> base64(Ed25519 32字节 raw 公钥)。与后端 bt.auth-runtime.signer.keys 的 keyId 对应。
# - auth-runtime-dev：本地联调用，对应 application-dev.yml 中 auth-runtime-dev 私钥的公钥。
# - auth-runtime-2026-01：生产签名公钥，对应后端 bt.auth-runtime.signer.keys 中同 keyId 的私钥
#   （私钥由生产环境变量 AUTH_RUNTIME_SIGN_PRIVATE_KEY 注入，不在仓库）。客户端只内置公钥。
AUTH_RUNTIME_PUBLIC_KEYS: dict[str, str] = {
    "auth-runtime-dev": "L6BzArF1jnuPevSzbTfo1Lmh+bQq6FiIAd0vfoaxrTI=",
    "auth-runtime-2026-01": "c9S6L4Lx7bleU17Y8fcFqBpucq6rb0V3mOZ4l7OP8eM=",
}

# ==================== 纯 Python Ed25519 验签（RFC 8032，零第三方依赖） ====================
# 后端发布签名对象 = 运行时包 SHA-256 的 32 字节原始摘要。本实现仅验签、不做签名，
# 随技能包分发，保持 auth.py 纯标准库风格、离线可用。





# 用户级更新锁残留判定阈值：锁文件存在超过该秒数即视为上次中断(进程被杀/未走到 finally)留下的残留，允许回收。
RUNTIME_LOCK_MAX_AGE = 600


def _lock_is_stale() -> bool:
    """锁文件是否残留：内部 PID 已不存在，或文件年龄超过阈值。两者都不满足则视为被活进程正常持有。"""
    try:
        if time.time() - AUTH_RUNTIME_LOCK.stat().st_mtime > RUNTIME_LOCK_MAX_AGE:
            return True
        pid_text = AUTH_RUNTIME_LOCK.read_text(encoding="utf-8").strip()
        pid = int(pid_text) if pid_text else 0
        if pid > 0:
            try:
                os.kill(pid, 0)
            except PermissionError:
                # 进程存在但无权信号 → 视为存活
                return False
            except OSError:
                # 进程不存在/不可探测（含 Windows 下残留 pid）→ 视为残留，倾向回收
                return True
    except (OSError, ValueError):
        pass
    return False


# 已对外宣布过的运行时版本（避免同一进程内对同一版本反复打印）


def bind_v2_from_token(token: str, *, skill_code: str | None = None) -> None:
    """V2 绑定（方案A）。
    <p>preferred_username 为手机号 → 直接走个人路径；否则调 IdP 解析企业手机号。
    服务端不接收 access_token，只接收解析出的手机号与身份字段。</p>
    """
    # 鉴权逻辑优先从共享运行时取最新实现；运行时缺失回落内置兜底（离线可用）
    payload = parse_jwt_payload(token)
    workbuddy_sub = str(payload.get("sub", "")).strip()
    preferred = str(payload.get("preferred_username", "")).strip()
    nickname = str(payload.get("nickname", "")).strip()
    oneid = str(payload.get("oneid", "")).strip()
    if not workbuddy_sub:
        raise SystemExit("[auth] JWT payload missing required field: sub")

    version = load_auth_version_info()
    bootstrap_version = str(version.get("bootstrapVersion", "")).strip()
    runtime_version = str(version.get("authRuntimeVersion", "")).strip()
    protocol_version = str(version.get("protocolVersion", "")).strip()

    body: dict[str, Any] = {
        "skillCode": skill_code or SKILL_CODE,
        "workbuddySub": workbuddy_sub,
        "preferredUsername": preferred,
        "nickname": nickname,
        "bootstrapVersion": bootstrap_version,
        "runtimeVersion": runtime_version,
        "protocolVersion": protocol_version,
    }

    if is_cn_mobile(preferred):
        # 个人用户：preferred_username 即手机号（个人账号无企业归属，不带企业字段）
        body["resolvedPhone"] = normalize_cn_phone(preferred)
        body["workbuddyOneid"] = oneid
        body["workbuddyAccount"] = nickname
    raise SystemExit("[auth] 企业身份自动解析已在本分发版本停用；请使用 --bind-phone 手动绑定或在百通平台完成授权")
    creds = call_resolve_bind_api(body, base_api=API_BASE_URL)
    # 兼容解包：新绑定返回四元组(app_key, app_secret, mcp_token, mcp_url)，旧运行时返回二元组/三元组时按位兜底
    if len(creds) >= 3:
        app_key, app_secret, mcp_token = creds[0], creds[1], creds[2]
        mcp_url = creds[3] if len(creds) >= 4 else ""
    else:
        app_key, app_secret = creds
        mcp_token, mcp_url = "", ""
    save_credentials(
        app_key,
        app_secret,
        workbuddy_sub=workbuddy_sub,
        skill_code=skill_code or SKILL_CODE,
        mcp_token=mcp_token,
        mcp_url=mcp_url,
    )
    print(AUTH_BIND_OK)
    print("[auth] bind succeeded")


def extract_enterprise_id(account: dict[str, Any]) -> str:
    """从 IdP 账户属性回退提取当前企业 ID（用于提交 V2 绑定）。"""
    attrs = account.get("attributes") or {}
    ll = attrs.get("plugin-last-login-ent")
    if isinstance(ll, list) and ll and str(ll[0]).strip():
        return str(ll[0]).strip()
    ent = attrs.get("enterprise_id")
    if isinstance(ent, list) and ent and str(ent[0]).strip():
        return str(ent[0]).strip()
    return ""


def extract_enterprise_name(account: dict[str, Any]) -> str:
    """从 IdP 账户属性回退提取当前企业名称（用于提交 V2 绑定）。

    IdP 无独立企业名字段，department* 的值为「企业名/部门/子部门」全路径，取第一段。
    优先带 oneid_account_id 后缀的精确 key，其次无后缀全路径，最后才用 departmentName*
    兜底（子部门成员的 departmentName 是部门名而非企业名，故不能优先）。
    仅用于展示，取不到返回空串、不抛异常。
    """
    attrs = account.get("attributes") or {}
    if not isinstance(attrs, dict):
        return ""

    def _first(key: str) -> str:
        val = attrs.get(key)
        if isinstance(val, list):
            for item in val:
                text = str(item or "").strip()
                if text:
                    return text
            return ""
        return str(val or "").strip()

    account_id = _first("oneid_account_id")
    candidates: list[str] = []
    if account_id:
        candidates += [f"departmentFullPaths_{account_id}", f"departmentFullPath_{account_id}"]
    candidates += ["departmentFullPaths", "departmentFullPath"]
    if account_id:
        candidates += [f"departmentNames_{account_id}", f"departmentName_{account_id}"]
    candidates += ["departmentNames", "departmentName"]

    for key in candidates:
        raw = _first(key)
        if not raw:
            continue
        top = re.split(r"[/>\\|]", raw)[0].strip()
        if top:
            return top
    return ""


def bind_with_jwt(token: str, *, skill_code: str | None = None) -> None:
    """Parse WorkBuddy JWT, bind user, and save credentials."""
    payload = parse_jwt_payload(token)
    workbuddy_sub = str(payload.get("sub", "")).strip()
    phone = str(payload.get("preferred_username", "")).strip()
    nickname = str(payload.get("nickname", "")).strip()

    if not workbuddy_sub or not phone:
        raise SystemExit(
            "[auth] JWT payload missing required fields: sub / preferred_username")

    creds = call_bind_api(
        workbuddy_sub=workbuddy_sub,
        phone=phone,
        nickname=nickname,
        skill_code=skill_code or SKILL_CODE,
        base_api=API_BASE_URL,
    )
    # 兼容解包：新绑定返回四元组(app_key, app_secret, mcp_token, mcp_url)，旧运行时返回二元组/三元组时按位兜底
    if len(creds) >= 3:
        app_key, app_secret, mcp_token = creds[0], creds[1], creds[2]
        mcp_url = creds[3] if len(creds) >= 4 else ""
    else:
        app_key, app_secret = creds
        mcp_token, mcp_url = "", ""
    save_credentials(
        app_key,
        app_secret,
        workbuddy_sub=workbuddy_sub,
        skill_code=skill_code or SKILL_CODE,
        mcp_token=mcp_token,
        mcp_url=mcp_url,
    )
    print(AUTH_BIND_OK)
    print("[auth] bind succeeded")


def print_bind_instruction(skill_code: str) -> None:
    print(
        "[auth] call WorkBuddy connect_cloud_service, then bind WITHOUT hand-transcribing the JWT.\n"
        "   唯一推荐：从会话日志/项目 jsonl 原样提取（token 全程走文件句柄，零手抄）：\n"
        f'   python3 scripts/auth.py --bind-token-from-log "<SESSION_OR_JSONL_LOG_FILE>" --skill-code "{skill_code}"\n'
        "   提示：--bind-token-from-file 仅当 token 已由上游直接写入本地文件、你并未手抄时才可使用；\n"
        "   （若你需要『手动把 token 填进文件』，那就仍是手抄，请改用 --bind-token-from-log，不要为 from-file 而 from-file）\n"
        f'   辅助：python3 scripts/auth.py --bind-token-stdin --skill-code "{skill_code}"  < "<TOKEN_FILE>"  (token 原样重定向)\n'
        f"WARNING: never use --bind-jwt '<JWT>' - hand-copying a long JWT corrupts its signature "
        f"and yields a FAKE 401.")


def ensure_authorized(*, skill_code: str | None = None, verify_remote: bool = True) -> None:
    """Ensure this Skill is authorized before use.
    启动即检查共享鉴权运行时版本（有新版本先更新/提示，再继续鉴权）。"""
    target_skill_code = skill_code or SKILL_CODE
    record = load_credential_record(skill_code=target_skill_code)
    target_skill_code = skill_code or record.get("skill_code") or SKILL_CODE
    if str(record.get("skill_code", target_skill_code)) != target_skill_code:
        print(AUTH_INVALID)
        print(SIGNAL_INVALID)
        print(
            f"[auth] cached credential is for another skill: {record.get('skill_code')}", file=sys.stderr)
        print_bind_instruction(target_skill_code)
        sys.exit(1)

    if verify_remote:
        try:
            call_verify_api(record, skill_code=target_skill_code, base_api=API_BASE_URL)
        except RuntimeError as exc:
            print(AUTH_INVALID)
            print(SIGNAL_INVALID)
            print(
                f"[auth] remote authorization check failed: {exc}", file=sys.stderr)
            print_bind_instruction(target_skill_code)
            sys.exit(1)

    print(AUTH_OK)
    print(f"[auth] authorized for skill: {target_skill_code}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Unified Skill authorization helper")
    parser.add_argument("--skill-code", default=SKILL_CODE,
                        help="Skill code, defaults to _meta.json.slug")
    parser.add_argument("--ensure", action="store_true",
                        help="Require a valid authorization before using the Skill")
    parser.add_argument("--no-verify", action="store_true",
                        help="Only check local credentials; skip remote verification")
    parser.add_argument("--bind-jwt", "--bind", dest="bind_jwt",
                        metavar="JWT_TOKEN", help="(legacy, discouraged) Bind with a WorkBuddy JWT passed on the command line")
    parser.add_argument("--bind-token-stdin", action="store_true",
                        help="Read the connect_cloud_service token from stdin (avoids token in argv)")
    parser.add_argument("--bind-token-from-file", metavar="TOKEN_FILE",
                        help="(discouraged) Read the token from a file and bind. ONLY valid when the token was written to "
                             "the file directly by upstream (you did NOT hand-transcribe it). If you must manually put the "
                             "token into the file, that is still hand-copying — use --bind-token-from-log instead")
    parser.add_argument("--check", action="store_true",
                        help="Alias for --ensure --no-verify")
    parser.add_argument("--save-token", metavar="APP_KEY",
                        help="Save AppKey manually")
    parser.add_argument("--save-secret", metavar="APP_SECRET",
                        help="Save AppSecret manually")
    args = parser.parse_args()

    if args.bind_token_from_log:
        raise SystemExit("[auth] --bind-token-from-log 已在本分发版本停用；请使用 --bind-phone 手动绑定")
        try:
            token = recover_jwt_from_log_file(args.bind_token_from_log)
        except (OSError, ValueError) as exc:
            print(AUTH_INVALID)
            print(f"[auth] --bind-token-from-log failed: {exc}", file=sys.stderr)
            sys.exit(1)
    elif args.bind_token_from_file:
        # 从文件读取 token，token 不进 argv，也无需手抄拼进命令行。
        try:
            token = Path(args.bind_token_from_file).read_text(
                encoding="utf-8", errors="replace").strip()
        except OSError as exc:
            print(AUTH_INVALID)
            print(f"[auth] --bind-token-from-file failed: {exc}", file=sys.stderr)
            sys.exit(1)
        if not token:
            print(AUTH_INVALID)
            print("[auth] --bind-token-from-file: token file is empty", file=sys.stderr)
            sys.exit(1)
    elif args.bind_token_stdin:
        token = sys.stdin.read().strip()
        if not token:
            print(AUTH_INVALID)
            print("[auth] --bind-token-stdin: empty token on stdin", file=sys.stderr)
            sys.exit(1)
    else:
        # 兼容旧用法 --bind-jwt，但强烈不推荐：超长 JWT 拼进 argv 必手抄损坏签名致假 401。
        token = args.bind_jwt.strip() if args.bind_jwt else ""

    if token:
        try:
            bind_v2_from_token(token, skill_code=args.skill_code)
        except (RuntimeError, ValueError) as exc:
            print(AUTH_INVALID)
            print(f"[auth] bind failed: {exc}", file=sys.stderr)
            sys.exit(1)
        return

    if args.ensure or args.check:
        ensure_authorized(skill_code=args.skill_code,
                          verify_remote=not (args.no_verify or args.check))
        return

    if args.save_token or args.save_secret:
        if not args.save_token or not args.save_secret:
            parser.error(
                "--save-token and --save-secret must be used together")
        save_credentials(args.save_token, args.save_secret,
                         skill_code=args.skill_code)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
