#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_model.py — 财务模型结构扫描器
识别三表 sheet、年份列、关键科目行。只读模式。依赖 openpyxl。
"""
import argparse
import json
import re

from openpyxl import load_workbook

# sheet 识别词典
BS_HINTS = ["资产负债", "balance", "BS"]
IS_HINTS = ["利润", "损益", "income", "PL", "P&L"]
CF_HINTS = ["现金流", "cash ?flow", "CF"]
CAP_HINTS = ["股权", "交割", "cap ?table", "captable", "股权结构", "投后"]

BS_ITEMS = ["资产总计", "负债合计", "负债总计", "所有者权益", "股东权益", "未分配利润", "货币资金", "应收账款"]
IS_ITEMS = ["营业收入", "营业成本", "净利润", "毛利"]
CF_ITEMS = ["经营活动产生的现金流量净额", "经营活动现金流", "投资活动", "筹资活动", "期末现金"]

YEAR_RE = re.compile(r"(20\d{2}|FY\d{2}|FY ?20\d{2}|第[一二三四五六七八九十]+年|Y[1-5]\b)")


def match_sheet(name, hints):
    low = name.lower()
    return any(h.lower() in low for h in hints)


def scan(path):
    wb = load_workbook(path, read_only=True, data_only=False)
    result = {"sheets": [], "detected": {}}

    for ws in wb.worksheets:
        # 收集非空单元格样本（前 40 行 × 前 12 列）
        texts = []
        for row in ws.iter_rows(min_row=1, max_row=40, max_col=12):
            for cell in row:
                if cell.value is not None and isinstance(cell.value, str) and cell.value.strip():
                    texts.append((cell.coordinate, cell.value.strip()))
        sheet_info = {
            "name": ws.title,
            "rows": ws.max_row or 0,
            "cols": ws.max_column or 0,
            "has_formula": any("!" in t[1] for t in texts) or True,  # 公式在 data_only=False 下才有，文本扫描粗判
            "sample_size": len(texts),
        }
        result["sheets"].append(sheet_info)

        # 识别表类型 + 定位关键行/年份列
        all_text = " ".join(t[1] for t in texts)
        kind = None
        if match_sheet(ws.title, BS_HINTS) or sum(1 for i in BS_ITEMS if i in all_text) >= 3:
            kind = "balance"
        elif match_sheet(ws.title, IS_HINTS) or sum(1 for i in IS_ITEMS if i in all_text) >= 2:
            kind = "income"
        elif match_sheet(ws.title, CF_HINTS) or sum(1 for i in CF_ITEMS if i in all_text) >= 2:
            kind = "cashflow"
        elif match_sheet(ws.title, CAP_HINTS):
            kind = "captable"
        if kind:
            det = result["detected"].setdefault(kind, [])
            det.append({
                "sheet": ws.title,
                "years": _find_years(texts),
                "key_rows": _find_items(texts, {"balance": BS_ITEMS, "income": IS_ITEMS,
                                                 "cashflow": CF_ITEMS, "captable": []}.get(kind, [])),
            })
    wb.close()

    # 汇总建议
    result["summary"] = []
    for kind, label in [("balance", "资产负债表"), ("income", "利润表"), ("cashflow", "现金流量表"), ("captable", "股权/交割表")]:
        if kind in result["detected"]:
            s = ", ".join(d["sheet"] for d in result["detected"][kind])
            result["summary"].append(f"✓ {label}: {s}")
        else:
            result["summary"].append(f"✗ {label}: 未识别到（检查时需 --sheet 手动指定）")
    return result


def _find_years(texts):
    years = []
    for coord, v in texts:
        if YEAR_RE.search(v) and len(v) <= 12:
            years.append({"cell": coord, "text": v})
    return years[:8]


def _find_items(texts, items):
    found = []
    for coord, v in texts:
        for item in items:
            if item in v and len(v) <= len(item) + 10:
                found.append({"cell": coord, "item": item})
                break
    return found[:12]


def main():
    ap = argparse.ArgumentParser(description="财务模型结构扫描器")
    ap.add_argument("path", help="xlsx 文件路径")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    r = scan(args.path)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return

    print("=" * 60)
    print("财务模型结构扫描")
    print("=" * 60)
    print(f"\n工作簿共 {len(r['sheets'])} 个 sheet：")
    for s in r["sheets"]:
        print(f"  - {s['name']}（{s['rows']} 行 × {s['cols']} 列）")
    print("\n【三表识别】")
    for line in r["summary"]:
        print(f"  {line}")
    print("\n【识别详情】")
    for kind, dets in r["detected"].items():
        for d in dets:
            yr = ", ".join(f"{y['text']}@{y['cell']}" for y in d["years"][:5])
            items = ", ".join(f"{i['item']}@{i['cell']}" for i in d["key_rows"][:6])
            print(f"\n  [{kind}] {d['sheet']}")
            if yr:
                print(f"    年份列: {yr}")
            if items:
                print(f"    关键科目行: {items}")
    print("\n" + "=" * 60)
    print("下一步：check_balance / check_hardcode / check_cashflow / check_closing")


import sys

if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as e:
        print(f"❌ 文件不存在：{getattr(e, 'filename', e)}——请检查路径是否正确", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ JSON 文件格式错误（第 {e.lineno} 行）：{e.msg}——请检查文件内容是否为合法 JSON", file=sys.stderr)
        sys.exit(1)
    except UnicodeDecodeError:
        print("❌ 文件编码无法识别——请将文件另存为 UTF-8 编码后重试", file=sys.stderr)
        sys.exit(1)
    except PermissionError:
        print("❌ 无权限读取文件——请检查文件是否被占用或权限设置", file=sys.stderr)
        sys.exit(1)
    except (ValueError, KeyError, IndexError) as e:
        print(f"❌ 输入数据异常：{e}——请检查输入文件的字段完整性与取值范围", file=sys.stderr)
        sys.exit(1)