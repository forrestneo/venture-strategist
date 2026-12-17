#!/usr/bin/env python3
"""按计划开业日期倒推筹备任务时间线。

用法示例：
  python opening_timeline.py --date 2027-01-18 --type retail
  python opening_timeline.py --date 2027-01-18 --type catering
"""

import argparse
from datetime import datetime, timedelta

# (相对开业日天数, 阶段, 任务, 优先级, 适用业态 all/retail/catering/service)
TASKS = [
    (-60, "立项定位", "明确目标客群、品类与价格带，写出一句话定位", "P0", "all"),
    (-55, "市场调研", "踩点 3-5 家竞品，记录价格、客流、促销与营业时间", "P0", "all"),
    (-50, "预算", "拆分租金、装修、设备、进货、证照、人力、营销与备用金", "P0", "all"),
    (-45, "选址", "按选址打分卡评估至少 3 个备选点位并制表对比", "P0", "all"),
    (-40, "选址", "核查产权用途、电力、上下水、排烟、消防等硬件条件", "P0", "all"),
    (-38, "租约", "谈判押付、免租期、递增条款、转让权与退租条件", "P0", "all"),
    (-35, "证照", "名称预先核准，启动营业执照办理", "P0", "all"),
    (-34, "租约", "签约并核对租约中的用途、装修归属与违约责任", "P0", "all"),
    (-30, "证照", "按业态申请行业许可（食品经营/卫生/教育等）", "P0", "all"),
    (-28, "证照", "消防设计备案或消防安全检查，确认场地合规", "P0", "all"),
    (-25, "装修", "出具平面图、动线图与设备点位图，确认电力负荷", "P0", "all"),
    (-22, "供应链", "筛选供应商，每类至少 2 家备选，比较账期与退换货", "P1", "all"),
    (-20, "装修", "施工进场，隐蔽工程拍照留档", "P1", "all"),
    (-18, "设备", "按点位图采购设备，确认尺寸与水电要求一致", "P0", "all"),
    (-15, "供应链", "首批进货下单，按引流/主力/利润款结构配货", "P0", "all"),
    (-15, "人员", "启动招聘，明确岗位要求与薪酬结构", "P1", "all"),
    (-12, "系统", "收银系统安装调试，测试支付、小票、会员与库存模块", "P0", "all"),
    (-10, "装修", "施工验收，对照验收单逐项核对", "P0", "all"),
    (-10, "陈列", "制定陈列标准照，明确黄金位与关联陈列", "P1", "all"),
    (-8, "人员", "员工到岗，开展服务话术、收银流程与客诉处理培训", "P0", "all"),
    (-7, "营销", "预热启动：围挡/海报/社群倒计时，异业渠道对接", "P1", "all"),
    (-5, "供应链", "到货验收、效期登记、上架定位，建立商品档案", "P0", "all"),
    (-3, "营销", "开业物料到位：活动规则公示、赠品库存、价签核对", "P0", "all"),
    (-3, "运营", "编写门店 SOP 手册，明确开闭店清单与交接要求", "P1", "all"),
    (-2, "证照", "核对全部证照与公示要求，补齐遗漏", "P0", "all"),
    (-7, "试营业", "试营业 3-7 天，每天记录问题清单并当天复盘", "P0", "all"),
    (0, "开业", "正式开业：高峰排班、店长现场统筹、数据基线记录", "P0", "all"),
    (7, "复盘", "开业首周复盘：客流-转化-客单-复购四层拆解", "P1", "all"),
]

TYPE_LABELS = {"retail": "零售", "catering": "餐饮", "service": "服务业", "all": "通用"}


def main():
    parser = argparse.ArgumentParser(description="按开业日期倒推门店筹备倒计时计划")
    parser.add_argument("--date", required=True, help="计划开业日期，格式 YYYY-MM-DD")
    parser.add_argument("--type", choices=["all", "retail", "catering", "service"], default="all", help="业态，默认 all")
    args = parser.parse_args()

    try:
        open_date = datetime.strptime(args.date, "%Y-%m-%d").date()
    except ValueError:
        parser.error("--date 必须为 YYYY-MM-DD 格式")

    rows = []
    for offset, phase, task, priority, types in TASKS:
        if types != "all" and args.type not in types.split("|"):
            continue
        task_date = open_date + timedelta(days=offset)
        countdown = f"T{offset:+d}" if offset != 0 else "T0 开业日"
        rows.append((offset, countdown, task_date.isoformat(), phase, task, priority))

    rows.sort(key=lambda r: r[0])

    print(f"## 开店筹备倒计时计划（{TYPE_LABELS[args.type]} · 开业日 {args.date}）\n")
    print("| 倒计时 | 日期 | 阶段 | 关键任务 | 优先级 |")
    print("|---|---|---|---|---|")
    for _, countdown, date_str, phase, task, priority in rows:
        print(f"| {countdown} | {date_str} | {phase} | {task} | {priority} |")

    print("\n> 时间线为通用节奏，证照办理时限、装修周期因地方与场地差异较大，实际以主管部门要求和施工排期为准。")
    print("> P0 必做 / P1 重要 / P2 优化；每阶段完成后对照交付物确认再进入下一阶段。")


if __name__ == "__main__":
    main()
