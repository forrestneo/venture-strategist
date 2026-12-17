#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mc-integrated 路由表自动生成：从 references/cards/*.md 提取工具名/触发词/簇/关系 → 生成 router_table.json。

用法: python3 build_router_table.py [skill_dir]
默认 skill_dir = 脚本所在目录的上级目录（即 mc-integrated/）。
每次工具增减或簇调整后运行，确保 JSON 与卡片以卡片为准。
"""
import sys, os, re, json
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

CLUSTER_MAP = {
    "cluster1-strategy-external": "战略外部环境分析",
    "cluster2-strategy-internal": "战略内部环境与定位",
    "cluster3-portfolio": "业务组合与战略选择",
    "cluster4-hr-performance": "人力资源与绩效",
    "cluster5-decision-planning": "决策与计划",
    "cluster6-innovation-change": "创新与变革",
    "cluster7-organization-leadership": "组织与领导力",
}

def get_skill_dir():
    d = os.path.dirname(os.path.abspath(__file__))  # references/
    return os.path.dirname(d)  # mc-integrated/

def parse_trigger_words_en(card_text):
    """从触发行 + 上下文中提取英文触发词。"""
    # 直接取触发行全文
    m = re.search(r'\*\*触发\*\*[：:]\s*(.+?)(?:\n\*\*|$)', card_text, re.S)
    if not m:
        return []
    raw = m.group(1).replace('\n', ' ').strip()
    # 提取所有英文词/缩写（2+字母）
    words = re.findall(r'\b([A-Za-z][A-Za-z0-9+\-]{2,}(?:\s*/\s*[A-Za-z][A-Za-z0-9+\-]{2,})*)\b', raw)
    # 拆分 / 分割的复合词
    out = []
    for w in words:
        for part in w.split('/'):
            part = part.strip()
            if len(part) > 2:
                out.append(part.lower())
    return list(dict.fromkeys(out))[:5]  # top 5, dedup

def parse_related(card_text):
    """解析「联用」行：dep=A(B), con=C, com=D, E"""
    m = re.search(r'\*\*联用\*\*[：:]\s*(.+?)$', card_text, re.M)
    if not m:
        return [], [], []
    raw = m.group(1).strip()

    def extract(prefix):
        """从 raw 中提取 dep=/con=/com= 的值"""
        p = re.search(rf'{prefix}=(.+?)(?:\s*\|\s*|\s*$)', raw)
        if not p:
            return []
        val = p.group(1).strip()
        # 去掉中文括号注释
        val = re.sub(r'[（(][^）)]*[）)]', '', val)
        # 按逗号分割，清洗
        items = []
        for x in val.split(','):
            x = x.strip()
            if x and x != '无' and x != '-':
                items.append(x)
        return items

    deps = extract('dep')
    conts = extract('con')
    comps = extract('com')
    return deps, conts, comps

def main():
    skill_dir = sys.argv[1] if len(sys.argv) > 1 else get_skill_dir()
    cards_dir = os.path.join(skill_dir, 'references', 'cards')
    out_path = os.path.join(skill_dir, 'references', 'router_table.json')

    if not os.path.isdir(cards_dir):
        print(f"❌ cards/ 目录不存在: {cards_dir}")
        sys.exit(2)

    result = []
    seen = set()

    for fname in sorted(os.listdir(cards_dir)):
        if not fname.endswith('.md'):
            continue
        fpath = os.path.join(cards_dir, fname)
        txt = open(fpath, encoding='utf-8').read()
        cluster = CLUSTER_MAP.get(fname.replace('.md', ''), '未归类')

        # 提取所有 ### tool-name · 卡片
        cards = re.finditer(r'^###\s+([a-z0-9-]+)\s+·\s*(.+?)$', txt, re.M)
        for c in cards:
            name = c.group(1)
            if name in seen:
                continue
            seen.add(name)

            # 取该卡片的完整内容（到下一个 ### 或文件结束）
            start = c.end()
            next_card = re.search(r'\n###\s+', txt[start:])
            if next_card:
                card_body = txt[start:start + next_card.start()]
            else:
                card_body = txt[start:]

            trig_en = parse_trigger_words_en(card_body)
            deps, conts, comps = parse_related(card_body)

            result.append({
                "name": name,
                "cluster": cluster,
                "desc": "",
                "trigger_words_en": trig_en,
                "related": {
                    "depends-on": deps,
                    "contrasts-with": conts,
                    "composes-with": comps
                }
            })

    if not result:
        print("❌ 未提取到任何工具卡片")
        sys.exit(1)

    # 写 JSON
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"✅ 生成 {out_path}: {len(result)} 工具")
    for t in result:
        deps = t['related']['depends-on']
        conts = t['related']['contrasts-with']
        comps = t['related']['composes-with']
        print(f"  {t['name']} [{t['cluster']}] trig={t['trigger_words_en']} "
              f"dep={deps or '-'} con={conts or '-'} com={comps or '-'}")

if __name__ == '__main__':
    main()
