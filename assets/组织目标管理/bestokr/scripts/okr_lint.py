#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
okr_lint.py — OKR 文本自动体检（零第三方依赖，仅标准库）

用法:
    python okr_lint.py 终稿.md
    python okr_lint.py 终稿.md --json
    python okr_lint.py 终稿.md --mode A          # 模式 A：额外检查对齐标注
    cat 终稿.md | python okr_lint.py -

判定规则与 references/kr-craft.md 的体检评分维度一致。
只做静态文本检查：能抓格式病，抓不了业务合理性。业务判断仍由人来做。
"""

import argparse
import json
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ---------------- 词典 ----------------

VAGUE_WORDS = [
    "优化", "提升", "加强", "改善", "完善", "推进", "深化", "强化", "夯实",
    "赋能", "抓手", "闭环", "对齐", "做好", "抓好", "推动", "加快", "持续",
    "提高", "增强", "形成机制", "推进落地",
]

# O 命中判 ❌；KR 命中只判 ⚠（KR 的首要毛病是量化，不是文风）
INFORMAL_WORDS = [
    # 口语比喻
    "做厚", "盘子", "搞起来", "搞上去", "弄好", "兜住", "撑起来", "底下的洞",
    "漏水", "补窟窿", "立住", "扛住", "拉齐", "拉通", "跑通",
    # 互联网黑话
    "抓手", "闭环", "赋能", "颗粒度", "打法", "组合拳", "心智", "沉淀",
    "体感", "护城河", "生态化反", "顶层设计", "全链路",
    # 夸张修辞 / 口号
    "极致", "颠覆", "一流", "第一", "跨越式", "弯道超车", "引爆",
    "现象级", "指数级", "全面领先", "引领行业", "打造标杆",
]

TASK_VERBS = [
    "完成", "推进", "上线", "开发", "开展", "组织", "搭建", "启动",
    "落地", "实施", "参与", "建设", "编写", "梳理",
]

TIME_RE = re.compile(
    r"(\d{1,2}\s*[-/月]\s*\d{1,2}|Q[1-4]|[一二三四1-4]\s*季度|"
    r"季[末初]|年[底末]|\d+\s*(月底|月末|日前|周内)|H[12]|半年内)"
)

NUM_RE = re.compile(r"\d+(\.\d+)?\s*[%％]?|\d+(\.\d+)?\s*(pp|个百分点)")

BASELINE_RE = re.compile(
    r"(从\s*[^，。；\s]{1,15}\s*(?:到|至|提升至?|降低至?|提高至?|增长至?|降至?)\s*[^，。；\s]{1,15}"
    r"|→|->|-->"
    r"|(?:提升|提高|增长|降低|下降|压缩|缩短|减少|净增)[^0-9，。；]{0,8}\d+(\.\d+)?\s*[%％]?"
    r"|(?:达到|维持在|控制在|保持在|不低于|不超过|≤|≥)\s*\d+(\.\d+)?\s*[%％]?)"
)

SOURCE_RE = re.compile(
    r"(数据(?:取自|来源|来自|以)|统计|报表|监控|口径|埋点|CRM|系统|平台|"
    r"台账|第三方|验收|问卷|看板|后台|考核|调研|抽查|财报|工单|"
    r"由[^，。；]{0,12}(?:提供|确认|统计|核定)|以[^，。；]{0,10}为准)"
)

CONF_RE = re.compile(r"(?:信心|置信|信心指数)\s*[:：]?\s*(0?\.\d+|1(?:\.0)?)")

TODO_MARK_RE = re.compile(r"(⚠|❓|待确认|待填|【待填|建议区间)")

ALIGN_ICONS = {
    "\U0001F3AF": "直接承接",   # 🎯
    "\U0001F517": "间接支撑",   # 🔗
    "\U0001F680": "杠杆放大",   # 🚀
    "\U0001F6E1": "基线保障",   # 🛡
    "\U0001F331": "自主补充",   # 🌱
}

# 兼容写法：O： / O1： / O1. / **O1：** / - **KR1.1** 内容
# 分隔符只认 中文冒号/英文冒号/顿号/空白。不能用裸 "." —— KR2.2 的小数点会被误当分隔符。
SEP = r"(?:[：:、]|\s)\s*"
O_RE = re.compile(r"^\s*(?:[-*#>•\s]*)O\s*[\d.]*\**\s*" + SEP + r"(.+?)\s*$")
KR_RE = re.compile(r"^\s*(?:[-*#>•\s]*)KR\s*[\d.]*\**\s*" + SEP + r"(.+?)\s*$")
TABLE_RE = re.compile(r"^\s*\|")


# ---------------- 解析 ----------------

def parse(text):
    """返回 [{'o': str, 'krs': [str, ...]}, ...]"""
    groups = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if TABLE_RE.match(line):   # 跳过 markdown 表格行（对齐地图、清单等）
            continue
        m_o = O_RE.match(line)
        m_kr = KR_RE.match(line)
        if m_o:
            groups.append({"o": m_o.group(1).strip(), "krs": [], "raw": line})
        elif m_kr:
            if not groups:
                groups.append({"o": "(未命名目标)", "krs": [], "raw": ""})
            groups[-1]["krs"].append(m_kr.group(1).strip())
    return groups


def core_o(o_text):
    """去掉 (承接：…) 之类的括注后再统计字数"""
    return re.split(r"[（(]", o_text)[0].strip()


def cn_len(s):
    return len([c for c in s if c.strip()])


# ---------------- 检查 ----------------

def lint(text, mode="auto"):
    groups = parse(text)
    issues = []
    all_krs = [k for g in groups for k in g["krs"]]
    n_o, n_kr = len(groups), len(all_krs)

    if n_o == 0:
        issues.append(("❌", "未解析到任何 O（目标）。请用 `O：` 或 `O1：` 开头。"))
        return {"groups": groups, "issues": issues, "score": 0, "breakdown": {},
                "counts": {"o": 0, "kr": 0}}

    # --- O 层检查 ---
    o_len_ok = True
    o_num_ok = True
    o_tone_penalty = 0
    if n_o > 3:
        issues.append(("❌", f"O 有 {n_o} 个，超过 3 个 → 说明没有聚焦，砍到 1-3 个。"))
    for i, g in enumerate(groups, 1):
        core = core_o(g["o"])
        L = cn_len(core)
        if L > 30:
            o_len_ok = False
            issues.append(("⚠", f"O{i} 核心表述 {L} 字，超过 30 字 → 「{core}」建议收敛。"))
        if re.search(r"\d", core):
            o_num_ok = False
            issues.append(("⚠", f"O{i} 含数字，O 应定性、数字属于 KR → 「{core}」。"))
        hits = [w for w in INFORMAL_WORDS if w in core]
        if hits:
            o_tone_penalty += len(hits)
            issues.append(("❌", f"O{i} 语域不正式，含 {hits[:4]}"
                                f"（口语/黑话/夸张词）→ 「{core}」建议改为书面表达。"))

    for i, kr in enumerate(all_krs, 1):
        hits = [w for w in INFORMAL_WORDS if w in kr]
        if hits:
            issues.append(("⚠", f"KR{i} 含 {hits[:3]}，正式汇报场合建议替换 → 「{kr[:28]}…」"))

    # --- KR 层检查 ---
    has_num = has_time = has_base = has_src = 0
    task_kr, vague_kr = [], []
    for gi, g in enumerate(groups, 1):
        if g["o"] == "(未命名目标)":
            continue
        if len(g["krs"]) < 3:
            issues.append(("❌", f"O{gi} 下只有 {len(g['krs'])} 条 KR，不足 3 条 → 要么 O 太虚，要么 KR 没拆开。"))
        elif len(g["krs"]) > 5:
            issues.append(("⚠", f"O{gi} 下有 {len(g['krs'])} 条 KR，超过 5 条 → O 太胖，建议拆成两个 O。"))

    for i, kr in enumerate(all_krs, 1):
        tag = f"KR{i}"
        if NUM_RE.search(kr):
            has_num += 1
        else:
            issues.append(("❌", f"{tag} 未含任何数字 → 「{kr}」"))
        if TIME_RE.search(kr):
            has_time += 1
        else:
            issues.append(("⚠", f"{tag} 未含截止时间 → 「{kr}」"))
        if BASELINE_RE.search(kr):
            has_base += 1
        else:
            issues.append(("⚠", f"{tag} 未见「基线→目标」结构（如 从 X 提升至 Y）→ 「{kr}」"))
        if SOURCE_RE.search(kr):
            has_src += 1
        else:
            issues.append(("ℹ", f"{tag} 未注明数据来源 / 验收方，复盘时无法验证 → 「{kr}」"))

        if any(kr.lstrip().startswith(v) for v in TASK_VERBS) and not NUM_RE.search(kr):
            task_kr.append(tag)
            issues.append(("❌", f"{tag} 是任务式 KR（只描述动作、无结果指标）→ 「{kr}」"))
        hits = [w for w in VAGUE_WORDS if w in kr]
        if hits and not NUM_RE.search(kr):
            vague_kr.append(tag)
            issues.append(("❌", f"{tag} 含模糊词 {hits[:3]} 且无量化 → 「{kr}」"))

    # --- 对齐 / 信心（模式 A） ---
    aligned = sum(1 for kr in all_krs if any(ic in kr for ic in ALIGN_ICONS))
    confs = [float(m.group(1)) for m in (CONF_RE.search(k) for k in all_krs) if m]
    conf_low = sum(1 for c in confs if c <= 0.5)
    conf_high = len(confs) and all(c >= 0.9 for c in confs)

    if mode == "A":
        if all_krs and aligned < len(all_krs):
            issues.append(("⚠", f"{len(all_krs) - aligned}/{len(all_krs)} 条 KR 未标注对齐模式"
                                f"（🎯🔗🚀🛡🌱）→ 无法追溯承接关系。"))
        d = {}
        for kr in all_krs:
            for ic, name in ALIGN_ICONS.items():
                if ic in kr:
                    d[name] = d.get(name, 0) + 1
        if d.get("自主补充", 0) > 1:
            issues.append(("⚠", f"🌱 自主补充有 {d['自主补充']} 条，超过 1 条 → 会稀释对齐度。"))
        if d.get("杠杆放大", 0) > 1:
            issues.append(("⚠", f"🚀 杠杆放大有 {d['杠杆放大']} 条，超过 1 条 → 注意力被分散。"))
        if d and not d.get("直接承接"):
            issues.append(("❌", "没有一条 🎯 直接承接的 KR → 这份 OKR 和上级目标没挂上。"))
    if confs and conf_low == 0:
        issues.append(("⚠", f"没有任何一条 KR 的信心指数 ≤0.5（当前最低 {min(confs)}）→ 目标可能定低了。"))
    if conf_high:
        issues.append(("⚠", "所有 KR 信心指数都 ≥0.9 → 这不是 OKR，是工作计划。"))

    # --- 评分 ---
    def ratio(n):
        return (n / n_kr) if n_kr else 0.0

    b = {}
    b["O 聚焦度"] = round((5 if 1 <= n_o <= 3 else 0) + (5 if o_len_ok else 0)
                         + (3 if o_num_ok else 0) + max(0, 2 - o_tone_penalty), 1)
    b["KR 可量化性"] = round(ratio(has_num) * 15 + ratio(has_base) * 10 + ratio(has_time) * 5, 1)
    b["KR 结果导向"] = round((15 if not task_kr else max(0, 15 - 5 * len(task_kr)))
                            + (10 if not vague_kr else max(0, 10 - 3 * len(vague_kr))), 1)
    b["可验证性"] = round(ratio(has_src) * 15, 1)
    b["挑战度"] = round((10 if conf_low else 0) + (0 if conf_high else 5) if confs else 5, 1)
    score = int(round(sum(b.values())))

    return {
        "groups": groups,
        "issues": issues,
        "score": score,
        "breakdown": b,
        "counts": {"o": n_o, "kr": n_kr, "aligned": aligned,
                   "todo_marks": len(TODO_MARK_RE.findall(text))},
    }


def grade(score):
    if score >= 85:
        return "85-100：可直接用，微调即可"
    if score >= 70:
        return "70-84：能用，但有明显硬伤需改"
    if score >= 50:
        return "50-69：需要较大幅度重写"
    return "<50：本质上是任务清单，建议重新从 O 开始推"


def render(res, mode, src_name):
    L = []
    c = res["counts"]
    L.append(f"OKR 体检报告 · {src_name}    （模式 {mode}）")
    L.append("─" * 52)
    if c["o"] == 0:
        L.append("未解析到 O / KR，无法体检。请确认格式为 `O：` `KR1：`。")
        return "\n".join(L)
    dist = "  ".join(f"O{i}:{len(g['krs'])}" for i, g in enumerate(res["groups"], 1))
    L.append(f"O 数量：{c['o']}   ｜   KR 总数：{c['kr']}   ｜   分布：{dist}")
    L.append(f"对齐标注：{c['aligned']}/{c['kr']}   ｜   待确认标记：{c['todo_marks']} 处")
    L.append("")
    L.append("【问题】")
    if res["issues"]:
        for lvl, msg in res["issues"]:
            L.append(f"  {lvl} {msg}")
    else:
        L.append("  ✅ 未发现明显问题")
    L.append("")
    L.append("【评分】")
    for k, v in res["breakdown"].items():
        L.append(f"  {k:<12} {v:>5}")
    L.append(f"  {'总分':<12} {res['score']:>5} / 100")
    L.append(f"  → {grade(res['score'])}")
    L.append("")
    L.append("注：本脚本只做静态文本检查，能抓格式病，抓不了业务合理性。")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="OKR 文本自动体检")
    ap.add_argument("file", help="待检查的 .md/.txt 文件，'-' 表示从 stdin 读取")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--mode", default="auto", choices=["auto", "A", "B"],
                    help="A=承接拆解（检查对齐标注） B=润色美化")
    ap.add_argument("--from", dest="from_kw", default=None,
                    help="只解析包含该关键词的行之后的内容（用于跳过文档里的上级 OKR 原文与说明段）")
    a = ap.parse_args()

    if a.file == "-":
        text, name = sys.stdin.read(), "<stdin>"
    else:
        with open(a.file, "r", encoding="utf-8") as f:
            text = f.read()
        name = a.file

    if a.from_kw:
        lines = text.splitlines()
        idx = next((i for i, l in enumerate(lines) if a.from_kw in l), None)
        if idx is None:
            print(f"[warn] 未找到关键词「{a.from_kw}」，改为全文检查。", file=sys.stderr)
        else:
            text = "\n".join(lines[idx:])
            name = f"{name} (from 「{a.from_kw}」)"

    res = lint(text, a.mode)

    if a.json:
        out = {k: v for k, v in res.items() if k != "groups"}
        out["source"] = name
        out["grade"] = grade(res["score"])
        out["issues"] = [{"level": lv, "msg": m} for lv, m in res["issues"]]
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(render(res, a.mode, name))

    sys.exit(0 if res["score"] >= 70 else 1)


if __name__ == "__main__":
    main()
