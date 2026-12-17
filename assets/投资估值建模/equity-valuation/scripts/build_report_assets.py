#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_report_assets.py — 估值分析报告 → 网页版(HTML) + Word版(DOCX)

读取 equity-valuation 生成的 markdown 报告（约定名 `{标的}-{YYYYMMDD}估值分析报告.md`），
解析其受控 markdown 子集，统一渲染为：
  - 同目录 `<basename>.html`  ：自包含、专业金融报告风格（封面 hero / 侧边目录 / 着色表格 / 结论分色 / 打印优化）
  - 同目录 `<basename>.docx`  ：可编辑/流转，含封面页 + 表头着色，中文用 Microsoft YaHei

支持的 markdown 子集（与 report-template.md 对齐）：
  #/##/### 标题、> 引用（可多行）、- / 数字. 列表（支持嵌套）、GFM 表格、
  **粗体** *斜体* `代码`、--- 分隔线、``` 围栏代码块、普通段落。

用法：
  python build_report_assets.py <报告markdown路径> [--no-docx] [--no-html]
依赖：python-docx（DOCX 渲染）。HTML 渲染无第三方依赖。

⚠️ 参数契约（调用方必读 · v1.7.7 起强制校验）
  本引擎**只接受**上面两个可选 flag，**不支持任何输出重定向参数**（无 --outdir / --out / -o）：
  HTML 与 DOCX 固定输出至 markdown 文件同目录、同名（`<basename>.html` / `<basename>.docx`）。
  传入未知参数将报错并以退出码 2 终止（不再静默忽略）。
  若需产物落在指定目录，请**先把 markdown 复制到目标目录**再执行本脚本。
  退出码：0 成功｜1 用法/文件错误｜2 参数非法。
"""
import sys
import os
import re

CJK = "Microsoft YaHei"

# 报告页脚免责声明（网页版尾注 + Word 版每页页脚）
FOOTER_TEXT = "本报告由 依然飯特矽 开发的「股权投资估值 Skill」equity-valuation 技能生成 · 仅作估值分析，不涉及股价涨跌及投资建议"

# docx 相关符号延迟初始化（避免未安装 python-docx 时顶层 import 崩溃，保证 HTML 始终可用）
Document = Pt = RGBColor = Inches = WD_ALIGN_PARAGRAPH = qn = OxmlElement = None
PRIMARY = PRIMARY_D = MUTED = None


def _ensure_docx():
    """延迟导入 python-docx 并初始化颜色常量；未安装时抛 ImportError 由调用方兜底。"""
    global Document, Pt, RGBColor, Inches, WD_ALIGN_PARAGRAPH, qn, OxmlElement, PRIMARY, PRIMARY_D, MUTED
    if Document is not None:
        return True
    from docx import Document as _D
    from docx.shared import Pt as _Pt, RGBColor as _RC, Inches as _In
    from docx.enum.text import WD_ALIGN_PARAGRAPH as _W
    from docx.oxml.ns import qn as _qn
    from docx.oxml import OxmlElement as _OE
    Document = _D
    Pt = _Pt
    RGBColor = _RC
    Inches = _In
    WD_ALIGN_PARAGRAPH = _W
    qn = _qn
    OxmlElement = _OE
    PRIMARY = RGBColor(0x1F, 0x4E, 0x79)
    PRIMARY_D = RGBColor(0x16, 0x3A, 0x5A)
    MUTED = RGBColor(0x5B, 0x6B, 0x7B)
    return True


# ======================= 内联解析（粗体/斜体/代码） =======================
def inline(text):
    """返回片段列表 [(type, value), ...]，type ∈ text|b|i|code。"""
    segs = []
    parts = re.split(r'(`[^`]+`)', text)
    for part in parts:
        if part.startswith('`') and part.endswith('`') and len(part) >= 2:
            segs.append(('code', part[1:-1]))
            continue
        for b in re.split(r'(\*\*[^*]+\*\*)', part):
            if b.startswith('**') and b.endswith('**') and len(b) >= 4:
                segs.append(('b', b[2:-2]))
            else:
                for it in re.split(r'(\*[^*]+\*)', b):
                    if it.startswith('*') and it.endswith('*') and len(it) >= 2:
                        segs.append(('i', it[1:-1]))
                    elif it:
                        segs.append(('text', it))
    return segs


def plain(segs):
    """把 inline 片段列表拼回纯文本（用于识别占位标题、生成目录文本）。"""
    return ''.join(v for typ, v in segs)


def split_row(line):
    s = line.strip()
    if s.startswith('|'):
        s = s[1:]
    if s.endswith('|'):
        s = s[:-1]
    return [inline(c.strip()) for c in s.split('|')]


def is_special(line):
    s = line.strip()
    if s == '':
        return False
    if re.match(r'^#{1,6}\s+', line):
        return True
    if s.startswith('>'):
        return True
    if re.match(r'^(\s*)(-\s+|\d+\.\s+)', line):
        return True
    if s.startswith('```'):
        return True
    if re.match(r'^([-*_])(\s*\1){2,}$', s):
        return True
    return False


def _looks_like_table_start(lines, i):
    """判断第 i 行是否为 markdown 表格的表头行（其下一行是分隔行 |---|---|）。

    用于段落累积循环：遇到表头行即停止累积，使表格在下一轮被正确识别，
    避免「表格紧跟段落、无空行」时被整段吞入 <p> 当成纯文本。
    """
    if i + 1 >= len(lines):
        return False
    s = lines[i].strip()
    if '|' not in s:
        return False
    nxt = lines[i + 1].strip()
    return bool(re.match(r'^\s*\|?[\s:|-]+\|?\s*$', nxt)) and '-' in nxt


def parse_list(lines, i, indent_thresh, ordered):
    items = []
    n = len(lines)
    while i < n:
        line = lines[i]
        if line.strip() == '':
            i += 1
            continue
        m = re.match(r'^(\s*)((?:\d+\.)|[-*])\s+(.*)$', line)
        if not m:
            break
        cur_indent = len(m.group(1))
        if cur_indent < indent_thresh:
            break
        content = m.group(3)
        i += 1
        sub = []
        sub_ordered = ordered
        if i < n:
            nm = re.match(r'^(\s*)((?:\d+\.)|[-*])\s+', lines[i])
            if nm and len(nm.group(1)) > cur_indent:
                sub, sub_ordered, i = parse_list(
                    lines, i, len(nm.group(1)),
                    bool(re.match(r'\d+\.', nm.group(2))))
        items.append((inline(content), sub, sub_ordered))
    return items, ordered, i


def parse_markdown(text):
    # 防御性剥离：模板顶部「写作指引」段落误入正文时自动剔除（对齐 FA 引擎 _strip_step_hint 模式）。
    # 命中均为模板固定元说明，绝不可能是合法正文内容。
    _META_STRIP = (
        '报告正文第一章（`## 一、`）前保留',
    )
    lines = [ln for ln in text.split('\n')
             if not any(m in ln for m in _META_STRIP)
             and not ln.strip().startswith('**写作质量纪律')]
    blocks = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        if s == '':
            i += 1
            continue
        if s.startswith('```'):
            code = []
            i += 1
            while i < n and not lines[i].strip().startswith('```'):
                code.append(lines[i])
                i += 1
            i += 1
            blocks.append(('code', '\n'.join(code)))
            continue
        if re.match(r'^([-*_])(\s*\1){2,}$', s):
            blocks.append(('hr', ''))
            i += 1
            continue
        m = re.match(r'^(#{1,6})\s+(.*)$', line)
        if m:
            blocks.append(('h', (len(m.group(1)), inline(m.group(2)))))
            i += 1
            continue
        if s.startswith('>'):
            q = []
            while i < n and lines[i].strip().startswith('>'):
                q.append(re.sub(r'^>\s?', '', lines[i]))
                i += 1
            blocks.append(('quote', [inline(x) for x in q]))
            continue
        if '|' in s and i + 1 < n and re.match(r'^\s*\|?[\s:|-]+\|?\s*$', lines[i + 1]) and '-' in lines[i + 1]:
            header = split_row(lines[i])
            i += 2
            rows = []
            while i < n and '|' in lines[i].strip() and lines[i].strip() != '':
                rows.append(split_row(lines[i]))
                i += 1
            blocks.append(('table', (header, rows)))
            continue
        if re.match(r'^(\s*)(-\s+|\d+\.\s+)', line):
            ordered = bool(re.match(r'^(\s*)\d+\.\s+', line))
            base_indent = len(re.match(r'^(\s*)', line).group(1))
            items, ordered, i = parse_list(lines, i, base_indent, ordered)
            blocks.append(('list', (items, ordered)))
            continue
        # paragraph
        ps = []
        while i < n and lines[i].strip() != '' and not is_special(lines[i]) \
                and not _looks_like_table_start(lines, i):
            ps.append(lines[i])
            i += 1
        blocks.append(('p', inline(' '.join(ps))))
    return blocks


# ======================= HTML 渲染 =======================
def html_inline(segs):
    out = []
    for typ, val in segs:
        v = (val.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))
        if typ == 'b':
            out.append(f'<strong>{v}</strong>')
        elif typ == 'i':
            out.append(f'<em>{v}</em>')
        elif typ == 'code':
            out.append(f'<code>{v}</code>')
        else:
            out.append(v)
    return ''.join(out)


def html_list(items, ordered):
    tag = 'ol' if ordered else 'ul'
    out = [f'<{tag}>']
    for segs, sub, sub_ordered in items:
        out.append(f'<li>{html_inline(segs)}')
        if sub:
            out.append(html_list(sub, sub_ordered))
        out.append('</li>')
    out.append(f'</{tag}>')
    return ''.join(out)


def _quote_class(text):
    """根据引用文本归类：结论(绿) / 警示(橙红) / 普通信息(蓝)。"""
    t = text.lower()
    if any(k in t for k in ['结论', '综合', '建议', '投资结论', '估值结论']):
        return 'conclusion'
    if any(k in t for k in ['⚠', '风险', '警示', '高估', '严重', '注意', '警惕', '下调', '下修']):
        return 'warn'
    return 'info'


def _is_num_cell(segs):
    """数值型单元格自动加 class="num" 实现右对齐（激活 CSS 中 td.num/th.num）。
    识别: 可选千分位、负号(含 Unicode − U+2212)、可选小数、可选尾随 %；允许 **粗体** 包裹。"""
    t = plain(segs).strip().strip('*').strip()
    return bool(re.match(r'^[−\-]?[\d,]+(\.\d+)?%?$', t))


def render_html(blocks, title):
    # ---- 预扫描：目录 + 标题 id + 首个 quote 索引 ----
    toc = []
    render_map = {}
    hc = 0
    toc_ph = None          # 目录占位（## 目录）索引
    first_h2 = None        # 第一个真实章节（## 1.）索引
    first_quote = next((i for i, b in enumerate(blocks) if b[0] == 'quote'), None)
    first_h1 = next((i for i, b in enumerate(blocks) if b[0] == 'h' and b[1][0] == 1), None)
    doc_title = plain(blocks[first_h1][1][1]).strip() if first_h1 is not None else title
    for i, blk in enumerate(blocks):
        if blk[0] == 'h' and blk[1][0] in (2, 3):
            htxt = plain(blk[1][1]).strip()
            if htxt == '目录':
                if toc_ph is None:
                    toc_ph = i
                continue  # 目录占位本身不入 toc
            if blk[1][0] == 2 and first_h2 is None:
                first_h2 = i
            hc += 1
            cid = f's{hc}'
            render_map[i] = cid
            lvl = blk[1][0]
            txt = html_inline(blk[1][1])
            cls = ' class="sub"' if lvl == 3 else ''
            toc.append(f'<a href="#{cid}"{cls}>{txt}</a>')
    toc_html = '\n  '.join(toc) if toc else '<a href="#">（无章节）</a>'
    toc_block = ('<div class="toc-block"><div class="toc-h">目录</div>'
                 '<nav class="toc-list">\n  ' + toc_html + '\n  </nav></div>')

    # ---- 副标题：取首个引用块（估值结论）作为副标题，不再单列"摘要"卡 ----
    if first_quote is not None:
        subtitle = ''.join(plain(s) for s in blocks[first_quote][1])
    else:
        subtitle = '股权估值分析报告'

    # ---- 主体 ----
    body = []
    for i, blk in enumerate(blocks):
        if blk[0] == 'quote' and i == first_quote:
            continue  # 已用作摘要卡
        # 无目录占位时，在第一个真实章节前自动插入页内目录
        if toc_ph is None and first_h2 is not None and i == first_h2:
            body.append(toc_block)
        kind = blk[0]
        if kind == 'h' and plain(blk[1][1]).strip() == '目录':
            # 目录占位 → 渲染页内目录区块（含"目录"标题）
            body.append(toc_block)
            continue
        if kind == 'h':
            if i == first_h1:
                continue  # 一级标题已作为 hero 标题，正文不重复渲染
            lvl, segs = blk[1]
            cid = render_map.get(i)
            if cid:
                body.append(f'<h{lvl} id="{cid}">{html_inline(segs)}</h{lvl}>')
            else:
                body.append(f'<h{lvl}>{html_inline(segs)}</h{lvl}>')
        elif kind == 'p':
            body.append(f'<p>{html_inline(blk[1])}</p>')
        elif kind == 'quote':
            txt = ''.join(html_inline(s) for s in blk[1])
            cls = _quote_class(txt)
            inner = ''.join(f'<p>{html_inline(s)}</p>' for s in blk[1])
            body.append(f'<blockquote class="{cls}">{inner}</blockquote>')
        elif kind == 'list':
            items, ordered = blk[1]
            body.append(html_list(items, ordered))
        elif kind == 'table':
            header, rows = blk[1]
            th = ''.join(f'<th>{html_inline(c)}</th>' for c in header)
            body.append(f'<table><thead><tr>{th}</tr></thead><tbody>')
            for row in rows:
                cells = []
                for c in row:
                    cls = ' class="num"' if _is_num_cell(c) else ''
                    cells.append(f'<td{cls}>{html_inline(c)}</td>')
                body.append(f'<tr>{"".join(cells)}</tr>')
            body.append('</tbody></table>')
        elif kind == 'code':
            safe = blk[1].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            body.append(f'<pre><code>{safe}</code></pre>')
        elif kind == 'hr':
            body.append('<hr>')

    style = """
    :root{--primary:#1f4e79;--primary-d:#163a5a;--accent:#2b6cb0;--bg:#eef1f5;--card:#ffffff;--text:#1f2933;--muted:#5b6b7b;--border:#dfe5ec;--info:#2b6cb0;--warn:#c05621;--ok:#2f855a;}
    *{box-sizing:border-box;}
    html{scroll-behavior:smooth;}
    body{margin:0;font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;color:var(--text);background:var(--bg);line-height:1.78;font-size:15px;}
    .layout{display:flex;max-width:1200px;margin:0 auto;gap:0;}
    .sidebar{position:sticky;top:0;align-self:flex-start;width:252px;height:100vh;overflow-y:auto;padding:26px 16px 40px;border-right:1px solid var(--border);background:#fff;flex-shrink:0;}
    .sidebar .toc-title{font-size:12px;letter-spacing:.1em;color:var(--muted);text-transform:uppercase;margin-bottom:14px;font-weight:800;}
    .sidebar a{display:block;color:var(--muted);text-decoration:none;font-size:13.5px;padding:7px 11px;border-radius:7px;border-left:2px solid transparent;transition:.15s;line-height:1.45;}
    .sidebar a:hover{background:#f0f4f9;color:var(--primary);border-left-color:var(--primary);}
    .sidebar a.sub{padding-left:26px;font-size:12.5px;}
    .main{flex:1;min-width:0;padding:0 44px 90px;background:var(--bg);}
    .hero{background:linear-gradient(135deg,var(--primary) 0%,var(--accent) 100%);color:#fff;padding:46px 44px 36px;margin:0 -44px 26px;border-radius:0 0 18px 18px;box-shadow:0 6px 22px rgba(31,78,121,.20);}
    .hero .badge{display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.38);padding:4px 13px;border-radius:20px;font-size:12px;letter-spacing:.06em;margin-bottom:16px;}
    .hero h1{margin:0;font-size:30px;font-weight:800;letter-spacing:.4px;color:#fff;border:none;padding:0;line-height:1.32;}
    .hero .sub{margin-top:12px;opacity:.92;font-size:14px;text-align:justify;text-justify:inter-ideograph;}
    .summary{background:#fff;border:1px solid var(--border);border-left:4px solid var(--accent);border-radius:12px;padding:18px 24px;margin:-6px -44px 34px;box-shadow:0 3px 14px rgba(0,0,0,.05);}
    .summary .lbl{font-size:12px;color:var(--accent);font-weight:800;letter-spacing:.05em;margin-bottom:10px;}
    .summary p{margin:6px 0;font-size:14.5px;color:#33424f;text-align:justify;text-justify:inter-ideograph;}
    h2{font-size:21px;color:var(--primary);margin:40px 0 14px;padding:0 0 0 15px;border-left:4px solid var(--primary);line-height:1.4;scroll-margin-top:20px;}
    h3{font-size:16px;color:var(--primary-d);margin:26px 0 10px;padding-left:13px;border-left:3px solid var(--accent);}
    table{border-collapse:collapse;width:100%;margin:18px 0;font-size:14px;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 8px rgba(0,0,0,.06);}
    th,td{border:1px solid var(--border);padding:9px 13px;text-align:left;vertical-align:top;}
    th{background:var(--primary);color:#fff;font-weight:600;border-color:var(--primary-d);}
    tbody tr:nth-child(even){background:#f6f9fc;}
    tbody tr:hover{background:#eaf2fb;}
    td:first-child,th:first-child{font-weight:600;}
    td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;}
    blockquote{margin:16px -44px;padding:13px 20px;border-radius:0 10px 10px 0;color:#33424f;font-size:14.5px;text-align:justify;text-justify:inter-ideograph;}
    blockquote p{margin:5px 0;text-align:justify;text-justify:inter-ideograph;}
    blockquote.info{background:#eef5fc;border-left:4px solid var(--info);}
    blockquote.warn{background:#fdf2e9;border-left:4px solid var(--warn);}
    blockquote.conclusion{background:#eafaf1;border-left:4px solid var(--ok);}
    code{font-family:Consolas,"Courier New",monospace;background:#e8ebef;padding:1px 6px;border-radius:4px;font-size:13px;color:#b5314d;}
    pre{background:#0f1b2d;color:#e6edf3;padding:16px 18px;border-radius:10px;overflow-x:auto;font-size:13px;}
    pre code{background:none;color:inherit;padding:0;}
    .toc-block{margin:0 0 40px;}
    .toc-block .toc-h{font-size:22px;color:var(--primary);font-weight:800;margin:0 0 14px;padding-left:15px;border-left:4px solid var(--primary);}
    .toc-block .toc-list{display:flex;flex-direction:column;gap:1px;}
    .toc-block .toc-list a{color:var(--muted);text-decoration:none;font-size:18px;font-weight:700;padding:7px 0;border-radius:7px;transition:.15s;line-height:1.6;}
    .toc-block .toc-list a:hover{background:#f0f4f9;color:var(--primary);}
    .toc-block .toc-list a.sub{padding-left:30px;font-size:14.5px;}
    hr{border:none;border-top:1px solid var(--border);margin:32px 0;}
    ul,ol{margin:12px 0;padding-left:26px;}
    li{margin:5px 0;}
    .totop{position:fixed;right:26px;bottom:26px;background:var(--primary);color:#fff;width:44px;height:44px;border-radius:50%;display:flex;align-items:center;justify-content:center;text-decoration:none;box-shadow:0 4px 14px rgba(31,78,121,.45);font-size:19px;transition:.15s;}
    .totop:hover{background:var(--accent);transform:translateY(-2px);}
    .report-footer{max-width:1200px;margin:0 auto;padding:22px 44px 40px;color:var(--muted);font-size:12.5px;text-align:center;line-height:1.7;border-top:1px solid var(--border);background:#fff;}
    @media (max-width:900px){.layout{flex-direction:column;}.sidebar{position:static;width:auto;height:auto;border-right:none;border-bottom:1px solid var(--border);}.main{padding:0 18px 60px;}.hero{margin:0 -18px 20px;border-radius:0;padding:34px 18px 26px;}.hero h1{font-size:24px;}.main blockquote{margin:16px -18px;}.summary{margin:-6px -18px 34px;}.report-footer{padding:18px 18px 30px;}}
    @media print{.sidebar,.totop{display:none;}.main{padding:0;background:#fff;}.hero{box-shadow:none;-webkit-print-color-adjust:exact;print-color-adjust:exact;}.summary,table,blockquote{box-shadow:none;} h2,h3{page-break-after:avoid;} table,blockquote,pre{page-break-inside:avoid;}.report-footer{border-top:1px solid #ccc;}}
    """
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{doc_title}</title>
<style>{style}</style>
</head>
<body id="top">
<div class="layout">
<aside class="sidebar">
  <div class="toc-title">目录</div>
  {toc_html}
</aside>
<main class="main">
  <div class="hero">
    <span class="badge">股权估值分析报告</span>
    <h1>{doc_title}</h1>
    <div class="sub">{subtitle}</div>
  </div>
  {''.join(body)}
</main>
</div>
<footer class="report-footer">{FOOTER_TEXT}</footer>
<a class="totop" href="#top" title="回到顶部">↑</a>
</body>
</html>"""


# ======================= DOCX 渲染 =======================
def set_eastasia(run, name=CJK):
    """设置中英文字体，并顺带把 run 已有字号写入 w:szCs（东亚字号）。

    python-docx 的 run.font.size 只写西文 w:sz；缺 w:szCs 时 Word/WPS 显示中文
    会回退到 Normal 默认字号（11pt），出现「文件里是小三、实际显示五号」的错位。
    所有调用点都在设置字号之后调用本函数，故在此统一补齐，无需逐个改动。
    """
    run.font.name = name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), name)
    rFonts.set(qn('w:ascii'), name)
    rFonts.set(qn('w:hAnsi'), name)
    if run.font.size is not None:
        val = str(int(round(run.font.size.pt * 2)))     # 半磅值
        szCs = rPr.find(qn('w:szCs'))
        if szCs is None:
            szCs = OxmlElement('w:szCs')
            rPr.append(szCs)
        szCs.set(qn('w:val'), val)


def add_bookmark(paragraph, name):
    """在标题段落前后插入书签（bookmarkStart / bookmarkEnd），供目录超链接跳转。"""
    p = paragraph._p
    bs = OxmlElement('w:bookmarkStart')
    bs.set(qn('w:id'), str(add_bookmark.counter))
    bs.set(qn('w:name'), name)
    be = OxmlElement('w:bookmarkEnd')
    be.set(qn('w:id'), str(add_bookmark.counter))
    add_bookmark.counter += 1
    pPr = p.find(qn('w:pPr'))
    if pPr is not None:
        pPr.addnext(bs)
    else:
        p.insert(0, bs)
    p.append(be)


add_bookmark.counter = 1


def add_pageref_field(paragraph, bname):
    """插入 PAGEREF 域，显示该章节所在页码（Word 打开/打印时自动填充）。"""
    r = paragraph.add_run()
    fb = OxmlElement('w:fldChar'); fb.set(qn('w:fldCharType'), 'begin'); r._r.append(fb)
    r2 = paragraph.add_run()
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' PAGEREF %s \\h ' % bname
    r2._r.append(instr)
    r3 = paragraph.add_run()
    fs = OxmlElement('w:fldChar'); fs.set(qn('w:fldCharType'), 'separate'); r3._r.append(fs)
    r4 = paragraph.add_run('1')            # 占位页码，Word 打开时由域刷新
    r4.font.size = Pt(11.5)
    r4.font.color.rgb = MUTED
    set_eastasia(r4)
    r5 = paragraph.add_run()
    fe = OxmlElement('w:fldChar'); fe.set(qn('w:fldCharType'), 'end'); r5._r.append(fe)


def set_update_fields(doc):
    """让 Word 打开文档时自动更新域。
    updateFields 必须插在 w:compat 之前（CT_Settings 元素顺序约束），否则 Word 判文档损坏。"""
    settings = doc.settings.element
    for e in settings.findall(qn('w:updateFields')):
        settings.remove(e)
    uf = OxmlElement('w:updateFields')
    uf.set(qn('w:val'), 'true')
    compat = settings.find(qn('w:compat'))
    if compat is not None:
        compat.addprevious(uf)
    else:
        settings.append(uf)


def add_runs(p, segs):
    for typ, val in segs:
        r = p.add_run(val)
        if typ == 'b':
            r.bold = True
        elif typ == 'i':
            r.italic = True
        elif typ == 'code':
            r.font.name = 'Consolas'
            set_eastasia(r, 'Consolas')
        else:
            set_eastasia(r)
    return p


def shade(p, fill):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    pPr.append(shd)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)


def add_heading(doc, segs, level):
    p = doc.add_paragraph()
    sizes = {1: 18, 2: 15, 3: 13, 4: 12, 5: 11, 6: 11}
    add_runs(p, segs)
    for r in p.runs:
        r.bold = True
        r.font.size = Pt(sizes.get(level, 12))
        r.font.color.rgb = PRIMARY if level <= 2 else PRIMARY_D
    p.paragraph_format.space_before = Pt(14 if level <= 2 else 8)
    p.paragraph_format.space_after = Pt(6)
    return p


def add_para(doc, segs, italic=False, indent=None, color=None, size=None):
    p = doc.add_paragraph()
    add_runs(p, segs)
    if italic:
        for r in p.runs:
            r.italic = True
    if indent is not None:
        p.paragraph_format.left_indent = Pt(indent)
    if color is not None:
        for r in p.runs:
            r.font.color.rgb = RGBColor(*color)
    if size is not None:
        for r in p.runs:
            r.font.size = Pt(size)
    return p


def add_hr(doc):
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '999999')
    pbdr.append(bottom)
    pPr.append(pbdr)


def render_docx_list(doc, items, ordered, depth=0):
    for segs, sub, sub_ordered in items:
        p = doc.add_paragraph(style='List Bullet' if not ordered else 'List Number')
        p.paragraph_format.left_indent = Pt(18 + 18 * depth)
        add_runs(p, segs)
        if sub:
            render_docx_list(doc, sub, sub_ordered, depth + 1)


def _quote_class_docx(text):
    t = text.lower()
    if any(k in t for k in ['结论', '综合', '建议', '投资结论', '估值结论']):
        return 'EAF7EF'
    if any(k in t for k in ['⚠', '风险', '警示', '高估', '严重', '注意', '警惕', '下调', '下修']):
        return 'FDF2E9'
    return 'EEF5FC'


def _add_toc_docx(doc, toc_entries):
    """在 DOCX 正文插入目录：每条「超链接（跳转到章节书签）+ 右对齐点引线 + PAGEREF 页码」。

    采用「预渲染 + 域页码」而非 Word TOC 域：docx 若落在同步盘/网络盘（带 Mark of the
    Web），Word 常处于受保护视图、不自动更新域，用户只看到占位文字、误以为「目录生成
    不了」。预渲染目录打开即见、可点击跳转，页码由 PAGEREF 域自动填充。
    （原先此处是纯文本行——既不可点击，也没有页码。）
    """
    from docx.shared import Cm as _Cm
    from docx.enum.text import WD_TAB_ALIGNMENT as _TA, WD_TAB_LEADER as _TL

    p = doc.add_paragraph()
    r = p.add_run('目录')
    r.bold = True
    r.font.size = Pt(18)
    r.font.color.rgb = PRIMARY
    set_eastasia(r)
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(8)
    if not toc_entries:
        pe = doc.add_paragraph()
        re_ = pe.add_run('（无章节）')
        re_.font.size = Pt(12)
        re_.font.color.rgb = MUTED
        set_eastasia(re_)
        return
    for lvl, txt, bname in toc_entries:
        size = 13 if lvl == 2 else 11.5
        pp = doc.add_paragraph()
        pp.paragraph_format.left_indent = Pt(18 if lvl == 3 else 0)
        pp.paragraph_format.space_after = Pt(3)
        # A4 正文区约 15.6cm，页码右对齐于此（点引线自动填充）
        pp.paragraph_format.tab_stops.add_tab_stop(_Cm(15.6), _TA.RIGHT, _TL.DOTS)
        # 超链接（跳转到标题书签）
        hl = OxmlElement('w:hyperlink')
        hl.set(qn('w:anchor'), bname)
        rr = OxmlElement('w:r')
        rPr = OxmlElement('w:rPr')
        rFonts = OxmlElement('w:rFonts')
        for a in ('w:eastAsia', 'w:ascii', 'w:hAnsi'):
            rFonts.set(qn(a), CJK)
        rPr.append(rFonts)
        if lvl == 2:
            rPr.append(OxmlElement('w:b'))
        half = str(int(round(size * 2)))
        sz = OxmlElement('w:sz'); sz.set(qn('w:val'), half); rPr.append(sz)
        szCs = OxmlElement('w:szCs'); szCs.set(qn('w:val'), half); rPr.append(szCs)
        col = OxmlElement('w:color'); col.set(qn('w:val'), '5B6B7B'); rPr.append(col)
        rr.append(rPr)
        t = OxmlElement('w:t'); t.text = txt; rr.append(t)
        hl.append(rr)
        pp._p.append(hl)
        pp.add_run()._r.append(OxmlElement('w:tab'))
        add_pageref_field(pp, bname)


def render_docx(blocks, title, out_path):
    _ensure_docx()
    doc = Document()
    style = doc.styles['Normal']
    style.font.name = CJK
    style.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), CJK)

    # ---- 预扫描：目录条目 + 目录占位 + 第一个真实章节 ----
    # 每条目录项预分配书签名，下方按同一顺序为标题段落打书签——
    # 目录超链接 w:anchor 与标题书签 w:name 一一对应，缺一即跳转失效。
    toc_entries = []
    heading_queue = []
    toc_ph = None
    first_h2 = None
    add_bookmark.counter = 1
    for i, blk in enumerate(blocks):
        if blk[0] == 'h' and blk[1][0] in (2, 3):
            htxt = plain(blk[1][1]).strip()
            if htxt == '目录':
                if toc_ph is None:
                    toc_ph = i
                continue
            bname = '_Toc%04d' % (len(toc_entries) + 1)
            toc_entries.append((blk[1][0], htxt, bname))
            heading_queue.append((htxt, bname))
            if blk[1][0] == 2 and first_h2 is None:
                first_h2 = i

    # ---- 封面页 ----
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rc = pc.add_run('股权估值分析报告')
    rc.bold = True
    rc.font.size = Pt(26)
    rc.font.color.rgb = PRIMARY
    set_eastasia(rc)
    pc.paragraph_format.space_before = Pt(90)
    pc.paragraph_format.space_after = Pt(10)

    ps = doc.add_paragraph()
    ps.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = ps.add_run(title)
    rs.font.size = Pt(15)
    rs.font.color.rgb = MUTED
    set_eastasia(rs)

    m = re.search(r'(\d{8})', title)
    if m:
        d = m.group(1)
        pd = doc.add_paragraph()
        pd.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rd = pd.add_run(f'报告日期：{d[:4]}-{d[4:6]}-{d[6:]}')
        rd.font.size = Pt(11)
        rd.font.color.rgb = MUTED
        set_eastasia(rd)
    add_hr(doc)
    doc.add_paragraph()

    for i, blk in enumerate(blocks):
        kind = blk[0]
        # 无目录占位时，在第一个真实章节前自动插入目录
        if toc_ph is None and first_h2 is not None and i == first_h2:
            _add_toc_docx(doc, toc_entries)
        if kind == 'h' and plain(blk[1][1]).strip() == '目录':
            _add_toc_docx(doc, toc_entries)
            continue
        if kind == 'h':
            lvl, segs = blk[1]
            par = add_heading(doc, segs, 2 if lvl == 1 else lvl)   # 一级标题在封面已表达
            if lvl in (2, 3):
                htxt = plain(segs).strip()
                if heading_queue and heading_queue[0][0] == htxt:
                    add_bookmark(par, heading_queue.pop(0)[1])
        elif kind == 'p':
            add_para(doc, blk[1])
        elif kind == 'quote':
            txt = ''.join(html_inline(s) for s in blk[1])
            fill = _quote_class_docx(txt)
            for s in blk[1]:
                p = add_para(doc, s, indent=12, color=(90, 90, 90))
                shade(p, fill)
        elif kind == 'list':
            items, ordered = blk[1]
            render_docx_list(doc, items, ordered)
        elif kind == 'table':
            header, rows = blk[1]
            t = doc.add_table(rows=1, cols=len(header))
            t.style = 'Table Grid'
            for j, c in enumerate(header):
                cell = t.rows[0].cells[j]
                cell.paragraphs[0].add_run('')
                add_runs(cell.paragraphs[0], c)
                for r in cell.paragraphs[0].runs:
                    r.bold = True
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                shade_cell(cell, '1F4E79')
            for row in rows:
                cells = t.add_row().cells
                for j, c in enumerate(row):
                    cells[j].paragraphs[0].add_run('')
                    add_runs(cells[j].paragraphs[0], c)
                    for r in cells[j].paragraphs[0].runs:
                        set_eastasia(r)
                    if _is_num_cell(c):
                        cells[j].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
        elif kind == 'code':
            p = doc.add_paragraph()
            add_runs(p, [('code', blk[1])])
            shade(p, 'F2F2F2')
        elif kind == 'hr':
            add_hr(doc)

    # ---- 页脚（每页底部，免责声明） ----
    footer = doc.sections[0].footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run(FOOTER_TEXT)
    fr.font.size = Pt(8.5)
    fr.font.color.rgb = MUTED
    set_eastasia(fr)

    set_update_fields(doc)          # 打开文档时自动刷新 PAGEREF 页码
    doc.save(out_path)


# ======================= 交付前逻辑自检（warning 级，不阻断） =======================
def self_check(md_text):
    """内化 equity-valuation-engine 红线，对报告 markdown 做轻量逻辑自检。

    返回警告字符串列表；仅作提示，不阻断 HTML/DOCX 渲染。检测项：
      (1) 非上市折扣加法叠加（应为乘法）
      (2) 终值占比 >75% 未披露 / 未交叉验证
      (3) 金融机构出现 EV 类倍数（绝对禁用）
      (4) 永续增长 g ≥ 折现率 r
      (5) 残留未填充占位符（缺失数据未标注）
      (6) 口径配对：FCFF 须配 WACC、FCFE 须配股权成本
      (7) 亏损/未盈利企业使用静态 P/E（分母为负或零，须改用 P/S 等）
      (8) GTM 已含控制权溢价却再扣 DLOC（重复计算控制权）
      (9) 用收购方/母公司 WACC 折被收购方现金流
      (10) D1 = D0(1+g) 在非清洁盈余假设下直接使用
    均为启发式正则扫描，warning 级，漏报/误报不阻断交付。
    """
    warnings = []
    if not md_text:
        return warnings

    # (1) 折扣加法叠加（应为乘法 1−(1−DLOC)(1−DLOM)）
    if (re.search(r'DLOC\s*\+\s*DLOM', md_text)
            or re.search(r'DLOM\s*\+\s*DLOC', md_text)
            or re.search(r'1\s*[−\-]\s*\(?\s*(?:DLOC|DLOM)\s*\+', md_text)):
        warnings.append('⚠ [折扣叠加] 检测到 DLOC 与 DLOM 疑似用加法叠加（1−(DLOC+DLOM)）；'
                        '正确为乘法 1−(1−DLOC)(1−DLOM)。加法必然高估折扣、低估价值。')

    # (2) 终值占比 >75% 须披露并交叉验证
    tv = re.search(r'终值[^。\n]{0,40}?(\d{1,3}(?:\.\d+)?)\s*%', md_text)
    if tv:
        try:
            pct = float(tv.group(1))
            if pct > 75:
                disclosed = ('交叉验证' in md_text) or ('延长预测期' in md_text) \
                    or ('第六章' in md_text) or ('局限' in md_text)
                if not disclosed:
                    warnings.append(f'⚠ [终值占比] 终值占比约 {pct}%，超过 75% 阈值；'
                                    '须延长预测期或强制双法交叉验证，并在局限章（第六章）披露，'
                                    '否则属一票否决项。')
        except ValueError:
            pass

    # (3) 金融机构禁用 EV 类倍数
    # 仅在「标的确为金融机构」且「使用 EV 类倍数」时触发；若报告已显式声明标的为
    # 非金融（如「非金融 Fabless」「标的为非金融」），或金融关键词仅出现在「非银行/
    # 非保险/非券商/非金融机构」否定语境，则抑制误报。注：EV/Sales、EV/EBITDA 对
    # 非金融成长型企业（尤其未盈利 Fabless）属合法相对估值倍数，不应因文本出现
    # 「金融机构」一词（如排除法说明、可比组筛选）而误判。
    is_financial = bool(re.search(r'(银行|保险|券商|金融机构)', md_text))
    uses_ev = bool(re.search(r'EV/EBITDA|EV/Sales|EV 倍数|EV/EBIT', md_text))
    explicit_non_financial = bool(re.search(r'非金融', md_text))
    financial_negated = bool(re.search(r'非\s*(?:银行|保险|券商|金融机构)', md_text))
    if is_financial and uses_ev and not explicit_non_financial and not financial_negated:
        if not re.search(r'(严禁|禁止|不得|绝对禁用).{0,25}EV', md_text):
            warnings.append('⚠ [金融 EV 禁用] 标的为银行/保险/券商等金融机构，却出现 EV 类倍数；'
                            'EV 倍数对金融机构绝对禁用，须改用 RI、P/B、DDM。')

    # (4) g ≥ r（百分比刻度，两者均 >1 时比较才有效）
    gm = re.search(r'永续增长率\s*g\s*[=：]\s*(\d+(?:\.\d+)?)', md_text)
    rm = re.search(r'WACC\s*[=：]\s*(\d+(?:\.\d+)?)', md_text) \
        or re.search(r'(?:股权成本|权益成本)\s*(?:r|Ke)\s*[=：]\s*(\d+(?:\.\d+)?)', md_text)
    if gm and rm:
        try:
            gv, rv = float(gm.group(1)), float(rm.group(1))
            if gv >= rv and gv > 1 and rv > 1:
                warnings.append(f'⚠ [g≥r] 检测到永续增长 g={gv} 不小于折现率 r={rv}；'
                                '任何 DDM/GGM/CCM 中 g≥r 均导致价值无穷大或负值，须下调 g 至低于 r。')
        except ValueError:
            pass

    # (5) 残留未填充占位符（缺失数据未标注）
    if re.search(r'\{\s*\}', md_text) or re.search(r'\{\}', md_text):
        warnings.append('⚠ [缺失数据] 报告仍存在未填充占位符「{ }」；须填补真实数据或显式标注'
                        '「数据缺失·基于假设」，不得留空交付。')

    # (6) 口径配对：FCFF 须有 WACC、FCFE 须有股权成本
    has_fcff = bool(re.search(r'FCFF', md_text))
    has_fcfe = bool(re.search(r'FCFE', md_text))
    has_wacc = bool(re.search(r'WACC', md_text))
    has_ke = bool(re.search(r'股权成本|权益成本|Ke\b', md_text))
    if has_fcff and not has_wacc:
        warnings.append('⚠ [口径配对] 报告使用 FCFF 但未披露 WACC；FCFF 须与 WACC 配对折现，'
                        '须在 WACC build-up 表完整披露各部件。')
    if has_fcfe and not has_ke:
        warnings.append('⚠ [口径配对] 报告使用 FCFE 但未披露股权成本（Ke/r）；FCFE 须与股权成本配对折现。')

    # (7) 亏损 / 未盈利企业使用静态 P/E（分母为负或零，P/E 无意义）
    loss_making = re.search(r'(亏损|净亏损|净利润为负|未盈利|尚未盈利|未实现盈利|当年亏损)', md_text)
    uses_static_pe = bool(re.search(r'(P/E|市盈率)', md_text)) \
        and not bool(re.search(r'(Forward|动态|预期|领先|远期)', md_text))
    if loss_making and uses_static_pe:
        pe_exclusion = re.search(
            r'(P/E|市盈率).{0,20}(不适用|禁止|无意义|无法使用|禁用|不得)'
            r'|(不适用|禁止|无意义|无法使用|禁用|不得).{0,20}(P/E|市盈率)', md_text)
        if not pe_exclusion:
            warnings.append('⚠ [静态P/E·亏损] 标的为亏损/未盈利企业，却使用静态 P/E（市盈率）；'
                            '亏损企业 P/E 分母为负或零、倍数无意义，须改用 P/S、Forward 估值或分部估值。')

    # (8) GTM 已含控制权溢价却再扣 DLOC（重复计算控制权）
    uses_gtm = bool(re.search(r'(可比交易法|指导性交易法|GTM|交易可比)', md_text))
    has_control = bool(re.search(r'控制权溢价', md_text))
    has_dloc = bool(re.search(r'(DLOC|少数股权折价)', md_text))
    if uses_gtm and has_control and has_dloc:
        if not re.search(r'(不重复|不得重复|不再重复|避免重复|仅(?:施加|取).{0,12}(?:其一|一个)|二选一|倍数已含|已含控制权|已含则)', md_text):
            warnings.append('⚠ [GTM·控制权重复] 可比交易法(GTM)的交易案例本身已含控制权溢价，'
                            '若再对结果扣减 DLOC/少数股权折价属重复计算；二者仅可取其一。')

    # (9) 用收购方 / 母公司 WACC 折被收购方现金流
    acq_wacc = bool(re.search(r'收购方\s*WACC|母公司\s*WACC|收购方.{0,12}(?:资本成本|WACC)', md_text))
    if acq_wacc:
        if not re.search(r'(须用|应采用|改用|应当使用).{0,18}(?:标的|被收购方|目标公司|自身)\s*(?:WACC|资本成本)', md_text):
            warnings.append('⚠ [收购方WACC] 检测到使用「收购方/母公司 WACC」折被收购方现金流；'
                            'WACC 须用被收购方（标的）自身资本结构测算，收购方 WACC 会系统性错配资本成本。')

    # (10) D1 = D0(1+g) 在非清洁盈余假设下直接使用
    d0d1 = bool(re.search(r'D1\s*[=＝]\s*D0\s*\(?\s*1\s*[+＋]\s*g', md_text)) \
        or bool(re.search(r'D_1\s*[=＝]\s*D_0', md_text))
    if d0d1:
        if not re.search(r'(清洁盈余|clean surplus|显性预测|逐期预测|逐期预测股利)', md_text):
            warnings.append('⚠ [清洁盈余·D0D1] 检测到 D1 = D0(1+g) 形式；该式仅在清洁盈余假设下成立，'
                            '若分红政策/再投资率非恒定，须改用逐期显性股利预测。')

    return warnings


# ======================= 主流程 =======================
LEGAL_FLAGS = ('--no-docx', '--no-html')


def main():
    if len(sys.argv) < 2:
        print("用法: python build_report_assets.py <报告markdown路径> [--no-docx] [--no-html]")
        sys.exit(1)

    # ---- 参数白名单校验（v1.7.7 加固）----
    # 【背景】2026-09-21 常州欣盛项目实测暴露：本引擎原先只判合法 flag 是否存在，
    #   对任何其它参数（含 `--outdir <dir>`）一律静默吞掉，产物直接写回 md 文件同目录。
    #   后果：调用方以为产物落在临时/指定目录，实际覆盖了交付产物（且因 DOCX = ZIP 包、
    #   内嵌修改时间，重渲染后整包 sha256 必然变化，事后难以察觉是同一内容）。
    # 【处置】出现任何未知参数即报错退出，并明示「本引擎不支持输出重定向」。
    unknown = [a for a in sys.argv[1:] if a.startswith('-') and a not in LEGAL_FLAGS]
    # 排除 md 路径本身可能以 '-' 开头的情形（极罕见，但避免误伤）
    unknown = [a for a in unknown if not os.path.isfile(a)]
    if unknown:
        print("❌ 不支持的参数: " + ' '.join(unknown))
        print("   本引擎仅接受 <报告markdown路径> 与 [--no-docx] [--no-html]。")
        print("   注意：**本引擎不支持输出重定向（无 --outdir / --out 参数）**，"
              "HTML 与 DOCX 固定输出至 markdown 文件同目录、同名。")
        print("   若需产物落在其它位置，请先把 markdown 复制到目标目录再执行本脚本。")
        sys.exit(2)

    positional = [a for a in sys.argv[1:] if not a.startswith('-')]
    if len(positional) != 1:
        print("❌ 必须且只能提供一个 markdown 路径，当前收到: "
              + (', '.join(positional) if positional else '（无）'))
        print("   用法: python build_report_assets.py <报告markdown路径> [--no-docx] [--no-html]")
        sys.exit(2)
    md_path = positional[0]
    no_docx = '--no-docx' in sys.argv
    no_html = '--no-html' in sys.argv
    if not os.path.isfile(md_path):
        print(f"❌ 文件不存在: {md_path}")
        sys.exit(1)
    # 显式声明产物落点，杜绝「以为写到了别处」
    print(f"ℹ️ 产物输出目录（固定）: {os.path.dirname(os.path.abspath(md_path)) or os.getcwd()}")
    with open(md_path, 'r', encoding='utf-8') as f:
        text = f.read()

    # ---- 交付前逻辑自检（warning 级，不阻断渲染） ----
    warnings = self_check(text)
    if warnings:
        print("── 交付前自检警告（不阻断，请人工复核）──")
        for w in warnings:
            print(w)
        print("（以上为启发式提示，不代表计算错误；请结合报告上下文判断）")
    else:
        print("✅ 交付前自检：未触发红线警告")

    base = os.path.splitext(md_path)[0]
    title = os.path.basename(base)
    blocks = parse_markdown(text)

    if not no_html:
        html = render_html(blocks, title)
        html_path = base + '.html'
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"✅ HTML  : {html_path}")
    if not no_docx:
        try:
            docx_path = base + '.docx'
            render_docx(blocks, title, docx_path)
            print(f"✅ DOCX  : {docx_path}")
        except ImportError:
            print("⚠️ 未安装 python-docx，跳过 DOCX（pip install python-docx 后可启用）")
    print("完成。")


if __name__ == '__main__':
    main()
