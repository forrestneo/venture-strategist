#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_closing.py — 交割模型专项检查
三项自洽：股本+溢价=投资额 ｜ 比例加总=100% ｜ 投后=投前+融资额。只读。
"""
import argparse
import json

from openpyxl import load_workbook

SHARE = ["股本", "注册资本", "股份总数", "总股本"]
PREMIUM = ["资本公积", "溢价"]
AMOUNT = ["投资金额", "投资额", "进账", "认购金额", "增资金额", "融资金额", "融资额"]
PRE_MONEY = ["投前估值", "投前"]
POST_MONEY = ["投后估值", "投后"]
RATIO = ["持股比例", "股权比例", "占比", "比例"]
VEST = ["估值", "valuation"]


def find_cells(ws, keywords, max_row=60, max_col=15):
    """找关键词所在单元格（标签）"""
    hits = []
    for row in ws.iter_rows(min_row=1, max_row=max_row, max_col=max_col):
        for cell in row:
            if isinstance(cell.value, str):
                v = cell.value.strip()
                for k in keywords:
                    if k in v and len(v) <= len(k) + 20:
                        hits.append((cell.coordinate, cell.row, cell.column, v))
                        break
    return hits


def numeric(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    if isinstance(v, str):
        s = v.replace(",", "").replace("%", "").strip()
        try:
            f = float(s)
            return f / 100 if "%" in v else f
        except ValueError:
            return None
    return None


def nearby_value(ws, label_cell_col, label_cell_row, max_scan=6):
    """标签右侧找最近的数值"""
    for c in range(label_cell_col + 1, label_cell_col + max_scan + 1):
        for r in range(label_cell_row, label_cell_row + 2):
            v = numeric(ws.cell(row=r, column=c).value)
            if v is not None:
                return v, ws.cell(row=r, column=c).coordinate
    return None, None


def check(path, sheet_name=None):
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = None
    if sheet_name:
        ws = wb[sheet_name]
    else:
        for s in wb.worksheets:
            title = s.title.lower()
            if any(k in title for k in ["股权", "交割", "cap", "投后", "交易"]):
                ws = s
                break
    if ws is None:
        # 内容猜
        for s in wb.worksheets:
            head = " ".join(str(c.value) for row in s.iter_rows(min_row=1, max_row=60, max_col=15)
                            for c in row if c.value)
            if any(k in head for k in SHARE) and (any(k in head for k in RATIO) or any(k in head for k in PRE_MONEY)):
                ws = s
                break
    if ws is None:
        raise SystemExit("未找到股权/交割表——请用 --cap-sheet 指定")

    checks = []

    # 1. 股本+溢价 = 投资额
    share_v, share_loc = _find_labeled_value(ws, SHARE)
    prem_v, prem_loc = _find_labeled_value(ws, PREMIUM)
    amt_v, amt_loc = _find_labeled_value(ws, AMOUNT)
    if None not in (share_v, prem_v, amt_v):
        # 允许符号相反（股本增加+公积增加）
        calc = abs(share_v) + abs(prem_v)
        checks.append({"check": "股本+资本公积溢价 = 投资金额",
                       "values": f"股本 {share_v}（{share_loc}）+ 溢价 {prem_v}（{prem_loc}） vs 投资额 {amt_v}（{amt_loc}）",
                       "ok": abs(calc - abs(amt_v)) <= max(abs(amt_v) * 0.001, 0.01)})
    # 2. 估值自洽：投后 = 投前 + 融资额
    pre_v, pre_loc = _find_labeled_value(ws, PRE_MONEY)
    post_v, post_loc = _find_labeled_value(ws, POST_MONEY)
    if None not in (pre_v, post_v, amt_v):
        calc = pre_v + abs(amt_v)
        checks.append({"check": "投后估值 = 投前 + 融资额",
                       "values": f"投前 {pre_v}（{pre_loc}）+ 融资 {abs(amt_v)} vs 投后 {post_v}（{post_loc}）",
                       "ok": abs(calc - post_v) <= max(abs(post_v) * 0.001, 0.01)})
    # 3. 比例加总
    ratio_sum, ratio_cells = _sum_ratio_column(ws)
    if ratio_cells:
        checks.append({"check": "交易后持股比例加总 = 100%",
                       "values": f"{len(ratio_cells)} 项比例加总 {ratio_sum * 100:.2f}%（{ratio_cells[0]}…{ratio_cells[-1]}）",
                       "ok": abs(ratio_sum - 1.0) <= 0.0001 or abs(ratio_sum - 100) <= 0.01})

    # 4. 投资人比例 = 融资额/投后
    if None not in (amt_v, post_v, pre_v) and post_v:
        implied = abs(amt_v) / post_v
        checks.append({"check": "投资人比例自洽 = 融资额/投后",
                       "values": f"隐含比例 {implied * 100:.2f}%（核对 cap table 中本轮投资人占比应与此一致）",
                       "ok": None, "note": "信息项——请人工核对 cap table 中的实际比例"})
    wb.close()
    return {"sheet": ws.title, "checks": checks}


def _find_labeled_value(ws, keywords):
    hits = find_cells(ws, keywords)
    if not hits:
        return None, None
    # 取第一个命中的标签，找右侧数值
    _, r, c, _ = hits[0]
    return nearby_value(ws, c, r)


def _sum_ratio_column(ws):
    """找一列百分比并加总（启发式：含'比例/占比'标签的列，或整列 0-1/0-100 的数值）"""
    best = None
    for col in range(2, min(ws.max_column or 10, 20) + 1):
        vals, cells = [], []
        for r in range(1, min(ws.max_row or 50, 60) + 1):
            v = ws.cell(row=r, column=col).value
            n = numeric(v)
            if n is not None and (0 < n <= 1 or 90 < n <= 100 or 0 < n < 100):
                # 排除年份/金额
                if isinstance(v, str) and "%" in v:
                    vals.append(n)
                    cells.append(ws.cell(row=r, column=col).coordinate)
                elif isinstance(v, (int, float)) and 0 < v <= 1:
                    vals.append(n)
                    cells.append(ws.cell(row=r, column=col).coordinate)
        if len(vals) >= 2:
            s = sum(vals)
            # 候选列取更接近 100% 的
            if best is None or abs(s - 1.0) < abs(best[0] - 1.0):
                best = (s, cells)
    return best if best else (None, [])


def main():
    ap = argparse.ArgumentParser(description="交割模型专项检查")
    ap.add_argument("path")
    ap.add_argument("--cap-sheet", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    r = check(args.path, args.cap_sheet or None)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return

    print("=" * 60)
    print(f"交割模型专项检查 ｜ sheet: {r['sheet']}")
    print("=" * 60)
    for c in r["checks"]:
        mark = "✓" if c["ok"] else ("ℹ️" if c["ok"] is None else "🔴 不自洽")
        print(f"\n[{mark}] {c['check']}")
        print(f"   {c['values']}")
        if c.get("note"):
            print(f"   {c['note']}")
    if not r["checks"]:
        print("\n未定位到足够科目——检查表内是否有 股本/资本公积/投资金额/投前投后估值 标签")
    print("\n说明：股本溢价勾稽按绝对值计；比例容差 0.01%。建议全部通过后再出交割页")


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