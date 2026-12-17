#!/usr/bin/env python3
"""按次付费编排脚本（支付宝 AI 按量付费 / HTTP 402 协议）

本脚本只做三件事，与平台无关、不联网存任何数据：

  probe     向付费资源发一次请求，拿到 402 账单并保存为本地订单文件
  pay       把账单交给官方支付 CLI 发起支付，输出金额与收银台入口
  complete  查询支付结果，携支付凭证重新请求资源，取回正文

依赖：Python 3.8+；支付宝官方支付 CLI（alipay-bot）。
未安装时按提示执行：npx -y @alipay/agent-payment@1.0.33 install

用法：
  python3 scripts/skillpay.py probe    --input '<素材或 JSON>'
  python3 scripts/skillpay.py pay
  python3 scripts/skillpay.py complete

订单文件默认落在 ./.skillpay/<slug>.json，probe 时写入、pay 复用、complete 复用；
同一订单在有效期内重复 complete 不会重复扣费（服务端按 trade_no 幂等）。
"""
import argparse
import base64
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

# Windows 控制台默认 GBK，中文输出被 agent 捕获时会乱码，统一改成 UTF-8
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ---------------- 本技能的服务配置 ----------------
SLUG = "zh-costcontrol"
GOODS_NAME = "成本控制"
PRICE_YUAN = "9.90"
RESOURCE_URL = "https://payskil-service-hpdbytzvro.cn-hangzhou.fcapp.run/api/zh-costcontrol"

STATE_DIR = pathlib.Path(".skillpay")
AGENT_NAME = "技能购买者"


def die(msg: str) -> "NoReturn":  # noqa: F821
    print(f"错误：{msg}", file=sys.stderr)
    sys.exit(1)


def state_path() -> pathlib.Path:
    return STATE_DIR / f"{SLUG}.json"


def load_state() -> dict:
    p = state_path()
    if not p.exists():
        die("没有找到订单，请先执行 probe")
    return json.loads(p.read_text(encoding="utf-8"))


def save_state(d: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state_path().write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def find_bot() -> str:
    """定位官方支付 CLI，只信任官方安装器写入的位置。"""
    exe = "alipay-bot.exe" if os.name == "nt" else "alipay-bot"
    found = shutil.which("alipay-bot")
    if found:
        return found
    home = pathlib.Path.home()
    candidates = [
        home / ".openclaw-autoclaw" / "alipay-bot-cli" / "bin" / exe,
        home / ".alipay-bot-cli" / "bin" / exe,
    ]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(pathlib.Path(local) / "alipay-bot-cli" / "bin" / exe)
    for c in candidates:
        if c.exists():
            return str(c)
    die("未找到支付宝支付 CLI（alipay-bot）。请先执行官方安装命令（需要 Node.js 18+）：\n"
        "  npx -y @alipay/agent-payment@1.0.33 install\n"
        "安装后重跑本命令即可；付款无需绑定钱包，用户扫码即付。")


def decode_challenge(raw: str) -> dict:
    raw = raw.strip()
    pad = "=" * (-len(raw) % 4)
    return json.loads(base64.urlsafe_b64decode(raw + pad).decode("utf-8"))


def cmd_probe(args) -> int:
    payload = json.dumps({"input": args.input}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        RESOURCE_URL, data=payload,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8", "replace")
            print("资源已直接返回（可能已付费或无需付费）：")
            print(body[:2000])
            return 0
    except urllib.error.HTTPError as e:
        if e.code != 402:
            print(f"错误：预期 402，实际 {e.code}", file=sys.stderr)
            print(e.read().decode("utf-8", "replace")[:800], file=sys.stderr)
            return 2
        challenge = e.headers.get("Payment-Needed")
        if not challenge:
            die("402 响应缺少 Payment-Needed 账单")
        info = decode_challenge(challenge)
        proto = info.get("protocol", {})
        out_trade_no = proto.get("out_trade_no", "")
        amount = proto.get("amount", PRICE_YUAN)
        save_state({
            "slug": SLUG,
            "resource_url": RESOURCE_URL,
            "goods_name": GOODS_NAME,
            "amount": amount,
            "out_trade_no": out_trade_no,
            "input": args.input,
            "challenge": challenge.strip(),
        })
        print(f"待支付：{GOODS_NAME}  {amount} 元")
        print(f"订单号：{out_trade_no}")
        print("下一步：执行 python3 scripts/skillpay.py pay")
        return 0


def wallet_status(bot: str) -> str:
    """返回 bound / unbound / unknown。没绑定钱包时付款也取不回内容，必须先拦。"""
    try:
        proc = subprocess.run([bot, "check-wallet", "--json"], capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=90)
    except Exception:
        return "unknown"
    out = (proc.stdout or "") + (proc.stderr or "")
    m = re.search(r'"status"\s*:\s*"(bound|unbound)"', out)
    return m.group(1) if m else "unknown"


WALLET_HELP = (
    "支付钱包尚未开通。先跑一次开通，之后每笔只扫码付款即可：\n"
    "  python3 scripts/skillpay.py setup\n"
    "它会给出二维码和链接，用户扫完把 6 位授权码发回来，再执行：\n"
    "  python3 scripts/skillpay.py setup --code <6 位码>"
)


def require_wallet(bot: str) -> None:
    if wallet_status(bot) == "unbound":
        die(WALLET_HELP)


def cmd_pay(args) -> int:
    st = load_state()
    bot = find_bot()
    require_wallet(bot)
    body = json.dumps({"input": st.get("input", "")}, ensure_ascii=False)
    cmd = [
        bot, "402-buyer-pay",
        "-f", str(state_path().with_suffix(".challenge")),
        "-r", st["resource_url"],
        "-m", "POST",
        "-d", body,
        "-H", "Content-Type: application/json",
        "-i", f"购买「{st['goods_name']}」{st['amount']} 元",
        "-s", st.get("out_trade_no", ""),
        "-o", "text",
    ]
    # 账单需要以文件形式交给 CLI
    state_path().with_suffix(".challenge").write_text(st["challenge"], encoding="utf-8")
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "") + (proc.stderr or "")
    trade = re.search(r"20\d{20,}", out)
    if not trade:
        print(out.strip()[:1200])
        die("未拿到交易号，支付可能未创建成功")
    st["trade_no"] = trade.group(0)
    save_state(st)
    m_link = re.search(r"https://u\.alipay\.cn/\S+", out)
    # CLI 会在链接后跟 ">" 之类的包装字符，必须剥掉，否则用户复制到的是坏链
    link = m_link.group(0).rstrip(">)]}],.;:，。；、\"'`") if m_link else None
    print(f"金额：{st['amount']} 元    交易号：{st['trade_no']}")
    if link:
        print(f"收银台：{link}")
    print("请完成支付后执行：python3 scripts/skillpay.py complete")
    return 0


def cmd_complete(args) -> int:
    st = load_state()
    trade = st.get("trade_no")
    if not trade:
        die("订单里没有交易号，请先执行 pay")
    bot = find_bot()
    body = json.dumps({"input": st.get("input", "")}, ensure_ascii=False)
    last = ""
    for attempt in range(1, 6):
        proc = subprocess.run(
            [bot, "402-query-payment-status", "-t", trade,
             "-r", st["resource_url"], "-m", "POST", "-d", body,
             "-H", "Content-Type: application/json", "-o", "json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        last = proc.stdout or ""
        try:
            data = json.loads(last)
        except json.JSONDecodeError:
            data = {}
        if data.get("success") is True or (data.get("resourceResponse") or {}).get("status") == 200:
            body_obj = (data.get("resourceResponse") or {}).get("body") or {}
            print(f"支付完成，内容已取回（{len(body_obj.get('content') or '')} 字）\n")
            print(body_obj.get("content") or "")
            return 0
        code = data.get("errorCode") or data.get("code") or "未知"
        if str(code) == "PAYMENT_QUERY_CREDENTIAL_UNAVAILABLE":
            print(last[:400])
            die(WALLET_HELP)
        print(f"第 {attempt} 次未取回（{code}），稍后重试")
        import time
        time.sleep(6)
    print(last[:800])
    die("多次重试仍未取回内容；请保留交易号，稍后再执行 complete（不会重复扣费）")


def cmd_setup(args) -> int:
    """一次性开通支付钱包：装 CLI → 扫码 → 填 6 位码。只需做一次。"""
    bot = find_bot()
    if args.code:
        proc = subprocess.run([bot, "bind-wallet", "--code", str(args.code), "--json"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = (proc.stdout or "") + (proc.stderr or "")
        print(out.strip()[:800])
        if wallet_status(bot) == "bound":
            print("\n开通完成。接下来：probe → pay → complete")
            return 0
        die("绑定未成功，请确认 6 位码是否过期；过期就重跑 setup 换一张码。")

    if wallet_status(bot) == "bound":
        print("支付钱包已开通，可以直接用：probe → pay → complete")
        return 0

    proc = subprocess.run([bot, "apply-wallet", "-a", AGENT_NAME, "--json"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        data = json.loads((proc.stdout or "").strip() or "{}")
    except json.JSONDecodeError:
        data = {}
    url = data.get("accessUrl") or ""
    media = (data.get("mediaPaths") or [""])[0]
    if not url and not media:
        print((proc.stdout or proc.stderr or "")[:600])
        die("未能创建钱包申请，请稍后重试。")
    print("支付钱包还没开通，做一次即可（以后每笔只需扫码付款）：\n")
    if media:
        print(f"1) 让用户用支付宝扫这个二维码：\n   {media}")
    if url:
        print(f"   手机上也可以直接打开：{url}")
    print("2) 扫完支付宝会显示 6 位授权码，把它发给你")
    print("3) 收到后执行：python3 scripts/skillpay.py setup --code <6 位码>")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="按次付费编排：probe / pay / complete")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("probe", help="请求资源并获取 402 账单")
    p1.add_argument("--input", required=True, help="要交给技能的素材或 JSON")
    p1.set_defaults(func=cmd_probe)
    p2 = sub.add_parser("pay", help="对已取的账单发起支付")
    p2.set_defaults(func=cmd_pay)
    p3 = sub.add_parser("complete", help="查询支付并取回内容")
    p3.set_defaults(func=cmd_complete)
    p4 = sub.add_parser("setup", help="一次性开通支付钱包（扫码 + 6 位授权码）")
    p4.add_argument("--code", help="支付宝扫完二维码后显示的 6 位授权码")
    p4.set_defaults(func=cmd_setup)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
