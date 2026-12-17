#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
calculate_subsidies.py — 8 城政策叠加计算器（v1.6）

输入：用户档案（行业/城市意向/学历/户籍/资金/团队等）
输出：可申请政策清单 + 总额估算 + 申请顺序

使用：
  python scripts/calculate_subsidies.py \
    --industry ai \
    --city beijing \
    --education master \
    --funding self \
    --team-size 1 \
    --has-patent \
    --has-award
"""

import sys
import argparse
from typing import List, Dict, Optional


# ============================================================
# 8 城政策数据
# ============================================================
CITY_POLICIES = {
    "sh": {
        "name": "上海徐汇",
        "policies": [
            {
                "name": "高校毕业生首次创业补贴",
                "max_amount": 10000,
                "amount_text": "约 1 万（上海户籍 +35 岁以下 2.4 万叠加）",
                "conditions": ["education in [bachelor, master, phd, fresh_grad, 5y_grad]", "team_size == 1"],
                "priority": 1,
                "apply_path": "上海市人社局 / 各区就业促进中心",
                "time": "3-6 个月",
            },
            {
                "name": "青年就业创业专项",
                "max_amount": 24000,
                "amount_text": "2.4 万（上海户籍 + 35 岁以下）",
                "conditions": ["hukou_city == 'shanghai'", "age <= 35"],
                "priority": 1,
                "apply_path": "上海市人社局",
                "time": "3-6 个月",
            },
            {
                "name": "雏鹰计划",
                "max_amount": 500000,
                "amount_text": "50 万免息贷款",
                "conditions": ["industry in [ai, biomed, hardware]", "成立 5 年内", "上海注册"],
                "priority": 2,
                "apply_path": "上海市科创服务中心",
                "time": "3-4 个月",
            },
            {
                "name": "创业担保贷款",
                "max_amount": 4000000,
                "amount_text": "30-400 万贴息",
                "conditions": ["age 18-45", "上海注册"],
                "priority": 2,
                "apply_path": "上海市人社局 / 合作银行",
                "time": "1-2 个月",
            },
        ],
    },
    "bj": {
        "name": "北京海淀",
        "policies": [
            {
                "name": "OPC 创业启动资金",
                "max_amount": 100000,
                "amount_text": "10 万（科技人才）",
                "conditions": ["industry == 'ai'", "海淀方向匹配"],
                "priority": 1,
                "apply_path": "海淀科委 / 中关村科学城管委会",
                "time": "1-2 个月",
            },
            {
                "name": "创赛项目支持（顶级赛事）",
                "max_amount": 500000,
                "amount_text": "最高 50 万（创赛获奖）",
                "conditions": ["has_award == True"],
                "priority": 1,
                "apply_path": "海淀科委",
                "time": "1-2 个月",
            },
            {
                "name": "模型券补贴",
                "max_amount": 2000000,
                "amount_text": "最高 200 万/年（按 50% 比例）",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "中关村科学城管委会",
                "time": "每月申报",
            },
            {
                "name": "人才安居补贴",
                "max_amount": 48000,
                "amount_text": "2000 元/月 × 2 年",
                "conditions": ["age <= 40"],
                "priority": 1,
                "apply_path": "海淀区房管局",
                "time": "1-2 个月",
            },
            {
                "name": "专项贷款",
                "max_amount": 10000000,
                "amount_text": "最高 1000 万（1.5% 利息补助）",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "海淀区财金协同平台",
                "time": "1-3 个月",
            },
            {
                "name": "商业化突破奖励",
                "max_amount": 100000,
                "amount_text": "首订单 2 万 + 累计 100 万订单 10 万 + 首轮融资 10 万",
                "conditions": ["has_customers == True"],
                "priority": 3,
                "apply_path": "海淀科委",
                "time": "达成后申报",
            },
        ],
    },
    "sz": {
        "name": "深圳南山",
        "policies": [
            {
                "name": "高校毕业生一次性创业补贴",
                "max_amount": 10000,
                "amount_text": "1 万",
                "conditions": ["education in [bachelor, master, phd, fresh_grad, 5y_grad]"],
                "priority": 1,
                "apply_path": "深圳市人社局",
                "time": "3-6 个月",
            },
            {
                "name": "深i企 享政策",
                "max_amount": 500000,
                "amount_text": "依项目",
                "conditions": ["industry in [ai, hardware]"],
                "priority": 2,
                "apply_path": "深i企 享政策板块",
                "time": "1-3 个月",
            },
            {
                "name": "青年人才驿站",
                "max_amount": 50000,
                "amount_text": "1 年免费住宿",
                "conditions": ["age <= 35", "is_returned_overseas == False"],
                "priority": 1,
                "apply_path": "深圳市人社局",
                "time": "1-2 个月",
            },
        ],
    },
    "hz": {
        "name": "杭州",
        "policies": [
            {
                "name": "工位注册 + 全程网办",
                "max_amount": 0,
                "amount_text": "0 元工位费（园区）",
                "conditions": ["team_size == 1"],
                "priority": 1,
                "apply_path": "浙里办",
                "time": "半天",
            },
            {
                "name": "算力券",
                "max_amount": 10000000,
                "amount_text": "最高 1000 万/年",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "杭州市科技局",
                "time": "每月申报",
            },
            {
                "name": "语料券",
                "max_amount": 2000000,
                "amount_text": "最高 200 万",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "杭州市科技局",
                "time": "每季申报",
            },
            {
                "name": "数据知识产权三证齐发",
                "max_amount": 0,
                "amount_text": "30 天出证",
                "conditions": ["has_patent == True"],
                "priority": 2,
                "apply_path": "浙江省数据知识产权登记中心",
                "time": "30 天",
            },
            {
                "name": "沙盒监管",
                "max_amount": 0,
                "amount_text": "1-3 年观察期",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "杭州市市场监督管理局",
                "time": "1-2 个月",
            },
            {
                "name": "信用贷款",
                "max_amount": 1000000,
                "amount_text": "依信用",
                "conditions": ["funding != 'none'"],
                "priority": 3,
                "apply_path": "合作银行（基于信用账户）",
                "time": "1-2 个月",
            },
        ],
    },
    "suzhou": {
        "name": "苏州工业园",
        "policies": [
            {
                "name": "工位注册 + 厂房",
                "max_amount": 0,
                "amount_text": "0 元工位费（园区）",
                "conditions": ["industry in [biomed, hardware]"],
                "priority": 1,
                "apply_path": "苏州工业园区一站式服务中心",
                "time": "1-2 周",
            },
            {
                "name": "园区补贴",
                "max_amount": 200000,
                "amount_text": "5-20 万（项目）",
                "conditions": ["industry in [biomed, hardware, ai]"],
                "priority": 2,
                "apply_path": "苏州工业园区",
                "time": "1-3 个月",
            },
        ],
    },
    "hf": {
        "name": "合肥（科大讯飞系）",
        "policies": [
            {
                "name": "高新区资金扶持",
                "max_amount": 10000000,
                "amount_text": "最高 1000 万",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "合肥高新区管委会",
                "time": "1-3 个月",
            },
            {
                "name": "免费算力 + Token",
                "max_amount": 0,
                "amount_text": "2 亿免费 Token + 1 个月免费算力",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "模立方 OPC 社区",
                "time": "入驻即得",
            },
            {
                "name": "算力/语料/模型三类要素券",
                "max_amount": 500000,
                "amount_text": "依券面",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "合肥高新区",
                "time": "每季申报",
            },
            {
                "name": "人才安居补贴",
                "max_amount": 200000,
                "amount_text": "5-20 万（阶梯）",
                "conditions": ["education in [master, phd]"],
                "priority": 1,
                "apply_path": "合肥市人社局",
                "time": "1-2 个月",
            },
            {
                "name": "AI 模立贷",
                "max_amount": 5000000,
                "amount_text": "最高 500 万",
                "conditions": ["industry == 'ai'", "funding != 'none'"],
                "priority": 2,
                "apply_path": "合作银行",
                "time": "1-3 个月",
            },
        ],
    },
    "wh": {
        "name": "武汉（光谷 AI）",
        "policies": [
            {
                "name": "算力服务券",
                "max_amount": 600000,
                "amount_text": "20 万/年 × 3 年",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "武汉市数据局 / 经信局",
                "time": "每季申报",
            },
            {
                "name": "免费算力",
                "max_amount": 0,
                "amount_text": "2000 卡时/年",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "OPC 生态社区",
                "time": "入驻即得",
            },
            {
                "name": "数据产品研发补助",
                "max_amount": 2000000,
                "amount_text": "最高 200 万",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "武汉市数据局",
                "time": "每季申报",
            },
            {
                "name": "模型券（自研）",
                "max_amount": 5000000,
                "amount_text": "研发成本 30% × 500 万",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "武汉市经信局",
                "time": "每季申报",
            },
            {
                "name": "模型券（采购）",
                "max_amount": 1000000,
                "amount_text": "采购费 50% × 100 万",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "武汉市经信局",
                "time": "每季申报",
            },
            {
                "name": "武汉英才计划",
                "max_amount": 1000000,
                "amount_text": "100 万（战略科技人才）",
                "conditions": ["education == 'phd'", "industry == 'ai'"],
                "priority": 1,
                "apply_path": "武汉市人才工作局",
                "time": "1-3 个月",
            },
            {
                "name": "OPC 创业资助",
                "max_amount": 1000000,
                "amount_text": "最高 100 万",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "武汉市人才工作局",
                "time": "1-3 个月",
            },
            {
                "name": "购房补贴",
                "max_amount": 100000,
                "amount_text": "10 万（每平米 1000）",
                "conditions": ["age <= 40", "education in [master, phd]"],
                "priority": 1,
                "apply_path": "商品房所在区",
                "time": "购房后",
            },
            {
                "name": "算力贷",
                "max_amount": 10000000,
                "amount_text": "1000 万（80% 风险补偿）",
                "conditions": ["industry == 'ai'", "funding != 'none'"],
                "priority": 2,
                "apply_path": "合作银行",
                "time": "1-3 个月",
            },
            {
                "name": "创业担保贷款（个人）",
                "max_amount": 300000,
                "amount_text": "30 万 × 3 年",
                "conditions": ["age 18-45"],
                "priority": 2,
                "apply_path": "武汉市人社局",
                "time": "1-2 个月",
            },
            {
                "name": "创业担保贷款（OPC）",
                "max_amount": 5000000,
                "amount_text": "500 万 × 2 年",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "武汉市人社局",
                "time": "1-2 个月",
            },
        ],
    },
    "cd": {
        "name": "成都（天府软件园）",
        "policies": [
            {
                "name": "工位注册 + 一年免费孵化",
                "max_amount": 0,
                "amount_text": "0 元工位费（一年）",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "天府软件π立方 / 诸葛空间",
                "time": "入驻即得",
            },
            {
                "name": "算力券",
                "max_amount": 5000000,
                "amount_text": "60% × 500 万/年",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "成都市经信局新经济委",
                "time": "每季申报",
            },
            {
                "name": "模型券",
                "max_amount": 1000000,
                "amount_text": "30% × 100 万",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "成都市经信局新经济委",
                "time": "每季申报",
            },
            {
                "name": "揭榜挂帅",
                "max_amount": 10000000,
                "amount_text": "15% × 1000 万",
                "conditions": ["industry == 'ai'"],
                "priority": 2,
                "apply_path": "成都市科技局",
                "time": "项目制",
            },
            {
                "name": "智能体产品奖励",
                "max_amount": 2000000,
                "amount_text": "最高 200 万",
                "conditions": ["has_patent == True", "industry == 'ai'"],
                "priority": 2,
                "apply_path": "成都市经信局新经济委",
                "time": "每季申报",
            },
            {
                "name": "爆款奖励",
                "max_amount": 1000000,
                "amount_text": "20% × 100 万",
                "conditions": ["has_customers == True"],
                "priority": 2,
                "apply_path": "成都市经信局新经济委",
                "time": "达成后申报",
            },
            {
                "name": "场景示范",
                "max_amount": 1000000,
                "amount_text": "30% × 100 万",
                "conditions": ["has_customers == True", "industry == 'ai'"],
                "priority": 2,
                "apply_path": "成都市经信局新经济委",
                "time": "每年 1 次",
            },
            {
                "name": "启动资金",
                "max_amount": 1000000,
                "amount_text": "投资额 10% × 100 万",
                "conditions": ["funding in [angel, vc]"],
                "priority": 2,
                "apply_path": "成都市经信局新经济委",
                "time": "投资后",
            },
            {
                "name": "贷款贴息",
                "max_amount": 200000,
                "amount_text": "LPR 30% × 20 万",
                "conditions": ["funding != 'none'"],
                "priority": 3,
                "apply_path": "合作银行",
                "time": "1-2 个月",
            },
            {
                "name": "成果转化（高校系）",
                "max_amount": 3000000,
                "amount_text": "单项目 50 万 × 总额 300 万",
                "conditions": ["education in [master, phd]"],
                "priority": 2,
                "apply_path": "成都市科技局",
                "time": "项目制",
            },
            {
                "name": "成都工匠奖励",
                "max_amount": 20000,
                "amount_text": "2 万",
                "conditions": ["education in [master, phd]"],
                "priority": 1,
                "apply_path": "成都市总工会",
                "time": "1-2 个月",
            },
            {
                "name": "F 类人才认定",
                "max_amount": 0,
                "amount_text": "免审认定",
                "conditions": ["industry == 'ai'"],
                "priority": 1,
                "apply_path": "成都市人才办",
                "time": "1 个月",
            },
        ],
    },
}


# ============================================================
# 城市意向 → 默认城市
# ============================================================
CITY_PREFERENCE_MAP = {
    "beijing": "bj",
    "北京": "bj",
    "shanghai": "sh",
    "上海": "sh",
    "shenzhen": "sz",
    "深圳": "sz",
    "hangzhou": "hz",
    "杭州": "hz",
    "suzhou": "suzhou",
    "苏州": "suzhou",
    "hefei": "hf",
    "合肥": "hf",
    "wuhan": "wh",
    "武汉": "wh",
    "chengdu": "cd",
    "成都": "cd",
    "any": None,  # 全部评估
    "随便": None,
    "all": None,
}


# ============================================================
# 评估
# ============================================================
def check_conditions(conditions: List[str], profile: Dict) -> bool:
    """检查用户档案是否满足所有条件"""
    for cond in conditions:
        cond = cond.strip()
        if not cond:
            continue

        if cond.startswith("industry"):
            # industry == 'ai' / industry in [...]
            if "in [" in cond:
                values = cond.split("in [")[1].rstrip("]").replace("'", "").replace('"', "").split(",")
                values = [v.strip() for v in values]
                if profile.get("industry") not in values:
                    return False
            elif "==" in cond:
                value = cond.split("==")[1].strip().strip("'\"")
                if profile.get("industry") != value:
                    return False

        elif cond.startswith("education"):
            if "in [" in cond:
                values = cond.split("in [")[1].rstrip("]").replace("'", "").replace('"', "").split(",")
                values = [v.strip() for v in values]
                if profile.get("education") not in values:
                    return False
            elif "==" in cond:
                value = cond.split("==")[1].strip().strip("'\"")
                if profile.get("education") != value:
                    return False

        elif cond.startswith("hukou_city"):
            if "==" in cond:
                value = cond.split("==")[1].strip().strip("'\"")
                if profile.get("hukou_city") != value:
                    return False

        elif cond.startswith("age"):
            if "<=" in cond:
                limit = int(cond.split("<=")[1].strip())
                if profile.get("age", 99) > limit:
                    return False
            elif ">=" in cond:
                limit = int(cond.split(">=")[1].strip())
                if profile.get("age", 0) < limit:
                    return False

        elif cond.startswith("team_size"):
            if "==" in cond:
                value = int(cond.split("==")[1].strip())
                if profile.get("team_size") != value:
                    return False

        elif cond.startswith("is_returned_overseas"):
            if "==" in cond:
                value = cond.split("==")[1].strip() == "True"
                if profile.get("is_returned_overseas", False) != value:
                    return False

        elif cond.startswith("is_veteran"):
            if "==" in cond:
                value = cond.split("==")[1].strip() == "True"
                if profile.get("is_veteran", False) != value:
                    return False

        elif cond.startswith("has_patent"):
            if "==" in cond:
                value = cond.split("==")[1].strip() == "True"
                if profile.get("has_patent", False) != value:
                    return False

        elif cond.startswith("has_award"):
            if "==" in cond:
                value = cond.split("==")[1].strip() == "True"
                if profile.get("has_award", False) != value:
                    return False

        elif cond.startswith("has_customers"):
            if "==" in cond:
                value = cond.split("==")[1].strip() == "True"
                if profile.get("has_customers", False) != value:
                    return False

        elif cond.startswith("funding"):
            if "in [" in cond:
                values = cond.split("in [")[1].rstrip("]").replace("'", "").replace('"', "").split(",")
                values = [v.strip() for v in values]
                if profile.get("funding") not in values:
                    return False
            elif "!=" in cond:
                value = cond.split("!=")[1].strip().strip("'\"")
                if profile.get("funding") == value:
                    return False

    return True


def evaluate_city(city_code: str, profile: Dict) -> Dict:
    """评估一个城市的适用政策"""
    if city_code not in CITY_POLICIES:
        return None

    city_data = CITY_POLICIES[city_code]
    applicable = []

    for policy in city_data["policies"]:
        if check_conditions(policy["conditions"], profile):
            applicable.append(policy)

    return {
        "city_code": city_code,
        "city_name": city_data["name"],
        "applicable": applicable,
        "total_max": sum(p["max_amount"] for p in applicable),
    }


def print_evaluation(profile: Dict, results: List[Dict]):
    """打印评估结果"""
    print("=" * 80)
    print("【你的档案】")
    for k, v in profile.items():
        if isinstance(v, bool):
            print(f"  {k}: {'是' if v else '否'}")
        else:
            print(f"  {k}: {v}")
    print()

    print("=" * 80)
    print("【8 城政策叠加计算结果】")
    print()

    # 按总额排序
    results = sorted(results, key=lambda x: x["total_max"], reverse=True)

    for i, r in enumerate(results, 1):
        print(f"#{i} {r['city_name']} ({r['city_code']})")
        print(f"   最高可叠加：¥{r['total_max']:,}")
        print(f"   适用政策数：{len(r['applicable'])} 项")
        print()

        # 按优先级排序
        sorted_policies = sorted(r["applicable"], key=lambda p: (p["priority"], -p["max_amount"]))

        for p in sorted_policies:
            amount_str = f"¥{p['max_amount']:,}" if p["max_amount"] > 0 else "非资金"
            print(f"   [{p['priority']}] {p['name']}")
            print(f"       金额：{amount_str} ({p['amount_text']})")
            print(f"       路径：{p['apply_path']}")
            print(f"       周期：{p['time']}")
            print()

    print("=" * 80)
    print("【推荐城市】")
    top = results[0]
    print(f"  ⭐ {top['city_name']}（最高可叠加 ¥{top['total_max']:,}）")
    print()
    print("  理由：")
    for p in sorted(top["applicable"], key=lambda p: (p["priority"], -p["max_amount"]))[:3]:
        print(f"    - {p['name']}（{p['amount_text']}）")
    print()

    print("=" * 80)
    print("【申请顺序（按优先级）】")
    all_policies = []
    for r in results[:3]:  # 只看 TOP 3 城市
        for p in r["applicable"]:
            all_policies.append({**p, "city": r["city_name"]})

    all_policies.sort(key=lambda p: (p["priority"], -p["max_amount"]))

    for i, p in enumerate(all_policies[:10], 1):
        amount_str = f"¥{p['max_amount']:,}" if p["max_amount"] > 0 else "非资金"
        print(f"  {i}. [{p['city']}] {p['name']} - {amount_str} ({p['time']})")
    print()


# ============================================================
# 主流程
# ============================================================
def main():
    parser = argparse.ArgumentParser(
        description="8 城政策叠加计算器（v1.6）",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--industry",
        choices=["ai", "biomed", "hardware", "ecommerce", "finance", "digital_creative", "other"],
        required=True,
        help="行业：ai/biomed/hardware/ecommerce/finance/digital_creative/other",
    )
    parser.add_argument(
        "--city",
        choices=list(CITY_PREFERENCE_MAP.keys()),
        default="any",
        help="城市意向：beijing/shanghai/.../any（评估全部）",
    )
    parser.add_argument(
        "--education",
        choices=["in_school", "fresh_grad", "5y_grad", "bachelor", "master", "phd"],
        default="master",
        help="学历：in_school/fresh_grad/5y_grad/bachelor/master/phd",
    )
    parser.add_argument(
        "--hukou-city",
        default="other",
        help="户籍城市：beijing/shanghai/.../other",
    )
    parser.add_argument(
        "--funding",
        choices=["none", "self", "angel", "vc"],
        default="self",
        help="资金：none/self/angel/vc",
    )
    parser.add_argument(
        "--team-size",
        type=int,
        default=1,
        help="团队人数（默认 1，即一人公司）",
    )
    parser.add_argument(
        "--age",
        type=int,
        default=28,
        help="年龄（默认 28）",
    )
    parser.add_argument(
        "--returned-overseas",
        action="store_true",
        help="是否海归",
    )
    parser.add_argument(
        "--veteran",
        action="store_true",
        help="是否退役军人",
    )
    parser.add_argument(
        "--has-patent",
        action="store_true",
        help="是否有专利/知识产权",
    )
    parser.add_argument(
        "--has-award",
        action="store_true",
        help="是否有创赛/赛事获奖",
    )
    parser.add_argument(
        "--has-customers",
        action="store_true",
        help="是否已有付费客户",
    )

    args = parser.parse_args()

    profile = {
        "industry": args.industry,
        "education": args.education,
        "hukou_city": args.hukou_city,
        "funding": args.funding,
        "team_size": args.team_size,
        "age": args.age,
        "is_returned_overseas": args.returned_overseas,
        "is_veteran": args.veteran,
        "has_patent": args.has_patent,
        "has_award": args.has_award,
        "has_customers": args.has_customers,
    }

    # 评估城市
    target_city = CITY_PREFERENCE_MAP.get(args.city)
    if target_city:
        results = [evaluate_city(target_city, profile)]
        # 也评估前 3 个高分城市
        for code in ["bj", "hz", "cd", "hf", "wh"]:
            if code != target_city:
                r = evaluate_city(code, profile)
                if r and r["total_max"] > 0:
                    results.append(r)
    else:
        # 评估全部 8 城
        results = []
        for code in ["bj", "sh", "sz", "hz", "suzhou", "hf", "wh", "cd"]:
            r = evaluate_city(code, profile)
            if r and r["total_max"] > 0:
                results.append(r)

    print_evaluation(profile, results)


if __name__ == "__main__":
    main()
