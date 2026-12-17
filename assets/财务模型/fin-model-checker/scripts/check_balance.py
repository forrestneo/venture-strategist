#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_balance.py — 资产负债表配平校验
逐期校验 资产总计 = 负债合计 + 所有者权益，差额定位到单元格。只读。
"""
import argparse
import json
import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from formula_eval import resolve

ASSET_TOTAL = ["资产总计", "资产合计", "总资产"]
LIAB_TOTAL = ["负债合计", "负债总计"]
EQUITY_TOTAL = ["所有者权益合计", "所有者权益总计", "股东权益合计", "所有者权益", "股东权益"]

TOLERANCE_PCT = 0.001  # 0.1% 容差


def find_row(ws, keywords, max_row=80, max_col=3):
    """在 A-C 列找科目所在行"""
    for row in ws.iter_rows(min_row=1, max_row=max_row, max_col=max_col):
        for cell in row:
            if isinstance(cell.value, str):
                v = cell.value.strip()
                for k in keywords:
                    if k in v and len(v) <= len(k) + 8:
                        return cell.row, cell.column, v
    return None, None, None


def numeric(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.replace(",", "").replace("，", "").replace("(", "-").replace(")", "").strip()
        try:
            return float(s)
        except ValueError:
            return None
    return None


class _SheetAdapter:
    """把 resolved 数据包装成 ws 接口（title/cell(row,col).value/iter_rows）"""
    def __init__(self, title, data):
        self.title = title
        self._data = data
        self.max_row = max((int(re.sub(r"\D", "", k)) for k in data), default=0)
        self.max_column = max((_col_num(k) for k in data), default=0)

    def cell(self, row, column):
        from openpyxl.utils import get_column_letter
        coord = f"{get_column_letter(column)}{row}"
        v = self._data.get(coord)
        holder = type("C", (), {"value": v, "column_letter": get_column_letter(column), "row": row, "column": column})()
        return holder

    def iter_rows(self, min_row=1, max_row=None, max_col=None, values_only=False):
        max_row = max_row or self.max_row
        max_col = max_col or self.max_column
        for r in range(min_row, min(max_row, self.max_row) + 1):
            row_cells = []
            for c in range(1, min(max_col, self.max_column) + 1):
                row_cells.append(self.cell(r, c))
            if values_only:
                yield tuple(cell.value for cell in row_cells)
            else:
                yield row_cells


def _col_num(coord):
    from openpyxl.utils import column_index_from_string
    return column_index_from_string(re.sub(r"\d+", "", coord))


def check(path, sheet_name=None):
    resolved = resolve(path)
    # 定位资产负债表
    if sheet_name:
        ws = _SheetAdapter(sheet_name, resolved.get(sheet_name, {}))
    else:
        ws = None
        for s, data in resolved.items():
            if "资产负债" in s or "balance" in s.lower():
                ws = _SheetAdapter(s, data)
                break
        if ws is None:
            for s, data in resolved.items():
                head = " ".join(str(v) for v in data.values() if v is not None)
                if any(k in head for k in ASSET_TOTAL) and any(k in head for k in LIAB_TOTAL):
                    ws = _SheetAdapter(s, data)
                    break
    if ws is None or not ws._data:
        raise SystemExit("未找到资产负债表——请用 --bs-sheet 指定 sheet 名")

    a_row, _, a_label = find_row(ws, ASSET_TOTAL)
    l_row, _, l_label = find_row(ws, LIAB_TOTAL)
    e_row, _, e_label = find_row(ws, EQUITY_TOTAL)
    missing = []
    if not a_row:
        missing.append("资产总计行")
    if not l_row:
        missing.append("负债合计行")
    if not e_row:
        missing.append("所有者权益行")
    if missing:
        raise SystemExit(f"科目定位失败：{('、'.join(missing))}——请检查科目命名或手动指定行")

    # 扫描数据列（第 2 列起，取数值）
    results = []
    for col in range(2, min(ws.max_column or 2, 30) + 1):
        a = numeric(ws.cell(row=a_row, column=col).value)
        l = numeric(ws.cell(row=l_row, column=col).value)
        e = numeric(ws.cell(row=e_row, column=col).value)
        if a is None or (l is None and e is None):
            continue
        le = (l or 0) + (e or 0)
        diff = a - le
        tol = abs(a) * TOLERANCE_PCT if a else 0.01
        col_letter = ws.cell(row=1, column=col).column_letter
        col_head = ws.cell(row=1, column=col).value or ws.cell(row=2, column=col).value or f"第{col}列"
        results.append({
            "period": str(col_head), "col": f"{col_letter}{a_row}",
            "assets": a, "liab": l, "equity": e, "liab_equity": le,
            "diff": round(diff, 4),
            "status": "✓ 平" if abs(diff) <= tol else "✗ 不平",
        })

    # 期初衔接：本期期初 vs 上期期末（若模型有期初列）
    carry_issues = []
    for i in range(1, len(results)):
        if results[i].get("liab") is not None and results[i - 1].get("liab") is not None:
            pass  # 期初衔接需要期初列结构，简化处理：只做提示
    return {
        "sheet": ws.title,
        "rows": {"assets": f"{a_label}@行{a_row}", "liab": f"{l_label}@行{l_row}", "equity": f"{e_label}@行{e_row}"},
        "checks": results,
        "unbalanced": [r for r in results if r["status"] == "✗ 不平"],
        "note": "期初余额衔接需人工核对：本期'期初'列应等于上期'期末'列（脚本不自动判读期初列结构）",
    }


def main():
    ap = argparse.ArgumentParser(description="资产负债表配平校验")
    ap.add_argument("path")
    ap.add_argument("--bs-sheet", default="", help="资产负债表 sheet 名（自动识别失败时指定）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    r = check(args.path, args.bs_sheet or None)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return

    print("=" * 60)
    print(f"资产负债表配平校验 ｜ sheet: {r['sheet']}")
    print(f"科目定位: 资产 {r['rows']['assets']} ｜ 负债 {r['rows']['liab']} ｜ 权益 {r['rows']['equity']}")
    print("=" * 60)
    print(f"\n{'期间':<12}{'资产':>12}{'负债+权益':>12}{'差额':>10}  状态")
    for c in r["checks"]:
        print(f"{c['period'][:11]:<12}{c['assets']:>12,.1f}{c['liab_equity']:>12,.1f}{c['diff']:>10,.2f}  {c['status']}")
    if r["unbalanced"]:
        print(f"\n🔴 不平期间 {len(r['unbalanced'])} 个：")
        for c in r["unbalanced"]:
            print(f"   {c['period']}: 差额 {c['diff']:,.2f}（定位 {c['col']} 一行三科目交叉核对）")
        print("   排查顺序：①SUM范围漏科目 ②四舍五入层级 ③期初衔接")
    else:
        print("\n🟢 全部期间配平")
    print(f"\nℹ️ {r['note']}")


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