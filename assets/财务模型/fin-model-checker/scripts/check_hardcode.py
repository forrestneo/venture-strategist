#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_hardcode.py — 硬编码检测 + 公式错误扫描
公式区域内混入的裸数字逐格标出；#REF! 等公式错误检测；假设区自动豁免。只读。
"""
import argparse
import json
import re

from openpyxl import load_workbook

# 公式错误标记
ERR_VALUES = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NULL!", "#NUM!"}
# 假设区豁免关键词（行首/列首含这些词的整行/整列视为输入区）
ASSUME_HINTS = ["假设", "assume", "输入", "input", "参数", "parameter", "情景", "scenario", "备注", "note", "单位", "Unit"]

# 硬编码豁免模式：年份、比例格式文本、0/1 开关、序号
YEAR_ONLY = re.compile(r"^(19|20)\d{2}年?$")
PCT_OK = re.compile(r"^\d+(\.\d+)?%$")


def is_assume_context(ws, row, col):
    """行首或列首是否为假设/输入区"""
    # 行首（A 列）
    for c in range(1, min(col, 4) + 1):
        v = ws.cell(row=row, column=c).value
        if isinstance(v, str) and any(h in v.lower() for h in ASSUME_HINTS):
            return True
    # 列首（第 1-2 行）
    for r in range(1, min(row, 3) + 1):
        v = ws.cell(row=r, column=col).value
        if isinstance(v, str) and any(h in v.lower() for h in ASSUME_HINTS):
            return True
    return False


def check(path, sheet_name=None, max_row=100, max_col=30):
    wb = load_workbook(path, read_only=False, data_only=False)  # 要公式
    sheets = [wb[sheet_name]] if sheet_name else wb.worksheets
    issues = {"hardcode": [], "formula_err": [], "assumption_cell": []}
    stats = {}

    for ws in sheets:
        s_stat = {"formulas": 0, "numbers": 0, "hardcode": 0, "errs": 0}
        # 先统计该 sheet 公式数量，判断是否为计算型 sheet
        for row in ws.iter_rows(min_row=1, max_row=max_row, max_col=max_col):
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    s_stat["formulas"] += 1
        stats[ws.title] = s_stat
        if s_stat["formulas"] < 10:
            continue  # 公式太少的 sheet（纯输入表）不查硬编码

        for row in ws.iter_rows(min_row=1, max_row=max_row, max_col=max_col):
            for cell in row:
                v = cell.value
                if isinstance(v, str) and v.startswith("="):
                    # 公式错误检测
                    for err in ERR_VALUES:
                        if err in v:
                            issues["formula_err"].append({
                                "loc": f"{ws.title}!{cell.coordinate}", "formula": v[:80], "err": err})
                            s_stat["errs"] += 1
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    s_stat["numbers"] += 1
                    # 数值：判断是否在公式密集区被硬编码
                    # 条件：同行或同列存在公式 → 计算区
                    if _in_formula_zone(ws, cell, max_row, max_col) and not is_assume_context(ws, cell.row, cell.column):
                        # 豁免：0/1 开关、整数序号（行首为序号列）
                        if v in (0, 1):
                            continue
                        # 豁免：年份
                        if YEAR_ONLY.match(str(v)) or (1900 < v < 2100 and v == int(v)):
                            continue
                        issues["hardcode"].append({
                            "loc": f"{ws.title}!{cell.coordinate}", "value": v,
                            "context": _row_label(ws, cell.row)})
                        s_stat["hardcode"] += 1
    wb.close()
    return {"stats": stats, "issues": issues}


def _in_formula_zone(ws, cell, max_row, max_col):
    """同行右侧或同列下方存在公式 → 视为计算区"""
    for c in range(cell.column + 1, min(cell.column + 4, max_col + 1)):
        v = ws.cell(row=cell.row, column=c).value
        if isinstance(v, str) and v.startswith("="):
            return True
    for r in range(cell.row + 1, min(cell.row + 4, max_row + 1)):
        v = ws.cell(row=r, column=cell.column).value
        if isinstance(v, str) and v.startswith("="):
            return True
    return False


def _row_label(ws, row):
    v = ws.cell(row=row, column=1).value or ws.cell(row=row, column=2).value
    return str(v)[:20] if v else ""


def main():
    ap = argparse.ArgumentParser(description="硬编码与公式错误检测")
    ap.add_argument("path")
    ap.add_argument("--sheet", default="", help="指定 sheet（默认全部）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    r = check(args.path, args.sheet or None)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return

    print("=" * 60)
    print("硬编码与公式错误检测")
    print("=" * 60)
    print("\n【各 sheet 概况】")
    for name, s in r["stats"].items():
        if s["formulas"] >= 10:
            print(f"  {name}: {s['formulas']} 公式 ｜ 硬编码 {s['hardcode']} ｜ 公式错误 {s['errs']}")
    hc = r["issues"]["hardcode"]
    fe = r["issues"]["formula_err"]
    print(f"\n【公式错误】{len(fe)} 处（必须修复）")
    for e in fe[:20]:
        print(f"  🔴 {e['loc']}  {e['formula']}")
    print(f"\n【疑似硬编码】{len(hc)} 处（公式区内的裸数字）")
    for h in hc[:30]:
        ctx = f"（行：{h['context']}）" if h["context"] else ""
        print(f"  🟡 {h['loc']}  值={h['value']} {ctx}")
    if len(hc) > 30:
        print(f"  ... 其余 {len(hc) - 30} 处见 --json 输出")
    if not hc and not fe:
        print("\n🟢 未发现硬编码与公式错误")
    print("\n说明：假设区/输入区已自动豁免；年份、0/1 开关不计。硬编码应改为引用假设单元格")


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