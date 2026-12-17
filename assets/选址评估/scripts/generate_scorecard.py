#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成开店选址评分表（Excel，可套用打分）。

按业态权重生成六维度 25 项指标评分表，支持多铺位并列填写，
内置维度均分与加权总分公式，填完即出分。

用法：
    python3 generate_scorecard.py --business 通用 --sites "铺位A,铺位B" --output 评分表.xlsx
    python3 generate_scorecard.py --business "餐饮—快餐/小吃" --sites "1号,2号,3号" -o 比选.xlsx
"""
import argparse
import sys

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    print("需要 openpyxl，请先安装：pip install openpyxl", file=sys.stderr)
    sys.exit(1)

DIM_NAME = {
    "M": "商圈与客群匹配", "T": "客流规模与质量", "C": "竞品与竞争环境",
    "V": "可视性与可达性", "F": "成本与财务承载力", "R": "风险与退出机制",
}

# 与 references/industry-weights.md 保持一致
WEIGHTS = {
    "通用": {"M": 20, "T": 25, "C": 15, "V": 15, "F": 20, "R": 5},
    "餐饮—正餐/宴请": {"M": 22, "T": 22, "C": 15, "V": 18, "F": 18, "R": 5},
    "餐饮—快餐/小吃": {"M": 15, "T": 30, "C": 18, "V": 15, "F": 17, "R": 5},
    "餐饮—咖啡/饮品": {"M": 20, "T": 28, "C": 15, "V": 18, "F": 15, "R": 4},
    "零售—便利店": {"M": 28, "T": 22, "C": 18, "V": 15, "F": 14, "R": 3},
    "零售—生鲜/社区超市": {"M": 30, "T": 20, "C": 15, "V": 12, "F": 20, "R": 3},
    "零售—服饰/鞋包": {"M": 20, "T": 25, "C": 15, "V": 20, "F": 15, "R": 5},
    "零售—母婴/童品": {"M": 28, "T": 20, "C": 15, "V": 15, "F": 17, "R": 5},
    "零售—烟酒/特产": {"M": 25, "T": 20, "C": 18, "V": 18, "F": 14, "R": 5},
    "服务—教培/托育": {"M": 30, "T": 15, "C": 15, "V": 18, "F": 17, "R": 5},
    "服务—美容美发/美甲": {"M": 25, "T": 20, "C": 18, "V": 18, "F": 15, "R": 4},
    "服务—健身/瑜伽": {"M": 25, "T": 18, "C": 15, "V": 20, "F": 17, "R": 5},
    "服务—汽修/洗车": {"M": 25, "T": 15, "C": 18, "V": 22, "F": 15, "R": 5},
    "服务—宠物": {"M": 28, "T": 18, "C": 15, "V": 18, "F": 16, "R": 5},
    "目的地型": {"M": 30, "T": 12, "C": 18, "V": 22, "F": 13, "R": 5},
}

INDICATORS = {
    "M": [("M1", "商圈类型匹配", "5=与业态高度契合；1=相悖"),
          ("M2", "目标客群密度", "5=步行15分钟客群充足；1=稀薄"),
          ("M3", "消费力匹配", "5=匹配定价带；1=明显低于定位"),
          ("M4", "客群画像契合", "5=画像一致；1=明显错位")],
    "T": [("T1", "门前日有效客流", "5=远高于保本客流；1=低于保本客流"),
          ("T2", "时段分布匹配", "5=高峰与营业时段吻合；1=错开"),
          ("T3", "动线与顺路度", "5=经门口且愿停留；1=匆匆路过"),
          ("T4", "进店转化潜力", "5=高于同业均值；1=门面不利")],
    "C": [("C1", "直接竞品密度", "5=500m内稀少；1=高度扎堆"),
          ("C2", "竞品经营状况", "5=对手普遍不旺；1=龙头强势"),
          ("C3", "商圈饱和度", "5=供需宽松；1=严重过剩"),
          ("C4", "差异化空间", "5=有明显空白；1=无余地")],
    "V": [("V1", "门头可见度", "5=展示面宽无遮挡；1=被遮挡/深巷"),
          ("V2", "交通可达性", "5=近地铁公交；1=交通不便"),
          ("V3", "停车便利性", "5=车位充足；1=无法停车"),
          ("V4", "动线便利性", "5=主通道双向可达；1=单向/隔离阻隔")],
    "F": [("F1", "租售比", "5=≤10%；1=≥25%"),
          ("F2", "押付与递增", "5=押一付三递增温和；1=押三付六高递增"),
          ("F3", "一次性投入", "5=费用低；1=畸高"),
          ("F4", "回本周期", "5=≤12个月；1=≥36个月"),
          ("F5", "保本可行性", "5=保本客流远低；1=高于门前客流")],
    "R": [("R1", "产权与证照", "5=清晰可办证；1=纠纷/无法办证"),
          ("R2", "租期与稳定性", "5=租期≥3年稳定；1=短租随时收回"),
          ("R3", "政策与规划", "5=无改造迁移风险；1=已知拆迁"),
          ("R4", "退出成本", "5=易转租残值高；1=转租难")],
}

THIN = Side(style="thin", color="000000")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor="CCCCCC")
SUB_FILL = PatternFill("solid", fgColor="F2F2F2")
TOTAL_FILL = PatternFill("solid", fgColor="DDEBF7")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def build(business, sites, output):
    w = WEIGHTS.get(business)
    if w is None:
        print(f"未收录业态「{business}」，已自动使用「通用」权重。", file=sys.stderr)
        w = WEIGHTS["通用"]
    wb = Workbook()
    ws = wb.active
    ws.title = "评分表"

    n_site = len(sites)
    last_col = 5 + n_site  # A-E 元信息，F 起为铺位
    site_cols = [get_column_letter(6 + i) for i in range(n_site)]

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    c = ws.cell(1, 1, f"开店选址评估评分表（业态：{business}）")
    c.font = Font(bold=True, size=14)
    c.alignment = CENTER
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    c = ws.cell(2, 1, "评分口径：5=显著优于同业 · 4=良好 · 3=达标 · 2=偏弱 · 1=明显缺陷；"
                      "无法评价给 3 分并注明【待核】。任一红旗项命中即判不推荐。")
    c.font = Font(size=9, color="808080")
    c.alignment = LEFT

    headers = ["维度", "编号", "指标", "评分锚点", "权重%"] + sites
    for j, h in enumerate(headers, 1):
        cell = ws.cell(4, j, h)
        cell.font = Font(bold=True)
        cell.fill = HEAD_FILL
        cell.alignment = CENTER
        cell.border = BORDER

    r = 5
    dim_avg_cells = {}
    for dim, inds in INDICATORS.items():
        start = r
        for code, name, anchor in inds:
            ws.cell(r, 1, DIM_NAME[dim]).border = BORDER
            ws.cell(r, 2, code).border = BORDER
            ws.cell(r, 3, name).border = BORDER
            ws.cell(r, 4, anchor).border = BORDER
            ws.cell(r, 5, w[dim]).border = BORDER
            for col in site_cols:
                ws[f"{col}{r}"].border = BORDER
                ws[f"{col}{r}"].alignment = CENTER
            ws.cell(r, 1).alignment = CENTER
            ws.cell(r, 2).alignment = CENTER
            ws.cell(r, 3).alignment = LEFT
            ws.cell(r, 4).alignment = LEFT
            ws.cell(r, 5).alignment = CENTER
            r += 1
        end = r - 1
        ws.cell(r, 3, "维度均分")
        ws.cell(r, 3).font = Font(bold=True)
        ws.cell(r, 4, f"{DIM_NAME[dim]}（权重{w[dim]}%）")
        ws.cell(r, 4).font = Font(bold=True, size=9)
        for j in range(1, 6):
            ws.cell(r, j).fill = SUB_FILL
            ws.cell(r, j).border = BORDER
        ws.cell(r, 3).alignment = CENTER
        ws.cell(r, 4).alignment = LEFT
        for col in site_cols:
            ws[f"{col}{r}"] = f"=IF(COUNT({col}{start}:{col}{end})=0,\"\",ROUND(AVERAGE({col}{start}:{col}{end}),2))"
            ws[f"{col}{r}"].font = Font(bold=True)
            ws[f"{col}{r}"].fill = SUB_FILL
            ws[f"{col}{r}"].border = BORDER
            ws[f"{col}{r}"].alignment = CENTER
        dim_avg_cells[dim] = r
        r += 1

    # 加权总分行
    r += 1
    ws.cell(r, 3, "加权总分（百分制）")
    ws.cell(r, 3).font = Font(bold=True, size=12)
    total_row = r
    for col in site_cols:
        terms = "+".join(f"IF({col}{dim_avg_cells[d]}=\"\",0,{col}{dim_avg_cells[d]})*{w[d]}" for d in INDICATORS)
        ws[f"{col}{r}"] = f"=IF(SUM({col}{dim_avg_cells['M']}:{col}{dim_avg_cells['R']})=0,\"\",ROUND(({terms})/100*20,1))"
        ws[f"{col}{r}"].font = Font(bold=True, size=12, color="C00000")
        ws[f"{col}{r}"].fill = TOTAL_FILL
        ws[f"{col}{r}"].border = BORDER
        ws[f"{col}{r}"].alignment = CENTER
    ws.cell(r, 1, "结论门槛：≥85强烈推荐 / 70-84推荐 / 60-69谨慎 / <60不推荐").font = Font(size=9, italic=True)
    ws.cell(r, 1).alignment = LEFT

    widths = [16, 7, 16, 30, 8] + [12] * n_site
    for j, wd in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = wd

    # 说明页
    ws2 = wb.create_sheet("权重说明")
    ws2.append(["业态", "M", "T", "C", "V", "F", "R"])
    for j in range(1, 8):
        ws2.cell(1, j).font = Font(bold=True)
        ws2.cell(1, j).fill = HEAD_FILL
    for biz, ww in WEIGHTS.items():
        ws2.append([biz, ww["M"], ww["T"], ww["C"], ww["V"], ww["F"], ww["R"]])
    ws2.column_dimensions["A"].width = 24
    for col in "BCDEFG":
        ws2.column_dimensions[col].width = 6
    ws2.append([])
    ws2.append(["总分 = Σ(维度均分 × 权重) ÷ 100 × 20，满分 100"])
    ws2.append(["维度最低线：T 或 F 维度均分 < 2.5，总分降一档"])

    wb.save(output)
    print(f"已生成评分表：{output}")
    print(f"业态权重：{business} -> {w}")
    print(f"铺位列：{', '.join(sites)}")
    print(f"指标数：{sum(len(v) for v in INDICATORS.values())} 项，六维度")


def main():
    p = argparse.ArgumentParser(description="生成开店选址评估评分表（Excel）")
    p.add_argument("--business", default="通用", help="业态（默认：通用）")
    p.add_argument("--sites", default="铺位A", help="铺位名称，逗号分隔，如 '铺位A,铺位B'")
    p.add_argument("-o", "--output", default="选址评分表.xlsx", help="输出 xlsx 路径")
    args = p.parse_args()
    sites = [s.strip() for s in args.sites.split(",") if s.strip()] or ["铺位A"]
    build(args.business, sites, args.output)


if __name__ == "__main__":
    main()
