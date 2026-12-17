#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI商业模式设计师 - 商业模式画布生成器
输入创业想法，输出结构化商业画布JSON

使用方法：
    python 商业模式画布生成器.py "AI写作助手" "中小企业" "提升写作效率"

作者：柒匹狼
版本：1.0.1
"""

import json
import sys
import re
from typing import Dict, List, Optional

def validate_input(idea: str, market: str, problem: str) -> bool:
    """验证输入参数"""
    if not idea or len(idea.strip()) < 2:
        print("❌ 想法不能为空或少于2个字符")
        return False
    if not market:
        print("⚠️ 目标市场未提供，将使用通用描述")
    if not problem:
        print("⚠️ 解决的问题未提供，将基于想法推断")
    return True

def infer_value_proposition(idea: str, problem: str) -> List[str]:
    """基于想法和问题推断价值主张"""
    vps = []
    
    # 基于关键词推断
    keywords_map = {
        "AI": ["智能化", "自动化", "效率提升"],
        "写作": ["快速产出", "质量稳定", "灵感激发"],
        "中小": ["性价比", "易上手", "专业支持"],
        "效率": ["节省时间", "降低成本", "简化流程"],
        "管理": ["流程优化", "数据驱动", "决策支持"],
        "销售": ["业绩提升", "客户洞察", "转化优化"],
    }
    
    combined = (idea + problem).lower()
    for key, values in keywords_map.items():
        if key.lower() in combined:
            vps.extend(values)
    
    # 去重并返回前4个
    vps = list(dict.fromkeys(vps))[:4]
    if not vps:
        vps = ["提升效率", "降低成本", "改善体验", "创造价值"]
    
    return vps

def infer_customer_segments(idea: str, market: str) -> List[str]:
    """推断客户细分"""
    segments = []
    
    # 基于市场推断
    if "中小" in market or "SMB" in market:
        segments.append("中小企业主（1-100人）")
    if "个人" in market or "C端" in market:
        segments.append("个人用户/消费者")
    if "企业" in market or "B端" in market:
        segments.append("中大型企业")
    
    # 基于想法补充
    if not segments:
        segments.append("目标用户群")
    
    return segments

def infer_channels(idea: str, market: str) -> List[str]:
    """推断渠道"""
    channels = []
    
    if "中小" in market or "B端" in market:
        channels.extend([
            "官网/落地页",
            "LinkedIn/行业社群",
            "线下活动/行业展会",
            "客户推荐/案例分享"
        ])
    else:
        channels.extend([
            "社交媒体（小红书/抖音/微博）",
            "内容营销（博客/视频）",
            "应用商店（ASO优化）",
            "口碑推荐"
        ])
    
    return channels

def infer_revenue_streams(idea: str) -> List[Dict]:
    """推断收入流"""
    revenues = []
    
    # SaaS订阅模式
    revenues.extend([
        {"name": "基础版订阅", "type": "subscription", "price": "¥99-199/月"},
        {"name": "专业版订阅", "type": "subscription", "price": "¥299-499/月"},
        {"name": "企业版定制", "type": "subscription", "price": "¥999+/月"}
    ])
    
    # 按需付费
    revenues.append({"name": "按量付费", "type": "pay_per_use", "price": "¥0.5-2/次"})
    
    return revenues

def infer_cost_structure(idea: str, market: str) -> Dict:
    """推断成本结构"""
    costs = {}
    
    # 技术开发成本
    costs["技术开发"] = "¥5,000-20,000/月"
    
    # 获客成本
    if "中小" in market or "B端" in market:
        costs["销售获客"] = "¥200-500/线索"
    else:
        costs["营销获客"] = "¥20-50/用户"
    
    # 运营成本
    costs["运营维护"] = "¥2,000-5,000/月"
    
    # 其他
    costs["服务器/云服务"] = "¥1,000-3,000/月"
    costs["客户支持"] = "¥3,000-8,000/月"
    
    return costs

def calculate_unit_economics(revenues: List[Dict], channels: List[str]) -> Dict:
    """计算单位经济模型"""
    # 估算ARPU
    arpu = 200  # 默认年ARPU
    
    # CAC估算
    if "企业" in str(channels):
        cac = 500
    elif "B端" in str(channels):
        cac = 200
    else:
        cac = 50
    
    # LTV估算（假设3年生命周期）
    ltv = arpu * 3
    
    return {
        "ARPU": arpu,
        "ARPU_unit": "¥/年",
        "CAC": cac,
        "CAC_unit": "¥",
        "LTV": ltv,
        "LTV_unit": "¥",
        "LTV_CAC_ratio": round(ltv / cac, 1),
        "CAC_payback_months": round(cac / (arpu / 12), 1)
    }

def generate_canvas(idea: str, market: str = "", problem: str = "", solution: str = "") -> Dict:
    """
    生成商业模式画布
    
    Args:
        idea: 创业想法
        market: 目标市场
        problem: 解决的问题
        solution: 解决方案
        
    Returns:
        商业画布JSON
    """
    # 清理输入
    idea = idea.strip()
    market = market.strip() if market else "待定义"
    problem = problem.strip() if problem else ""
    solution = solution.strip() if solution else ""
    
    # 推断各项
    value_propositions = infer_value_proposition(idea, problem)
    customer_segments = infer_customer_segments(idea, market)
    channels = infer_channels(idea, market)
    revenue_streams = infer_revenue_streams(idea)
    cost_structure = infer_cost_structure(idea, market)
    unit_economics = calculate_unit_economics(revenue_streams, channels)
    
    # 构建完整画布
    canvas = {
        "meta": {
            "idea": idea,
            "market": market,
            "problem": problem,
            "solution": solution,
            "version": "1.0.1",
            "generated_by": "AI商业模式设计师"
        },
        "canvas": {
            "value_propositions": {
                "title": "价值主张",
                "items": value_propositions,
                "description": f"帮用户解决{problem if problem else '核心痛点'}的问题"
            },
            "customer_segments": {
                "title": "客户细分",
                "items": customer_segments,
                "description": f"面向{market}用户提供服务"
            },
            "channels": {
                "title": "渠道",
                "items": channels[:4],
                "description": "触达客户的路径"
            },
            "customer_relationships": {
                "title": "客户关系",
                "items": [
                    "在线客服支持",
                    "帮助文档/FAQ",
                    "社区互动",
                    "定期功能更新通知"
                ],
                "description": "建立和维护客户关系的方式"
            },
            "revenue_streams": {
                "title": "收入流",
                "items": revenue_streams,
                "description": "从客户获取收入的方式"
            },
            "key_resources": {
                "title": "关键资源",
                "items": [
                    "核心技术/产品",
                    "用户数据",
                    "品牌影响力",
                    "运营团队"
                ],
                "description": "商业模式运行所需的核心资产"
            },
            "key_activities": {
                "title": "关键活动",
                "items": [
                    "产品研发迭代",
                    "用户获取激活",
                    "客户服务运营",
                    "商业化变现"
                ],
                "description": "商业模式执行的核心工作"
            },
            "key_partnerships": {
                "title": "关键合作伙伴",
                "items": [
                    "云服务提供商",
                    "支付渠道商",
                    "推广渠道",
                    "行业生态伙伴"
                ],
                "description": "帮助商业模式成功的合作伙伴"
            },
            "cost_structure": {
                "title": "成本结构",
                "items": cost_structure,
                "description": "商业模式运行的主要成本"
            }
        },
        "unit_economics": unit_economics,
        "health_check": {
            "LTV_CAC_ratio": {
                "value": unit_economics["LTV_CAC_ratio"],
                "standard": 3,
                "status": "✅ 健康" if unit_economics["LTV_CAC_ratio"] >= 3 else "⚠️ 需优化"
            },
            "TAM": {
                "value": "待评估",
                "standard": ">10亿",
                "status": "⚠️ 需验证"
            }
        }
    }
    
    return canvas

def print_canvas_summary(canvas: Dict):
    """打印画布摘要"""
    print("\n" + "="*60)
    print("📋 商业模式画布摘要")
    print("="*60)
    print(f"\n💡 想法：{canvas['meta']['idea']}")
    print(f"🎯 市场：{canvas['meta']['market']}")
    
    print("\n【价值主张】")
    for i, vp in enumerate(canvas['canvas']['value_propositions']['items'], 1):
        print(f"  {i}. {vp}")
    
    print("\n【客户细分】")
    for i, seg in enumerate(canvas['canvas']['customer_segments']['items'], 1):
        print(f"  {i}. {seg}")
    
    print("\n【收入流】")
    for rev in canvas['canvas']['revenue_streams']['items']:
        print(f"  • {rev['name']}: {rev['price']}")
    
    print("\n【单位经济】")
    ue = canvas['unit_economics']
    print(f"  • ARPU: {ue['ARPU']}{ue['ARPU_unit']}")
    print(f"  • CAC: {ue['CAC']}{ue['CAC_unit']}")
    print(f"  • LTV: {ue['LTV']}{ue['LTV_unit']}")
    print(f"  • LTV/CAC: {ue['LTV_CAC_ratio']} ({canvas['health_check']['LTV_CAC_ratio']['status']})")
    print(f"  • CAC回收期: {ue['CAC_payback_months']}月")
    
    print("\n" + "="*60)

def main():
    """主函数"""
    print("🚀 AI商业模式设计师 - 画布生成器 v1.0.1")
    print("-" * 50)
    
    # 解析命令行参数
    args = sys.argv[1:]
    
    if len(args) < 1:
        print("\n📖 使用方法：")
        print("  python 商业模式画布生成器.py <想法> [市场] [问题]")
        print("\n📝 示例：")
        print('  python 商业模式画布生成器.py "AI写作助手" "中小企业" "提升写作效率"')
        print("\n💡 或者在Python中调用：")
        print("  from 商业模式画布生成器 import generate_canvas")
        print('  canvas = generate_canvas("AI写作助手", "中小企业", "提升写作效率")')
        print("  print(canvas)")
        sys.exit(0)
    
    idea = args[0]
    market = args[1] if len(args) > 1 else ""
    problem = args[2] if len(args) > 2 else ""
    
    # 验证输入
    if not validate_input(idea, market, problem):
        sys.exit(1)
    
    # 生成画布
    canvas = generate_canvas(idea, market, problem)
    
    # 打印摘要
    print_canvas_summary(canvas)
    
    # 保存JSON
    output_file = "商业画布_" + re.sub(r'[^\w\s]', '', idea)[:10] + ".json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(canvas, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 完整JSON已保存至: {output_file}")
    print("📄 如需完整内容，请读取该JSON文件")
    
    return canvas

if __name__ == "__main__":
    main()