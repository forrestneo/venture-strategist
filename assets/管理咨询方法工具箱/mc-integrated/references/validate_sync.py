#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mc-integrated 同步自检：references/cards/*.md 卡片 ↔ router_table.json 工具列表 diff。

用法: python3 validate_sync.py [skill_dir]
默认 skill_dir = 脚本所在目录的上级目录（即 mc-integrated/）。
返回码: 0=一致, 1=不一致, 2=文件缺失。
"""
import sys, os, re, json, glob
# Windows GBK 兼容
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

def get_skill_dir():
    d = os.path.dirname(os.path.abspath(__file__))  # references/
    return os.path.dirname(d)  # mc-integrated/

def extract_card_names(cards_dir):
    """从 references/cards/*.md 提取所有 `### tool-name ·` 卡片名。"""
    if not os.path.isdir(cards_dir):
        print(f"❌ cards/ 目录不存在: {cards_dir}")
        sys.exit(2)
    names = []
    for f in sorted(glob.glob(os.path.join(cards_dir, '*.md'))):
        txt = open(f, encoding='utf-8').read()
        found = re.findall(r'^###\s+([a-z0-9-]+)\s+·', txt, re.M)
        names.extend(found)
    return sorted(set(names))

def extract_json_names(router_json_path):
    """从 router_table.json 提取工具名列表。"""
    if not os.path.exists(router_json_path):
        print(f"❌ router_table.json 不存在: {router_json_path}")
        sys.exit(2)
    data = json.load(open(router_json_path, encoding='utf-8'))
    return sorted(set(t['name'] for t in data))

def main():
    skill_dir = sys.argv[1] if len(sys.argv) > 1 else get_skill_dir()
    cards_d = os.path.join(skill_dir, 'references', 'cards')
    js = os.path.join(skill_dir, 'references', 'router_table.json')

    cards = extract_card_names(cards_d)
    jsons = extract_json_names(js)

    only_cards = [n for n in cards if n not in jsons]
    only_json  = [n for n in jsons if n not in cards]

    print(f"references/cards/ 卡片: {len(cards)} 工具")
    print(f"router_table.json: {len(jsons)} 工具")

    if only_cards:
        print(f"\n⚠️ 有卡片但 JSON 缺失 ({len(only_cards)}):")
        for n in only_cards: print(f"  - {n}")

    if only_json:
        print(f"\n⚠️ 有 JSON 但缺卡片 — 幽灵工具 ({len(only_json)}):")
        for n in only_json: print(f"  - {n}")

    if not only_cards and not only_json:
        print(f"\n✅ 一致: {len(cards)} 工具全部双向匹配。")
    else:
        print(f"\n❌ 不同步。卡→无JSON={len(only_cards)}, JSON→无卡={len(only_json)}")
        sys.exit(1)

if __name__ == '__main__':
    main()
