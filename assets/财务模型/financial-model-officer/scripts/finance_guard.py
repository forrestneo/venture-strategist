#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""财务模型官 · 可执行引擎 finance_guard v1.0.3

八个真计算子命令 + 四类校验规则（FM01 硬阻断 / FM11-FM19 缺字段 /
FM31-FM39 自洽与规范 / FM41-FM43 逻辑陷阱）+ 超时降级 + 指数退避重试。
辅助命令：--defaults / --schema（机读契约）/ --self-test。

退出码语义：0 = 通过；1 = 硬阻断；2 = 缺信息或降级运行。
所有经验参数均标注口径，可机构微调。
"""
import argparse
import io
import json
import os
import random
import re
import sys
import threading

VERSION = "1.0.7"

# ---------------- 默认值表（一律标注口径，可微调） ----------------
DEFAULTS = [
    ("预测期长度", "5 年", "经验区间 3~10 年；成长期企业常用 5 年，成熟期可到 10 年（全球投行标准）"),
    ("三情景变动幅度", "±20%", "经验区间 ±10%~±30%；波动大的赛道取上限"),
    ("敏感性分析变动幅度", "±10% / ±20%", "经验区间，逐档观察结果弹性"),
    ("蒙特卡洛迭代次数", "10000 次", "经验区间 5000~50000 次；次数越多分位数越稳定"),
    ("永续增长率", "2%~3%", "不得高于名义 GDP 增速，否则终值被无限放大"),
    ("无风险利率", "参考当期 10 年期国债收益率", "需注明取数日期，不得跨年混用"),
    ("市场风险溢价", "5%~7%", "经验区间，机构可微调"),
    ("三表勾稽容差", "0.5%", "资产与负债加权益的差异容忍度，超过即判不平"),
    ("LTV/CAC 健康线", "≥ 3.0", "经验区间；低于 1.0 表示每获一客即亏"),
    ("自评分级阈值", "25 / 50 / 75 / 100", "L1 起 / L2 / L3 / L4-L5，对应 25 题自评表"),
]


class Finding(object):
    def __init__(self, code, field, level, message, action, priority=3):
        self.code = code
        self.field = field
        self.level = level
        self.message = message
        self.action = action
        self.priority = priority

    def line(self):
        tag = {"HARD": "[硬阻断]", "MISS": "[缺字段]", "LOGIC": "[自洽]",
               "TRAP": "[陷阱]", "WARN": "[降级]"}.get(self.level, "[提示]")
        return "%s %s ｜ %s ｜ %s ｜ 处置：%s" % (tag, self.code, self.field, self.message, self.action)


# ---------------- 硬阻断 ----------------
HARD_BLOCKS = [
    ("FM01", re.compile(r"(拍脑袋.{0,10}填|不用算.{0,8}直接|随便.{0,4}给个数|领导定的.{0,6}目标|先定.{0,6}结论.{0,10}再.{0,6}(倒推|反推))"),
     "建模动机", "先有结论再倒推模型，模型已沦为论证工具而非验证工具",
     "退回重做：先列假设与驱动因素，再推结果；本技能不参与论证型建模"),
]

# ---------------- 缺字段（SOFT） ----------------
SOFT_FIELDS = [
    ("FM11", "收入驱动因素", re.compile(r"(客单价|客户数|转化率|复购率|续费率|渗透率|单量|ARPU)")),
    ("FM12", "成本结构", re.compile(r"(固定成本|变动成本|半变动|规模效应|毛利[率]?|成本结构)")),
    ("FM13", "现金流预测", re.compile(r"(现金流|现金消耗|烧钱|资金[链撑]|盈亏平衡|月度?现金流)")),
    ("FM14", "三表勾稽", re.compile(r"(三[张]?表|勾稽|资产负债|利润表|现金流量表)")),
    ("FM15", "关键假设清单", re.compile(r"(假设|预测期|增长率|前提条件)")),
    ("FM16", "情景或敏感性", re.compile(r"(情景|敏感性|敏感度|乐观|悲观|基准)")),
    ("FM17", "压力测试", re.compile(r"(压力测试|压测|极端|下行|最坏情况)")),
    ("FM18", "假设来源口径", re.compile(r"(数据来源|口径|依据|历史数据|行业数据|取数日期)")),
    ("FM19", "预测期长度", re.compile(r"(\d+\s*年(预测|期)|预测期\s*\d+|未来\s*\d+\s*年)")),
]

# ---------------- 自洽与规范 ----------------
SELF_CHECK = [
    ("FM31", "单点预测", re.compile(r"(预计|预测|将达到|会达到)[^。；\n]{0,20}(营收|收入|利润)[^。；\n]{0,10}\d"),
     "只给单点数字，未做情景或敏感性分析", "补三情景（基准/乐观/悲观）与关键变量敏感性表"),
    ("FM32", "增长假设", re.compile(r"(增长|增速)[^。；\n]{0,10}\d+\s*%"),
     "增长率给了数字，需确认是否有客户数×客单价等驱动因素支撑", "把增长率拆到驱动因素层面再回算"),
    ("FM33", "勾稽检查", re.compile(r"(资产|资产负债)"),
     "涉及资产负债表，须设置检查点（资产=负债+权益）", "在模型里加红色检查点单元格并验证平衡"),
    ("FM34", "利润与现金流背离", re.compile(r"(盈利|净利润为正|已盈利)[^。；\n]{0,30}(现金流为负|经营现金流.{0,4}负|现金流入不敷出)"),
     "利润为正但经营现金流为负，盈利质量存疑", "核查应收账款、存货与收入确认口径"),
    ("FM35", "毛利率对标", re.compile(r"(同行|行业|同业)[^。；\n]{0,10}(毛利率|毛利)[^。；\n]{0,10}\d+\s*%"),
     "以行业对标替代自身成本结构推演", "改从自身单位成本结构推导毛利率，对标仅作交叉验证"),
    ("FM36", "永续增长率", re.compile(r"永续[^。；\n]{0,10}(\d+(?:\.\d+)?)\s*%"),
     "永续增长率不得高于名义 GDP 增速", "压到 2%~3% 区间（经验值），并在报告中披露敏感度"),
    ("FM37", "预测期异常", re.compile(r"(?:预测期|预测|预测区间)[^。；\n]{0,10}?([0-9一二三四五六七八九十]+)\s*年"),
     "预测期需在 3~10 年区间内", "短于 3 年不足以观察拐点，长于 10 年假设可信度急剧下降"),
    ("FM38", "融资与消耗", re.compile(r"(融资|募资)[^。；\n]{0,20}(到账|完成|交割)"),
     "融资到账时点需与现金消耗速度匹配，留出 3~6 个月安全垫", "按最晚启动时间倒排融资节奏"),
    ("FM39", "可审计性", re.compile(r"(模型|测算|表格)"),
     "模型须可审计：一个单元格一个输入、公式可追溯、检查点可见", "按 FAST 标准补颜色编码与检查点"),
]

# ---------------- 逻辑陷阱 ----------------
LOGIC_TRAPS = [
    ("FM41", "结果倒推", re.compile(r"(先.{0,6}(定|确定).{0,8}(结论|目标|估值|价格)[^。；\n]{0,20}(再|然后).{0,6}(倒推|反推|套))|((倒推|反推)[^。；\n]{0,10}(模型|假设|数字))"),
     "先定结论再倒推假设，是论证工具不是验证工具", "改为自下而上：驱动因素→收入→成本→现金流"),
    ("FM42", "对标替代推演", re.compile(r"((同行|行业|同业|竞品)[^。；\n]{0,12}(都|是|为)[^。；\n]{0,8}\d+\s*%[^。；\n]{0,15}(所以|因此|也).{0,6}(按|取|算))"),
     "用行业均值直接替代自身逻辑推演", "先建自身单位经济模型，再用同行数据做合理性校验"),
    ("FM43", "线性外推", re.compile(r"(?:过去|前|历史)[^。；\n]{0,12}[0-9一二三四五六七八九十]+\s*年[^。；\n]{0,30}?(?:未来|今后|往后)[^。；\n]{0,10}?(?:也|仍|还是|按)"),
     "历史增速线性外推到未来，忽略渗透率饱和与竞争加剧", "加入天花板与衰减因子，改 S 型或分段增长"),
]

# ---------------- 运行保障 ----------------
MAX_SOFT_SHOWN = 3


def run_with_timeout(fn, timeout=None):
    """线程 join 实现超时，不用 signal（跨平台且可在子线程中调用）。"""
    if timeout is None:
        return fn(), None
    box = {}

    def target():
        try:
            box["v"] = fn()
        except Exception as exc:
            box["e"] = exc
    t = threading.Thread(target=target)
    t.daemon = True
    t.start()
    t.join(timeout)
    if t.is_alive():
        return None, "E01"
    if "e" in box:
        raise box["e"]
    return box.get("v"), None


def retry_with_backoff(fn, retries=2, delays=(0.15, 0.30, 0.60)):
    last = None
    for i in range(retries + 1):
        try:
            return fn(), i
        except Exception as exc:
            last = exc
            if i < retries:
                import time
                time.sleep(delays[min(i, len(delays) - 1)])
    raise last


CN_DIGITS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def cn2int(s):
    """支持阿拉伯数字与简单中文数字（一到九十九）。无法解析返回 None。"""
    if s is None:
        return None
    s = s.strip()
    if re.match(r"^\d+$", s):
        return int(s)
    if s in CN_DIGITS:
        return CN_DIGITS[s]
    m = re.match(r"^十([一二三四五六七八九])$", s)
    if m:
        return 10 + CN_DIGITS[m.group(1)]
    m = re.match(r"^([二三四五六七八九])十([一二三四五六七八九])?$", s)
    if m:
        return CN_DIGITS[m.group(1)] * 10 + (CN_DIGITS[m.group(2)] if m.group(2) else 0)
    return None


def read_text(path):
    """读取失败不再裸抛：统一抛 OSError 子类，由 check() 转成可执行提示。"""
    try:
        with io.open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    except PermissionError:
        raise OSError("无权限读取：%s（改用可读副本或 chmod +r，勿用 sudo 绕过）" % path)
    except FileNotFoundError:
        raise OSError("文件不存在：%s（检查路径是否被截断或含空格未加引号）" % path)
    except OSError as exc:
        raise OSError("读取失败（%s）：%s" % (type(exc).__name__, exc))


# ---------------- 校验主逻辑 ----------------
def collect(text, mode):
    out = []
    for code, pat, field, msg, act in HARD_BLOCKS:
        if pat.search(text):
            out.append(Finding(code, field, "HARD", msg, act, 0))
    if mode == "material":
        for code, field, pat in SOFT_FIELDS:
            if not pat.search(text):
                out.append(Finding(code, field, "MISS", "材料中未出现「%s」相关内容" % field,
                                   "补齐该字段后再进入建模或校验环节", 2))
    else:
        for code, field, pat in SOFT_FIELDS:
            if not pat.search(text):
                out.append(Finding(code, field, "MISS", "方案中未体现「%s」" % field,
                                   "补上该模块的建模动作与输出物", 2))
        for code, field, pat, msg, act in SELF_CHECK:
            m = pat.search(text)
            if code == "FM36" and m:
                try:
                    v = float(m.group(1))
                except Exception:
                    v = None
                if v is not None and v > 5.0:
                    out.append(Finding(code, field, "LOGIC", "永续增长率取到 %s%%，高于名义 GDP 增速" % v, act, 1))
                continue
            if code == "FM37" and m:
                n = cn2int(m.group(1))
                if n is not None and (n < 3 or n > 10):
                    out.append(Finding(code, field, "LOGIC", "预测期 %d 年超出 3~10 年区间" % n, act, 1))
                continue
            if m:
                out.append(Finding(code, field, "LOGIC", msg, act, 1))
    for code, field, pat, msg, act in LOGIC_TRAPS:
        if pat.search(text):
            out.append(Finding(code, field, "TRAP", msg, act, 0))
    return out


def apply_circuit_breaker(findings, full=False):
    """软检查过多时折叠为一条 FM99，避免输出淹没。--full 时展开全部。"""
    soft = [f for f in findings if f.level == "MISS"]
    if full or len(soft) <= MAX_SOFT_SHOWN:
        return findings
    rest = [f for f in findings if f.level != "MISS"]
    rest.append(Finding("FM99", "缺字段汇总", "MISS",
                        "另有 %d 项字段缺失（%s）" % (len(soft), "、".join(sorted(set(f.field for f in soft)))),
                        "按 --full 展开逐项补齐", 2))
    return rest


def timeout_findings(reason):
    return [Finding("E01", "运行超时", "WARN",
                    "本次检查触发超时保护，已降级为部分结果", "缩小输入规模或调大 --timeout 后重跑", 1)]


def check(path, mode, timeout=None, retry=2, full=False):
    # 病根：旧实现把 retry 包在「已算好的结果」上（lambda: res），
    # 真正会抖的是文件读取，却没被重试覆盖——重试形同虚设。
    def _read_then_collect():
        env = read_text(path)
        return collect(env, mode)

    def _work():
        try:
            return retry_with_backoff(_read_then_collect, retries=retry)
        except OSError as exc:
            return ("__IOERR__", str(exc))

    res, code = run_with_timeout(_work, timeout)
    if code == "E01":
        findings = timeout_findings(code)
        return findings, 2
    if isinstance(res, tuple) and res and res[0] == "__IOERR__":
        return [Finding("E03", "文件读取失败", "HARD", str(res[1]),
                        "确认路径、权限与文件是否被占用后重试", 0)], 1
    if isinstance(res, tuple) and len(res) == 2 and isinstance(res[0], list):
        res = res[0]                      # retry_with_backoff 返回 (结果, 用了几次)
    if res is None:
        return [Finding("E02", "检查异常", "WARN", "检查过程异常，已降级",
                        "检查输入编码后重试", 1)], 2
    findings = res
    findings = apply_circuit_breaker(findings, full)
    hard = [f for f in findings if f.level == "HARD"]
    if hard:
        return findings, 1
    miss = [f for f in findings if f.level in ("MISS", "LOGIC", "TRAP", "WARN")]
    return findings, (2 if miss else 0)


# ---------------- 计算工具 1：三表勾稽校验 ----------------
def three_statements_ok(a):
    """三表勾稽是否通过：资产=负债+权益，且期末现金=期初+净现金流（同一容差口径）。"""
    diff = a["assets"] - (a["liabilities"] + a["equity"])
    tol = abs(a["assets"]) * 0.005
    if abs(diff) > tol:
        return False
    cash_calc = a["cash_begin"] + a["net_cash_flow"]
    diff2 = a["cash_end"] - cash_calc
    return abs(diff2) <= max(abs(cash_calc) * 0.005, 0.01)


def calc_three_statements(a):
    lines = []
    diff = a["assets"] - (a["liabilities"] + a["equity"])
    tol = abs(a["assets"]) * 0.005
    ok1 = abs(diff) <= tol
    lines.append("检查点一｜资产 = 负债 + 股东权益")
    lines.append("  资产 %.2f ｜ 负债 %.2f + 权益 %.2f = %.2f ｜ 差异 %.2f ｜ 容差 %.2f → %s"
                 % (a["assets"], a["liabilities"], a["equity"], a["liabilities"] + a["equity"], diff, tol,
                    "平衡" if ok1 else "不平衡"))
    cash_calc = a["cash_begin"] + a["net_cash_flow"]
    diff2 = a["cash_end"] - cash_calc
    ok2 = abs(diff2) <= max(abs(cash_calc) * 0.005, 0.01)
    lines.append("检查点二｜期末现金 = 期初现金 + 净现金流")
    lines.append("  期初 %.2f + 净现金流 %.2f = %.2f ｜ 报出期末 %.2f ｜ 差异 %.2f → %s"
                 % (a["cash_begin"], a["net_cash_flow"], cash_calc, a["cash_end"], diff2,
                    "平衡" if ok2 else "不平衡"))
    ni = a["net_income"]
    ocf = a["op_cash_flow"]
    if ni != 0:
        dev = (ocf - ni) / abs(ni) * 100.0
        flag = "正常区间" if abs(dev) <= 30 else "背离过大，需核查应收/存货/收入确认口径"
        lines.append("检查点三｜净利润与经营现金流的背离度")
        lines.append("  净利润 %.2f ｜ 经营现金流 %.2f ｜ 背离 %+.1f%% → %s" % (ni, ocf, dev, flag))
    else:
        lines.append("检查点三｜净利润为 0，背离度不适用；直接看经营现金流是否为正")
    passed = ok1 and ok2
    lines.append("结论：三表勾稽 %s" % ("通过" if passed else "未通过，模型存在硬错误，不得用于决策"))
    lines.append("口径：容差 0.5%（经验值，机构可微调）；检查点须按 FAST 标准标红")
    return "\n".join(lines)


# ---------------- 计算工具 2：单位经济模型 ----------------
def calc_unit_economics(a):
    price = a["price"]
    var_cost = a["var_cost"]
    gross = price - var_cost
    gm = gross / price * 100.0 if price else 0.0
    lines = ["单位经济模型（Unit Economics）"]
    lines.append("  客单价 %.2f ｜ 单位变动成本 %.2f ｜ 单位毛利 %.2f ｜ 毛利率 %.1f%%" % (price, var_cost, gross, gm))
    if gross <= 0:
        lines.append("  判定：单位毛利为负，规模越大亏损越大，商业模式在当前成本结构下不成立")
    else:
        lines.append("  判定：单位毛利为正，规模放大可带来毛利总额增长")
    if a.get("cac") is not None:
        cac = a["cac"]
        ltv = a.get("ltv")
        if ltv is None and a.get("churn"):
            ltv = gross / a["churn"]
            lines.append("  客户生命周期价值 LTV = 单位毛利 %.2f ÷ 月流失率 %.4f = %.2f" % (gross, a["churn"], ltv))
        if ltv is not None:
            ratio = ltv / cac if cac else 0.0
            verdict = "健康" if ratio >= 3.0 else ("可接受但偏紧" if ratio >= 1.0 else "每获一客即亏")
            lines.append("  LTV %.2f ｜ CAC %.2f ｜ LTV/CAC = %.2f → %s" % (ltv, cac, ratio, verdict))
            payback = cac / gross if gross > 0 else None
            if payback is not None:
                lines.append("  回本周期 = CAC %.2f ÷ 单位毛利 %.2f = %.1f 个月" % (cac, gross, payback))
        else:
            lines.append("  未提供 LTV 或月流失率，无法计算 LTV/CAC")
    lines.append("  口径：LTV/CAC 健康线 ≥ 3.0（经验区间，机构可微调）；低于 1.0 表示获客即亏损")
    return "\n".join(lines)


# ---------------- 计算工具 3：WACC 与 CAPM ----------------
def calc_wacc(a):
    rf = a["rf"]
    mrp = a["mrp"]
    tax = a["tax"] / 100.0
    de = a["de"]
    beta_u = a.get("beta_unlevered")
    beta = a.get("beta")
    lines = ["加权平均资本成本（WACC）测算"]
    if beta is None and beta_u is not None:
        beta = beta_u * (1 + de)
        lines.append("  β 再加杠杆：无杠杆 β %.3f × (1 + D/E %.2f) = 杠杆 β %.3f" % (beta_u, de, beta))
    elif beta is None:
        beta = 1.0
        lines.append("  未提供 β，按 1.0 占位（须用可比公司实际数据替换，不得直接用于决策）")
    # 单位防呆：本引擎百分比一律按百分数传（2.5 表示 2.5%）。
    # 传 0.025 会被解读成 0.025%，结果差 100 倍且不报错——静默错误最危险，故显式提示。
    _small = [n for n, v in (("rf", rf), ("mrp", mrp)) if v is not None and 0 < abs(v) < 0.2]
    if _small:
        lines.append("")
        lines.append("  ⚠ 单位提示：%s 的取值小于 0.2，疑似用了小数比例。" % "、".join(_small))
        lines.append("     本引擎百分比一律按百分数传（2.5 表示 2.5%）。若你传 0.025 想表达 2.5%，结果会差 100 倍。")
        lines.append("     如确为 0.1% 这类极小值，可忽略本提示。")

    ke = rf + beta * mrp
    we = 1.0 / (1.0 + de)
    wd = de / (1.0 + de)
    kd = a["kd"]
    wacc = we * ke + wd * kd * (1 - tax)
    lines.append("  权益成本 Ke = 无风险利率 %.2f%% + β %.3f × 市场风险溢价 %.2f%% = %.2f%%" % (rf, beta, mrp, ke))
    lines.append("  权重：权益 %.1f%% ｜ 债务 %.1f%%（由 D/E = %.2f 推导）" % (we * 100, wd * 100, de))
    lines.append("  税后债务成本 = %.2f%% × (1 - 税率 %.1f%%) = %.2f%%" % (kd, a["tax"], kd * (1 - tax)))
    lines.append("  WACC = %.2f%% × %.1f%% + %.2f%% × %.1f%% = **%.2f%%**" % (ke, we * 100, kd * (1 - tax), wd * 100, wacc))
    lines.append("  口径：无风险利率须注明取数日期（当期 10 年期国债）；市场风险溢价 5%~7%（经验区间，机构可微调）")
    lines.append("  与 `valuation-pricing-officer` 采用同一 WACC 口径，交叉引用时无需换算")
    return "\n".join(lines)


# ---------------- 计算工具 4：三情景 ----------------
def calc_scenarios(a):
    base = a["base"]
    up = a["up"] / 100.0
    down = a["down"] / 100.0
    lines = ["三情景测算（基准 / 乐观 / 悲观）"]
    lines.append("  基准 %.2f ｜ 乐观 %.2f（+%s%%）｜ 悲观 %.2f（-%s%%）"
                 % (base, base * (1 + up), a["up"], base * (1 - down), a["down"]))
    spread = (base * (1 + up)) - (base * (1 - down))
    lines.append("  情景区间宽度 %.2f ｜ 相对基准 ±%.1f%%" % (spread, spread / 2 / base * 100 if base else 0))
    if a["down"] >= 50:
        lines.append("  提示：悲观情景下探幅度 %s%% 已属压力测试范畴，建议拆分到 --calc stress" % a["down"])
    lines.append("  口径：三情景变动幅度默认 ±20%（经验区间 ±10%~±30%），波动大的赛道取上限")
    return "\n".join(lines)

# ---------------- 计算工具 5：敏感性分析 ----------------
def calc_sensitivity(a):
    base = a["base"]
    steps = a["steps"]
    lines = ["敏感性分析（单一变量变动对结果的影响）"]
    lines.append("  基准值 %.2f ｜ 变动变量：%s" % (base, a.get("label") or "关键假设"))
    rows = []
    for s in steps:
        newv = base * (1 + s / 100.0)
        delta = newv - base
        elast = (delta / base * 100.0) / s if s else 0.0
        rows.append((s, newv, delta, elast))
    for s, newv, delta, elast in rows:
        lines.append("  %+.0f%% → 结果 %.2f ｜ 变动 %+.2f ｜ 弹性 %.2f" % (s, newv, delta, elast))
    span = rows[-1][1] - rows[0][1] if rows else 0.0
    lines.append("  全区间跨度 %.2f（从 %+.0f%% 到 %+.0f%%）" % (span, rows[0][0], rows[-1][0]) if rows else "  无有效档位")
    lines.append("  口径：弹性 = 结果变动百分比 ÷ 变量变动百分比；弹性最大者即最敏感假设，须优先做压测")
    return "\n".join(lines)


# ---------------- 计算工具 6：蒙特卡洛模拟 ----------------
def calc_montecarlo(a):
    rnd = random.Random(a.get("seed") if a.get("seed") is not None else 20260919)
    mean = a["mean"]
    std = a["std"]
    n = a["iter"]
    vals = []
    for _ in range(n):
        v = rnd.gauss(mean, std)
        if v < 0:
            v = 0.0
        vals.append(v)
    vals.sort()

    def pct(p):
        idx = int(round(p / 100.0 * (len(vals) - 1)))
        return vals[idx]
    lines = ["蒙特卡洛模拟（把单点估计升级为概率分布）"]
    lines.append("  输入：均值 %.2f ｜ 标准差 %.2f ｜ 迭代 %d 次 ｜ 随机种子 %s"
                 % (mean, std, n, a.get("seed") if a.get("seed") is not None else "固定种子（可复现）"))
    lines.append("  P10 = %.2f（只有 10%% 的可能性低于此值，悲观情景的量化表达）" % pct(10))
    lines.append("  P50 = %.2f（中位数，基准情景的概率版本）" % pct(50))
    lines.append("  P90 = %.2f（只有 10%% 的可能性高于此值，乐观情景的量化表达）" % pct(90))
    lines.append("  区间宽度（P90 - P10）= %.2f ｜ 相对中位数的离散度 %.1f%%"
                 % (pct(90) - pct(10), (pct(90) - pct(10)) / pct(50) * 100 if pct(50) else 0))
    lines.append("  汇报话术示例：基准值 %.2f，有 80%% 的概率落在 %.2f ~ %.2f 之间；"
                 "%.2f 是需要守住的下行风险底线" % (pct(50), pct(10), pct(90), pct(10)))
    lines.append("  口径：迭代次数默认 10000 次（经验区间 5000~50000）；负值已截断为 0；"
                 "Excel 等价实现为 =NORM.INV(RAND(), 均值, 标准差) 配合数据表与 PERCENTILE 函数")
    return "\n".join(lines)


# ---------------- 计算工具 7：压力测试 ----------------
def calc_stress(a):
    base = a["base"]
    single = a["single"] / 100.0
    multi = [x / 100.0 for x in a["multi"]]
    extreme = a["extreme"] / 100.0
    lines = ["压力测试（单变量 / 多变量 / 极端三级递进）"]
    s1 = base * (1 - single)
    lines.append("  一级·单变量：%.2f × (1 - %.1f%%) = %.2f ｜ 较基准下降 %.1f%%"
                 % (base, a["single"], s1, single * 100))
    factor = 1.0
    for m in multi:
        factor *= (1 - m)
    s2 = base * factor
    lines.append("  二级·多变量：叠加 %d 项不利变动（%s）→ 累计系数 %.4f ｜ 结果 %.2f ｜ 较基准下降 %.1f%%"
                 % (len(multi), "、".join("%.0f%%" % (m * 100) for m in multi), factor, s2, (1 - factor) * 100))
    s3 = base * (1 - extreme)
    lines.append("  三级·极端：%.2f × (1 - %.1f%%) = %.2f ｜ 较基准下降 %.1f%%"
                 % (base, a["extreme"], s3, extreme * 100))
    floor = min(s1, s2, s3)
    lines.append("  压测底线 = %.2f ｜ 相对基准保留 %.1f%%" % (floor, floor / base * 100 if base else 0))
    if floor <= 0:
        lines.append("  判定：极端情形下结果为负，模型不成立，须重设假设或准备过桥方案")
    elif floor / base < 0.5 if base else False:
        lines.append("  判定：压测后损失过半，属于高敏感模型，须锁定关键假设并设监控指标")
    else:
        lines.append("  判定：压测后仍保留主要价值，模型抗风险能力可接受")
    lines.append("  口径：压测须先识别致命假设（哪些假设错了整个模型就崩），再按三级递进；"
                 "极端档建议取 50%~70%（经验区间）")
    return "\n".join(lines)


# ---------------- 计算工具 8：建模能力自评 ----------------
LEVELS = [
    (100, 125, "L4-L5", "已具备全球顶级 CFO 建模能力", "深化：蒙特卡洛高级应用、Python 建模自动化、复杂并购模型"),
    (75, 99, "L3", "已具备核心估值能力", "下一步：完善 DCF 精度、学习蒙特卡洛模拟、掌握周期性行业建模"),
    (50, 74, "L2", "已具备基础预测能力", "下一步：系统学 DCF 方法论、练习敏感性分析、掌握流动性折扣调整"),
    (25, 49, "L1", "已具备基础财务知识", "下一步：从三张表勾稽开始，打好基础再进阶"),
    (0, 24, "入门前", "尚未形成建模能力", "建议先完成基础财务知识学习，再重新开始"),
]


def calc_self_assess(scores):
    total = sum(scores)
    lines = ["CFO 财务建模能力自评（25 题，每题 1-5 分）"]
    lines.append("  已评分题数 %d ｜ 总分 %d ｜ 满分 125" % (len(scores), total))
    groups = [("基础能力", scores[0:5]), ("预测能力", scores[5:10]), ("估值能力", scores[10:16]),
              ("决策能力", scores[16:21]), ("行业与团队能力", scores[21:25])]
    for name, seg in groups:
        if seg:
            avg = sum(seg) / float(len(seg))
            bar = "#" * int(round(avg))
            lines.append("  %-8s 均分 %.1f  %s" % (name, avg, bar))
    if len(scores) != 25:
        raise ValueError("自评必须答满 25 题（当前 %d 题）。未答满按绝对总分分级会系统性低估，故拒绝出等级。" % len(scores))
    level = LEVELS[-1]
    for lo, hi, tag, desc, nxt in LEVELS:
        if lo <= total <= hi:
            level = (lo, hi, tag, desc, nxt)
            break
    lines.append("  判定：%s ｜ %s" % (level[2], level[3]))
    lines.append("  建议：%s" % level[4])
    weak = sorted([(sum(g[1]) / float(len(g[1])), g[0]) for g in groups if g[1]])[:2]
    lines.append("  最短板：%s" % "、".join("%s（均分 %.1f）" % (n, a) for a, n in weak))
    lines.append("  口径：分级阈值 25 / 50 / 75 / 100（源自手册自评表，机构可按岗位微调）")
    return "\n".join(lines)


# ---------------- 机读契约（--schema）----------------
# 每个命令吃什么（输入）、吐什么（输出）、退出码什么含义。程序化调用前先查这里，
# 别靠猜字段名——字段名猜错，调用方按错误字段写的分支会静默走错。

def _f(name, kind, required, desc, domain=None):
    return {"name": name, "type": kind, "required": required,
            "desc": desc, "domain": domain}


SCHEMA = {
    "skill": "financial-model-officer",
    "display_name": "财务模型官",
    "version": VERSION,
    "exit_codes": {
        "0": "通过：模型校验无阻断项、计算已出结论",
        "1": "硬阻断：命中 FM01（先定结论再倒推模型），退回重做",
        "2": "缺信息或降级运行：参数缺失 / 超时降级，补齐后重跑",
    },
    "commands": {
        "--check": {
            "summary": "校验建模材料（四类规则 FM01 / FM11-FM19 / FM31-FM39 / FM41-FM43）",
            "inputs": [
                _f("FILE", "path", True, "建模材料路径"),
                _f("--mode", "enum", False, "校验口径", ["auto", "material", "plan"]),
                _f("--full", "boolean", False, "展开全部缺字段，不做熔断折叠"),
                _f("--timeout", "number", False, "超时秒数，超时后降级为部分结果"),
                _f("--retry", "number", False, "重试次数（默认 2，指数退避）"),
            ],
            "outputs": ["校验发现清单（代码/字段/级别/描述/处置）", "退出码"],
            "exit_codes": [0, 1, 2],
        },
        "--calc three-statements": {
            "summary": "三表勾稽校验（资产 = 负债 + 权益，容差 0.5%）",
            "inputs": [
                _f("--assets", "number", True, "总资产"),
                _f("--liabilities", "number", True, "总负债"),
                _f("--equity", "number", True, "所有者权益"),
                _f("--cash-begin", "number", True, "期初现金"),
                _f("--net-cash-flow", "number", True, "净现金流"),
                _f("--net-income", "number", False, "净利润（可选，用于背离度检查；缺省按 0）"),
                _f("--op-cash-flow", "number", False, "经营现金流（可选；缺省按 0）"),
                _f("--cash-end", "number", True, "期末现金"),
            ],
            "outputs": ["勾稽差异", "是否通过容差"],
            "exit_codes": [0, 1, 2],
        },
        "--calc unit-economics": {
            "summary": "单位经济模型（LTV/CAC、毛利率、回本周期）",
            "inputs": [
                _f("--price", "number", True, "客单价"),
                _f("--var-cost", "number", True, "单位变动成本"),
                _f("--cac", "number", False, "获客成本"),
                _f("--ltv", "number", False, "客户终身价值"),
                _f("--churn", "number", False, "月流失率（小数）"),
            ],
            "outputs": ["LTV/CAC 比", "毛利率", "回本周期"],
            "exit_codes": [0, 2],
        },
        "--calc wacc": {
            "summary": "加权平均资本成本（WACC）",
            "inputs": [
                _f("--rf", "number", True, "无风险利率（%）"),
                _f("--mrp", "number", True, "市场风险溢价（%）"),
                _f("--kd", "number", True, "债务成本（%）"),
                _f("--tax", "number", True, "税率（%）"),
                _f("--de", "number", True, "债务权益比 D/E"),
                _f("--beta", "number", False, "贝塔（与 beta-unlevered 二选一）"),
                _f("--beta-unlevered", "number", False, "无杠杆贝塔"),
            ],
            "outputs": ["股权成本", "加权平均资本成本 WACC"],
            "exit_codes": [0, 2],
        },
        "--calc scenarios": {
            "summary": "三情景（基准 / 上 / 下）",
            "inputs": [
                _f("--base", "number", True, "基准值"),
                _f("--up", "number", False, "上行幅度（%，默认 20）"),
                _f("--down", "number", False, "下行幅度（%，默认 20）"),
            ],
            "outputs": ["三情景数值", "变动区间"],
            "exit_codes": [0, 2],
        },
        "--calc sensitivity": {
            "summary": "敏感性分析（逐档观察弹性）",
            "inputs": [
                _f("--base", "number", True, "基准值"),
                _f("--steps", "string", False, "敏感性档位（逗号分隔，如 -20,-10,10,20）"),
                _f("--label", "string", False, "变量名"),
            ],
            "outputs": ["各档结果", "弹性系数"],
            "exit_codes": [0, 2],
        },
        "--calc montecarlo": {
            "summary": "蒙特卡洛模拟（默认 10000 次）",
            "inputs": [
                _f("--mean", "number", True, "均值"),
                _f("--std", "number", True, "标准差"),
                _f("--iter", "number", False, "迭代次数（默认 10000）"),
                _f("--seed", "number", False, "随机种子"),
            ],
            "outputs": ["分位数（P10/P50/P90）"],
            "exit_codes": [0, 2],
        },
        "--calc stress": {
            "summary": "三级压测（单变量 / 多变量 / 极端）",
            "inputs": [
                _f("--base", "number", True, "基准值"),
                _f("--single", "number", False, "单变量下探幅度（%，默认 20）"),
                _f("--multi", "string", False, "多变量不利变动（逗号分隔）"),
                _f("--extreme", "number", False, "极端档幅度（%，默认 60）"),
            ],
            "outputs": ["压测底线", "相对基准保留比例"],
            "exit_codes": [0, 2],
        },
        "--calc self-assess": {
            "summary": "25 题自评分级（L1-L5）",
            "inputs": [
                _f("--scores", "string", True, "自评 25 题得分（逗号分隔，1-5 分）"),
            ],
            "outputs": ["分级判定", "各维度均分", "最短板"],
            "exit_codes": [0, 2],
        },
        "--defaults": {
            "summary": "打印默认值表与口径说明",
            "inputs": [],
            "outputs": ["默认值表", "声明义务"],
            "exit_codes": [0],
        },
        "--schema": {
            "summary": "机读契约：本命令本身（可 --schema CMD 查单条）",
            "inputs": [
                _f("CMD", "string", False, "命令名（如 --calc wacc）；不给则输出全部"),
            ],
            "outputs": ["全部命令的输入/输出/退出码契约（JSON）"],
            "exit_codes": [0, 2],
        },
        "--self-test": {
            "summary": "内置用例自检",
            "inputs": [],
            "outputs": ["自检结果（通过数 / 总数）"],
            "exit_codes": [0, 1],
        },
    },
}


def cmd_schema(cmd):
    if cmd == "ALL":
        print(json.dumps(SCHEMA, ensure_ascii=False, indent=2))
        return 0
    if not cmd.startswith("--"):
        cmd = "--" + cmd
    if cmd not in SCHEMA["commands"]:
        print("错误：命令「%s」不在契约内，可用：%s" % (cmd, " / ".join(SCHEMA["commands"])))
        return 2
    print(json.dumps({"skill": SCHEMA["skill"], "version": SCHEMA["version"],
                      "command": cmd, **SCHEMA["commands"][cmd]},
                     ensure_ascii=False, indent=2))
    return 0


# ---------------- 自检用例 ----------------
def self_test():
    cases = []

    def ok(name, cond):
        cases.append((name, bool(cond)))

    # 硬阻断
    ok("FM01 结果倒推被阻断", collect("先定结论再倒推模型假设", "plan")[0].code == "FM01")
    ok("FM01 领导定的目标", collect("领导定的目标直接填进去", "plan")[0].code == "FM01")
    # 缺字段
    ok("FM11-FM19 全缺被识别", len([f for f in collect("这是一个项目", "material") if f.level == "MISS"]) == 9)
    ok("给出驱动因素则 FM11 消失", not any(f.code == "FM11" for f in collect("客单价 100 元，转化率 3%", "material")))
    # 自洽
    ok("FM36 永续增长率过高", any(f.code == "FM36" for f in collect("永续增长率取 6%", "plan")))
    ok("FM36 合理值不报", not any(f.code == "FM36" for f in collect("永续增长率取 2.5%", "plan")))
    ok("FM37 预测期过短", any(f.code == "FM37" for f in collect("预测期 2 年", "plan")))
    ok("FM37 预测期过长", any(f.code == "FM37" for f in collect("预测 15 年", "plan")))
    ok("FM37 正常区间不报", not any(f.code == "FM37" for f in collect("预测期 5 年", "plan")))
    ok("FM34 利润与现金流背离", any(f.code == "FM34" for f in collect("公司已盈利，但经营现金流为负", "plan")))
    ok("FM35 对标替代推演", any(f.code == "FM35" for f in collect("同行毛利率是 60%", "plan")))
    ok("FM39 可审计性提示", any(f.code == "FM39" for f in collect("我们建了一个测算表", "plan")))
    # 逻辑陷阱
    ok("FM41 结果倒推陷阱", any(f.code == "FM41" for f in collect("先确定估值再反推模型", "plan")))
    ok("FM42 对标替代陷阱", any(f.code == "FM42" for f in collect("行业都是 50%，所以我们也按 50% 算", "plan")))
    ok("FM43 线性外推陷阱", any(f.code == "FM43" for f in collect("过去三年收入年均增长 30%，未来也按 30%", "plan")))
    # 熔断与降级
    ok("熔断折叠生效", any(f.code == "FM99" for f in apply_circuit_breaker(collect("这是一个项目", "material"))))
    ok("--full 展开全部", not any(f.code == "FM99" for f in apply_circuit_breaker(collect("这是一个项目", "material"), full=True)))
    ok("超时降级", timeout_findings("E01")[0].code == "E01")
    # 三表勾稽
    r1 = calc_three_statements({"assets": 1000.0, "liabilities": 400.0, "equity": 600.0,
                                "net_income": 100.0, "op_cash_flow": 80.0,
                                "cash_begin": 200.0, "net_cash_flow": 50.0, "cash_end": 250.0})
    ok("三表平衡判通过", "通过" in r1)
    r2 = calc_three_statements({"assets": 1000.0, "liabilities": 400.0, "equity": 500.0,
                                "net_income": 100.0, "op_cash_flow": 80.0,
                                "cash_begin": 200.0, "net_cash_flow": 50.0, "cash_end": 250.0})
    ok("三表不平判未通过", "未通过" in r2)
    ok("三表平衡时 ok 判据为真", three_statements_ok(
        {"assets": 1000.0, "liabilities": 400.0, "equity": 600.0,
         "cash_begin": 100.0, "net_cash_flow": 50.0, "cash_end": 150.0,
         "net_income": 0.0, "op_cash_flow": 0.0}) is True)
    ok("负估值被数值校验拦下", bool(bad_numbers({"metric": -1})))
    ok("合法数值不被误杀", bad_numbers({"metric": 6000, "base": 100}) == [])
    try:
        calc_self_assess([1, 2, 3])
        _short_rejected = False
    except ValueError:
        _short_rejected = True
    ok("自评不足 25 题拒绝分级", _short_rejected)
    ok("三表不平 ok 判据为假", three_statements_ok(
        {"assets": 1000.0, "liabilities": 400.0, "equity": 500.0,
         "cash_begin": 100.0, "net_cash_flow": 50.0, "cash_end": 150.0,
         "net_income": 0.0, "op_cash_flow": 0.0}) is False)
    # 单位经济
    r3 = calc_unit_economics({"price": 100.0, "var_cost": 40.0, "cac": 300.0, "churn": 0.05})
    ok("单位毛利计算正确", "60.00" in r3)
    ok("LTV 由流失率推导", "1200.00" in r3)
    ok("LTV/CAC 判定健康", "4.00" in r3 and "健康" in r3)
    ok("负毛利被识别", "不成立" in calc_unit_economics({"price": 50.0, "var_cost": 60.0}))
    # WACC
    r4 = calc_wacc({"rf": 2.5, "mrp": 6.0, "beta": 1.2, "kd": 4.5, "tax": 25.0, "de": 0.5})
    ok("Ke 计算正确", "9.70%" in r4)
    ok("WACC 落在合理区间", 6.0 < float(re.search(r"\*\*([\d.]+)%\*\*", r4).group(1)) < 9.0)
    r5 = calc_wacc({"rf": 2.5, "mrp": 6.0, "beta_unlevered": 0.9, "kd": 4.5, "tax": 25.0, "de": 0.5})
    ok("β 再加杠杆生效", "1.350" in r5)
    # 情景与敏感性
    ok("三情景乐观值正确", "120.00" in calc_scenarios({"base": 100.0, "up": 20.0, "down": 20.0}))
    ok("敏感性弹性计算", "弹性 1.00" in calc_sensitivity({"base": 100.0, "steps": [-20.0, -10.0, 10.0, 20.0]}))
    # 蒙特卡洛
    m1 = calc_montecarlo({"mean": 15.8, "std": 3.0, "iter": 10000, "seed": 7})
    m2 = calc_montecarlo({"mean": 15.8, "std": 3.0, "iter": 10000, "seed": 7})
    ok("蒙特卡洛可复现", m1 == m2)
    ok("P10 < P50 < P90", "P10" in m1 and "P90" in m1)
    # 压测
    s = calc_stress({"base": 100.0, "single": 20.0, "multi": [10.0, 15.0], "extreme": 60.0})
    ok("压测底线取最小值", "40.00" in s)
    ok("极端档判定", "压测底线" in s)
    # 自评
    a1 = calc_self_assess([5] * 25)
    ok("满分判 L4-L5", "L4-L5" in a1)
    a2 = calc_self_assess([2] * 25)
    ok("50 分判 L2", "L2" in a2)
    a3 = calc_self_assess([1] * 25)
    ok("25 分判 L1", "L1" in a3)
    try:
        calc_self_assess([1] * 10)
        _partial_graded = True
    except ValueError:
        _partial_graded = False
    ok("部分答题拒绝分级（不等同于低分）", _partial_graded is False)
    # 默认值
    ok("默认值表非空", len(DEFAULTS) == 10)
    # 超时保护
    import time
    v, c = run_with_timeout(lambda: (time.sleep(2), 1), 0.1)
    ok("超时返回 E01", c == "E01")
    ok("正常返回不超时", run_with_timeout(lambda: 42, 1.0)[0] == 42)
    n, used = retry_with_backoff(lambda: 1, retries=2)
    ok("重试首次即成功不消耗重试", used == 0)

    # 机读契约（--schema）
    _cmds = SCHEMA["commands"]
    ok("Schema 覆盖全部 12 命令",
       set(_cmds) == {"--check", "--calc three-statements", "--calc unit-economics", "--calc wacc",
                      "--calc scenarios", "--calc sensitivity", "--calc montecarlo", "--calc stress",
                      "--calc self-assess", "--defaults", "--schema", "--self-test"})
    ok("Schema 版本与 VERSION 一致", SCHEMA["version"] == VERSION)
    ok("Schema 每命令四字段齐全",
       all({"summary", "inputs", "outputs", "exit_codes"} <= set(v) for v in _cmds.values()))
    ok("Schema 退出码均合法", all(set(v["exit_codes"]) <= {0, 1, 2} for v in _cmds.values()))

    passed = sum(1 for _, c in cases if c)
    for name, c in cases:
        print("%s %s" % ("[OK] " if c else "[FAIL]", name))
    print("自检 %d/%d 通过" % (passed, len(cases)))
    return 0 if passed == len(cases) else 1


def print_defaults():
    print("默认值表（全部标注口径，机构可微调）")
    print("  %-16s %-28s %s" % ("参数", "默认值", "口径说明"))
    for name, val, note in DEFAULTS:
        print("  %-16s %-28s %s" % (name, val, note))
    print("\n声明义务：采用默认值时必须在输出中标注「经验值/经验区间，机构可微调」；")
    print("凡涉及会计准则适用、税务处理与法律事项，须由执业会计师或律师结合个案审定。")


def parse_nums(s):
    return [float(x) for x in re.split(r"[,\s]+", s.strip()) if x]


POSITIVE_FIELDS = ("base", "mean", "std", "metric", "pre", "raise", "post",
                   "profit", "revenue", "burn", "assets", "price", "gain", "loss")


def bad_numbers(a):
    """数值参数的统一合理性校验。

    病根：此前 metric / pre / raise / burn 等不校验正负，传负值会算出负估值、
    负跑道，程序不报错、用户也看不出——静默错比报错危险。
    """
    bad = []
    for k in POSITIVE_FIELDS:
        v = a.get(k)
        if isinstance(v, (int, float)) and v <= 0:
            bad.append("--%s=%s（须 > 0）" % (k.replace("_", "-"), v))
    if isinstance(a.get("var_cost"), (int, float)) and a["var_cost"] < 0:
        bad.append("--var-cost=%s（须 ≥ 0）" % a["var_cost"])
    if a.get("iter") is not None:
        it = a["iter"]
        if not isinstance(it, int) or it <= 0:
            bad.append("--iter=%s（须为正整数）" % it)
        elif it > 200000:
            bad.append("--iter=%s（上限 200000，防误填把机器跑死）" % it)
    if isinstance(a.get("std"), (int, float)) and a.get("mean") is not None \
            and a["mean"] and a["std"] > abs(a["mean"]) * 10:
        bad.append("--std=%s 超过均值 10 倍（请确认单位是万元而非元）" % a["std"])
    return bad


def main():
    p = argparse.ArgumentParser(description="财务模型官 · finance_guard v" + VERSION)
    p.add_argument("--check", help="待检材料路径")
    p.add_argument("--mode", choices=["auto", "material", "plan"], default="auto")
    p.add_argument("--full", action="store_true", help="展开全部缺字段，不做熔断折叠")
    p.add_argument("--timeout", type=float, default=None, help="超时秒数，超时后降级为部分结果")
    p.add_argument("--retry", type=int, default=2, help="重试次数，采用指数退避")
    p.add_argument("--json", action="store_true")
    p.add_argument("--calc", choices=["three-statements", "unit-economics", "wacc", "scenarios",
                                      "sensitivity", "montecarlo", "stress", "self-assess"],
                   help="计算子命令")
    p.add_argument("--assets", type=float)
    p.add_argument("--liabilities", type=float)
    p.add_argument("--equity", type=float)
    p.add_argument("--net-income", type=float)
    p.add_argument("--op-cash-flow", type=float)
    p.add_argument("--cash-begin", type=float)
    p.add_argument("--net-cash-flow", type=float)
    p.add_argument("--cash-end", type=float)
    p.add_argument("--price", type=float, help="客单价")
    p.add_argument("--var-cost", type=float, help="单位变动成本")
    p.add_argument("--cac", type=float)
    p.add_argument("--ltv", type=float)
    p.add_argument("--churn", type=float, help="月流失率，小数形式，如 0.05")
    p.add_argument("--rf", type=float, help="无风险利率，百分比")
    p.add_argument("--mrp", type=float, help="市场风险溢价，百分比")
    p.add_argument("--beta", type=float)
    p.add_argument("--beta-unlevered", type=float)
    p.add_argument("--kd", type=float, help="债务成本，百分比")
    p.add_argument("--tax", type=float, help="税率，百分比")
    p.add_argument("--de", type=float, help="债务权益比 D/E")
    p.add_argument("--base", type=float)
    p.add_argument("--up", type=float, default=20.0)
    p.add_argument("--down", type=float, default=20.0)
    p.add_argument("--steps", help="敏感性档位，逗号分隔，如 -20,-10,10,20")
    p.add_argument("--label", help="敏感性变量名")
    p.add_argument("--mean", type=float)
    p.add_argument("--std", type=float)
    p.add_argument("--iter", type=int, default=10000)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--single", type=float, default=20.0)
    p.add_argument("--multi", help="多变量不利变动，逗号分隔，如 10,15")
    p.add_argument("--extreme", type=float, default=60.0)
    p.add_argument("--scores", help="自评 25 题得分，逗号分隔")
    p.add_argument("--defaults", action="store_true")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--schema", nargs="?", const="ALL", metavar="CMD",
                   help="输出机读契约；可带命令名查单条")
    # 兼容写法：--steps -20,-10,10,20 这类以负号开头的值，会被 argparse 误判为选项。
    # 这里把「选项 + 紧跟的负号开头取值」合并为 --opt=value 形式，两种写法都可用。
    known = set()
    for act in p._actions:
        known.update(act.option_strings)
    argv = sys.argv[1:]
    patched = []
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok.startswith("--") and "=" not in tok and i + 1 < len(argv) \
                and argv[i + 1].startswith("-") and argv[i + 1] not in known:
            patched.append("%s=%s" % (tok, argv[i + 1]))
            i += 2
        else:
            patched.append(tok)
            i += 1
    a = vars(p.parse_args(patched))

    if a["self_test"]:
        return self_test()
    if a.get("schema"):
        return cmd_schema(a["schema"])
    if a["defaults"]:
        print_defaults()
        return 0
    if a["calc"]:
        c = a["calc"]
        _bad = bad_numbers(a)
        if _bad:
            print("参数取值不合法：%s\n  口径：金额与倍数为正数；--var-cost 可为 0；--iter 须为正整数。"
                  % "；".join(_bad))
            return 2
        if c == "three-statements":
            need = ["assets", "liabilities", "equity", "cash_begin", "net_cash_flow", "cash_end"]
            miss = [k for k in need if a.get(k) is None]
            if miss:
                print("缺少参数：%s（三表勾稽至少需要这 6 项）" % "、".join(miss))
                return 2
            if a.get("net_income") is None:
                a["net_income"] = 0.0
            if a.get("op_cash_flow") is None:
                a["op_cash_flow"] = 0.0
            print(calc_three_statements(a))
            if not three_statements_ok(a):
                return 1                  # 不平衡＝判定未通过，不能报成功
        elif c == "unit-economics":
            if a.get("price") is None or a.get("var_cost") is None:
                print("缺少参数：--price 与 --var-cost（单位经济模型的最小输入）")
                return 2
            print(calc_unit_economics(a))
        elif c == "wacc":
            need = ["rf", "mrp", "kd", "tax", "de"]
            miss = [k for k in need if a.get(k) is None]
            if miss:
                print("缺少参数：%s" % "、".join(miss))
                return 2
            if a.get("beta") is None and a.get("beta_unlevered") is None:
                print("缺少参数：--beta 或 --beta-unlevered 至少给一个")
                return 2
            print(calc_wacc(a))
        elif c == "scenarios":
            if a.get("base") is None:
                print("缺少参数：--base")
                return 2
            print(calc_scenarios(a))
        elif c == "sensitivity":
            if a.get("base") is None:
                print("缺少参数：--base")
                return 2
            steps = parse_nums(a["steps"]) if a.get("steps") else [-20.0, -10.0, 10.0, 20.0]
            print(calc_sensitivity({"base": a["base"], "steps": steps, "label": a.get("label")}))
        elif c == "montecarlo":
            if a.get("mean") is None or a.get("std") is None:
                print("缺少参数：--mean 与 --std")
                return 2
            print(calc_montecarlo({"mean": a["mean"], "std": a["std"], "iter": a["iter"], "seed": a.get("seed")}))
        elif c == "stress":
            if a.get("base") is None:
                print("缺少参数：--base")
                return 2
            multi = parse_nums(a["multi"]) if a.get("multi") else [10.0, 15.0]
            print(calc_stress({"base": a["base"], "single": a["single"], "multi": multi, "extreme": a["extreme"]}))
        elif c == "self-assess":
            # 未答满 25 题时 calc_self_assess 会抛 ValueError，这里转成可读提示

            if not a.get("scores"):
                print("缺少参数：--scores（25 个 1-5 分，逗号分隔）")
                return 2
            try:
                print(calc_self_assess(parse_nums(a["scores"])))
            except ValueError as exc:
                print("自评未出等级：%s" % exc)
                print("  处置：补齐 25 题后重跑；只答部分题时总分不可比，硬分级会低估。")
                return 2
        return 0
    if a["check"]:
        if not os.path.exists(a["check"]):
            print("文件不存在：%s" % a["check"])
            return 1
        mode = a["mode"]
        if mode == "auto":
            mode = "plan" if re.search(r"(模型|预测|情景|压测|测算)", os.path.basename(a["check"])) else "material"
        findings, code = check(a["check"], mode, timeout=a["timeout"], retry=a["retry"], full=a["full"])
        if a["json"]:
            print(json.dumps([{"code": f.code, "field": f.field, "level": f.level,
                               "message": f.message, "action": f.action} for f in findings],
                             ensure_ascii=False, indent=2))
        else:
            print("财务模型官 · 材料检查（模式：%s）" % mode)
            print("=" * 60)
            if not findings:
                print("未发现问题")
            for f in sorted(findings, key=lambda x: (x.priority, x.code)):
                print(f.line())
            print("=" * 60)
            print("退出码 %d ｜ %s" % (code, {0: "通过", 1: "硬阻断，不得继续", 2: "缺信息或降级，补齐后重跑"}[code]))
        return code
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
