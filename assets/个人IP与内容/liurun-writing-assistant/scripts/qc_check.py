#!/usr/bin/env python3
"""刘润式商业写作质检脚本。

12 项检查，分三类：结构 4 项、风格 5 项、内容 3 项。
零依赖，仅用标准库。

用法：
    python3 scripts/qc_check.py <文章路径>
    python3 scripts/qc_check.py <文章路径> --json
    python3 scripts/qc_check.py <文章路径> --golden-ref <金句参考库.txt>

退出码：0 = 无 FAIL；1 = 存在 FAIL；2 = 用法或文件错误。

阈值定义见 references/language-metrics.md 第 5、6 节。
"""

import argparse
import json
import re
import sys
from pathlib import Path

# ---------- 阈值（见 references/language-metrics.md） ----------
AVG_SENT_MAX = 20.0        # 平均句长上限
SINGLE_SENT_MAX = 40       # 单句字数上限
SHORT_RATIO_MIN = 0.30     # 短句（<=10字）占比下限
SHORT_LEN = 10             # 短句定义
PARA_SENT_MAX = 3          # 每段句数上限
QUESTION_MIN = 3           # 设问-回答轮次下限
YOU_DENSITY_MIN = 8.0      # "你"字密度（每千字），待验证
BENZHI_MAX = 2             # "本质上"频次上限
GOLDEN_MIN_LEN = 8         # 金句候选最短字数
GOLDEN_LEN = 20            # 金句候选长度上限

# ---------- AI 味禁词（见 references/ai-flavor-ban.md） ----------
BANNED = [
    "首先，", "其次，", "最后，", "综上所述", "值得注意的是", "不难发现", "由此可见",
    "赋能", "抓手", "打造闭环", "生态化反",
    "在当今", "随着技术的不断进步", "近年来，",
    "说白了", "这意味着", "换句话说", "不可否认",
    "据报道", "有消息称", "业内普遍认为", "相关数据显示",
]
VAGUE = ["某工具", "某个模型", "一些公司", "很多企业", "有些人"]
PLURAL = ["大家", "各位"]

# 元讨论标记：本行在讨论/禁止这些词时，豁免禁词命中
META_MARKERS = ("禁止", "不要写", "这类词", "禁词", "替换", "应避免", "禁用")

SENT_END = re.compile(r"[。！？!?；;]")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.、)])\s+")


def read_text(path):
    p = Path(path)
    if not p.exists():
        print(f"文件不存在：{path}", file=sys.stderr)
        sys.exit(2)
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return p.read_text(encoding="utf-8", errors="replace")


def strip_markdown(text):
    """去掉 markdown 语法，保留正文用于统计。"""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```") or s.startswith(">"):
            continue
        s = HEADING.sub(r"\2", s)
        s = LIST_ITEM.sub("", s)
        s = re.sub(r"[*_`~]", "", s)
        s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
        if s:
            out.append(s)
    return "\n".join(out)


def split_sentences(body):
    """按中文句末标点切句，返回非空句子列表。"""
    parts = []
    for line in body.splitlines():
        buf = ""
        for ch in line:
            buf += ch
            if SENT_END.match(ch):
                if buf.strip():
                    parts.append(buf.strip())
                buf = ""
        if buf.strip():
            parts.append(buf.strip())
    return [s for s in parts if re.search(r"[\u4e00-\u9fff]", s)]


def split_paragraphs(body):
    blocks = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
    return blocks


def cjk_len(s):
    return len(re.sub(r"\s", "", s))


class Report:
    def __init__(self):
        self.items = []

    def add(self, cid, name, level, ok, detail):
        self.items.append({"id": cid, "name": name, "level": level,
                           "ok": ok, "detail": detail})

    def fail(self, cid, name, detail):
        self.add(cid, name, "FAIL", False, detail)

    def warn(self, cid, name, detail):
        self.add(cid, name, "WARN", False, detail)

    def ok(self, cid, name, detail=""):
        self.add(cid, name, "PASS", True, detail)

    def counts(self):
        f = sum(1 for i in self.items if i["level"] == "FAIL")
        w = sum(1 for i in self.items if i["level"] == "WARN")
        p = sum(1 for i in self.items if i["level"] == "PASS")
        return p, w, f


# ---------------- 结构类 ----------------
def check_structure(text, body, sents, headings, r):
    # S1 逻辑节点可辨识
    markers = ["背景", "冲突", "问题", "答案", "场景导入", "打破认知", "核心逻辑"]
    hit = [m for m in markers if m in text]
    if len(hit) >= 2:
        r.ok("S1", "逻辑节点可辨识", f"命中 {hit[:4]}")
    else:
        r.warn("S1", "逻辑节点可辨识", "未识别到 SCQA 节点，建议在小标题或首句显式标注")

    # S2 排布结构可辨识
    h2 = [h for lv, h in headings if lv >= 2]
    n_h2 = len(h2)
    sig = []
    if 2 <= n_h2 <= 4:
        sig.append("3段式")
    if 8 <= n_h2 <= 12:
        sig.append("10点式")
    if 20 <= n_h2 <= 36:
        sig.append("32条")
    if re.search(r"^0?1[\s、.．]|引言|最后的话", text, re.M):
        sig.append("3段式(01/03特征)")
    if sig:
        r.ok("S2", "排布结构可辨识", "、".join(sorted(set(sig))))
    else:
        r.warn("S2", "排布结构可辨识", f"二级标题 {n_h2} 个，未匹配 3段式/10点式/32条 特征")

    # S3 小标题信息密度
    # 3段式的结构标题（01 引言 / 02 内容 / 03 最后的话）是模板定义，不算分区标签
    STRUCT_HEADS = {"引言", "内容", "最后的话", "正文", "结语", "序言", "写在最后"}
    if not h2:
        r.warn("S3", "小标题信息密度", "无小标题，读者无法模块化阅读")
    else:
        def is_struct_head(h):
            t = re.sub(r"^\s*0?\d+[\s、.．]*", "", h).strip()
            return t in STRUCT_HEADS
        struct = [h for h in h2 if is_struct_head(h)]
        content_heads = [h for h in h2 if not is_struct_head(h)]
        if not content_heads:
            r.warn("S3", "小标题信息密度",
                   "仅有结构标题（引言/内容/最后的话），建议在正文中增设承载观点的内容小标题")
        else:
            bad = [h for h in content_heads if cjk_len(h) < 8 or
                   re.match(r"^(第[一二三四五六七八九十\d]+[部分点节]|正文|内容)$", h.strip())]
            if bad:
                r.warn("S3", "小标题信息密度", f"{len(bad)} 个内容小标题过短或是分区标签：{bad[:3]}")
            else:
                r.ok("S3", "小标题信息密度",
                     f"{len(content_heads)} 个内容小标题均承载完整观点（另有 {len(struct)} 个结构标题）")

    # S4 小标题句式统一
    if len(h2) < 3:
        r.warn("S4", "小标题句式统一", "小标题少于 3 个，无法判断句式统一性")
    else:
        q = sum(1 for h in h2 if h.rstrip().endswith("？") or "？" in h)
        if 0 < q < len(h2):
            r.warn("S4", "小标题句式统一", f"提问式 {q} 个、非提问式 {len(h2)-q} 个，句式混用")
        else:
            r.ok("S4", "小标题句式统一", "句式一致")


# ---------------- 风格类 ----------------
def check_style(text, body, sents, r):
    # E1 设问-回答轮次
    q = text.count("？") + text.count("?")
    if q >= QUESTION_MIN:
        r.ok("E1", "设问-回答轮次", f"{q} 处设问")
    else:
        r.warn("E1", "设问-回答轮次", f"仅 {q} 处设问，低于 {QUESTION_MIN}，偏单向灌输")

    # E2 "你"字密度
    density = round(text.count("你") / max(cjk_len(body), 1) * 1000, 1)
    if density >= YOU_DENSITY_MIN:
        r.ok("E2", "「你」字密度", f"{density}/千字（待验证指标）")
    else:
        r.warn("E2", "「你」字密度", f"{density}/千字，低于 {YOU_DENSITY_MIN}，对象感偏弱（待验证指标）")

    # E3 第二人称纪律
    hits = [w for w in PLURAL if w in text]
    if hits:
        r.fail("E3", "第二人称纪律", f"出现复数称呼 {hits}，破坏一对一对话感")
    else:
        r.ok("E3", "第二人称纪律", "未使用「大家」「各位」")

    # E4 AI 味禁词
    found = []
    for line in text.splitlines():
        if any(m in line for m in META_MARKERS):
            continue
        for w in BANNED + VAGUE:
            if w in line:
                found.append(w)
    if found:
        uniq = sorted(set(found))
        r.fail("E4", "AI 味禁词", f"{len(found)} 处：{'、'.join(uniq[:6])}")
    else:
        r.ok("E4", "AI 味禁词", "未命中")

    # E4b 差异化项："本质上"允许但受限
    n_bz = text.count("本质上")
    if n_bz == 0:
        r.ok("E4b", "「本质上」频次", "未使用")
    elif n_bz <= BENZHI_MAX:
        paired = ("表面上" in text) or ("看起来" in text) or ("表面看" in text)
        if paired:
            r.ok("E4b", "「本质上」频次", f"{n_bz} 次，且与「表面上」类表述配对")
        else:
            r.warn("E4b", "「本质上」频次", f"{n_bz} 次，但未见「表面上」类配对，需形成完整推理")
    else:
        r.fail("E4b", "「本质上」频次", f"{n_bz} 次，超过上限 {BENZHI_MAX}，形成机械排比")

    # E5 短句联合约束
    lens = [cjk_len(s) for s in sents]
    if not lens:
        r.warn("E5", "短句联合约束", "未能切分出句子")
        return
    avg = round(sum(lens) / len(lens), 1)
    mx = max(lens)
    short = round(sum(1 for x in lens if x <= SHORT_LEN) / len(lens), 2)
    problems = []
    if avg > AVG_SENT_MAX:
        problems.append(f"平均句长 {avg} > {AVG_SENT_MAX}")
    if mx > SINGLE_SENT_MAX:
        problems.append(f"最长句 {mx} > {SINGLE_SENT_MAX}")
    if short < SHORT_RATIO_MIN:
        problems.append(f"短句占比 {short:.0%} < {SHORT_RATIO_MIN:.0%}")
    if problems:
        r.fail("E5", "短句联合约束", "；".join(problems))
    else:
        r.ok("E5", "短句联合约束", f"平均 {avg} 字 / 最长 {mx} 字 / 短句占比 {short:.0%}")

    # 段落长度（并入 E5 之外的提示，作为 E5 的补充项，计入 WARN）
    longparas = [i + 1 for i, p in enumerate(split_paragraphs(body))
                 if len(split_sentences(p)) > PARA_SENT_MAX]
    if longparas:
        r.warn("E5b", "段落句数", f"{len(longparas)} 段超过 {PARA_SENT_MAX} 句，位置：{longparas[:5]}")


# ---------------- 内容类 ----------------
def check_content(text, body, r):
    # C1 案例机制痕迹
    case_markers = ["举个例子", "比如", "例如", "案例", "有个", "有一次", "当年"]
    hits = [m for m in case_markers if m in text]
    if hits:
        r.ok("C1", "案例痕迹", f"命中 {hits[:4]}")
    else:
        r.warn("C1", "案例痕迹", "未识别到案例。多个观点应有具体案例支撑机制")

    # C2 数据来源标注
    nums = re.findall(r"\d+(?:\.\d+)?\s*(?:%|％|万|亿|倍|元|天|个月|年|家)", text)
    src = re.findall(r"来源|数据来源|据.{0,12}(?:报告|统计|研究)|\(.*?\d{4}.*?\)|（.*?\d{4}.*?）", text)
    if not nums:
        r.ok("C2", "数据来源标注", "未使用量化数据")
    elif src:
        r.ok("C2", "数据来源标注", f"{len(nums)} 处数据，{len(src)} 处来源标记")
    else:
        r.fail("C2", "数据来源标注", f"{len(nums)} 处数据未见来源标注，违反三级数据纪律")

    # C3 结尾金句（原创性由 --golden-ref 或人工确认）
    paras = split_paragraphs(body)
    tail = paras[-1] if paras else ""
    tail_sents = [s for s in split_sentences(tail) if not s.rstrip().endswith("？")]
    short_tail = [s for s in tail_sents if GOLDEN_MIN_LEN <= cjk_len(s) <= GOLDEN_LEN]
    if short_tail:
        r.ok("C3", "结尾金句", f"结尾含 20 字以内收束句：{short_tail[-1]}")
    else:
        r.warn("C3", "结尾金句", "结尾未见 20 字以内的收束句，建议补一句金句")


def check_golden_ref(text, ref_path, r):
    """可选：与参考金句库做字符重合度检查。"""
    ref = Path(ref_path)
    if not ref.exists():
        r.warn("C3b", "金句原创性", f"参考库不存在：{ref_path}")
        return
    refs = [l.strip() for l in read_text(ref_path).splitlines() if l.strip()]
    body = strip_markdown(text)
    hits = []
    for rl in refs:
        if len(rl) < 6:
            continue
        # 以 6 字滑窗检测重合
        for i in range(0, len(rl) - 5):
            if rl[i:i + 6] in body:
                hits.append(rl)
                break
    if hits:
        r.fail("C3b", "金句原创性", f"与参考库重合 {len(hits)} 条：{hits[:3]}")
    else:
        r.ok("C3b", "金句原创性", f"与参考库（{len(refs)} 条）无 6 字以上连续重合")


def main():
    ap = argparse.ArgumentParser(description="刘润式商业写作质检")
    ap.add_argument("article", help="待检查的文章路径")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--golden-ref", default=None, help="金句参考库（每行一句）")
    args = ap.parse_args()

    text = read_text(args.article)
    body = strip_markdown(text)
    sents = split_sentences(body)
    headings = []
    for line in text.splitlines():
        m = HEADING.match(line.strip())
        if m:
            headings.append((len(m.group(1)), m.group(2).strip()))

    r = Report()
    check_structure(text, body, sents, headings, r)
    check_style(text, body, sents, r)
    check_content(text, body, r)
    if args.golden_ref:
        check_golden_ref(text, args.golden_ref, r)

    p, w, f = r.counts()

    if args.json:
        print(json.dumps({"article": args.article, "pass": p, "warn": w, "fail": f,
                          "items": r.items,
                          "verdict": "通过" if f == 0 else "不通过"},
                         ensure_ascii=False, indent=2))
    else:
        print(f"PASS {p} / WARN {w} / FAIL {f}")
        for it in r.items:
            if it["level"] != "PASS":
                print(f"  [{it['level']}] {it['id']} {it['name']}：{it['detail']}")
        print(f"结论：{'通过' if f == 0 else '不通过'}")

    return 0 if f == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
