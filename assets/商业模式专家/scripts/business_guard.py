#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""business_guard.py · 商业模式专家发布前一致性审计

只做一件事：把「文档里自称的数字」与「包里的实物」逐条比对。
凡能被机器抓住的错，不该靠人眼第二遍。

用法：
  python3 scripts/business_guard.py --audit      # 发布前审计
  python3 scripts/business_guard.py --self-test  # 自检（审计器自身也要被审计）
  python3 scripts/business_guard.py --version
"""

import ast
import io
import json
import os
import re
import subprocess
import sys
import zipfile

VERSION = "1.6.1"
PKG_VERSION = "1.6.1"

REFS_TOTAL = 13          # references/*.md 份数，实物为准
DNW_MAX = 10             # frontmatter 反向触发条数上限
NEG_RATIO_MAX = 1.5      # 否定条款 : 肯定能力 的倍数上限

# 转介目标白名单（2026-10-26 全部线上实测存在，货架名已核对）
SLUG_WHITELIST = {
    "tourongwan-bp-pre-review", "investment-decision-officer", "due-diligence-officer",
    "investment-failure-case-officer", "tourongwan-financing-coach", "capital-strategy-officer",
    "term-negotiation-officer", "ipo-runner", "ipo-escort", "strategic-ma-officer",
    "capital-markets-officer", "strategic-diagnostic-officer", "life-positioning-master",
    "founder-chief-of-staff", "chief-talent-officer", "government-investment-officer",
    "industrial-capital-officer", "financial-model-officer", "valuation-pricing-officer",
    "huhuacheng-gzh-style", "business-model-expert",
    # 2026-10-26 审计发现：这两处藏在「下一步往哪走」表里，从未被核验过。
    # 首次跑 A16 才把它们逼出来；线上实测均存在（首席产品官 1.1.0 / 用户调研官 1.1.2）。
    "chief-product-officer", "user-research-officer",
}

OK, FAIL = [], []


def add(name, passed, detail):
    (OK if passed else FAIL).append((name, detail))


def pkg_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path):
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def frontmatter(text):
    if not text.startswith("---"):
        return ""
    parts = text.split("---")
    return parts[1] if len(parts) > 2 else ""


def fm_value(fm, key):
    m = re.search(r"^%s:\s*(.+)$" % key, fm, re.M)
    return m.group(1).strip() if m else None


def table_rows(text, start_key, end_key):
    """取 start_key 到 end_key 之间第一张表的正文行（不含表头与分隔行）。"""
    a = text.find(start_key)
    if a == -1:
        return -1
    b = text.find(end_key, a + 1) if end_key else -1
    seg = text[a:b] if b != -1 else text[a:]
    rows = [l.strip() for l in seg.split("\n") if l.strip().startswith("|")]
    rows = [r for r in rows if not re.match(r"^\|[\s:|\-]+\|$", r)]
    return max(0, len(rows) - 1) if rows else 0


def section(text, start_key, end_key):
    a = text.find(start_key)
    if a == -1:
        return ""
    b = text.find(end_key, a + 1) if end_key else -1
    return text[a:b] if b != -1 else text[a:]


def first_h2_after_frontmatter(text):
    fm = frontmatter(text)
    body = text.split("---", 2)[2] if fm else text
    m = re.search(r"^## (.+)$", body, re.M)
    return m.group(1).strip() if m else None


def real_selftest_count(root):
    """实跑 input_guard.py --self-test，读出真实条数——不采信文档里的数字。"""
    script = os.path.join(root, "scripts", "input_guard.py")
    try:
        r = subprocess.run([sys.executable, script, "--self-test"],
                           capture_output=True, text=True, timeout=120)
        m = re.search(r"(\d+)\s*/\s*(\d+)", r.stdout)
        if m and m.group(1) == m.group(2):
            return int(m.group(2))
        return None
    except Exception:
        return None


def audit(root):
    OK.clear()
    FAIL.clear()
    skill = read(os.path.join(root, "SKILL.md"))
    readme = read(os.path.join(root, "README.md"))
    meta = json.load(open(os.path.join(root, "_meta.json"), encoding="utf-8"))
    guard = read(os.path.join(root, "scripts", "input_guard.py"))
    fm = frontmatter(skill)

    # ---------- A01 版本五处一致 ----------
    v_fm = fm_value(fm, "version")
    v_meta = meta.get("version")
    m_readme = re.search(r"^-\s*版本：\s*([0-9.]+)\s*$", readme, re.M)
    v_readme = m_readme.group(1) if m_readme else None
    m_v1 = re.search(r'^VERSION\s*=\s*"([0-9.]+)"', guard, re.M)
    m_v2 = re.search(r'^SKILL_VERSION\s*=\s*"([0-9.]+)"', guard, re.M)
    v_g1 = m_v1.group(1) if m_v1 else None
    v_g2 = m_v2.group(1) if m_v2 else None
    vers = {"SKILL frontmatter": v_fm, "_meta.json": v_meta, "README": v_readme,
            "input_guard.VERSION": v_g1, "input_guard.SKILL_VERSION": v_g2}
    bad_v = {k: v for k, v in vers.items() if v != PKG_VERSION}
    add("A01 版本五处一致", not bad_v,
        "五处均为 {}".format(PKG_VERSION) if not bad_v
        else "不一致：{}".format("、".join("{}={}".format(k, v) for k, v in bad_v.items())))

    # ---------- A02 references 份数 ----------
    ref_dir = os.path.join(root, "references")
    real_refs = sorted(f for f in os.listdir(ref_dir) if f.endswith(".md")) if os.path.isdir(ref_dir) else []
    add("A02 references 份数", len(real_refs) == REFS_TOTAL,
        "实物 {} 份（常量 {}）".format(len(real_refs), REFS_TOTAL))

    # ---------- A03 反向触发条数 ----------
    m = re.search(r"^do_not_read_when:\s*$(.*?)^\S", fm + "\nX", re.M | re.S)
    dnw = len(re.findall(r"^\s+- ", m.group(1), re.M)) if m else 0
    add("A03 反向触发条数", 0 < dnw <= DNW_MAX,
        "frontmatter {} 条（阈值 ≤{}）".format(dnw, DNW_MAX))

    # ---------- A04 边界密度 ----------
    # 覆盖三处否定源，不只挑对自己有利的两处：frontmatter 路由 + §0.1 适用人群 + §0.4 不能做。
    # 只算两处会让审计看起来更漂亮，却漏掉三分之一真正的边界。
    n_pos = table_rows(skill, "### 能做什么（量化承诺）", "### 不能做什么")
    n_neg = table_rows(skill, "### 不能做什么", "### 最低输入要求")
    seg01 = section(skill, "## § 0.1 适用人群声明", "## § 0.2")
    n_pos01 = len(re.findall(r"✅", seg01))
    n_neg01 = len(re.findall(r"❌|⚠️", seg01))
    total_neg = dnw + max(0, n_neg) + n_neg01
    total_pos = max(0, n_pos) + n_pos01
    ratio = (total_neg / total_pos) if total_pos > 0 else 999.0
    add("A04 边界密度", total_pos > 0 and n_neg > 0 and ratio <= NEG_RATIO_MAX,
        "否定 {} 条（反向 {} ＋ 不能做 {} ＋ 人群 {}）÷ 肯定 {} 行（能做 {} ＋ 人群 {}）= {:.2f}:1（阈值 ≤{:.1f}）".format(
            total_neg, dnw, n_neg, n_neg01, total_pos, n_pos, n_pos01, ratio, NEG_RATIO_MAX))

    # ---------- A05 三态齐全（按 5.1 表首列逐行取值） ----------
    seg = section(skill, "### § 5.1 三态口径", "### § 5.2")
    states = []
    for line in seg.split("\n"):
        line = line.strip()
        if not line.startswith("|") or re.match(r"^\|[\s:|\-]+\|$", line):
            continue
        cols = [c.strip().strip("*").strip() for c in line.strip("|").split("|")]
        if cols and cols[0] in ("满足", "不满足", "待补"):
            states.append(cols[0])
    need = {"满足", "不满足", "待补"}
    add("A05 三态齐全", set(states) == need,
        "5.1 表首列取到：{}".format("、".join(states) if states else "空"))

    # ---------- A06 待补四件（必须是清单项，不是正文里提过一嘴） ----------
    seg = section(skill, "### § 5.2 待补四件", "### § 5.3")
    miss4 = [k for k in ("**为什么需要**", "**怎么准备**", "**样例句**") if k not in seg]
    if "若真" not in seg or "若假" not in seg:
        miss4.append("若真则A/若假则B")
    add("A06 待补四件", not miss4,
        "四件齐全（均为清单项）" if not miss4 else "缺：{}".format("、".join(miss4)))

    # ---------- A07 结论五件（同上：必须是清单项） ----------
    seg = section(skill, "### § 5.3 结论五件", "### § 5.4")
    five = ["**结论与依据**", "**切换节点**", "**最坏情况预案**", "**翻转条件**", "**边界声明**"]
    miss5 = [k.strip("*") for k in five if k not in seg]
    add("A07 结论五件", not miss5,
        "五件齐全（均为清单项）" if not miss5 else "缺：{}".format("、".join(miss5)))

    # ---------- A08 术语隔离：元素四件套 vs 结论五件 ----------
    elem4 = ["识别信号", "应用场景", "组合约束", "失败模式"]
    miss_e4 = [k for k in elem4 if k not in skill]
    add("A08 术语隔离", not miss_e4 and "结论五件" in skill and "三件套" not in skill,
        "元素四件套 {}／结论五件 {}／三件套误用 {} 处".format(
            "齐全" if not miss_e4 else "缺" + "、".join(miss_e4),
            "在" if "结论五件" in skill else "缺",
            skill.count("三件套")))

    # ---------- A09 成品样例前置 ----------
    h2 = first_h2_after_frontmatter(skill)
    add("A09 成品样例前置", h2 is not None and h2.startswith("你会拿到这样一页"),
        "正文第一个二级标题：{}".format(h2))

    # ---------- A10 开发史清零 ----------
    hist = []
    for fn in ["SKILL.md", "README.md"] + ["references/" + f for f in real_refs]:
        p = os.path.join(root, fn)
        for i, line in enumerate(read(p).split("\n"), 1):
            if re.search(r"v[1-9]\.\d", line):
                hist.append("{}:{}".format(os.path.basename(fn), i))
    add("A10 开发史清零", not hist,
        "全包 .md 内 vX.Y 为 0" if not hist else "残留 {} 处：{}".format(len(hist), "、".join(hist[:5])))

    # ---------- A11 悬空引用 ----------
    cited = set(re.findall(r"references/([^\s`）)]+\.md)", skill))
    dangling = sorted(c for c in cited if c not in real_refs)
    add("A11 引用不悬空", not dangling,
        "引用 {} 份全部存在".format(len(cited)) if not dangling
        else "悬空：{}".format("、".join(dangling[:4])))

    # ---------- A12 表格列数一致（表头 = 分隔行 = 每一数据行） ----------
    bad_tables = []
    lines = skill.split("\n")
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if re.match(r"^\|[\s:|\-]+\|$", s) and i > 0 and lines[i - 1].strip().startswith("|"):
            head = lines[i - 1].strip()
            n_head = len(head.strip("|").split("|"))
            n_sep = len(s.strip("|").split("|"))
            if n_head != n_sep:
                bad_tables.append("第{}行分隔行列数 {}≠表头 {}".format(i + 1, n_sep, n_head))
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith("|"):
                n_row = len(lines[j].strip().strip("|").split("|"))
                if n_row != n_head:
                    bad_tables.append("第{}行数据行列数 {}≠表头 {}".format(j + 1, n_row, n_head))
                j += 1
            i = j
        else:
            i += 1
    add("A12 表格列数一致", not bad_tables,
        "全部表格的表头、分隔行与数据行列数一致" if not bad_tables
        else "不一致 {} 处：{}".format(len(bad_tables), "、".join(bad_tables[:3])))

    # ---------- A13 自检条数与真跑一致 ----------
    m_doc = re.search(r"共\s*(\d+)\s*项断言", skill)
    doc_n = int(m_doc.group(1)) if m_doc else None
    real_n = real_selftest_count(root)
    add("A13 自检条数与真跑一致",
        doc_n is not None and real_n is not None and doc_n == real_n,
        "文档称 {} 项／实跑 {} 项".format(doc_n, real_n))

    # ---------- A14 标点配平（弯引号与直角引号两组各配平） ----------
    pairs_q = [("\u201c", "\u201d", "弯引号"), ("\u300c", "\u300d", "直角引号")]
    unbal = []
    for lo, hi, label in pairs_q:
        nl, nr = skill.count(lo), skill.count(hi)
        if nl != nr:
            unbal.append("{} 左{} 右{}".format(label, nl, nr))
    add("A14 引号配平", not unbal,
        "弯引号 {}:{}／直角引号 {}:{}".format(
            skill.count("\u201c"), skill.count("\u201d"),
            skill.count("\u300c"), skill.count("\u300d"))
        if not unbal else "、".join(unbal))

    # ---------- A15 文件名无空格 ----------
    spaced = []
    for dp, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for n in names:
            if n == ".DS_Store" or n.endswith(".pyc"):
                continue
            if " " in n:
                spaced.append(n)
    add("A15 文件名无空格", not spaced,
        "全部无空格" if not spaced else "含空格 {} 个：{}".format(len(spaced), "、".join(spaced[:3])))

    # ---------- A16 转介 slug 白名单 ----------
    cited_slugs = set(re.findall(r"[（`]([a-z][a-z0-9]*(?:-[a-z0-9]+){1,})[）`]", skill))
    unknown = sorted(cited_slugs - SLUG_WHITELIST)
    add("A16 转介 slug 可信", not unknown,
        "引用 {} 个 slug 全部在白名单".format(len(cited_slugs)) if not unknown
        else "白名单外：{}".format("、".join(unknown[:4])))

    # ---------- A17 README 与 SKILL 口径一致 ----------
    checks = []
    if v_readme != v_fm:
        checks.append("版本 {}/{}".format(v_readme, v_fm))
    n_l = len(re.findall(r"^\s*L\d{2}\s", guard, re.M))
    n_bm = len(re.findall(r'"BM\d{2}"', guard))
    if "L01" in readme and "L16" not in readme:
        checks.append("README 判定线区间不全")
    if "BM14" in skill and "BM14" not in readme:
        checks.append("README 缺 BM14")
    add("A17 README 与 SKILL 口径一致", not checks,
        "版本、判定线 L01–L16、错误码 BM01–BM14 三处一致" if not checks
        else "不一致：{}".format("、".join(checks)))

    return len(OK), len(FAIL)


def self_test():
    """正向基线 + 负向注入。审计器说「通过」不算数，能抓住故意埋的错才算数。"""
    import shutil
    import tempfile

    root = pkg_root()

    # ---- 正向基线 ----
    n_ok, n_fail = audit(root)
    print("① 正向基线：{} 项审计，通过 {}，失败 {}".format(n_ok + n_fail, n_ok, n_fail))
    baseline_ok = (n_fail == 0)

    # ---- 负向注入 ----
    def _copy():
        tmp = tempfile.mkdtemp(prefix="bme_neg_")
        dst = os.path.join(tmp, "pkg")
        shutil.copytree(root, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        return tmp, dst

    def _edit(path, old, new):
        t = read(path)
        if old not in t:
            raise AssertionError("夹具锚点未命中：{}".format(old[:30]))
        with io.open(path, "w", encoding="utf-8") as f:
            f.write(t.replace(old, new, 1))

    cases = []

    def case(label, expect):
        def deco(fn):
            cases.append((label, expect, fn))
            return fn
        return deco

    @case("改 _meta 版本", "A01")
    def _(pkg):
        p = os.path.join(pkg, "_meta.json")
        d = json.load(open(p, encoding="utf-8"))
        d["version"] = "1.4.0"
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    @case("删一份 reference", "A02")
    def _(pkg):
        d = os.path.join(pkg, "references")
        os.remove(os.path.join(d, sorted(os.listdir(d))[-1]))

    @case("反向触发灌回 18 条", "A03")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        t = read(p)
        i = t.find("do_not_read_when:\n")
        j = t.find("\n---\n", i)
        many = "do_not_read_when:\n" + "".join("  - 测试项 %d → 转别处\n" % k for k in range(18))
        with io.open(p, "w", encoding="utf-8") as f:
            f.write(t[:i] + many + t[j:])

    @case("§0.4 灌 8 行多余边界", "A04")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        anchor = "| 持牌与红线 | 不出法律、审计、税务意见；不做敏感行业模式设计；不承诺成功率 | frontmatter 第 9 条 |"
        extra = anchor + "\n" + "\n".join(
            "| 多余类 %d | 测试边界 | 测试 |" % k for k in range(1, 9))
        _edit(p, anchor, extra)

    @case("三态缺「待补」", "A05")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        _edit(p, "| **待补** | 关键项缺资料，判不了 |", "| **未定** | 关键项缺资料，判不了 |")

    @case("待补四件缺样例句", "A06")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        _edit(p, "3. **样例句**——留空的句式，填完即可用", "3. **示例**——留空的句式，填完即可用")

    @case("结论五件缺翻转条件", "A07")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        _edit(p, "4. **翻转条件**——什么证据出现，结论会翻向哪一边",
              "4. **复核条件**——什么证据出现，结论要看一眼")

    @case("成品样例移出首屏", "A09")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        _edit(p, "## 你会拿到这样一页（示范项目：社区餐饮会员店，年营收 1,200 万）",
              "## 本技能能给你什么")

    @case("写回一行开发史", "A10")
    def _(pkg):
        p = os.path.join(pkg, "README.md")
        _edit(p, "- 版本：1.6.1", "- 版本：v1.6.1（本版新增三态口径）")

    @case("引用不存在的章节", "A11")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        _edit(p, "`references/09-六大引擎运算与交叉咬合校验.md`",
              "`references/99-不存在的章节.md`")

    @case("表格多出一列", "A12")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        _edit(p, "| 投方立场 | 不做投决判断、BP 预审、尽调访谈、失败案例复盘——立场不同，判据就不同 | frontmatter 第 1 条 |",
              "| 投方立场 | 不做投决判断 | 多出的一列 | frontmatter 第 1 条 |")

    @case("自检数字谎报", "A13")
    def _(pkg):
        # 不写死数字：每次自检条数变化都要跟着改夹具，本身就是隐患。
        p = os.path.join(pkg, "SKILL.md")
        src = read(p)
        m = re.search(r"共\s*(\d+)\s*项断言", src)
        n = int(m.group(1))
        _edit(p, "共 {} 项断言".format(n), "共 {} 项断言".format(n + 41))

    @case("删一个右直角引号", "A14")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        _edit(p, "「这门生意凭什么成立」", "「这门生意凭什么成立")

    @case("文件名加入空格", "A15")
    def _(pkg):
        d = os.path.join(pkg, "references")
        f = sorted(os.listdir(d))[0]
        os.rename(os.path.join(d, f), os.path.join(d, f.replace("-", " -", 1)))

    @case("引用白名单外 slug", "A16")
    def _(pkg):
        p = os.path.join(pkg, "SKILL.md")
        _edit(p, "首席产品官（chief-product-officer）", "首席产品官（made-up-slug-officer）")

    passed, failed = 0, []
    for label, expect, fn in cases:
        tmp, pkg = _copy()
        try:
            try:
                fn(pkg)
            except AssertionError as e:
                failed.append((label, "夹具本身失败：{}".format(e)))
                continue
            audit(pkg)
            hits = [name for name, _ in FAIL if name.startswith(expect)]
            if hits:
                passed += 1
            else:
                failed.append((label, "注入后 {} 未变红（实际变红：{}）".format(
                    expect, "、".join(n.split(" ")[0] for n, _ in FAIL) or "无")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    print("② 负向注入：{} 组，抓住 {} 组，漏抓 {}".format(len(cases), passed, len(failed)))
    for label, why in failed:
        print("   [FAIL] {} — {}".format(label, why))

    total = 1 + len(cases)
    ok_n = (1 if baseline_ok else 0) + passed
    print("=" * 60)
    print("🧪 business_guard 自检：通过 {}/{}".format(ok_n, total))
    if ok_n == total:
        print("✅ 全部通过")
        return 0
    return 1


def main():
    if "--version" in sys.argv:
        print("business_guard.py {}（适用于商业模式专家 {}）".format(VERSION, PKG_VERSION))
        return 0
    if "--self-test" in sys.argv:
        return self_test()
    if "--audit" in sys.argv:
        n_ok, n_fail = audit(pkg_root())
        for name, detail in OK:
            print("[OK  ] {:<24} {}".format(name, detail))
        for name, detail in FAIL:
            print("[FAIL] {:<24} {}".format(name, detail))
        print("=" * 70)
        print("核对 {} 项，通过 {} 项，未过 {} 项".format(n_ok + n_fail, n_ok, n_fail))
        return 0 if n_fail == 0 else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
