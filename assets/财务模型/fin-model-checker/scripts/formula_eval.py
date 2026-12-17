#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
formula_eval.py — 轻量公式求值器（配平/现金流检查的共享模块）
openpyxl data_only=True 只能读到 Excel 上次保存的缓存值；无缓存（程序生成的模型）时
用本模块做安全的公式求值：支持 + - * / 括号、数字、单元格引用（含跨表）。
不执行任何函数调用以外的逻辑；SUM/ROUND 特判。
"""
import json
import sys
import re
from openpyxl import load_workbook

TOKEN_RE = re.compile(r"(=)?([A-Za-z\u4e00-\u9fff_]+!)?(\$?[A-Z]{1,3}\$?\d{1,5})|([A-Z]{1,3}\d{1,5})|(\d+\.?\d*)|([-+*/()^,])", re.X)


def load_values(path):
    """返回 {sheet: {coord: value}}，data_only 缓存优先"""
    wb_cached = load_workbook(path, read_only=True, data_only=True)
    wb_formula = load_workbook(path, read_only=True, data_only=False)
    data = {}
    for ws in wb_formula.worksheets:
        cached_ws = wb_cached[ws.title]
        sheet_map = {}
        for row in ws.iter_rows():
            for cell in row:
                v = cell.value
                if v is None:
                    continue
                if isinstance(v, str) and v.startswith("="):
                    cached = cached_ws[cell.coordinate].value
                    if cached is not None:
                        sheet_map[cell.coordinate] = cached  # 有缓存用缓存
                    else:
                        sheet_map[cell.coordinate] = v       # 无缓存标记为公式
                else:
                    sheet_map[cell.coordinate] = v
        data[ws.title] = sheet_map
    wb_cached.close()
    wb_formula.close()
    return data


def resolve(path, max_depth=20):
    """全表求值：返回 {sheet: {coord: 数值或原值}}"""
    data = load_values(path)
    wb = load_workbook(path, read_only=True, data_only=False)
    memo = {}

    def get_value(sheet, coord, depth=0):
        key = f"{sheet}!{coord}"
        if key in memo:
            return memo[key]
        if depth > max_depth:
            return None
        v = data.get(sheet, {}).get(coord)
        if v is None:
            return None
        if not (isinstance(v, str) and v.startswith("=")):
            return v
        # 公式：求值
        result = eval_formula(v[1:], sheet, depth + 1)
        memo[key] = result
        return result

    def eval_formula(expr, cur_sheet, depth):
        # SUM(range) 特判
        expr = expr.replace(" ", "")
        sum_m = re.fullmatch(r"SUM\(([A-Za-z\u4e00-\u9fff_]+!)?(\$?[A-Z]{1,3}\$?\d{1,5}):(\$?[A-Z]{1,3}\$?\d{1,5})\)", expr)
        if sum_m:
            sheet = sum_m.group(1).rstrip("!") if sum_m.group(1) else cur_sheet
            total = 0.0
            for coord in _range_cells(sum_m.group(2), sum_m.group(3)):
                v = get_value(sheet, coord.replace("$", ""), depth)
                if isinstance(v, (int, float)):
                    total += v
            return total
        # ROUND(x, n) 特判
        round_m = re.fullmatch(r"ROUND\((.+),\s*(\d+)\)", expr)
        if round_m:
            v = eval_expr(round_m.group(1), cur_sheet, depth)
            if isinstance(v, (int, float)):
                return round(v, int(round_m.group(2)))
            return None
        return eval_expr(expr, cur_sheet, depth)

    def eval_expr(expr, cur_sheet, depth):
        """替换单元格引用为数值后算术求值"""
        def repl(m):
            sheet = m.group(1).rstrip("!") if m.group(1) else cur_sheet
            coord = m.group(2).replace("$", "")
            v = get_value(sheet, coord, depth)
            if isinstance(v, (int, float)):
                return repr(v)
            return "0"  # 引用不到按 0（简化：文本/空单元格）
        # 逐个替换引用（先长后短避免部分匹配）
        expr2 = re.sub(r"([A-Za-z\u4e00-\u9fff_]+!)?(\$?[A-Z]{1,3}\$?\d{1,5})", repl, expr)
        if not re.fullmatch(r"[-+*/().,\d\s]+", expr2):
            return None  # 含未支持函数
        try:
            return eval(expr2, {"__builtins__": {}}, {})
        except Exception:
            return None

    # 输出
    resolved = {}
    for sheet, cells in data.items():
        resolved[sheet] = {}
        for coord, v in cells.items():
            if isinstance(v, str) and v.startswith("="):
                resolved[sheet][coord] = get_value(sheet, coord)
            else:
                resolved[sheet][coord] = v
    wb.close()
    return resolved


def _range_cells(start, end):
    """展开 A1:B5 为坐标列表"""
    from openpyxl.utils import range_boundaries
    min_c, min_r, max_c, max_r = range_boundaries(f"{start}:{end}")
    for r in range(min_r, max_r + 1):
        for c in range(min_c, max_c + 1):
            yield f"{chr(64 + c) if c <= 26 else 'A' + chr(64 + c - 26)}{r}"


if __name__ == "__main__":
    try:
        import sys
        r = resolve(sys.argv[1])
        for sheet, cells in r.items():
            print(f"\n[{sheet}]")
            for coord in sorted(cells, key=lambda x: (x[0], int(re.sub(r'\D', '', x))))[:15]:
                print(f"  {coord} = {cells[coord]}")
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
