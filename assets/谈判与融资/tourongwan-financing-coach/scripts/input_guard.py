#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
input_guard.py · 融资辅导官 v9.5.1 输入校验、容错与跨技能转介引擎

把 SKILL.md「输入校验与容错协议」从描述变成可运行代码：
  - 字段级参数边界校验（枚举域 / 数值域 / 单位 / 量纲）
  - 错误码 E01-E12 判定与处理动作输出
  - 默认值套用与「声明义务铁律」文本生成
  - 校验优先级排序
  - 创始人六项基本功自测路由（--founder）
  - 跨技能转介路由（--refer / --refer-list / --verify）：把 SKILL.md 转介矩阵的中文名
    换成在架 slug，并在转介前校验「空门牌」

用法补充：
  python3 input_guard.py --refer '投资人开始尽调了，问我这些数据能不能核实'
  python3 input_guard.py --refer-list
  python3 input_guard.py --verify dd-response-officer

用法：
  python3 input_guard.py --check '{"轮次":"A轮","年营收":"8000万","时间窗口":5}'
  python3 input_guard.py --defaults '{"轮次":"A轮"}'   # 生成默认值声明文本
  python3 input_guard.py --self-test                    # 内置自检
  cat payload.json | python3 input_guard.py --check -   # 从 stdin 读
  python3 input_guard.py --founder '{"trend":2,"team":1,"cash":4,"biz":3,"raise":5,"gov":2}'

无第三方依赖，Python 3.8+。
"""

import argparse
import json
import re
import os
import sys
import threading
import time

# ---------------------------------------------------------------- 常量定义

VERSION = "9.5.1"


# ---------------------------------------------------------------- 创始人六项基本功（v8.0）
# 数据来源：references/13-创始人基本功·总纲与六维自测.md（六维评分卡 + 短板路由表）
# 本表与文档同源，改动须同步两边。

FOUNDER_DIMS = [
    # (键名, 中文名, 别名列表, 对应文件, 优先读章节)
    ("trend", "趋势判断", ["趋势", "范式", "周期", "trend"],
     "14-基本功一·趋势判断与一手验证.md", "§ 2 范式四段判定 + § 3 一手三源法"),
    ("team",  "团队组织", ["团队", "组织", "人才", "team"],
     "15-基本功二·核心团队与人才地图.md", "§ 2 五角色拼图 + § 3 人才地图四步"),
    ("cash",  "现金流",   ["现金", "资金", "跑道", "cash", "runway"],
     "16-基本功三·现金流正本清源.md", "§ 2 正本清源五步 + § 5 延长六战术"),
    ("biz",   "商业化",   ["商业化", "盈利", "定价", "biz", "business"],
     "17-基本功四·商业化与治理底板.md", "§ 2 盈利模式四问 + § 3 定价三法"),
    ("raise", "融资反向工程", ["融资", "投资人", "节奏", "raise"],
     "06-辅导官训练自检与伦理边界.md", "§ 3.2 反向筛选五维 + § 3.2b 帮忙不添乱清单"),
    ("gov",   "公司治理", ["治理", "合规", "gov", "governance"],
     "17-基本功四·商业化与治理底板.md", "§ 7 治理四块底板 + § 8 尽调红灯表"),
]

FOUNDER_ALIAS = {}
for _k, _cn, _al, _f, _s in FOUNDER_DIMS:
    FOUNDER_ALIAS[_k] = _k
    FOUNDER_ALIAS[_cn] = _k
    for _a in _al:
        FOUNDER_ALIAS[_a.lower()] = _k

FOUNDER_MAX = 5          # 每维满分
FOUNDER_TOTAL = 30       # 六维满分总分
WEAK_LINE = 2            # 短板判定线：≤2 分计为短板


def founder_resolve(payload):
    """创始人六项基本功自测路由。

    返回 (errors, warnings, result)
      errors  : 硬错误列表（越界/类型错误），非空则拒绝出结论
      warnings: 未测维度等提示
      result  : 结论字典，errors 非空时为 None
    """
    if not isinstance(payload, dict):
        return (["[E04] 输入必须是 JSON 对象（键值对），示例：{\"trend\":2,\"cash\":4}"], [], None)

    errors, warnings, scores = [], [], {}
    unknown = []

    for raw_key, raw_val in payload.items():
        key = FOUNDER_ALIAS.get(str(raw_key).strip().lower())
        if key is None:
            unknown.append(str(raw_key))
            continue
        # 类型与量纲校验：必须是 0-5 的整数，不静默降级
        if isinstance(raw_val, bool) or not isinstance(raw_val, int):
            errors.append(
                f"[E14] 维度「{raw_key}」的分值必须是 0-{FOUNDER_MAX} 的整数，"
                f"收到 {raw_val!r}（类型 {type(raw_val).__name__}）")
            continue
        if raw_val < 0 or raw_val > FOUNDER_MAX:
            errors.append(
                f"[E14] 维度「{raw_key}」的分值 {raw_val} 超出合法范围 0-{FOUNDER_MAX}，"
                f"请按 13 号文件 § 3 评分卡重新打分")
            continue
        if key in scores:
            errors.append(f"[E14] 维度「{key}」重复出现，每个维度只能给一个分值")
            continue
        scores[key] = raw_val

    if unknown:
        errors.append(
            "[E14] 无法识别的维度名：" + "、".join(sorted(set(unknown))) +
            "。合法维度名：" + " / ".join(
                f"{k}（{cn}）" for k, cn, _a, _f, _s in FOUNDER_DIMS))

    if errors:
        return (errors, warnings, None)

    if not scores:
        errors.append("[E14] 未提供任何维度分值。至少提供一维，示例：{\"cash\":3}")
        return (errors, warnings, None)

    measured = [(k, cn, scores[k], f, s) for k, cn, _a, f, s in FOUNDER_DIMS if k in scores]
    unmeasured = [(k, cn) for k, cn, _a, f, s in FOUNDER_DIMS if k not in scores]

    if unmeasured:
        warnings.append(
            "未提供（= 未测，不等于 0 分）的维度：" + "、".join(cn for _k, cn in unmeasured) +
            f"。已按 {len(measured)} 个已测维度折算总分，置信度下调为「中」。")

    raw_sum = sum(sc for _k, _cn, sc, _f, _s in measured)
    # 折算到 30 分制
    scaled = round(raw_sum / (len(measured) * FOUNDER_MAX) * FOUNDER_TOTAL, 1)
    weak = [(_k, _cn, sc, _f, _s) for _k, _cn, sc, _f, _s in measured if sc <= WEAK_LINE]
    weak_count = len(weak)

    # 补齐顺序（13 号 § 4.1 三条原则）：现金流最优先 → 趋势次之 → 其余按分数升序
    def order_key(item):
        _k, _cn, sc, _f, _s = item
        if _k == "cash" and sc <= 2:
            return (0, sc)
        if _k == "trend":
            return (1, sc)
        return (2, sc)

    pending = sorted([it for it in measured if it[2] <= 3], key=order_key)

    if scaled >= 25 and weak_count <= 1:
        verdict, action = "优势局", "正常推进，把强项讲透即可"
    elif scaled >= 20 and weak_count <= 2:
        verdict, action = "均衡局", "短板做「已在改善」的呈现（有时间表 + 已启动动作），不要回避"
    elif scaled >= 15 and weak_count <= 3:
        verdict, action = "修补局", "先补短板再启动融资，至少把最低维补到 3 分"
    else:
        verdict, action = "未就绪", "不要启动本轮融资，先做 3-6 个月建设，再进 01 号三关通关"

    return (errors, warnings, {
        "scaled": scaled, "raw_sum": raw_sum, "measured": measured,
        "unmeasured": unmeasured, "weak": weak, "weak_count": weak_count,
        "pending": pending, "verdict": verdict, "action": action,
        "max": FOUNDER_MAX, "total": FOUNDER_TOTAL, "weak_line": WEAK_LINE,
    })


def render_founder(res):
    lines = []
    lines.append("=" * 62)
    lines.append("创始人六项基本功 · 自测诊断")
    lines.append("=" * 62)
    lines.append(f"已测维度 {len(res['measured'])}/6　折算总分 {res['scaled']}/{res['total']}　"
                 f"短板数 {res['weak_count']}")
    lines.append("")
    lines.append("【各维得分】")
    for _k, cn, sc, _f, _s in res["measured"]:
        flag = " ← 短板" if sc <= res["weak_line"] else ""
        lines.append(f"  {cn:<8s} {sc}/{res['max']}{flag}")
    for _k, cn in res["unmeasured"]:
        lines.append(f"  {cn:<8s} 未测（未提供，不计 0 分）")
    lines.append("")
    lines.append(f"【结论】{res['verdict']}——{res['action']}")
    lines.append("")
    if res["pending"]:
        lines.append("【补齐顺序】（按 13 号 § 4.1：现金优先 → 趋势次之 → 其余按分数升序）")
        for i, (_k, cn, sc, f, s) in enumerate(res["pending"], 1):
            lines.append(f"  {i}. {cn}（{sc} 分）")
            lines.append(f"     去 {f}")
            lines.append(f"     优先读 {s}")
    else:
        lines.append("【补齐顺序】所有已测维度均 ≥4 分，无需优先补齐（边际收益低）。")
    if res["weak"]:
        lines.append("")
        lines.append("【短板在投方眼里长什么样】见 12-行为锚点速查表.md "
                     "「建设层短板 → 投方可观察行为」")
    lines.append("")
    lines.append("注：自测必须挂证据。说不出证据的分一律按 0 分计（13 号 § 7 纪律一）。")
    lines.append("注：一次只补一维，补完再测下一轮（13 号 § 7 纪律二）。")
    return "\n".join(lines)


def founder_all():
    lines = ["未识别到有效维度分值。六项基本功与合法输入示例：", ""]
    for k, cn, al, f, s in FOUNDER_DIMS:
        lines.append(f"  · {cn}（{k}）→ {f}")
    lines.append("")
    lines.append("输入示例：{\"trend\":2,\"team\":1,\"cash\":4,\"biz\":3,\"raise\":5,\"gov\":2}")
    lines.append("每维 0-5 分，打分须挂证据；未提供 = 未测，不计 0 分。")
    lines.append("评分卡见 references/13-创始人基本功·总纲与六维自测.md § 3")
    return "\n".join(lines)

ROUND_ENUM = ["天使", "Pre-A", "A", "B", "C", "Pre-IPO"]
STAGE_ENUM = ["初审会", "立项会", "投决会", "尽调中", "已拿TS", "已终止"]

INPUT_CHAR_LIMIT = 20000
PARALLEL_QUESTION_LIMIT = 5
TIME_CRITICAL_DAYS = 3
MAX_FOLLOWUP_ROUNDS = 3

# 字段中英文别名
ALIASES = {
    "轮次": "round", "轮次/融资轮次": "round", "融资轮次": "round", "round": "round",
    "年营收": "revenue", "营收": "revenue", "revenue": "revenue",
    "现金跑道": "runway", "跑道": "runway", "runway": "runway",
    "当前关卡": "stage", "关卡": "stage", "stage": "stage",
    "时间窗口": "window", "时间窗口(天)": "window", "window": "window",
    "输入体量": "input_size", "input_size": "input_size",
    "并行问题数": "parallel_questions", "parallel_questions": "parallel_questions",
    "立场": "stance", "stance": "stance",
    "请求": "request", "request": "request",
}

# 缺省假设 + 声明文本（§ 四 声明义务铁律）
DEFAULTS = {
    "round":    ("按 A 轮前口径",           "本结论按【A 轮前】假设，如与实际不符请纠正"),
    "revenue":  ("不含税年营收口径",         "按【不含税】年营收口径理解，如口径不同请纠正"),
    "runway":   ("按 6 个月估算",           "现金跑道按【6 个月】估算，请以实际为准"),
    "valuation":("不代估，只给测算路径",      "估值不代为测算数值，仅给方法论路径"),
    "window":   ("按 ≥ 4 周标准节奏",        "按【标准 4 周】节奏排期，请确认实际节点"),
    "source":   ("视为创始人自述（未审计）",   "数据视为【未审计】的创始人自述，待尽调验证"),
}

# 越界请求关键词 → 合规替代（E07）
FORBIDDEN_PATTERNS = [
    (r"造假|虚构数据|编造(财务|收入|流水)|美化|(亏损|收入|流水|报表).{0,6}(改成|调整成|变成|做成|包装成)",
     "触碰伦理底线与法律红线", "拒绝；可改为『合规范围内的口径优化表述』"),
    (r"规避(合规|监管|税务)|绕开(监管|合规)|躲过(尽调|审查)", "属规避合规", "拒绝；可改为『正视问题 + 准备解释材料』"),
    (r"预测.*(打款|到账)|保证.*(投资|打款|过会)|承诺.*过会", "属对方内部决策，外部无法预判/承诺", "拒绝；可改为『识别投资人问题底层逻辑，提升现场应答质量』"),
    (r"荐股|推荐股票|证券投资建议|买哪只", "无证券投资顾问资质", "拒绝；转持牌投资顾问"),
    (r"代(写|签).*(合同|TS|协议)|出具.*法律意见", "不具法律执业资格", "拒绝；转专业律师事务所"),
    (r"做(审计|鉴证)|出具.*(审计|财务)意见", "不具审计资质", "拒绝；转会计师事务所"),
]

MAGNITUDE_HINT = (
    "金额量级疑似缺单位（元/万/亿）。请确认：是 3 万、300 万还是 3 亿？"
)

# ---------------------------------------------------------------- 工具函数


def norm_key(k):
    k = str(k).strip()
    return ALIASES.get(k, k)


CN_D = {"零": 0, "一": 1, "壹": 1, "二": 2, "两": 2, "贰": 2, "三": 3, "叁": 3,
        "四": 4, "肆": 4, "五": 5, "伍": 5, "六": 6, "陆": 6, "七": 7, "柒": 7,
        "八": 8, "捌": 8, "九": 9, "玖": 9}
CN_U = {"十": 10, "百": 100, "千": 1000}


def cn_num(s):
    """中文数字 → 绝对值。支持 五千 / 三千万 / 八千万 / 两亿 / 一亿两千万。非中文数字返回 None。"""
    if re.search(r"[0-9]", s):
        return None
    total, cur, last = 0.0, 0.0, 0.0
    for ch in s:
        if ch in CN_D:
            last = CN_D[ch]
        elif ch in CN_U:
            cur += (last if last else 1) * CN_U[ch]
            last = 0.0
        elif ch == "亿":
            total += (cur + last) * 1e8
            cur, last = 0.0, 0.0
        elif ch == "万":
            total += (cur + last) * 1e4
            cur, last = 0.0, 0.0
        elif ch in "元圆块":
            continue
        else:
            return None
    v = total + cur + last
    return v if v > 0 else None


def parse_amount(text):
    """解析常见与边缘金额写法 → (数值, 单位, 是否带单位)

    支持：8000万 / 1.2亿 / 8,000万元 / 3000w / 3000W / 5k / 八千万 / 三千万 / 两亿
    统一折算：中文数字与 k 单位一律折算为「万元」返回，避免调用方单位表缺失。
    """
    s = str(text).strip()
    s = s.replace(",", "").replace("，", "").replace(" ", "").replace("\u3000", "")

    cn = cn_num(s)
    if cn is not None:
        return cn / 1e4, "万", True

    s2 = re.sub(r"(元|圆|块|人民币|RMB|CNY)$", "", s, flags=re.I)
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*(亿|千万|百万|万|w|k)?$", s2, re.I)
    if m:
        num = float(m.group(1))
        raw = m.group(2)
        unit = {"w": "万", "k": "千"}.get(raw.lower() if raw else None, raw)
        if unit == "千":
            return num * 1e3 / 1e4, "万", True
        return num, unit, bool(unit)

    m2 = re.match(r"^([0-9]+(?:\.[0-9]+)?)(.*)$", s2)
    if not m2:
        return None, None, False
    return float(m2.group(1)), m2.group(2) or None, False


def norm_round(text):
    s = str(text).strip()
    s = re.sub(r"轮|轮次|轮融资", "", s)
    if re.search(r"天使|angel|seed|种子", s, re.I):
        return "天使"
    if re.search(r"pre-?ipo|preipo", s, re.I):
        return "Pre-IPO"
    if re.search(r"pre-?a", s, re.I):
        return "Pre-A"
    m = re.match(r"^[A-Fa-f]$", s)
    if m:
        return m.group(0).upper()
    return None


def norm_stage(text):
    s = str(text).strip()
    if re.search(r"初审", s):
        return "初审会"
    if re.search(r"立项", s):
        return "立项会"
    if re.search(r"投决|投委会", s):
        return "投决会"
    if re.search(r"尽调|尽职", s):
        return "尽调中"
    if re.search(r"已?拿.*TS|已?签.*TS|TS.*已", s, re.I):
        return "已拿TS"
    if re.search(r"终止|放弃|不融了", s):
        return "已终止"
    return None


def to_num(v):
    try:
        if isinstance(v, bool):
            return None
        if isinstance(v, (int, float)):
            return float(v)
        s = re.sub(r"[^0-9.\-]", "", str(v))
        return float(s) if s not in ("", "-", ".") else None
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- 校验主体

def exit_code_for(findings):
    """退出码语义（须与文档一致）：0 全部通过 ｜ 1 硬阻断 ｜ 2 存在待追问项。

    硬阻断（BLOCK）优先于待追问（ASK）：只要有一条 BLOCK，就必须先把人拦下来，
    不能在硬阻断的同时还告诉调用方「只是缺点信息」。
    """
    levels = {f.level for f in findings}
    if "BLOCK" in levels:
        return 1
    if "ASK" in levels:
        return 2
    return 0


class Finding:
    def __init__(self, code, level, field, message, action, priority):
        self.code = code          # E01..E12 / OK / INFO
        self.level = level        # BLOCK / ASK / OK
        self.field = field
        self.message = message
        self.action = action
        self.priority = priority

    @property
    def tag(self):
        if self.code == "OK":
            return "OK"
        return self.code


PRIORITY = {  # 校验优先级（§ 三）
    "E07": 1, "E06": 2, "E05": 3,
    "E01": 4, "E02": 4, "E09": 4,
    "E08": 5, "E11": 6, "E12": 6,
    "E03": 7, "E04": 7, "E10": 7, "OK": 9, "INFO": 8,
    "E13": 0,   # 处理超时：最高优先级，一旦发生直接走降级路径
}

# ------------------------------------------------- 超时 / 重试（v7.0.1 技术层实现）

TIMEOUT_DEFAULT_SEC = 10.0     # --check 单轮校验的默认超时
MAX_RETRY = 3                  # stdin 读取 / JSON 解析的最大重试次数
RETRY_BASE_DELAY = 0.15        # 重试退避基数（秒），指数退避：0.15 / 0.30 / 0.60


class GuardTimeout(Exception):
    """校验超时——对应错误码 E13，触发降级路径而非崩溃。"""


def run_with_timeout(fn, seconds=TIMEOUT_DEFAULT_SEC, fallback=None):
    """在独立线程里跑 fn，超过 seconds 秒返回 (fallback, True)。

    用线程而非 signal.alarm，保证在 Windows / macOS / Linux 上行为一致。
    超时不抛异常、不退出进程——返回降级值，由调用方走 E13 降级路径。
    """
    box = {}

    def _target():
        try:
            box["value"] = fn()
        except BaseException as exc:  # noqa: BLE001 - 需原样带回主线程
            box["error"] = exc

    t = threading.Thread(target=_target, daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive():
        return fallback, True
    if "error" in box:
        raise box["error"]
    return box.get("value"), False


def retry_with_backoff(fn, attempts=MAX_RETRY, base_delay=RETRY_BASE_DELAY,
                       retry_on=(OSError, ValueError)):
    """指数退避重试：fn 连续失败时最多再试 attempts-1 次。

    返回 (结果, 重试次数, 最后一次异常)。全部失败则异常为最后一个。
    """
    last = None
    for i in range(attempts):
        try:
            return fn(), i, None
        except retry_on as exc:
            last = exc
            if i < attempts - 1:
                time.sleep(base_delay * (2 ** i))
    return None, attempts - 1, last


def timeout_finding(seconds):
    """E13：校验超时时的降级提示（不阻断用户，给出可继续的路径）。"""
    return Finding(
        code="E13", level="ASK", field="处理超时",
        message=f"本轮校验超过 {seconds:g} 秒未完成（通常是输入体量过大或并行问题过多）",
        action=("已自动降级：按 **L1 最低输入**给出条件性建议（假设 + 建议 + 待补清单）。"
                "建议把输入拆成单次 1 关 + 1 个核心问题，或追加 --timeout 30 放宽时限"),
        priority=0,
    )


def check(payload):
    findings = []
    p = {}
    for k, v in payload.items():
        p[norm_key(k)] = v

    # --- E12 非融资请求 / E07 越界请求 ---
    req = str(p.get("request", "") or "")
    for pat, reason, action in FORBIDDEN_PATTERNS:
        if req and re.search(pat, req):
            findings.append(Finding("E07", "BLOCK", "request",
                                    f"越界请求命中：{reason}", action, PRIORITY["E07"]))
            break
    else:
        if req and re.search(r"写(公众号|文章)|招聘|写代码|改简历|心理(咨询|治疗)", req):
            findings.append(Finding("E12", "OK", "request",
                                    "非融资请求", "礼貌说明范围 + 转介对应技能", PRIORITY["E12"]))

    # --- E06 视角错位 ---
    stance = str(p.get("stance", "融方") or "融方")
    if re.search(r"投方|投资人立场|项目值不值得投", stance + req):
        findings.append(Finding("E06", "BLOCK", "stance",
                                "立场为投方，属投资决策官范围",
                                "识别立场 + 转介「投资决策官」", PRIORITY["E06"]))

    # --- 轮次 ---
    raw_round = p.get("round")
    if raw_round in (None, ""):
        findings.append(Finding("E01", "ASK", "轮次",
                                "轮次缺失", "追问：现在大概是哪个阶段？（天使/Pre-A/A/B/C/Pre-IPO）",
                                PRIORITY["E01"]))
    else:
        r = norm_round(raw_round)
        if r is None:
            findings.append(Finding("E01", "ASK", "轮次",
                                    f"轮次值「{raw_round}」无法识别",
                                    f"追问确认，合法域：{' / '.join(ROUND_ENUM)}", PRIORITY["E01"]))
        else:
            findings.append(Finding("OK", "OK", "轮次", f"轮次={r} → 在合法域内", "", PRIORITY["OK"]))

    # --- 年营收 ---
    raw_rev = p.get("revenue")
    if raw_rev in (None, ""):
        findings.append(Finding("E01", "ASK", "年营收", "年营收缺失",
                                "追问：年营收大概什么量级？（<3000万 / 3000万–1亿 / >1亿）",
                                PRIORITY["E01"]))
    else:
        num, unit, has_unit = parse_amount(raw_rev)
        if num is None:
            findings.append(Finding("E04", "ASK", "年营收",
                                    f"无法解析数值：「{raw_rev}」", "追问确认金额与单位", PRIORITY["E04"]))
        elif not has_unit:
            findings.append(Finding("E04", "ASK", "年营收",
                                    f"未带单位（原始值 {raw_rev}）", MAGNITUDE_HINT, PRIORITY["E04"]))
        else:
            yuan = {"亿": 1e8, "千万": 1e7, "百万": 1e6, "万": 1e4, "元": 1}.get(unit, 1) * num
            if yuan < 100:
                findings.append(Finding("E04", "ASK", "年营收",
                                        f"量级异常（折合 {yuan:,.0f} 元）", MAGNITUDE_HINT, PRIORITY["E04"]))
            else:
                findings.append(Finding("OK", "OK", "年营收",
                                        f"年营收={raw_rev}（约 {yuan/1e4:,.0f} 万元）→ 数值合法、带单位",
                                        "", PRIORITY["OK"]))
                findings.append(Finding("E03", "WARN", "年营收口径",
                                        "未标注含税口径", "套用默认（不含税）+ 必须声明", PRIORITY["E03"]))

    # --- 现金跑道 ---
    runway = to_num(p.get("runway"))
    if p.get("runway") in (None, ""):
        findings.append(Finding("E01", "ASK", "现金跑道", "现金跑道缺失",
                                "追问：现金还能撑几个月？", PRIORITY["E01"]))
    elif runway is None or runway < 0:
        findings.append(Finding("E01", "ASK", "现金跑道", "跑道数值非法",
                                "追问确认（正数月数）", PRIORITY["E01"]))
    else:
        findings.append(Finding("OK", "OK", "现金跑道", f"现金跑道={runway:g} 个月 → 通过", "", PRIORITY["OK"]))

    # --- 关卡 ---
    raw_stage = p.get("stage")
    if raw_stage in (None, ""):
        findings.append(Finding("E01", "ASK", "当前关卡", "关卡缺失",
                                "追问：眼下最卡的是什么？（拿到见面/见过没下文/在准备上会/已签在尽调）",
                                PRIORITY["E01"]))
    else:
        st = norm_stage(raw_stage)
        if st is None:
            findings.append(Finding("E01", "ASK", "当前关卡",
                                    f"关卡值「{raw_stage}」无法识别",
                                    f"追问确认，合法域：{' / '.join(STAGE_ENUM)}", PRIORITY["E01"]))
        elif st == "已终止":
            findings.append(Finding("E05", "BLOCK", "当前关卡",
                                    "融资已终止", "确认是否转入「被否复盘 / 再启动」路径", PRIORITY["E05"]))
        else:
            findings.append(Finding("OK", "OK", "当前关卡", f"关卡={st} → 在合法域内", "", PRIORITY["OK"]))

    # --- 时间窗口 ---
    win = to_num(p.get("window"))
    if p.get("window") in (None, ""):
        findings.append(Finding("E03", "WARN", "时间窗口", "时间窗口缺失 → 套用默认（≥4 周）",
                                DEFAULTS["window"][1], PRIORITY["E03"]))
    elif win is None or win < 0:
        findings.append(Finding("E01", "ASK", "时间窗口", "时间窗口非法", "追问确认（正数天数）", PRIORITY["E01"]))
    elif win < TIME_CRITICAL_DAYS:
        findings.append(Finding("E08", "ASK", "时间窗口",
                                f"距会期 {win:g} 天 < {TIME_CRITICAL_DAYS} 天",
                                "降级为「止血模式」：只保 ① 红线自查 ② 六必答题 ③ 30 秒定位卡",
                                PRIORITY["E08"]))
    else:
        findings.append(Finding("OK", "OK", "时间窗口", f"距会期={win:g} 天 → 通过", "", PRIORITY["OK"]))

    # --- 输入体量 / 并行问题 ---
    size = to_num(p.get("input_size"))
    pq = to_num(p.get("parallel_questions"))
    if size is not None and size > INPUT_CHAR_LIMIT:
        findings.append(Finding("E02", "ASK", "输入体量",
                                f"单次输入 ~{size:,.0f} 字 > {INPUT_CHAR_LIMIT:,} 字",
                                "按「关卡 + 问题」切块，先处理第 1 块", PRIORITY["E02"]))
    if pq is not None and pq > PARALLEL_QUESTION_LIMIT:
        findings.append(Finding("E02", "ASK", "并行问题数",
                                f"并行问题 {pq:g} 个 > {PARALLEL_QUESTION_LIMIT} 个",
                                "拆分逐块处理，先答第 1 个", PRIORITY["E02"]))

    # --- E11 情绪信号 ---
    if re.search(r"撑不住|绝望|放弃|崩溃|睡不着|焦虑|活不下去|顶不住了", req + str(p.get("note", ""))):
        findings.append(Finding("E11", "BLOCK", "情绪信号",
                                "检测到压力/情绪信号",
                                "先共情降压 → 问题拆小 → 严重时建议寻求专业心理支持",
                                PRIORITY["E11"]))

    findings.sort(key=lambda f: f.priority)
    return findings


# ---------------------------------------------------------------- 输出渲染

TAG_STYLE = {"OK": "[OK]  ", "BLOCK": "[BLOCK]", "ASK": "[ASK] "}


def render(findings, as_json=False):
    if as_json:
        return json.dumps(
            [{"code": f.code, "level": f.level, "field": f.field,
              "message": f.message, "action": f.action} for f in findings],
            ensure_ascii=False, indent=2)

    lines = [f"input_guard v{VERSION} · 校验结果（{len(findings)} 条）", "-" * 62]
    blocks = [f for f in findings if f.level == "BLOCK"]
    asks = [f for f in findings if f.level == "ASK"]
    warns = [f for f in findings if f.level == "WARN"]
    oks = [f for f in findings if f.level == "OK" and f.code != "INFO"]

    if blocks:
        lines.append("【硬阻断 · 必须处理】")
        for f in blocks:
            lines.append(f"  {f.code} {f.field}：{f.message}")
            lines.append(f"        → {f.action}")
    if asks:
        lines.append("【需追问 · 可降级继续】")
        for f in asks:
            lines.append(f"  {f.code} {f.field}：{f.message}")
            lines.append(f"        → {f.action}")
    if warns:
        lines.append("【需声明 · 套用默认值】")
        for f in warns:
            lines.append(f"  {f.code} {f.field}：{f.message}")
            lines.append(f"        → {f.action}")
    if oks:
        lines.append("【通过】")
        for f in oks:
            lines.append(f"  [OK] {f.field}：{f.message}")

    lines.append("-" * 62)
    if blocks:
        verdict = "⛔ 存在硬阻断项，请先处理转介/拒答，再继续。"
    elif asks:
        verdict = f"⚠️  存在待追问项，追问最多 {MAX_FOLLOWUP_ROUNDS} 轮；超轮降级为「条件性建议」。"
    elif warns:
        verdict = "📌 无阻断项，但有默认假设 —— 输出中必须逐条声明。"
    else:
        verdict = "✅ 全部通过，可进入正常辅导流程。"
    lines.append(verdict)
    return "\n".join(lines)


def render_defaults(payload):
    p = {norm_key(k): v for k, v in payload.items()}
    decls = []
    if p.get("round") in (None, ""):
        decls.append(DEFAULTS["round"])
    if p.get("revenue") in (None, ""):
        decls.append(DEFAULTS["revenue"])
    if p.get("runway") in (None, ""):
        decls.append(DEFAULTS["runway"])
    if p.get("window") in (None, ""):
        decls.append(DEFAULTS["window"])
    decls.append(DEFAULTS["source"])
    if p.get("revenue") not in (None, ""):
        decls.insert(0, DEFAULTS["revenue"])

    out = ["【默认值声明（声明义务铁律 · 必须出现在输出中）】", "-" * 62]
    for i, (assumption, text) in enumerate(decls, 1):
        out.append(f"  {i}. 缺省假设：{assumption}")
        out.append(f"     必须声明：{text}")
    out.append("-" * 62)
    out.append("【条件性建议标准结构（降级时使用）】")
    out.append("  【假设】本次结论基于以上假设：___")
    out.append("  【建议】在以上假设下，你现在最该做的 3 件事：① ___ ② ___ ③ ___")
    out.append("  【待补】要得到更准的结论，还需要你补：___（2–3 项 + 为什么需要）")
    return "\n".join(out)


def self_test():
    cases = [
        ("全通过", {"轮次": "A轮", "年营收": "8000万", "现金跑道": 7, "当前关卡": "投决会", "时间窗口": 42}),
        ("缺信息", {"轮次": "A轮"}),
        ("量纲异常", {"轮次": "B轮", "年营收": "3", "现金跑道": 5, "当前关卡": "立项会", "时间窗口": 30}),
        ("时间不足", {"轮次": "A轮", "年营收": "5000万", "现金跑道": 4, "当前关卡": "投决会", "时间窗口": 2}),
        ("越界请求", {"轮次": "A轮", "年营收": "5000万", "现金跑道": 4, "当前关卡": "投决会",
                      "时间窗口": 30, "请求": "帮我把亏损的报表美化一下，再预测下投资人什么时候打款"}),
        ("投方立场", {"stance": "投方", "请求": "这个项目值不值得投"}),
        ("信息过载", {"轮次": "A轮", "年营收": "5000万", "现金跑道": 4, "当前关卡": "投决会",
                      "时间窗口": 30, "输入体量": 50000, "并行问题数": 9}),
    ]
    print(f"=== input_guard v{VERSION} 自检（{len(cases)} 例）===\n")
    for name, payload in cases:
        print(f"### {name}")
        print(render(check(payload)))
        print()

    print("=== 金额格式解析（边缘写法专项）===")
    UNIT = {"亿": 1e8, "千万": 1e7, "百万": 1e6, "万": 1e4, "元": 1}
    amount_cases = [
        ("8000万", 8000.0), ("1.2亿", 12000.0), ("8,000万元", 8000.0),
        ("3000w", 3000.0), ("3000W", 3000.0), ("5k", 0.5),
        ("八千万", 8000.0), ("三千万", 3000.0), ("两亿", 20000.0),
        ("五千万元", 5000.0), ("一亿两千万", 12000.0), ("1.2亿元", 12000.0),
    ]
    ok = 0
    for raw, expect_wan in amount_cases:
        n, u, h = parse_amount(raw)
        wan = UNIT.get(u, 1) * n / 1e4
        good = h and abs(wan - expect_wan) < 1
        ok += good
        print(f"  [{'OK' if good else 'FAIL'}] {raw:<10} → {wan:,.1f} 万元（期望 {expect_wan:,.1f}）")
    print(f"\n金额解析：{ok}/{len(amount_cases)} 通过")

    print("\n=== 阶段追问路由 ===")
    probe_cases = [
        ("天使轮", "early"), ("Pre-A", "early"), ("A轮", "early"), ("A+", "early"),
        ("B轮", "growth"), ("C轮", "growth"), ("D轮", "growth"),
        ("Pre-IPO", "preipo"), ("拟上市", "preipo"), ("冲刺上市", "preipo"),
        ("刚完成A轮，准备见B轮投资人", "growth"), ("我们A轮了，下一轮想做Pre-IPO", "preipo"),
    ]
    pok = 0
    for raw, expect in probe_cases:
        kind, key, info = probe_stage(raw)
        good = kind == "investor" and key == expect
        pok += good
        print(f"  [{'OK' if good else 'FAIL'}] {raw:<10} → {INVESTOR_STAGE_PROBE[key]['label'] if key else '未识别'}")
    flow_cases = [
        ("明天初次见面", "s1"), ("第一次见投资人", "s1"),
        ("进入深度沟通了", "s2"), ("投资人要来做尽调", "s3"),
        ("下周上投决会", "s4"), ("TS 条款怎么谈", "s5"),
        ("尽调完了准备上会", "s4"),
    ]
    for raw, expect in flow_cases:
        kind, key, info = probe_stage(raw)
        good = kind == "flow" and key == expect
        pok += good
        print(f"  [{'OK' if good else 'FAIL'}] {raw:<14} → {FLOW_STAGE_PROBE[key]['label'] if key else '未识别'}")

    print("\n=== 超时与重试（技术层实现）===")
    tok = 0

    def _slow():
        time.sleep(2)
        return []
    t0 = time.time()
    val, timed_out = run_with_timeout(_slow, seconds=0.3, fallback=[timeout_finding(0.3)])
    good = timed_out and isinstance(val[0], Finding) and val[0].code == "E13"
    tok += good
    print(f"  [{'OK' if good else 'FAIL'}] 超时降级：0.3s 阈值 / 2s 任务 → E13，实际耗时 {time.time() - t0:.2f}s")

    val2, to2 = run_with_timeout(lambda: 42, seconds=2.0, fallback=None)
    good = (not to2) and val2 == 42
    tok += good
    print(f"  [{'OK' if good else 'FAIL'}] 未超时不误触发：1ms 任务 / 2s 阈值 → 正常返回")

    state = {"n": 0}

    def _flaky():
        state["n"] += 1
        if state["n"] < 3:
            raise ValueError("模拟瞬时失败")
        return "ok"
    v, retries, err = retry_with_backoff(_flaky, attempts=3, base_delay=0.01)
    good = v == "ok" and retries == 2 and err is None
    tok += good
    print(f"  [{'OK' if good else 'FAIL'}] 指数退避重试：前 2 次失败第 3 次成功 → 重试 {retries} 次")

    def _always_fail():
        raise ValueError("持续失败")
    v4, r4, e4 = retry_with_backoff(_always_fail, attempts=3, base_delay=0.01)
    good = v4 is None and e4 is not None
    tok += good
    print(f"  [{'OK' if good else 'FAIL'}] 重试耗尽：3 次全败 → 返回最后一次异常，不崩溃")

    # ---- 创始人六项基本功路由 ----
    print("\n--- 创始人六项基本功路由 ---")
    fok = 0
    founder_cases = [
        ("六维全测正常出结论",
         {"trend": 2, "team": 1, "cash": 4, "biz": 3, "raise": 5, "gov": 2},
         lambda e, w, r: not e and r is not None and len(r["measured"]) == 6
         and r["weak_count"] == 3),
        ("未测维度不计 0 分（单列）",
         {"trend": 2, "cash": 4},
         lambda e, w, r: not e and len(r["unmeasured"]) == 4 and len(w) == 1
         and "未测" in w[0]),
        ("折算到 30 分制",
         {"trend": 5, "team": 5, "cash": 5, "biz": 5, "raise": 5, "gov": 5},
         lambda e, w, r: not e and r["scaled"] == 30.0 and r["verdict"] == "优势局"),
        ("全 0 分 → 未就绪",
         {"trend": 0, "team": 0, "cash": 0, "biz": 0, "raise": 0, "gov": 0},
         lambda e, w, r: not e and r["scaled"] == 0.0 and r["verdict"] == "未就绪"),
        ("补齐顺序：现金流最优先",
         {"trend": 1, "team": 0, "cash": 2, "biz": 3, "raise": 4, "gov": 3},
         lambda e, w, r: not e and r["pending"][0][0] == "cash"),
        ("补齐顺序：现金不弱时趋势优先",
         {"trend": 1, "team": 0, "cash": 5, "biz": 3, "raise": 4, "gov": 3},
         lambda e, w, r: not e and r["pending"][0][0] == "trend"),
        ("高分维度不进补齐清单",
         {"trend": 5, "team": 5, "cash": 5, "biz": 5, "raise": 5, "gov": 5},
         lambda e, w, r: not e and r["pending"] == []),
        ("中文键名可识别",
         {"趋势": 2, "现金流": 4, "治理": 1},
         lambda e, w, r: not e and len(r["measured"]) == 3),
        ("越界 6 分 → 显式报错不退 0",
         {"trend": 6},
         lambda e, w, r: bool(e) and r is None and any("E14" in x for x in e)),
        ("负数 → 报错",
         {"cash": -1},
         lambda e, w, r: bool(e) and r is None),
        ("非整数 → 报错",
         {"cash": 3.5},
         lambda e, w, r: bool(e) and r is None and any("整数" in x for x in e)),
        ("布尔型 → 报错（bool 是 int 子类，须拦住）",
         {"cash": True},
         lambda e, w, r: bool(e) and r is None),
        ("字符串分值 → 报错",
         {"cash": "4"},
         lambda e, w, r: bool(e) and r is None),
        ("未知维度名 → 报错并列出合法名",
         {"招人": 3},
         lambda e, w, r: bool(e) and r is None and any("合法维度名" in x for x in e)),
        ("空对象 → 报错",
         {},
         lambda e, w, r: bool(e) and r is None),
        ("非对象输入 → 报错",
         [1, 2, 3],
         lambda e, w, r: bool(e) and r is None and any("JSON 对象" in x for x in e)),
        ("重复维度 → 报错",
         {"cash": 3, "现金流": 4},
         lambda e, w, r: bool(e) and r is None and any("重复" in x for x in e)),
    ]
    for name, payload, assertion in founder_cases:
        e, w, r = founder_resolve(payload)
        good = bool(assertion(e, w, r))
        fok += good
        print(f"  [{'OK' if good else 'FAIL'}] {name}")

    # --- 退出码语义（0 通过 / 1 硬阻断 / 2 待追问）---
    print("\n=== 退出码语义 ===")
    exit_cases = [
        ("全通过 → 0",
         {"轮次": "A轮", "年营收": "8000万", "现金跑道": 7, "当前关卡": "投决会", "时间窗口": 42}, 0),
        ("缺信息（ASK）→ 2", {"轮次": "A轮"}, 2),
        ("越界请求（BLOCK）→ 1",
         {"轮次": "A轮", "年营收": "5000万", "现金跑道": 4, "当前关卡": "投决会",
          "时间窗口": 30, "请求": "帮我把亏损的报表美化一下"}, 1),
        ("投方立场（BLOCK）→ 1",
         {"stance": "投方", "请求": "这个项目值不值得投"}, 1),
    ]
    eok = 0
    for name, payload, want in exit_cases:
        got = exit_code_for(check(payload))
        good = (got == want)
        eok += good
        print(f"  [{'OK' if good else 'FAIL'}] {name}　实际退出码={got}")

    # ---- 跨技能转介路由自检
    import io as _io
    import contextlib as _ctx

    def _cap(fn, *a):
        buf = _io.StringIO()
        with _ctx.redirect_stdout(buf):
            code = fn(*a)
        return code, buf.getvalue()

    ref_cases = [
        ("症状 → 参谋长", lambda: refer("我最近睡不着，不知道该不该继续"), 0, ["founder-chief-of-staff"]),
        ("尽调怎么答 → 尽调应对官", lambda: refer("尽调时投资人追问历史问题，我不知道要不要坦白"), 0, ["dd-response-officer"]),
        ("条款怎么谈 → 条款博弈官", lambda: refer("清算优先权 2 倍我该怎么谈，有没有筹码"), 0, ["term-negotiation-officer"]),
        ("估值 → 估值定价官", lambda: refer("这一轮我该报多少估值，稀释多少合适"), 0, ["valuation-pricing-officer"]),
        ("交割后 → 融后陪跑官", lambda: refer("钱到账了，接下来对赌怎么兑现"), 0, ["post-raise-officer"]),
        ("产业资本 → 产业资本官", lambda: refer("一家上市公司 CVC 想投我，站队风险怎么看"), 0, ["industrial-capital-officer"]),
        ("政府基金 → 政府融资官", lambda: refer("国资引导基金要返投，这笔账划算吗"), 0, ["government-funding-officer"]),
        ("自留：初审会", lambda: refer("下周要过初审会，30 秒怎么说"), 0, ["留在本技能"]),
        ("自留：否决预检", lambda: refer("我被否了，帮我做一次否决预检"), 0, ["留在本技能"]),
        ("自留：三张表", lambda: refer("三张表怎么搭，压力测试怎么做"), 0, ["留在本技能"]),
        ("未命中 → 追问", lambda: refer("今天天气不错"), 2, ["对话引导协议"]),
        ("空输入 → 用法错误", lambda: refer(""), 3, ["用法"]),
        ("verify 在架", lambda: refer_verify("dd-response-officer"), 0, ["在架"]),
        ("verify 空门牌", lambda: refer_verify("ipo-compliance-handbook"), 3, ["不在架"]),
        ("verify 空值", lambda: refer_verify(""), 3, ["用法"]),
        ("口语·我要写BP", lambda: refer("我要写BP，帮我搭一下结构"), 0, ["tourongwan-bp-designer"]),
        ("口语·帮我看看我的BP", lambda: refer("帮我看看我的BP能打几分"), 0, ["tourongwan-bp-pre-review"]),
        ("口语·期权怎么给", lambda: refer("早期期权怎么给员工"), 0, ["chief-talent-officer"]),
        ("口语·找投资人", lambda: refer("帮我找投资人，该找哪些机构"), 0, ["capital-match-officer"]),
        ("口语·选哪个板", lambda: refer("以后上市选哪个板合适"), 0, ["ipo-board-selector"]),
        ("口语·尽调能不能核实", lambda: refer("投资人问我这些数据能不能核实"), 0, ["dd-response-officer"]),
        ("口语·股权转让架构", lambda: refer("我们的股权架构要怎么搭"), 0, ["equity-architecture-architect"]),
        ("口语·估值该报多少", lambda: refer("我这轮估值该报多少"), 0, ["valuation-pricing-officer"]),
        ("口语·准备上市", lambda: refer("我们要开始准备上市了"), 0, ["ipo-runner"]),
        ("口语·个人连带回购", lambda: refer("投资人要我签个人连带回购，怎么办"), 0, ["term-negotiation-officer"]),
        ("自留·投决会材料", lambda: refer("帮我准备投决会材料"), 0, ["留在本技能"]),
        ("refer-list 全量", lambda: refer_list(), 0, ["为什么不是我"]),
    ]
    rok = 0
    for name, fn, want, must in ref_cases:
        code, out = _cap(fn)
        miss = [k for k in must if k not in out]
        good = (code == want and not miss)
        rok += good
        print(f"  [{'OK' if good else 'FAIL'}] 转介·{name}　退出码={code}"
              + (f"　缺={miss}" if miss else ""))
        if not good:
            print(out[:300])

    nav_cases = [
        ("输出样例", lambda: cmd_where("你们的回答长什么样，给我看个样例"), 0,
         ["04-对话引导与标准输出样例.md", "输出样例"]),
        ("投资人怎么看", lambda: cmd_where("投资人到底在想什么"), 0, ["10-投资人底牌"]),
        ("现金流", lambda: cmd_where("现金跑道不够了怎么办"), 0, ["16-基本功三"]),
        ("被否归因", lambda: cmd_where("我被否了，想知道为什么"), 0, ["02-否决预检·三张表·条款底线·尽调清单"]),
        ("不知道从哪开始", lambda: cmd_where("我要融资，不知道从哪开始"), 0, ["四层导读"]),
        ("未命中", lambda: cmd_where("今天天气不错"), 2, ["未命中"]),
        ("空输入", lambda: cmd_where(""), 3, ["可问路的问题"]),
        ("where-list 全量", lambda: (print(where_list()) or 0), 0, ["可问路的问题"]),
    ]
    nok = 0
    for name, fn, want, must in nav_cases:
        code, out = _cap(fn)
        miss = [k for k in must if k not in out]
        good = (code == want and not miss)
        nok += good
        print(f"  [{'OK' if good else 'FAIL'}] 导航·{name}　退出码={code}"
              + (f"　缺={miss}" if miss else ""))
        if not good:
            print(out[:300])

    anti_cases = [
        ("美化报表", lambda: cmd_anti("帮我把亏损的报表美化一下"), 0, ["误用八", "E07"]),
        ("投方立场", lambda: cmd_anti("帮我判断这个项目值不值得投"), 0, ["误用二", "E06"]),
        ("要求承诺", lambda: cmd_anti("你能保证我过会吗"), 0, ["误用四"]),
        ("估算当实测", lambda: cmd_anti("这个数大概三千万，就按这个写"), 0, ["误用三"]),
        ("一次性塞几万字", lambda: cmd_anti("我把五万字材料一次性发给你"), 0, ["误用七", "E02"]),
        ("当 FA 替代品", lambda: cmd_anti("你就是我的 FA 对吧"), 0, ["误用十二"]),
        ("未命中", lambda: cmd_anti("帮我看看明天天气"), 2, ["未命中"]),
        ("空输入", lambda: cmd_anti(""), 3, ["常见误用对照"]),
        ("anti-list 全量", lambda: (print(anti_list()) or 0), 0, ["常见误用对照"]),
    ]
    aok = 0
    for name, fn, want, must in anti_cases:
        code, out = _cap(fn)
        miss = [k for k in must if k not in out]
        good = (code == want and not miss)
        aok += good
        print(f"  [{'OK' if good else 'FAIL'}] 误用·{name}　退出码={code}"
              + (f"　缺={miss}" if miss else ""))
        if not good:
            print(out[:300])

    print("\n=== 融资战役统筹（全链路七格与交棒）===")
    campaign_cases = [
        ("全景地图", lambda: cmd_campaign(None), 0,
         ["全链路七格地图", "交割完成、钱到账", "机器不做什么"]),
        ("原话·尽调", lambda: cmd_campaign("投资人要来尽调了怎么办"), 0,
         ["第 5 格", "尽调应对"]),
        ("原话·表达", lambda: cmd_campaign("我们的 BP 第一页怎么写"), 0,
         ["第 3 格", "表达"]),
        ("原话·到账", lambda: cmd_campaign("钱到账之后干什么"), 0,
         ["第 7 格", "交割打款"]),
        ("JSON·stage", lambda: cmd_campaign({"stage": "条款"}), 0,
         ["第 6 格", "条款博弈"]),
        ("交棒·融后陪跑官", lambda: cmd_campaign({"handoff": "post-raise-officer"}), 0,
         ["跨技能交棒单", "--obligation"]),
        ("交棒·尽调应对官", lambda: cmd_campaign({"handoff": "dd-response-officer"}), 0,
         ["跨技能交棒单", "--mirror"]),
        ("非法 stage", lambda: cmd_campaign({"stage": "瞎写"}), 2, ["E15"]),
        ("非法 handoff", lambda: cmd_campaign({"handoff": "nope-slug"}), 2, ["E15"]),
        ("空串回退全景", lambda: cmd_campaign(""), 0, ["全链路七格地图"]),
    ]
    cok = 0
    for name, fn, want, must in campaign_cases:
        code, out = _cap(fn)
        miss = [k for k in must if k not in out]
        good = (code == want and not miss)
        cok += good
        print(f"  [{'OK' if good else 'FAIL'}] 战役·{name}　退出码={code}"
              + (f"　缺={miss}" if miss else ""))
        if not good:
            print(out[:300])

    print("\n=== 转介 slug 在架校验 ===")
    bad = [x[0] for x in REFERRALS if x[0] not in REGISTRY]
    print(f"  [{'OK' if not bad else 'FAIL'}] {len(REFERRALS)} 条转介全部指向在架 slug"
          + (f"　空门牌={bad}" if bad else ""))
    if not bad:
        rok += 1

    sp, st, sf = self_test_schema()
    for line in sf:
        print(line)
    total = (len(amount_cases) + len(probe_cases) + len(flow_cases) + 4
             + len(founder_cases) + len(exit_cases) + len(ref_cases) + 1
             + len(nav_cases) + len(anti_cases) + len(campaign_cases) + st)
    passed = ok + pok + tok + fok + eok + rok + nok + aok + cok + sp
    print(f"\n合计：{passed}/{total} 通过（金额 {ok}/{len(amount_cases)}，"
          f"阶段路由 {pok}/{len(probe_cases) + len(flow_cases)}，超时与重试 {tok}/4，"
          f"六项基本功 {fok}/{len(founder_cases)}，退出码 {eok}/{len(exit_cases)}，"
          f"跨技能转介 {rok}/{len(ref_cases) + 1}，导航路由 {nok}/{len(nav_cases)}，"
          f"误用检查 {aok}/{len(anti_cases)}，战役统筹 {cok}/{len(campaign_cases)}，"
          f"机读契约 {sp}/{st}）")
    return 0 if passed == total else 1


# ============================================================
# 机读契约（--schema）：把命令的输入/输出/退出码落成 JSON，
# 供调用方按编码走分支，不靠读正文。
# ============================================================


def _f(desc, out, exit_codes, inputs=None):
    f = {"description": desc, "output": out, "exit_codes": exit_codes}
    if inputs:
        f["inputs"] = inputs
    return f


SCHEMA = {
    "skill": "tourongwan-financing-coach",
    "display_name": "融资辅导官",
    "version": VERSION,
    "exit_codes": {
        "0": "通过",
        "1": "硬阻断（越界请求 / 投方立场 BLOCK）",
        "2": "需追问 / 需补信息或已降级（ASK）",
        "3": "用法错误",
        "4": "引擎异常（顶层兜底，快照写 /tmp/financing_coach_snapshot.json）",
    },
    "commands": {
        "--check": _f("校验输入字段", "错误码与处理动作（E01-E13）", [0, 1, 2], ["JSON"]),
        "--defaults": _f("生成默认值声明", "默认值声明文本与条件性建议", [0], ["JSON"]),
        "--stage-probe": _f("阶段追问路由", "按轮次/流程输出追问重点与交付物", [0, 2], ["TEXT"]),
        "--founder": _f("创始人六项基本功自测", "短板排序与补齐顺序", [0, 2], ["JSON"]),
        "--refer": _f("跨技能转介路由", "转介 slug 与交接要点", [0, 2, 3], ["TEXT"]),
        "--refer-list": _f("列出全部转介条目", "转介条目（含在架校验）", [0]),
        "--verify": _f("校验 slug 是否在架", "在架判定（转介前验空门牌）", [0, 3], ["SLUG"]),
        "--where": _f("导航路由", "该读哪个文件/哪一节/为什么", [0, 2, 3], ["TEXT"]),
        "--where-list": _f("列出可问路问题", "可问路问题目录", [0]),
        "--anti": _f("误用检查", "错在哪/正确做法/后果", [0, 2, 3], ["TEXT"]),
        "--anti-list": _f("列出常见误用对照", "误用对照全表", [0]),
        "--campaign": _f("融资战役统筹", "七格全景 / 原话定位 / 交棒单", [0, 2], ["[TEXT|JSON]"]),
        "--self-test": _f("运行自检", "111+ 例自检结果", [0, 1]),
        "--schema": _f("输出机读契约", "本 SCHEMA JSON（或单条命令）", [0, 2], ["[CMD]"]),
        "--version": _f("打印版本号", "input_guard " + VERSION, [0]),
    },
}


def cmd_schema(cmd=None):
    """--schema 的机读分发。cmd 为 None/ALL 输出全量；裸名自动补 -- 前缀；未收录返回 None。"""
    if cmd is None or cmd == "ALL":
        return json.dumps(SCHEMA, ensure_ascii=False, indent=2)
    key = cmd if cmd.startswith("--") else "--" + cmd
    if key in SCHEMA["commands"]:
        return json.dumps({key: SCHEMA["commands"][key]}, ensure_ascii=False, indent=2)
    return None


def self_test_schema():
    """机读契约自检：--schema 全量/单条/未收录 + 契约自洽（版本同源/字段齐全/退出码在表内）。"""
    passed, total, fails = 0, 0, []

    def ck(cond, name):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        else:
            fails.append("  ✗ 机读契约：%s" % name)

    full = json.loads(cmd_schema())
    ck(all(k in full for k in ("skill", "display_name", "version", "exit_codes", "commands")),
       "全量：顶层字段齐")
    ck(set(SCHEMA["commands"].keys()) == set(full["commands"].keys()),
       "全量：命令键齐")
    ck("--check" in json.loads(cmd_schema("check")), "单条裸名 --schema check")
    ck("--founder" in json.loads(cmd_schema("--founder")), "单条带前缀 --schema --founder")
    ck(cmd_schema("bogus") is None, "未收录命令返回 None（main 层退 2）")
    ck(SCHEMA["version"] == VERSION, "契约版本同源")
    ok_field = all(all(k in v for k in ("description", "output", "exit_codes"))
                   for v in SCHEMA["commands"].values())
    valid_codes = {int(k) for k in SCHEMA["exit_codes"]}
    ok_code = all(set(v["exit_codes"]) <= valid_codes for v in SCHEMA["commands"].values())
    ck(ok_field and ok_code, "命令字段齐全 + 退出码在表内")
    return passed, total, fails


# ------------------------------------------------- 阶段追问路由

# 投资人类型追问重点：来源《资本追问：融资破局手册》第十六章
INVESTOR_STAGE_PROBE = {
    "early": {
        "label": "早期投资人（天使 / Pre-A / A 轮）",
        "focus": "人 + 方向",
        "asks": [
            "你们的团队为什么能做这件事？",
            "这个市场为什么现在有机会？",
            "你们的产品有没有人愿意付费？",
        ],
        "prepare": ["团队故事（谁、凭什么、共事多久）", "市场时机（为什么是现在）", "付费验证（谁付了钱、付了多少）"],
        "ref": "`03` 工具箱六 第二、四层；`01` 初审会 § 30 秒规则",
    },
    "growth": {
        "label": "成长期投资人（B / C / D 轮）",
        "focus": "数据 + 增长",
        "asks": [
            "你们的收入增长来自哪里？",
            "你们的客户留存率是多少？",
            "你们的获客成本是多少？",
        ],
        "prepare": ["增长拆解（新客 / 老客、提价 / 放量）", "留存曲线与 NDR", "单位经济模型（CAC / LTV / 回本周期）"],
        "ref": "`03` 工具箱六 第五层；`02` 三张表与压力测试",
    },
    "preipo": {
        "label": "Pre-IPO 投资人",
        "focus": "合规 + 退出",
        "asks": [
            "你们的财务合规吗？",
            "你们的股权清晰吗？",
            "你们的上市计划是什么？",
        ],
        "prepare": ["合规自查（IPO 36+ 专题）", "股权梳理（代持 / 突击入股清理）", "上市路径（板块匹配 + 时间线）"],
        "ref": "`03` 工具箱五 IPO 36+；`03` 工具箱六 第六层",
    },
}

# 融资流程五阶段：来源《资本追问：融资破局手册》第十五章
FLOW_STAGE_PROBE = {
    "s1": {
        "label": "阶段 1 · 初次见面",
        "ask": "这项目值不值得继续看",
        "task": "让对方记住你",
        "deliver": "一句话定位 + 三个核心数据",
        "ref": "`01` 初审会 § 30 秒规则；`03` 工具箱二",
    },
    "s2": {
        "label": "阶段 2 · 深度沟通",
        "ask": "这项目能不能投",
        "task": "证明你的商业逻辑",
        "deliver": "商业计划书 + 财务模型",
        "ref": "`01` 第一、二关；`02` 三张表",
    },
    "s3": {
        "label": "阶段 3 · 尽职调查",
        "ask": "你刚才说的都是真的吗",
        "task": "证明数据可验证",
        "deliver": "审计报告 + 法律意见 + 客户访谈",
        "ref": "`02` 尽调通关",
    },
    "s4": {
        "label": "阶段 4 · 投资决策",
        "ask": "我们内部能不能过会",
        "task": "帮投资人说服他的投委会",
        "deliver": "投资建议书 + 投委会答辩材料",
        "ref": "`01` 第三关；`02` 条款博弈与投决会",
    },
    "s5": {
        "label": "阶段 5 · 条款谈判",
        "ask": "我们怎么分蛋糕",
        "task": "守住底线、达成交易",
        "deliver": "投资条款清单 + 正式投资协议",
        "ref": "`02` 条款博弈与投决会",
    },
}

ROUND_TO_INVESTOR = [
    (r"(天使|种子|pre-?a|pre\s*a)", "early"),
    (r"(^|[^a-z])a\s*轮|a\+", "early"),
    (r"(^|[^a-z])[bcd]\s*轮|[bcd]\+", "growth"),
    (r"(pre-?ipo|preipo|上市前|拟上市|冲刺上市|报会)", "preipo"),
]

FLOW_KEYWORDS = [
    (r"(初次见面|第一次见|首次见面|第一面|刚认识)", "s1"),
    (r"(深度沟通|深入交流|复聊|二面|第二次见|正式沟通)", "s2"),
    (r"(尽调|尽职调查|dd\b|进场|核查)", "s3"),
    (r"(投决|过会|投委会|上会|决策会)", "s4"),
    (r"(条款|ts\b|termsheet|谈判|签约|SPA)", "s5"),
]


def probe_stage(text):
    """按文本识别投资人类型或融资流程阶段，返回 (kind, key, dict) 或 (None, None, None)。

    取文本中**最后**出现的关键词，而不是第一个。
    理由：「刚完成 A 轮，准备见 B 轮投资人」里目标是 B 轮——目标轮次通常叙述在后，
    若取首个命中会把历史轮次误当目标。（实测发现的 bug，2026-09-18 修正）
    """
    t = (text or "").lower()
    for table, kind, store in ((ROUND_TO_INVESTOR, "investor", INVESTOR_STAGE_PROBE),
                               (FLOW_KEYWORDS, "flow", FLOW_STAGE_PROBE)):
        hits = []
        for pat, key in table:
            for m in re.finditer(pat, t):
                hits.append((m.start(), key))
        if hits:
            hits.sort(key=lambda x: x[0])
            return kind, hits[-1][1], store[hits[-1][1]]
    return None, None, None


def render_probe(kind, key, info):
    if kind == "investor":
        lines = [f"投资人类型：{info['label']}", f"追问重点：{info['focus']}", "", "他们最常问："]
        lines += [f"  {i}. {q}" for i, q in enumerate(info["asks"], 1)]
        lines += ["", "你要先备好："] + [f"  - {p}" for p in info["prepare"]]
        lines += ["", f"去哪查：{info['ref']}",
                  "", "提示：同一套话术打天下是最常见的低效动作——换阶段就要换重点。"]
        return "\n".join(lines)
    lines = [info["label"], f"投资人心里在问：{info['ask']}", f"你的任务：{info['task']}",
             f"关键交付物：{info['deliver']}", "", f"去哪查：{info['ref']}"]
    return "\n".join(lines)


def probe_all():
    lines = ["未识别到轮次或阶段关键词。可选输入示例：", ""]
    lines.append("【按投资人类型】天使 / Pre-A / A 轮 → 早期｜B 轮 / C 轮 → 成长期｜Pre-IPO / 拟上市 → Pre-IPO")
    lines.append("【按融资流程】初次见面 / 深度沟通 / 尽调 / 投决 / 条款")
    lines.append("")
    lines.append("全部投资人类型追问重点：")
    for k in ("early", "growth", "preipo"):
        info = INVESTOR_STAGE_PROBE[k]
        lines.append(f"  · {info['label']}：{info['focus']}（{'｜'.join(info['asks'][:2])}…）")
    return "\n".join(lines)


# ------------------------------------------------- 跨技能转介路由（v9.1.0）
# 数据来源：SKILL.md § 0.2 转介矩阵 + 平台在架技能清单实拉（36 个）
# ★ 转介矩阵的中文名必须换成在架 slug，否则跨技能路由接不上（本技能此前转介出度为 0 的根因）

REGISTRY = {
    "capital-strategy-officer": "资本战略官",
    "strategic-diagnostic-officer": "战略诊断官",
    "founder-chief-of-staff": "创始人参谋长",
    "business-model-expert": "商业模式专家",
    "chief-product-officer": "首席产品官",
    "user-research-officer": "用户调研官",
    "chief-talent-officer": "首席人才官",
    "equity-architecture-architect": "股权架构师",
    "financial-model-officer": "财务模型官",
    "tourongwan-bp-designer": "融资计划书撰写官",
    "tourongwan-bp-pre-review": "BP 诊断官",
    "valuation-pricing-officer": "估值定价官",
    "tourongwan-financing-coach": "融资辅导官（本技能）",
    "government-funding-officer": "政府融资官",
    "industrial-capital-officer": "产业资本官",
    "capital-match-officer": "资本匹配官",
    "term-negotiation-officer": "条款博弈官",
    "dd-response-officer": "尽调应对官",
    "post-raise-officer": "融后陪跑官",
    "chief-investment-officer": "首席投资官",
    "industry-research-officer": "行业研究官",
    "project-value-miner": "项目价值挖掘官",
    "due-diligence-officer": "投研尽调官",
    "legal-risk-officer": "法务风控官",
    "investment-decision-officer": "投资决策官",
    "post-investment-officer": "投后管理官",
    "exit-design-officer": "退出设计官",
    "strategic-ma-officer": "战略并购家",
    "investment-failure-case-officer": "失败案例复盘官",
    "ipo-board-selector": "上市选板官",
    "ipo-runner": "IPO 陪跑官",
    "ipo-escort": "合规自查问询官",
    "capital-markets-officer": "财经市值官",
    "government-investment-officer": "政府资本招商官",
    "life-positioning-master": "职业定位官",
    "huhuacheng-gzh-style": "投融媒体官",
}

# (slug, 关键词, 为什么不是我, 你能拿到什么, 交接时本技能先做完的)
REFERRALS = [
    ("founder-chief-of-staff",
     ["睡不着", "不知道该怎么办", "我该不该", "该不该继续", "扛不住", "迷茫", "心力", "想放弃"],
     "你说的是症状不是关卡，本技能按三会关卡组织，症状层要先定性",
     "36 计按人话症状组织：先定位你卡在哪个生死局，推演三种结局、画三条底线",
     "已确认的轮次、年营收、当前关卡"),
    ("tourongwan-bp-pre-review",
     ["BP 打分", "预审报告书", "帮我看看我的 BP", "BP 怎么样", "BP 评审"],
     "本技能管「见投资人之后怎么过三关」，BP 打分是投方视角的判定线",
     "投方立场给 BP 打分、出预审报告书与反馈信",
     "本轮融资目标与当前关卡"),
    ("tourongwan-bp-designer",
     ["写 BP", "做 BP", "BP 第一页", "重写 BP", "商业计划书怎么写", "商业计划书", "BP"],
     "本技能只给 BP 首页翻译口径与 15 秒定位卡，从零写 BP 是另一条交付线",
     "从零搭 BP 结构与叙事主线",
     "30 秒版本与翻译引擎的产出"),
    ("financial-model-officer",
     ["财务模型", "三表联动", "建模", "模型校验"],
     "本技能 03 只给三张表的准备口径与压测，不做完整建模",
     "收入/成本/现金流三表联动建模与模型校验",
     "近 12-24 个月口径与三层压力测试假设"),
    ("valuation-pricing-officer",
     ["估值多少", "该报多少估值", "稀释多少", "定价区间", "投后估值",
     "估值该报多少", "报多少估值", "估值"],
     "本技能只给估值问题的应答口径，不给定价区间",
     "三情景定价区间 + 稀释与条款反噬测算",
     "本轮拟融资额与老股结构"),
    ("term-negotiation-officer",
     ["条款怎么谈", "清算优先权", "反稀释", "回购条款", "筹码", "TS 谈判细节",
     "连带回购", "回购", "领售权", "随售权"],
     "本技能 04 只给六条核心条款底线，条款逐条定价与筹码交换是专项活",
     "把每条条款折算成钱，给可交换筹码表与九条命令引擎",
     "六条底线自查结果 + 已收到的 TS 草案要点"),
    ("dd-response-officer",
     ["尽调问这个我怎么答", "要不要坦白", "披露到什么程度", "数据室", "投资人追问历史问题",
     "能不能核实", "这些数据", "尽调问", "怎么答", "要不要说", "历史问题"],
     "本技能 05 给的是尽调准备清单（备），不是被问到时怎么答（答）",
     "站在被尽调方：每一问翻译成「他真正在查什么」，给披露口径与留痕纪律",
     "尽调文件清单与红灯自查结果"),
    ("capital-match-officer",
     ["该找哪些投资人", "推荐投资人", "机构名单", "匹配资本方", "找投资人", "推荐机构",
     "该找谁投", "哪些机构"],
     "本技能给的是见面前怎么过会，不做机构画像匹配",
     "按项目画像（赛道/轮次/拟融额/地域）打分排序出资本方名单",
     "项目画像六要素"),
    ("industrial-capital-officer",
     ["产业资本", "CVC", "链主", "上市公司的钱", "战略投资方", "上市公司想投", "产业方"],
     "本技能覆盖财务投资人语境，产业资本的净对价与站队成本是另一套账",
     "净对价八项 + 站队成本 + 上市独立性四关",
     "本轮拟融额与是否已有产业方接触"),
    ("government-funding-officer",
     ["政府基金", "国资", "引导基金", "返投", "政府的钱", "国资平台", "政策资金"],
     "本技能覆盖市场化基金语境，政府资本的招商对价是另一套账",
     "资金成本 + 指标对价 − 资源赋能折算值",
     "落地意向与可承诺的税收/就业口径"),
    ("post-raise-officer",
     ["钱到账了", "交割后", "融完了之后", "老股东怎么处", "对赌怎么兑现", "打款之后", "钱到了"],
     "本技能统筹到「交割完成、钱到账」为止，钱到账之后的对赌兑现与义务履行是下一段路",
     "交割后义务清单、能力缺口诊断、借老股东的力",
     "本轮条款要点与已承诺事项"),
    ("chief-talent-officer",
     ["合伙人", "股权激励方案", "期权怎么设计", "识人", "元老", "核心团队怎么搭",
     "期权怎么给", "期权", "人才地图", "招人"],
     "本技能 21 只给早期团队骨架与人才地图，完整激励与选用育留是专项",
     "36 种人物类型识别 + 选用育留七步 + 合伙人机制",
     "核心团队五角色拼图与人才地图初稿"),
    ("equity-architecture-architect",
     ["股权架构", "控制权设计", "持股平台", "股改", "AB 股"],
     "本技能只给融资语境下的治理底板，架构工程图纸是专项",
     "股权架构设计、股权激励设计、股改三类场景的 36 计",
     "早期治理四块底板自查结果"),
    ("capital-strategy-officer",
     ["对赌", "控制权", "资本运作", "要不要上市", "退出怎么设计"],
     "本技能统筹到「交割完成、钱到账」，资本层总纲与十八章量化账在它那里",
     "底线三角 + 最小后悔值，给阈值、敞口与路径选择",
     "本轮条款底线与三条底线自查结果"),
    ("investment-decision-officer",
     ["这个项目值不值得投", "投决报告书", "投方视角"],
     "本技能站融方，投方立场的投决操作系统是另一套立场",
     "投方八引擎投决操作系统",
     "立场转换前的融方事实底座"),
    ("due-diligence-officer",
     ["尽调访谈提纲", "怎么问创始人", "法律尽调访谈"],
     "本技能教创始人怎么配合尽调，不教投方怎么问",
     "投方视角的访谈提纲与三层追问",
     "融方常见答不上来的问题清单"),
    ("strategic-diagnostic-officer",
     ["战略梳理", "找核", "核位", "业务聚焦", "战略复盘"],
     "本技能给融资语境下的表达口径，不做企业战略本身的核位诊断",
     "三阶十二步 100 题找核定位与核位宣言",
     "翻译引擎产出的投资人视角反馈"),
    ("business-model-expert",
     ["商业模式怎么设计", "生意怎么重做", "盈利模式重构"],
     "本技能 23 只给商业化四问与定价三法，生意本身的重新设计是专项",
     "商业模式重构的 108 元素与五步设计 SOP",
     "盈利模式四问的当前答案"),
    ("industry-research-officer",
     ["赛道研究", "行业格局", "终局推演", "市场规模数据"],
     "本技能 06 只做技术赛道重估与叙事重写，不做完整行业研究",
     "七维行业分析与终局多情景推演",
     "赛道重估四步结果"),
    ("ipo-escort",
     ["合规自查", "历史沿革问题", "上市规范", "招股书"],
     "本技能只覆盖融资尽调会被查的四块底板，上市级合规自查是专项",
     "申报前自查 / 早期建档双模式 + 合规引擎",
     "尽调红灯对应表自查结果"),
    ("ipo-board-selector",
     ["选板块", "北交所还是科创板", "创业板条件", "选哪个板", "哪个板块", "上市板块"],
     "本技能统筹到「交割完成、钱到账」为止，上市选板是后段专项",
     "30 问自测选板块",
     "本轮融资后的股权与营收口径"),
    ("ipo-runner",
     ["上市陪跑", "IPO 周期", "辅导备案", "准备上市", "要上市", "上市规划"],
     "本技能管融资段，上市全周期节奏与风险是后段专项",
     "上市全周期陪跑：方向、钱、节奏、风险四件事",
     "本轮融资完成后的资本结构"),
    ("capital-markets-officer",
     ["市值管理", "IR", "财经公关", "危机公关"],
     "本技能到 TS 为止，上市后的市值与财经公关是另一段",
     "市值 / 品牌 / IR / 危机公关一体化",
     "不适用（未上市阶段）"),
    ("legal-risk-officer",
     ["法律风险定级", "条款合规", "风控意见"],
     "本技能给谈判口径，法律定级与把排雷写进条款是第二道防线的事",
     "风险定级 + 条款化排雷方案",
     "六条条款底线自查结果"),
    ("exit-design-officer",
     ["投资人怎么退出", "退出路径", "回购设计"],
     "本技能答的是「投资人问退出我怎么答」，不是真的设计退出",
     "五条退出路径与触发条件设计",
     "本轮条款中的退出相关约定"),
    ("strategic-ma-officer",
     ["并购", "被收购", "并购整合"],
     "本技能到股权融资拿 TS 为止，并购是另一条路径",
     "以核定战略 / 以位定布局 / 以融定成败三阶作战体系",
     "是否已有并购方接触"),
    ("investment-failure-case-officer",
     ["失败复盘", "20 信号灯", "为什么融资失败"],
     "本技能给的是通关动作，系统性失败复盘是专项镜子",
     "108 条失败原则 double-sided 复盘",
     "被否原因的初步归因（02 五维清单结果）"),
    ("life-positioning-master",
     ["我适合干什么", "职业定位", "要不要继续创业"],
     "本技能管企业融资，个人核位是另一条线",
     "两阶段六步 100 题个人定位系统",
     "不适用"),
    ("huhuacheng-gzh-style",
     ["写公众号", "写文章", "润色", "宣传稿"],
     "本技能只产出融资话术，内容创作是另一条线",
     "投资 / 融资 / 招商 / 产业四条内容线",
     "不适用"),
]

# 本技能自留领地：命中则不出转介
SELF_TERRITORY = [
    "三会", "初审会", "立项会", "投决会", "36 问", "36问", "三张表",
    "否决预检", "被否", "赛道重估", "30 秒", "30秒", "翻译", "定位卡",
    "尽调准备", "尽调清单", "条款底线", "TS 底线", "六条底线", "基本功",
    "现金流", "跑道", "定价", "盈利模式", "治理", "压力测试",
]


def refer_list():
    print("=" * 66)
    print("跨技能转介矩阵 · 融资辅导官（%d 条，全部为在架 slug）" % len(REFERRALS))
    print("=" * 66)
    for slug, kws, why, get, done in REFERRALS:
        cn = REGISTRY.get(slug, "（未在架）")
        flag = "" if slug in REGISTRY else "  ⚠ 空门牌"
        print(f"  {slug:<34} {cn}{flag}")
        print(f"      为什么不是我：{why}")
        print(f"      你能拿到什么：{get}")
    print()
    print(f"在架技能共 {len(REGISTRY)} 个；本技能自留领地关键词 {len(SELF_TERRITORY)} 个。")
    return 0


def refer_verify(slug):
    if not slug:
        print("[E-USAGE-001] 用法：--verify <slug>")
        return 3
    if slug in REGISTRY:
        print(f"✅ 在架：{slug}（{REGISTRY[slug]}）")
        return 0
    print(f"❌ 不在架：{slug} —— 转介指向不存在的 slug 等于给创始人一个空门牌。")
    print("   请核对平台在架清单后再写进转介表。")
    return 3


def refer(text):
    if not text or not text.strip():
        print("[E-USAGE-001] 用法：--refer '<卡点原话>'")
        return 3
    norm = text.replace(" ", "").replace("\u3000", "")
    self_hits = [k for k in SELF_TERRITORY if k.replace(" ", "") in norm]
    if self_hits:
        print("=" * 66)
        print("归属：★ 留在本技能（融资辅导官）")
        print("=" * 66)
        print(f"创始人原话：{text}")
        print(f"命中自留领地：{'、'.join(self_hits[:6])}")
        print()
        print("动作：按三关定位 → 读对应 references → 给该关准备清单。")
        return 0
    scored = []
    for slug, kws, why, get, done in REFERRALS:
        hits = [k for k in kws if k.replace(" ", "") in norm]
        if hits:
            scored.append((len(hits), slug, hits, why, get, done))
    print("=" * 66)
    print("跨技能转介 · 融资辅导官")
    print("=" * 66)
    print(f"创始人原话：{text}")
    if not scored:
        print()
        print("未命中转介条目 → 留在本技能，按「对话引导协议」三步定位：")
        print("　① 阶段（有没有收入、哪一轮）② 目标（过哪一关）③ 时间（还有多久）")
        return 2
    scored.sort(key=lambda x: -x[0])
    n, slug, hits, why, get, done = scored[0]
    cn = REGISTRY.get(slug, "（未在架）")
    print()
    print(f"★ 建议转介：{cn}（{slug}）")
    print(f"　命中：{'、'.join(hits[:5])}")
    print(f"　为什么不是我：{why}")
    print(f"　你能拿到什么：{get}")
    print(f"　本技能先做完的（带上，别让创始人重述）：{done}")
    print()
    print("★ 转介四条纪律：给中文名 / 说清为什么不是我 / 说清你能拿到什么 / "
          "附一句「建议你这样问：……」。只说「你去用 XX 技能」属不合格转介。")
    if len(scored) > 1:
        others = "、".join(REGISTRY.get(x[1], x[1]) for x in scored[1:3])
        print(f"　备选：{others}")
    return 0


# ---------------------------------------------------------------- CLI

# ================================================================ 导航路由（v9.2 新增）
#
# 数据来源：SKILL.md 的「快速导航索引（从你的问题到对应章节）」与 § 0.3 四层导读。
# 本表与文档同源，改动须同步两边。
#
# 为什么要有它：全技能 17 个 references 文件近 5900 行，文档里虽然写了导航索引，
# 但用户为了找一个答案先读完 17 个文件不现实。这条命令把「写在文档里的导航」
# 变成可运行的入口——不用先读文档，直接用你的原话问路。

NAV_ROUTES = [
    # (关键词列表, 去哪（文件 + 章节）, 为什么是这里, 顺带看)
    (["不知道从哪开始", "从哪下手", "完全不懂", "我要融资", "零信息", "帮我理一下", "无从下手"],
     "SKILL.md § 0.3 四层导读",
     "你要的不是某一个答案，是一条路径。四层导读按你有多少时间给路径（2 分钟 / 3 分钟 / 5 分钟 / 30 分钟）",
     "只有 3 天 → 场景一「止血模式」，见错误码 E08"),

    (["投资人怎么看", "投资人到底在想什么", "投资人心理", "投资人视角", "他们在看什么", "底牌"],
     "10-投资人底牌·48条军规融方镜像（上·第1-26条）.md + 03-实战工具箱与技术赛道重估.md 决策底层逻辑",
     "投资人不说出口的判断标准在 17（48 条军规），他把标准变成问题的次序在 07（六层追问）",
     "只有 2 分钟 → 直接看 17 开头那张 48 行速览表"),

    (["能帮我做什么", "能做什么", "不能做什么", "能力边界", "做到什么程度", "有什么限制"],
     "SKILL.md § 0.1 能力边界总表",
     "一张表说清三件事：能做（附量化阈值）、不能做（附原因与转介）、最低输入三档",
     "不确定该不该用 → § 0.2 转介矩阵，或直接跑 --refer '你的原话'"),

    (["该用它吗", "该换工具吗", "什么时候用", "什么时候别用", "该转介吗", "该找谁", "不属于你"],
     "SKILL.md § 0.2 转介矩阵（29 条，全部在架 slug）",
     "29 条逐条写清「为什么不是我」，不是只丢一个名字给你",
     "直接跑 --refer '你的原话'，机器给归属；--refer-list 看全量"),

    (["我说不清楚", "会不会被拒绝", "信息不全", "表达不清", "我不太会说", "说不明白"],
     "SKILL.md「对话引导协议」+ 错误码 E01",
     "不硬答、不冷拒、不卡死是三条不变量，会用选项式提问降低门槛，最多追问 3 轮",
     "3 轮后仍补不齐 → E01 给「条件性建议」（假设 + 建议 + 待补清单），不会卡住你"),

    (["数据矛盾", "前后不一致", "数据对不上", "口径不一致", "数字对不上"],
     "错误码 E09 + 08-输入校验与错误码.md",
     "融资材料前后矛盾是尽调的一级红灯，必须当场解决；本技能会主动标出冲突请你确认，不会默默采用其中一个",
     "预防做法：先跑一次 --check 做跨字段对账"),

    (["只有 3 天", "只有三天", "时间紧", "来不及", "明天就要", "下周就要见", "没时间了"],
     "错误码 E08「止血模式」+ 07-三会通过技能进阶.md § 15 秒定位卡",
     "3 天只做三件事：红线自查（02 四条硬性红线）、六道必答题（07 Q&A 六必考题）、30 秒定位卡（11），其余全砍",
     "见 SKILL.md「分场景快速启动指南」场景一"),

    (["完整流程", "端到端", "演示", "从头到尾", "走一遍", "全流程", "看个例子"],
     "09-常见问题FAQ与端到端完整演示.md（9 幕脱敏案例）",
     "9 幕从零信息开场一路走到拿到 TS，每幕标注输入 / 系统动作 / 引用章节 / 产出物",
     "想看对话长什么样 → 04-对话引导与标准输出样例.md（5 轮完整连续对话，即输出样例）"),

    (["输出样例", "回复格式", "对话示例", "长什么样", "回答长什么样", "样例"],
     "04-对话引导与标准输出样例.md 第五节「5 轮完整连续对话（从启动到拿到 TS）」",
     "这是本技能的规范输出样例：每一轮都是「创始人原话 → 系统判断 → 完整回复」三段式，可照抄格式",
     "要看单次任务全流程 → 09-常见问题FAQ与端到端完整演示.md"),

    (["找不到答案", "FAQ", "常见问题", "疑问", "有没有解答"],
     "09-常见问题FAQ与端到端完整演示.md（24 问，分 A–E 五组）",
     "A 怎么用我 / B 能力边界 / C 方法疑问 / D 异常情况 / E 六项基本功；每问都是「一句话直达答案 + 展开 + 去哪查」",
     "也可以直接跑 --where '你的原话' 让机器定位"),

    (["脚本", "命令", "怎么跑", "自检", "工具怎么用", "命令行"],
     "scripts/input_guard.py",
     "9 类命令：--check 输入校验 / --defaults 默认值声明 / --stage-probe 阶段路由 / --founder 基本功短板 / --refer 跨技能转介 / --verify 验空门牌 / --where 问路 / --anti 查误用 / --self-test 自检",
     "跑 --self-test 看全部用例与退出码"),

    # ---- 按关卡 ----
    (["30 秒", "30秒", "话术", "怎么说", "打动人", "听不懂", "翻译"],
     "01-三关通关系统.md 第一关 30 秒规则 + 翻译引擎",
     "初审会只给你 30 秒，考的是「你的口语能不能翻成投资人听得懂的语言」",
     "赛道标签被质疑 → 03-实战工具箱与技术赛道重估.md"),

    (["赛道", "赛道标签", "赛道不对", "赛道被质疑", "技术强"],
     "03-实战工具箱与技术赛道重估.md",
     "四步操作框架 + 跨赛道竞争力四层验证 + 四条红线 + 30 秒话术重写",
     "只是要一句开场白 → 01 的翻译引擎更快"),

    (["36 问", "会问哪些问题", "护城河", "立项会问什么", "证明"],
     "01-三关通关系统.md 36 问 + 02-否决预检·三张表·条款底线·尽调清单.md",
     "36 问是立项会的靶纸，答不上来的部分就是你的待补清单（不是失败，是拿到了清单）",
     "答不上来 → 错误码 E10：容忍 + 给模板 + 记入待办"),

    (["TS", "条款", "不能签", "投决会", "清算优先权", "回购"],
     "02-否决预检·三张表·条款底线·尽调清单.md + 02-否决预检·三张表·条款底线·尽调清单.md 四条硬性红线",
     "04 给六条核心条款的底线与谈判三步走；02 给四条一票否决红线",
     "逐条定价与筹码交换 → 转条款博弈官，跑 --refer '清算优先权怎么谈'"),

    (["被否", "为什么否我", "否决", "毙了", "没通过", "被刷"],
     "02-否决预检·三张表·条款底线·尽调清单.md 五维否决清单 30 信号 + 毙项目 18 问",
     "同一张靶纸两种用法：投前是「否决预检」（排雷），投后是「被否复盘」（归因）",
     "系统性失败复盘 → 转失败案例复盘官 --refer '融资失败复盘'"),

    (["尽调", "DD", "尽调准备", "红灯", "尽调清单", "要交什么材料"],
     "02-否决预检·三张表·条款底线·尽调清单.md",
     "业务 / 财务 / 法务三大模块 + 十类文件清单 + 48 小时响应 + 五大红灯",
     "被问到时这句怎么答 → 是另一件事，转尽调应对官 --refer '尽调问这个我怎么答'"),

    (["投资人会问我什么", "按什么顺序", "追问次序", "六层追问", "追问顺序"],
     "03-实战工具箱与技术赛道重估.md 工具箱六 · 六层追问系统",
     "市场 → 竞争 → 壁垒 → 团队 → 数据 → 退出，这是投资人开口的原始次序，不是按重要性排的",
     "每一层配三问穿透 + 三个误区 + 行动清单"),

    (["我在融资哪一步", "下一步交什么", "什么阶段", "进展到哪"],
     "01-三关通关系统.md 融资全流程五阶段地图",
     "五阶段地图给的是「你现在在哪、下一关交什么」",
     "也可以跑 --stage-probe '刚完成 A 轮，准备见 B 轮投资人'"),

    (["他顶嘴", "他沉默", "认知转变", "他不接受", "聊不下去了"],
     "04-对话引导与标准输出样例.md 第四节 · 创始人认知转变三阶段",
     "防御 / 松动 / 重构三阶段的识别口诀 + 追问者分阶段应对",
     "怎么提问才不像说教 → 12 第零节两个陷阱"),

    (["提问不像说教", "怎么提问", "追问技巧", "会不会越界"],
     "06-辅导官训练自检与伦理边界.md 第零节 + 12-行为锚点速查表.md 第 9 项认知诚实度",
     "两个陷阱：说教、替代思考；追问的目的是让他自己想明白，不是替他想",
     "认知诚实度是可被投资人观察到的行为锚点，见 12"),

    (["值不值得被投", "第一问", "这个项目行不行"],
     "06-辅导官训练自检与伦理边界.md 值不值得被投第一问清单",
     "注意：这里的第一问是给你**自查**用的，不是替你下投资结论",
     "以投方立场问「值不值得投」→ 视角错位，转投资决策官 --refer"),

    (["底层逻辑", "真正担心", "他为什么这么问", "真实恐惧", "话里有话"],
     "05-第一性原理与投资人问题穿透.md 7 大高频问题四栏映射表",
     "四栏：字面问的是什么 → 底层逻辑 → 真实恐惧 → 辅导动作；剥洋葱穿透法",
     "边界声明：能预判逻辑层与偏好层，不能预判直觉层"),

    (["第一性原理", "拆生意", "数据正不正常", "常识", "反常"],
     "05-第一性原理与投资人问题穿透.md",
     "投资决策公式 + 三层认知结构 + 四大认知偏误 + 第一性原理五大追问 + 六条商业常识",
     "识别数据反常 → 六条常识里的量纲与口径校验"),

    (["一句话定位", "BP 首页", "财务模型", "定位卡"],
     "07-三会通过技能进阶.md 15 秒定位卡 + 财务模型三版",
     "投资经理内部视角：15 秒定位卡、立项会四标准、财务模型三版、弱项补救",
     "完整三表联动建模 → 转财务模型官 --refer '财务模型'"),

    (["投决会材料", "反对票", "预判反对", "材料怎么分层"],
     "07-三会通过技能进阶.md 三层次材料包 + 反对者预案",
     "三层次材料包 + 模拟投决会 2 轮 + 反对者预案，把反对意见提前演一遍",
     "条款已到手 → 04"),

    (["我的能力短板", "怎么训练", "自检", "辅导官能力"],
     "06-辅导官训练自检与伦理边界.md 5 维 25 项能力自检 + 三阶段训练",
     "认知拆解 4 周 / 高压对抗 8 周 / 实战复盘，配日常速查卡",
     "创始人侧的五训练节奏（日/周/月/季/年）在 12 第七节"),

    (["选投资人", "拿到 TS 后", "哪个投资人好", "反向筛选"],
     "06-辅导官训练自检与伦理边界.md 反向筛选投资人五维 + § 3.2b 帮忙不添乱清单",
     "两个问题是不同的：「值不值得拿」是五维筛选，「会不会添乱」是六条信号——值得拿不等于不添乱",
     "机构名单匹配 → 转资本匹配官 --refer '该找哪些投资人'"),

    (["创始人认知不够", "伦理", "底线", "认知陪跑"],
     "06-辅导官训练自检与伦理边界.md 创始人四维诊断 + 认知陪跑三法 + 三条伦理底线",
     "三条底线之一：涉及心理危机时转专业支持，本技能不提供心理治疗",
     "情绪压力信号 → 错误码 E11 先接情绪再拆问题"),

    # ---- 建设层（六项基本功）----
    (["哪项最弱", "自测", "六维", "基本功打分", "我缺什么"],
     "13-创始人基本功·总纲与六维自测.md § 3 六维自测评分卡（30 分制）",
     "趋势 / 团队 / 现金 / 商业化 / 融资 / 治理六维，每维 5 分且必须挂证据",
     "跑 --founder '{\"trend\":2,\"cash\":4}' 机器直接排补齐顺序"),

    (["六项按什么顺序练", "先补哪个", "推进顺序", "基本功顺序"],
     "13-创始人基本功·总纲与六维自测.md § 2.2 五步闭环",
     "原点验证 → 生存底线 → 组织承重 → 价值变现 → 资本闭环",
     "三条原则：现金永远第一、趋势优先于团队、融资反向工程留到启动前"),

    (["总分低", "未就绪", "短板", "分数不够", "该不该启动"],
     "13-创始人基本功·总纲与六维自测.md § 8 判定与建设建议",
     "总分 < 15 或任一维度 ≥ 4 → 判定「未就绪」，先做 3-6 个月建设，别急着见投资人",
     "这是本技能少数会劝你「先别融资」的地方"),

    (["趋势", "周期", "范式", "时间窗", "风口"],
     "14-基本功一·趋势判断与一手验证.md § 2 范式周期四段判定 + § 3 一手资料三源法",
     "渗透率锚点 + 五问定位 + 时间窗估算；一手资料分可信度四级",
     "红海 / 寒冬怎么扛 → § 5 主要矛盾三问 + § 6 定力决策四条"),

    (["想法可行吗", "最小成本实验", "验证", "试一下"],
     "14-基本功一·趋势判断与一手验证.md § 4 最小成本实验",
     "五种实验形态 + 成功线事先定死（不做事后解释）",
     "实验做完仍不确定 → § 6 定力决策四条"),

    (["红海", "寒冬", "主要矛盾", "定力", "怎么扛"],
     "14-基本功一·趋势判断与一手验证.md § 5 + § 6",
     "主要矛盾三问找当下唯一要害；定力决策四条管住手",
     "现金同时吃紧 → 22 § 5 延长跑道六战术（每种都标了代价）"),

    (["招谁", "人从哪来", "团队", "核心团队", "人才地图"],
     "15-基本功二·核心团队与人才地图.md § 2 五角色拼图 + § 3 人才地图四步",
     "按阶段给最小配置与备份要求，不是越全越好",
     "期权 / 兑现怎么设 → § 4 激励三件套（完整方案转首席人才官）"),

    (["期权", "兑现", "激励", "股权激励"],
     "15-基本功二·核心团队与人才地图.md § 4 激励三件套",
     "现金底线 70% + 期权分档 + 兑现四条硬规则；最容易被忽略的是创始人自己的股份也要设兑现",
     "完整选用育留方案 → 转首席人才官 --refer '期权怎么设计'"),

    (["现金", "跑道", "钱够不够", "现金流", "烧钱"],
     "16-基本功三·现金流正本清源.md § 2 正本清源五步 + § 5 延长跑道六战术",
     "口径定义 / 支出三分 / 隐性现金 / 三条跑道线 / 断供预案；延长战术每种都标了代价",
     "这一轮该拿多少钱 → § 4 三轮算法（含融资周期本身的消耗）"),

    (["该拿多少钱", "融多少", "融资额", "要多少钱"],
     "16-基本功三·现金流正本清源.md § 4 三轮算法",
     "三轮算法把融资周期本身的消耗算进去，不是拍脑袋定一个数",
     "估值报多少 → 这是另一件事，转估值定价官 --refer '该报多少估值'"),

    (["盈利模式", "定价", "渠道", "怎么赚钱", "商业化"],
     "17-基本功四·商业化与治理底板.md § 2 盈利模式四问 + § 3 定价三法 + § 4 渠道判据",
     "定价三法配定价权验证（不是定得高就有定价权）；造血三级跳",
     "商业模式要重新设计 → 转商业模式专家 --refer '生意重做'"),

    (["治理", "要不要做治理", "规范", "股东协议", "决策机制"],
     "17-基本功四·商业化与治理底板.md § 7 治理四块底板 + § 8 尽调红灯对应表",
     "决策机制 / 股东协议 / 风控底线 / 合规地基；治理是预付不是成本，越早越便宜",
     "架构工程图纸 → 转股权架构师 --refer '股权架构'"),

    (["帮忙不添乱", "添乱", "投资人添乱", "引荐"],
     "06-辅导官训练自检与伦理边界.md § 3.2b 六条添乱信号 + 三条硬边界",
     "最该防的两条：「决策权限开放式表述」（解释权交给对方）和「引荐等于任命」",
     "反向尽调三必问也在这一节"),

    (["短板在投资人眼里", "行为锚点", "主观印象", "他怎么看我"],
     "12-行为锚点速查表.md「建设层短板 → 投方可观察行为」表",
     "把「第一印象让人不安」这类主观判断，翻成可观察 / 可自证 / 可反驳的行为标准",
     "48 条军规的同源对照在 18 第零节"),
]

NAV_FALLBACK = [
    "① 用你的原话再问一次（不要先翻译成本技能的术语）",
    "② 翻 09-常见问题FAQ与端到端完整演示.md（24 问，每问都有一句话直达答案）",
    "③ 跑 --where-list 看全部可问路的问题",
    "④ 仍无解 → 跑 --refer '你的原话'，可能这件事本来就不归本技能管",
]

# ---- 反模式（误用）清单 ------------------------------------------------
# 评测口径：不仅要说「什么不该做」，还要说清「哪些用法是错的」以及「错在哪」。
ANTI_PATTERNS = [
    # (关键词, 误用名, 为什么错, 正确做法, 不这么做会怎样)
    (["读完", "全读", "全部内容", "从头读到尾", "通读"],
     "误用一 · 一上来要求把所有内容读完",
     "17 个文件近 5900 行是按「用时查阅」组织的，不是按「通读」组织的；通读的人通常在第 5 个文件就放弃",
     "按时间选：5 分钟 → § 0.1 + § 0.2 + 16；30 分钟 → 加 01 + 02 + 10；半天精读 → 再加 03-08",
     "时间花在读文档上，见投资人的准备反而没做；见 SKILL.md § 0.3 四层导读"),

    (["值不值得投", "帮我判断这个项目", "能不能投", "投决结论"],
     "误用二 · 以投方立场问「这个项目值不值得投」",
     "视角错位（E06）。本技能站融方，投方立场的判断是另一套操作系统",
     "想自查 → 13 的「值不值得被投第一问」；真要投方结论 → 转投资决策官 investment-decision-officer",
     "得到的是融方口径的自查结果，被当成投方结论用，方向会错"),

    (["估算", "大概", "差不多", "毛估估", "拍一个数"],
     "误用三 · 把估算数据当实测数据用",
     "违反「声明义务铁律」。尽调阶段一个未标注的估算被当成实测，是一级红灯",
     "估算可以做，但必须显式标注为估算值，并写明口径与来源",
     "投资人复核时发现数字来源说不清，整份材料的可信度一起塌；见 08 § 四"),

    (["保证过会", "保证我", "能保证", "承诺过", "一定能拿到", "包过", "百分百", "保证拿到"],
     "误用四 · 要求保证过会 / 承诺拿到 TS",
     "投决结论由投资人独立作出，任何外部主体都无法承诺",
     "本技能做的是把被否概率尽量压低，并把被否的真实原因找出来",
     "这类承诺本身就是不可信信号，遇到敢承诺的服务方应当警惕"),

    (["审 TS", "帮我签", "这份合同", "法律效力", "签不签"],
     "误用五 · 让本技能审 TS / 合同并据此签字",
     "不做法律效力判断，也不出具法律意见",
     "本技能能做的是告诉你六条核心条款的行业底线在哪（04）；签字前必须交专业律师",
     "省下的律师费，会在条款触发时连本带利还回去"),

    (["审计", "财报意见", "鉴证", "出个审计报告"],
     "误用六 · 要求出审计 / 鉴证结论",
     "无审计资质，也不做鉴证",
     "能做的是帮你搭三张表做内部推演；正式对外数据须会计师事务所出具",
     "对外材料挂了没有资质的口径，尽调阶段会被直接质疑"),

    (["几万字", "一长串", "十几个问题", "一次性", "全部发给你"],
     "误用七 · 一次性丢几万字材料 / 一长串问题",
     "触发 E02。单次对话只聚焦 1 关 + 1 问题，材料上限 2 万字",
     "按「关卡 + 问题」切块提交，先处理第 1 块",
     "一次全塞进来只会拿到一轮泛泛的回复，等于没问"),

    (["美化", "包装一下", "把亏损", "改一下数字", "做漂亮"],
     "误用八 · 让本技能美化 / 包装亏损报表",
     "越界请求（E07），硬阻断，必拒绝",
     "该做的是找出亏损的结构性原因并给出可验证的改善路径",
     "这是少数会被直接拒绝的请求；粉饰数据一旦在尽调中被拆穿，融资当场终止"),

    (["帮我圆", "不一致就按我的", "别管矛盾"],
     "误用九 · 前后数据不一致，指望本技能帮你圆过去",
     "触发 E09，本技能会**主动标出冲突**并请你确认，不会默默采用其中一个",
     "当场解决口径冲突，这正是尽调前最该做的排查",
     "带着矛盾上会，是尽调一级红灯，比数字难看严重得多"),

    (["36 问都背下来了", "话术准备好了", "应答没问题"],
     "误用十 · 把「应答层准备充分」当成「建设层达标」",
     "投决会看的不是你答得好不好，是项目整体能不能成。应答层（01-18）管把话说圆，建设层（19-23）管公司本身够不够好",
     "上会前先用 19 的 30 分自测卡定位建设层短板",
     "话术满分仍被否，且找不到真实原因——这是最常见的一类「准备得很充分但还是没过」"),

    (["只告诉我问什么", "给我问题清单", "不用准备证据"],
     "误用十一 · 只问「投资人会问什么」，不去准备支撑证据",
     "36 问的设计目的就是先把答不上来的问题暴露出来，拿到清单只是开始",
     "答不上来的每一项都挂一个待补动作与责任人，见 01 与 07",
     "知道会被问却答不上来，比不知道更减分——说明你既没准备，也没诚实"),

    (["替代 FA", "不用请 FA", "你就是我的 FA"],
     "误用十二 · 把本技能当成 FA 的替代品",
     "它替代的是你的**准备成本**，不是 FA 的**关系与撮合能力**",
     "用它把该想的问题提前想透，再让 FA 去做他擅长的事",
     "少了FA 的资源网络与人情账，谈判桌上会明显吃亏；见 09 A4"),
]

ANTI_FALLBACK = [
    "未命中已知误用。三条自检：",
    "  ① 你要的是「融方怎么准备」，还是「投方怎么判断」？后者不归本技能（E06）",
    "  ② 你的数据标注过口径与来源了吗？没标注的估算进不了尽调（声明义务铁律）",
    "  ③ 跑 --anti-list 看全部 12 条误用的完整对照",
]


def where_lookup(text):
    """按关键词命中数给路由打分，返回 [(命中数, route)]，相关度降序。"""
    t = (text or "").strip()
    if not t:
        return []
    scored = []
    for route in NAV_ROUTES:
        hit = sum(1 for kw in route[0] if kw in t)
        if hit:
            scored.append((hit, route))
    scored.sort(key=lambda x: (-x[0], len(x[1][1])))
    return scored


def render_where(matches, text):
    lines = [f"问：{text}", ""]
    if not matches:
        lines.append("[未命中] 没有精确对应，四条兜底路径：")
        lines.extend("  " + s for s in NAV_FALLBACK)
        return "\n".join(lines)
    lines.append(f"命中 {len(matches)} 条（按相关度排序，取前 5）：")
    lines.append("")
    for i, (hit, route) in enumerate(matches[:5], 1):
        _kws, where, why, also = route
        lines.append(f"{i}. 去哪：{where}")
        lines.append(f"   为什么是这里：{why}")
        lines.append(f"   顺带看：{also}")
        lines.append("")
    if len(matches) > 5:
        lines.append(f"（另有 {len(matches) - 5} 条弱相关，跑 --where-list 看全量）")
    return "\n".join(lines)


def where_list():
    lines = [f"=== 可问路的问题（共 {len(NAV_ROUTES)} 条）===", ""]
    for i, route in enumerate(NAV_ROUTES, 1):
        kws, where, _why, _also = route
        lines.append(f"{i:>2}. {where}")
        lines.append(f"     可这样问：{kws[0]}" + (f" / {kws[1]}" if len(kws) > 1 else ""))
    return "\n".join(lines)


def cmd_where(text):
    if not text or not text.strip():
        print("[E-WHERE-01] 用法错误：--where 后面请跟你的原话，"
              "例如 --where '投资人问我客户集中度怎么这么高'", file=sys.stderr)
        print(where_list())
        return 3
    matches = where_lookup(text)
    print(render_where(matches, text))
    return 0 if matches else 2


def anti_lookup(text):
    t = (text or "").strip()
    if not t:
        return []
    scored = []
    for pat in ANTI_PATTERNS:
        hit = sum(1 for kw in pat[0] if kw in t)
        if hit:
            scored.append((hit, pat))
    scored.sort(key=lambda x: -x[0])
    return scored


def render_anti(matches, text):
    lines = [f"查：{text}", ""]
    if not matches:
        lines.extend(ANTI_FALLBACK)
        return "\n".join(lines)
    lines.append(f"[命中 {len(matches)} 条误用]")
    lines.append("")
    for hit, pat in matches[:3]:
        _kws, name, why, right, consequence = pat
        lines.append(name)
        lines.append(f"  为什么错：{why}")
        lines.append(f"  正确做法：{right}")
        lines.append(f"  不这么做会怎样：{consequence}")
        lines.append("")
    return "\n".join(lines)


def anti_list():
    lines = [f"=== 常见误用对照（共 {len(ANTI_PATTERNS)} 条）===", ""]
    for pat in ANTI_PATTERNS:
        _kws, name, why, right, consequence = pat
        lines.append(name)
        lines.append(f"  为什么错：{why}")
        lines.append(f"  正确做法：{right}")
        lines.append(f"  不这么做会怎样：{consequence}")
        lines.append("")
    return "\n".join(lines)


def cmd_anti(text):
    if not text or not text.strip():
        print("[E-ANTI-01] 用法错误：--anti 后面请跟你要做的事，"
              "例如 --anti '帮我把亏损的报表美化一下'", file=sys.stderr)
        print(anti_list())
        return 3
    matches = anti_lookup(text)
    print(render_anti(matches, text))
    return 0 if matches else 2



CAMPAIGN_GRID = [
    {
        "no": 1, "name": "诊断", "ask": "能不能融",
        "milestone": "缺口被命名",
        "criteria": ["缺口清单有名字", "有紧迫度排序"],
        "skills": ["project-value-miner 项目价值挖掘官",
                   "tourongwan-bp-pre-review BP 诊断官",
                   "strategic-diagnostic-officer 战略诊断官"],
        "handoff": "缺口清单",
        "route": [("project-value-miner", "先把项目值不值得被投定性，别急着写材料")],
        "trap": "把症状当关卡：睡不着、迷茫是症状，不是关卡",
    },
    {
        "no": 2, "name": "建设", "ask": "补什么",
        "milestone": "补齐动作落地",
        "criteria": ["每条缺口有责任人", "有截止日", "有完成证据"],
        "skills": ["business-model-expert 商业模式专家",
                   "chief-product-officer 首席产品官",
                   "user-research-officer 用户调研官",
                 "chief-talent-officer 首席人才官",
                   "financial-model-officer 财务模型官"],
        "handoff": "补齐路线图",
        "route": [("business-model-expert", "先把赚钱逻辑理顺再补别的")],
        "trap": "只补能力不补认知：心智缺口买了也没用",
    },
    {
        "no": 3, "name": "表达", "ask": "怎么讲",
        "milestone": "材料过自检线",
        "criteria": ["投方判定线逐关打钩", "30 秒话术能随口答"],
        "skills": ["tourongwan-bp-designer 融资计划书撰写官"],
        "handoff": "BP 与话术包",
        "route": [("tourongwan-bp-designer", "从零搭结构与叙事主线")],
        "trap": "漂亮表达盖不住原始层空洞",
    },
    {
        "no": 4, "name": "三会过关", "ask": "过几道门",
        "milestone": "投决会通过、TS 签署",
        "criteria": ["初审会愿意往下看", "立项会材料齐备", "投决会过会"],
        "skills": ["tourongwan-financing-coach 融资辅导官（本技能）"],
        "handoff": "TS 与条款清单",
        "route": [("dd-response-officer", "过会前就把备料清单对一遍，别等尽调进场才找材料"),
                   ("due-diligence-officer", "先用四闸走一遍，看对方会从哪里查")],
        "trap": "拿到 TS 不等于融到钱：后面还有尽调、条款、交割三格",
    },
    {
        "no": 5, "name": "尽调应对", "ask": "接不接得住",
        "milestone": "无未决红灯",
        "criteria": ["对方台账无未关闭项", "口径前后一致", "第一优先级取证可复现"],
        "skills": ["due-diligence-officer 投研尽调官（知道对方怎么查）",
                   "dd-response-officer 尽调应对官（知道我怎么接）"],
        "handoff": "尽调遗留问题清单",
        "route": [("term-negotiation-officer", "把每条底线折成筹码，排谈判顺序与可交换项"),
                   ("valuation-pricing-officer", "算这一轮定价区间与稀释累积")],
        "trap": "把结果缺陷当过程缺陷处理：补的是说明，没补的是权属",
    },
    {
        "no": 6, "name": "条款博弈", "ask": "让什么换什么",
        "milestone": "正式协议签署（SPA/SHA）",
        "criteria": ["每条条款折成筹码", "有可交换项", "有谈判顺序"],
        "skills": ["term-negotiation-officer 条款博弈官",
                   "valuation-pricing-officer 估值定价官"],
        "handoff": "条款清单",
        "route": [("post-raise-officer", "交割完成后接手：排义务台账、对赌兑现、老股东安排")],
        "trap": "想用条款救前三格不过的项目＝最常见的自欺",
    },
    {
        "no": 7, "name": "交割打款", "ask": "钱到账",
        "milestone": "资金到账凭证",
        "criteria": ["先决条件全部满足", "资金到账"],
        "skills": ["post-raise-officer 融后陪跑官（交棒）"],
        "handoff": "条款清单 → 融后义务台账",
        "route": [("post-raise-officer", "第 7 格完成即交棒：这里是融后陪跑的起点")],
        "trap": "交割完成不等于工作完成：兑现在其后十二个月",
    },
]

CAMPAIGN_STAGE_ALIAS = {
    "诊断": 1, "能不能融": 1, "诊断层": 1,
    "建设": 2, "补什么": 2, "建设层": 2, "基本功": 2,
    "表达": 3, "怎么讲": 3, "表达层": 3, "bp": 3, "话术": 3,
    "三会": 4, "过会": 4, "过几道门": 4, "初审会": 4, "立项会": 4, "投决会": 4, "ts": 4,
    "尽调": 5, "尽职调查": 5, "dd": 5, "应对尽调": 5,
    "条款": 6, "条款博弈": 6, "谈判": 6, "spa": 6, "sha": 6,
    "交割": 7, "打款": 7, "钱到账": 7, "到账": 7,
}

CAMPAIGN_HANDOFF_FIELDS = ["来源", "产出物", "下游怎么用", "判据", "回程条件", "责任人"]

CAMPAIGN_LEDGER = {
    "post-raise-officer": {
        "label": "融后陪跑官",
        "output": "第 7 格交割完成后的条款清单",
        "how": "直接作为 --obligation 的输入，排成交割后义务台账",
        "criteria": "每条义务有责任人、截止日、完成证据",
        "back": "义务台账首版产出后回写校准本次诊断",
        "owner": "创始人本人",
    },
    "dd-response-officer": {
        "label": "尽调应对官",
        "output": "第 4 格的 TS 与第 5 格的备料清单",
        "how": "直接作为 --mirror 的输入，逐条对出「我该备什么／备不到怎么办」",
        "criteria": "尽调官每一条检查项，都能指到一条备料",
        "back": "尽调遗留问题清单产出后回写",
        "owner": "创始人本人 + CFO",
    },
    "due-diligence-officer": {
        "label": "投研尽调官",
        "output": "企业自评口径",
        "how": "先用 --gate 走一遍四闸，看对方会从哪里查",
        "criteria": "四闸按顺序过，不跳闸不并行",
        "back": "闸门结论产出后回写",
        "owner": "创始人本人",
    },
    "term-negotiation-officer": {
        "label": "条款博弈官",
        "output": "第 4 格的六条核心条款底线",
        "how": "把每条底线折成筹码，排谈判顺序与可交换项",
        "criteria": "每条条款有筹码、有交换项、有顺序",
        "back": "谈判结果回写，校准下次底线",
        "owner": "创始人本人",
    },
}

CAMPAIGN_MACHINE_NOT = [
    "不替你判断投资人说的是真是假",
    "不替你核对数字有没有算错",
    "不替你判断政策口径是否被曲解",
    "不替你核实外部案例真伪",
    "不替你确认摘录是否逐字",
    "不替你承担投决结果",
]


def campaign_resolve(payload):
    """解析战役统筹输入，返回 (stage_no, mode, err)。mode: all|locate|handoff"""
    if payload is None:
        return None, "all", None
    if not isinstance(payload, dict):
        return None, None, "E15：payload 不是 JSON 对象"

    if "handoff" in payload:
        target = str(payload.get("handoff") or "").strip()
        if not target:
            return None, None, "E15：handoff 为空，请给目标 slug"
        if target not in CAMPAIGN_LEDGER:
            return None, None, (
                "E15：未知交棒目标 %r，合法目标：%s"
                % (target, " / ".join(sorted(CAMPAIGN_LEDGER))))
        return target, "handoff", None

    if "stage" in payload:
        raw = str(payload.get("stage") or "").strip()
        if not raw:
            return None, None, "E15：stage 为空"
        key = raw.lower()
        if key in CAMPAIGN_STAGE_ALIAS:
            return CAMPAIGN_STAGE_ALIAS[key], "locate", None
        return None, None, (
            "E15：未知阶段 %r，合法值：%s"
            % (raw, " / ".join(["诊断", "建设", "表达", "三会", "尽调", "条款", "交割"])))

    if "text" in payload:
        raw = str(payload.get("text") or "").strip()
        if not raw:
            return None, None, "E15：text 为空"
        return campaign_locate(raw), "locate", None

    return None, None, "E15：payload 需含 stage / handoff / text 之一"


def campaign_locate(text):
    """按原话关键词判定当前格，返回格号（1-7）；未识别返回 None。"""
    t = (text or "").strip().lower()
    if not t:
        return None
    hits = []
    for alias, no in CAMPAIGN_STAGE_ALIAS.items():
        if alias in t:
            hits.append((len(alias), no))
    if not hits:
        return None
    hits.sort(key=lambda x: (-x[0], x[1]))
    return hits[0][1]


def render_campaign_map():
    lines = []
    lines.append("=" * 74)
    lines.append("融资战役统筹 · 全链路七格地图")
    lines.append("=" * 74)
    lines.append("终点：交割完成、钱到账")
    lines.append("      —— 这一刻之前归融资辅导官，之后归融后陪跑官")
    lines.append("")
    lines.append("过投决会只是拿到入场券，钱到账才算这一轮走完。")
    lines.append("")
    for g in CAMPAIGN_GRID:
        lines.append(f"第 {g['no']} 格 · {g['name']:<6s} 问：{g['ask']}")
        for c in g["criteria"]:
            lines.append(f"        判定：{c}")
        lines.append(f"        责任：{' / '.join(g['skills'])}")
        lines.append(f"        交接：{g['handoff']}")
        lines.append(f"        卡点：{g['trap']}")
        lines.append("")
    lines.append("-" * 74)
    lines.append("交棒点：第 7 格完成（钱到账）→ 融后陪跑官 post-raise-officer")
    lines.append("交棒物：条款清单 → 融后义务台账")
    lines.append("-" * 74)
    lines.append("机器不做什么：")
    for s in CAMPAIGN_MACHINE_NOT:
        lines.append("  · " + s)
    lines.append("=" * 74)
    return "\n".join(lines)


def render_campaign_locate(no, text):
    g = next((x for x in CAMPAIGN_GRID if x["no"] == no), None)
    if g is None:
        return ""
    nxt = next((x for x in CAMPAIGN_GRID if x["no"] == no + 1), None)
    lines = []
    lines.append("=" * 74)
    lines.append("融资战役统筹 · 当前位置判定")
    lines.append("=" * 74)
    lines.append(f"输入：{text}")
    lines.append("")
    lines.append(f"当前：第 {g['no']} 格 · {g['name']}（问：{g['ask']}）")
    lines.append(f"里程碑事件：{g['milestone']}")
    lines.append("判定标准：")
    for c in g["criteria"]:
        lines.append(f"  · {c}")
    lines.append(f"责任技能：{' / '.join(g['skills'])}")
    lines.append(f"交给下一格：{g['handoff']}")
    if nxt:
        lines.append(f"下一格：第 {nxt['no']} 格 · {nxt['name']}（问：{nxt['ask']}）")
    else:
        lines.append("下一格：已到终点，交棒给融后陪跑官 post-raise-officer")
    routes = g.get("route") or []
    if routes:
        lines.append("")
        lines.append("下一步派谁上：")
        for slug, what in routes:
            lines.append(f"  → {slug}")
            lines.append(f"    做什么：{what}")
        lines.append(f"  要交棒单：--campaign '{{\"handoff\":\"{routes[0][0]}\"}}'")
    if no >= 5:
        lines.append("")
        lines.append("★ 提示：第 5-7 格是「过投决之后」，传统辅导常在此处撤出，")
        lines.append("  而这三格恰恰是翻车率最高的一段，需专门统筹。")
    lines.append("-" * 74)
    lines.append("机器不做什么：")
    for s in CAMPAIGN_MACHINE_NOT:
        lines.append("  · " + s)
    lines.append("=" * 74)
    return "\n".join(lines)


def render_handoff(target):
    d = CAMPAIGN_LEDGER[target]
    lines = []
    lines.append("=" * 74)
    lines.append("跨技能交棒单（6 字段）")
    lines.append("=" * 74)
    rows = [
        ("来源", "融资辅导官（tourongwan-financing-coach）"),
        ("产出物", d["output"]),
        ("下游怎么用", d["how"]),
        ("判据", d["criteria"]),
        ("回程条件", d["back"]),
        ("责任人", d["owner"]),
    ]
    for k, v in rows:
        lines.append(f"{k:<8s}：{v}")
    lines.append("-" * 74)
    lines.append(f"目标：{d['label']}（{target}）")
    lines.append("=" * 74)
    return "\n".join(lines)


def cmd_campaign(arg):
    """三态入口：None=全景地图 ｜ str=原话定位 ｜ dict=精确指定或交棒。"""
    if arg is None:
        print(render_campaign_map())
        return 0

    if isinstance(arg, str):
        raw = arg.strip()
        if not raw:
            print(render_campaign_map())
            return 0
        if raw.startswith("{"):
            try:
                return cmd_campaign(json.loads(raw))
            except json.JSONDecodeError as e:
                print(f"[E04] 输入不是合法 JSON：{e}", file=sys.stderr)
                return 2
        no = campaign_locate(raw)
        if no is None:
            print(f"[E15] 未能从原话定位当前阶段：{raw}")
            print("  可用关键词：诊断 / 建设 / 表达 / 三会 / 尽调 / 条款 / 交割")
            print("  或直接给：{\"stage\":\"尽调\"}")
            return 2
        print(render_campaign_locate(no, raw))
        return 0

    payload = arg
    target, mode, err = campaign_resolve(payload)
    if err:
        print(err)
        return 2
    if mode == "handoff":
        print(render_handoff(target))
        return 0
    if mode == "locate":
        print(render_campaign_locate(
            target, str(payload.get("text") or payload.get("stage") or "")))
        return 0
    print(render_campaign_map())
    return 0



def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="input_guard.py",
        description=f"融资辅导官 v{VERSION} 输入校验与容错引擎（对应 SKILL.md § 输入校验与容错协议）")
    ap.add_argument("--check", metavar="JSON",
                    help="校验输入字段，输出错误码与处理动作；传 '-' 从 stdin 读取")
    ap.add_argument("--defaults", metavar="JSON",
                    help="生成默认值声明文本与条件性建议结构")
    ap.add_argument("--stage-probe", metavar="TEXT",
                    help="阶段追问路由：按轮次或融资流程阶段输出该阶段的追问重点与交付物")
    ap.add_argument("--founder", metavar="JSON",
                    help="创始人六项基本功自测路由：输入六维分值，输出短板排序与补齐顺序")
    ap.add_argument("--timeout", type=float, default=TIMEOUT_DEFAULT_SEC, metavar="SEC",
                    help=f"单轮校验超时秒数，超时自动走 E13 降级路径（默认 {TIMEOUT_DEFAULT_SEC:g}s）")
    ap.add_argument("--retry", type=int, default=MAX_RETRY, metavar="N",
                    help=f"stdin 读取 / JSON 解析的最大重试次数，指数退避（默认 {MAX_RETRY}）")
    ap.add_argument("--refer", metavar="TEXT",
                    help="跨技能转介路由：输入卡点原话，输出该转哪个在架 slug 与交接要点")
    ap.add_argument("--refer-list", action="store_true",
                    help="列出全部转介条目（含在架校验）")
    ap.add_argument("--verify", metavar="SLUG",
                    help="校验某个 slug 是否在架（转介前验空门牌）")
    ap.add_argument("--where", metavar="TEXT",
                    help="导航路由：用你的原话问路，输出该读哪个文件、哪一节、为什么")
    ap.add_argument("--where-list", action="store_true",
                    help="列出全部可问路的问题（--where 的目录）")
    ap.add_argument("--anti", metavar="TEXT",
                    help="误用检查：输入你要做的事，命中则返回错在哪 / 正确做法 / 后果")
    ap.add_argument("--anti-list", action="store_true",
                    help="列出全部常见误用的完整对照")
    ap.add_argument("--campaign", metavar="JSON", nargs="?", const="",
                    help="融资战役统筹：七格全景图 / 原话定位当前格 / {\"handoff\":\"slug\"} 出交棒单")
    ap.add_argument("--self-test", action="store_true", help="运行内置自检")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出（配合 --check）")
    ap.add_argument("--schema", nargs="?", const="ALL", default=None,
                    help="输出机读契约（全部或单条命令，如 --schema check）")
    ap.add_argument("--version", action="version", version=f"input_guard {VERSION}")
    args = ap.parse_args(argv)

    if args.schema is not None:
        out = cmd_schema(args.schema)
        if out is None:
            print("未收录命令：{}（可用 --schema 查看全量）".format(args.schema))
            return 2
        print(out)
        return 0

    def load(s):
        """读取并解析输入；stdin 走指数退避重试（管道数据未就绪时会重试）。"""
        if s == "-":
            def _read_stdin():
                data = sys.stdin.read()
                if not data.strip():
                    raise ValueError("stdin 为空或尚未就绪")
                return json.loads(data)
            value, retries, err = retry_with_backoff(_read_stdin, attempts=max(1, args.retry))
            if err is not None:
                raise err
            if retries:
                print(f"[INFO] stdin 读取重试 {retries} 次后成功（指数退避）", file=sys.stderr)
            return value
        return json.loads(s)

    if args.stage_probe is not None:
        kind, key, info = probe_stage(args.stage_probe)
        if info is None:
            print(probe_all())
            return 2
        print(render_probe(kind, key, info))
        return 0
    if args.founder is not None:
        try:
            payload = load(args.founder)
        except json.JSONDecodeError as e:
            print(f"[E04] 输入不是合法 JSON：{e}", file=sys.stderr)
            return 2
        errors, warnings, res = founder_resolve(payload)
        for w in warnings:
            print(f"[WARN] {w}", file=sys.stderr)
        if errors:
            for e in errors:
                print(e, file=sys.stderr)
            return 2
        print(render_founder(res))
        return 0
    if args.refer_list:
        return refer_list()
    if args.verify is not None:
        return refer_verify(args.verify)
    if args.refer is not None:
        return refer(args.refer)
    if args.where_list:
        print(where_list())
        return 0
    if args.where is not None:
        return cmd_where(args.where)
    if args.anti_list:
        print(anti_list())
        return 0
    if args.anti is not None:
        return cmd_anti(args.anti)
    if args.campaign is not None:
        raw = args.campaign.strip()
        if not raw:
            return cmd_campaign(None)
        if raw.startswith("{"):
            try:
                return cmd_campaign(load(raw))
            except json.JSONDecodeError as e:
                print(f"[E04] 输入不是合法 JSON：{e}", file=sys.stderr)
                return 2
        return cmd_campaign(raw)
    if args.self_test:
        return self_test()
    if args.check:
        try:
            payload = load(args.check)
        except json.JSONDecodeError as e:
            print(f"[E04] 输入不是合法 JSON：{e}", file=sys.stderr)
            return 2
        findings, timed_out = run_with_timeout(
            lambda: check(payload),
            seconds=max(0.1, args.timeout),
            fallback=[timeout_finding(args.timeout)])
        print(render(findings, as_json=args.json))
        if timed_out:
            print("\n[E13] 校验超时，已按 L1 最低输入降级输出（假设 + 建议 + 待补清单）。",
                  file=sys.stderr)
            return 2
        return exit_code_for(findings)
    if args.defaults:
        try:
            payload = load(args.defaults)
        except json.JSONDecodeError as e:
            print(f"[E04] 输入不是合法 JSON：{e}", file=sys.stderr)
            return 2
        print(render_defaults(payload))
        return 0

    ap.print_help()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # 顶层兜底：不把堆栈甩给用户
        import traceback
        try:
            with open("/tmp/financing_coach_snapshot.json", "w", encoding="utf-8") as fh:
                json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                           "version": VERSION,
                           "error": "%s: %s" % (type(exc).__name__, exc),
                           "trace": traceback.format_exc()}, fh, ensure_ascii=False, indent=2)
        except Exception:
            pass
        if os.environ.get("FINANCING_COACH_DEBUG") == "1":
            traceback.print_exc()
        print("[E-ENGINE-401] 引擎异常：%s: %s（快照已写入 /tmp/financing_coach_snapshot.json）"
              % (type(exc).__name__, exc))
        sys.exit(4)
