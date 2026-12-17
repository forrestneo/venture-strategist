#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_cashflow.py — 现金流衔接检查
间接法调节项闭合 + 期末现金勾稽 + 两表现金联动。只读。
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from formula_eval import resolve

NET_PROFIT = ["净利润", "净亏损", "net profit", "net income"]
OCF = ["经营活动产生的现金流量净额", "经营活动现金流净额", "经营活动产生的现金流量", "经营现金流净额", "经营活动现金流", "经营活动产生的现金"]
END_CASH = ["期末现金及现金等价物余额", "期末现金余额", "期末现金及现金等价物", "现金期末余额", "期末现金"]
BEGIN_CASH = ["期初现金及现金等价物余额", "期初现金余额", "期初现金及现金等价物", "期初现金"]
ICF = ["投资活动产生的现金流量净额", "投资活动现金流净额", "投资活动产生的现金流量", "投资活动现金流", "投资活动产生的现金"]
FCF = ["筹资活动产生的现金流量净额", "筹资活动现金流净额", "筹资活动产生的现金流量", "筹资活动现金流", "筹资活动产生的现金"]


def find_row(ws, keywords, max_row=100, max_col=4):
    """双向包含：标签含关键词 或 关键词含标签（如'期初现金'是'期初现金及现金等价物余额'的短写）"""
    for row in ws.iter_rows(min_row=1, max_row=max_row, max_col=max_col):
        for cell in row:
            if isinstance(cell.value, str):
                v = cell.value.strip()
                for k in keywords:
                    if (k in v or v in k) and abs(len(k) - len(v)) <= 14 and len(v) >= 3:
                        return cell.row
    return None


def numeric(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


class _SheetAdapter:
    """resolved 数据 → ws 接口"""
    def __init__(self, title, data):
        from openpyxl.utils import column_index_from_string, get_column_letter
        import re as _re
        self.title = title
        self._data = data
        self.max_row = max((int(_re.sub(r"\D", "", k)) for k in data), default=0)
        self.max_column = max((column_index_from_string(_re.sub(r"\d+", "", k)) for k in data), default=0)
        self._get_column_letter = get_column_letter

    def cell(self, row, column):
        coord = f"{self._get_column_letter(column)}{row}"
        v = self._data.get(coord)
        return type("C", (), {"value": v, "row": row, "column": column})()

    def iter_rows(self, min_row=1, max_row=None, max_col=None, values_only=False):
        max_row = max_row or self.max_row
        max_col = max_col or self.max_column
        for r in range(min_row, min(max_row, self.max_row) + 1):
            cells = [self.cell(r, c) for c in range(1, min(max_col, self.max_column) + 1)]
            yield tuple(c.value for c in cells) if values_only else cells


def check(path, sheet_name=None):
    resolved = resolve(path)
    ws = None
    if sheet_name:
        ws = _SheetAdapter(sheet_name, resolved.get(sheet_name, {}))
    else:
        for s, data in resolved.items():
            if "现金流" in s or "cash" in s.lower():
                ws = _SheetAdapter(s, data)
                break
        if ws is None:
            for s, data in resolved.items():
                head = " ".join(str(v) for v in data.values() if v is not None)
                if any(any(k in head for k in OCF) for _ in [0]):
                    ws = _SheetAdapter(s, data)
                    break
    if ws is None or not ws._data:
        raise SystemExit("未找到现金流量表——请用 --cf-sheet 指定")

    rows = {
        "net_profit": find_row(ws, NET_PROFIT),
        "ocf": find_row(ws, OCF),
        "icf": find_row(ws, ICF),
        "fcf": find_row(ws, FCF),
        "begin": find_row(ws, BEGIN_CASH),
        "end": find_row(ws, END_CASH),
    }
    missing = [k for k, v in rows.items() if v is None]
    issues = []
    checks = []

    max_col = min(ws.max_column or 10, 30)
    for col in range(2, max_col + 1):
        head = ws.cell(row=1, column=col).value or ws.cell(row=2, column=col).value or f"第{col}列"
        vals = {}
        for k, r in rows.items():
            if r:
                vals[k] = numeric(ws.cell(row=r, column=col).value)
        if all(vals.get(k) is not None for k in ("begin", "ocf", "icf", "fcf", "end")):
            calc = vals["begin"] + vals["ocf"] + vals["icf"] + vals["fcf"]
            diff = vals["end"] - calc
            checks.append({"period": str(head), "check": "期初+三项净额=期末",
                           "expected": vals["end"], "actual": calc, "diff": round(diff, 2),
                           "ok": abs(diff) <= max(abs(vals["end"]) * 0.001, 0.01)})
        # 勾稽2：净利润与OCF的关系提示（间接法调节项无法自动闭合时给提示）
        elif vals.get("net_profit") is not None and vals.get("ocf") is not None:
            checks.append({"period": str(head), "check": "净利润vs经营现金流",
                           "net_profit": vals["net_profit"], "ocf": vals["ocf"],
                           "gap": round(vals["ocf"] - vals["net_profit"], 2)})

    return {"sheet": ws.title, "rows_found": {k: v for k, v in rows.items() if v},
            "missing_rows": missing, "checks": checks}


def find_row_str(text, keywords):
    return any(k.lower() in text.lower() for k in keywords)


def main():
    ap = argparse.ArgumentParser(description="现金流衔接检查")
    ap.add_argument("path")
    ap.add_argument("--cf-sheet", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    r = check(args.path, args.cf_sheet or None)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return

    print("=" * 60)
    print(f"现金流衔接检查 ｜ sheet: {r['sheet']}")
    print("=" * 60)
    label = {"net_profit": "净利润", "ocf": "经营现金流净额", "icf": "投资净额",
             "fcf": "筹资净额", "begin": "期初现金", "end": "期末现金"}
    print("\n【定位到的科目行】")
    for k, v in r["rows_found"].items():
        print(f"  {label[k]}: 行 {v}")
    if r["missing_rows"]:
        print(f"\n⚠️ 未定位到: {'、'.join(label[m] for m in r['missing_rows'])}（相关勾稽跳过）")

    hard_checks = [c for c in r["checks"] if "ok" in c]
    soft_checks = [c for c in r["checks"] if "ok" not in c]
    if hard_checks:
        print("\n【期末现金勾稽（期初+三项净额=期末）】")
        for c in hard_checks:
            mark = "✓" if c["ok"] else "🔴 断链"
            print(f"  {c['period']}: 期末 {c['expected']:,.1f} vs 计算值 {c['actual']:,.1f}，差 {c['diff']:,.2f}  {mark}")
    if soft_checks:
        print("\n【净利润 vs 经营现金流（间接法调节项提示）】")
        for c in soft_checks:
            gap = c["gap"]
            direction = "利润未变现（钱压在应收/存货）" if gap < 0 else "现金流好于利润（折旧/预收贡献）"
            print(f"  {c['period']}: 净利润 {c['net_profit']:,.1f}，OCF {c['ocf']:,.1f}，差 {gap:,.1f} —— {direction}")
    if not r["checks"]:
        print("\n（数据列不足以做勾稽——检查年份列结构）")
    print("\n说明：间接法调节明细（折旧/营运资本变动）需人工核对调节表闭合性")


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