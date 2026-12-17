#!/usr/bin/env python3
"""
商业模式画布生成器 v2（v1.0.3 新增）

基于 v1.0.2 画布生成器的升级版，v1.0.3 优化点：
- 多维度推断（不仅是关键词，还考虑用户身份、痛点类型）
- 行业模板匹配（8+ 行业预设）
- 模式对比矩阵输出
- AI 成本结构测算
- 分行业 PMF 基线参考
- 失败案例预警（识别"死亡信号"）

用法：
    python 商业模式画布生成器_v2.py --idea "AI 写作助手" --industry "AI"
"""

import json
import argparse
from datetime import datetime
from typing import Dict, List, Tuple

# ============== 行业模板 ==============

INDUSTRY_TEMPLATES = {
    "AI": {
        "default_mode": "Freemium + Token",
        "common_pricing": "¥29-99/月",
        "key_resources": "算法 + 数据 + 算力",
        "key_partners": "模型厂商、云计算厂商",
        "main_cost": "推理成本（边际成本>0）",
        "pmf_baseline": {"sean_ellis": 35, "retention": "周>40%", "conversion": "3-8%"},
        "case_references": ["Jasper", "Notion AI", "Cursor", "Kimi"],
        "warning_signs": ["用 GPT-4 但定价 ¥29", "未做成本测算", "无滥用限流"]
    },
    "SaaS": {
        "default_mode": "按席位订阅",
        "common_pricing": "$10-50/人/月",
        "key_resources": "产品技术 + 客户成功",
        "key_partners": "云服务、支付",
        "main_cost": "研发 + 销售",
        "pmf_baseline": {"sean_ellis": 40, "retention": "月>95%", "conversion": "5-10%"},
        "case_references": ["Notion", "Slack", "Figma", "Linear"],
        "warning_signs": ["销售周期过长", "客单价过低", "客户成功投入不足"]
    },
    "电商": {
        "default_mode": "商品销售 + 增值服务",
        "common_pricing": "客单价 ¥100-500",
        "key_resources": "供应链 + 流量",
        "key_partners": "物流、支付",
        "main_cost": "商品成本 + 流量",
        "pmf_baseline": {"sean_ellis": 35, "retention": "季>30%", "conversion": "2-5%"},
        "case_references": ["SHEIN", "完美日记", "蕉下"],
        "warning_signs": ["退货率 > 30%", "获客成本 > 客单价 1/3", "库存周转 > 90 天"]
    },
    "本地生活": {
        "default_mode": "平台抽成",
        "common_pricing": "抽成 8-20%",
        "key_resources": "商户 + 用户 + 配送",
        "key_partners": "商户、配送",
        "main_cost": "配送 + 补贴",
        "pmf_baseline": {"sean_ellis": 30, "retention": "月>50%", "conversion": "30-50%"},
        "case_references": ["美团", "大众点评", "瑞幸"],
        "warning_signs": ["补贴依赖度高", "商户留存 < 80%", "配送成本 > 收入 30%"]
    },
    "教育": {
        "default_mode": "课程订阅 + 训练营",
        "common_pricing": "¥999-9999/年",
        "key_resources": "内容 + 老师 + 平台",
        "key_partners": "学校、出版社",
        "main_cost": "内容生产 + 老师",
        "pmf_baseline": {"sean_ellis": 35, "retention": "月>80%", "conversion": "5-15%"},
        "case_references": ["得到", "新东方", "Khan Academy"],
        "warning_signs": ["完课率 < 30%", "复购率 < 20%", "获客成本 > 客单价"]
    },
    "金融": {
        "default_mode": "交易抽成 + 订阅",
        "common_pricing": "抽成 0.1-1% + 订阅",
        "key_resources": "牌照 + 风控 + 资金",
        "key_partners": "银行、监管",
        "main_cost": "合规 + 风控",
        "pmf_baseline": {"sean_ellis": 30, "retention": "年>90%", "conversion": "5-10%"},
        "case_references": ["蚂蚁", "东方财富", "Robinhood"],
        "warning_signs": ["监管风险被低估", "风控投入不足", "牌照未拿到就启动"]
    },
    "医疗": {
        "default_mode": "订阅 + 监管合作",
        "common_pricing": "¥99-999/月",
        "key_resources": "医生 + 数据 + 监管",
        "key_partners": "医院、监管、保险公司",
        "main_cost": "医生薪酬 + 监管合规",
        "pmf_baseline": {"sean_ellis": 30, "retention": "月>70%", "conversion": "1-5%"},
        "case_references": ["平安好医生", "丁香医生", "微医"],
        "warning_signs": ["监管被低估", "AI 替代医生承诺", "变现路径不清晰"]
    },
    "硬件": {
        "default_mode": "硬件销售 + 订阅服务",
        "common_pricing": "硬件 ¥999-9999 + 订阅",
        "key_resources": "硬件 + 软件 + 供应链",
        "key_partners": "代工厂、芯片厂商",
        "main_cost": "物料 + 制造",
        "pmf_baseline": {"sean_ellis": 30, "retention": "月>85%", "conversion": "1-3%"},
        "case_references": ["小米", "大疆", "Peloton"],
        "warning_signs": ["库存积压", "硬件毛利 < 20%", "软件订阅转化 < 5%"]
    }
}


# ============== 死亡信号检测 ==============

DEATH_SIGNALS = {
    "财务": [
        ("估值倍数远高于同行", "商业模式不匹配"),
        ("持续亏损 > 18 个月", "用钱买时间太久了"),
        ("现金流为负", "卖得越多亏得越多"),
        ("LTV < CAC", "获客成本无法收回")
    ],
    "客户": [
        ("客户集中度 > 50%", "失去 1 个客户 = 失去公司"),
        ("客户续约率 < 70%", "产品没价值"),
        ("客户是'愿景'买单", "不是真需求")
    ],
    "团队": [
        ("创始人权力无法制衡", "Theranos/WeWork 风险"),
        ("核心技术未独立验证", "空中楼阁"),
        ("跨行业无老炮", "Watson Health 教训")
    ]
}


def detect_death_signals(idea: str, industry: str, mode: str) -> List[str]:
    """检测死亡信号"""
    signals = []
    idea_lower = idea.lower()
    
    # 财务信号
    if "颠覆" in idea or "革命" in idea or "取代" in idea:
        signals.append("⚠️ 用词'颠覆/革命/取代'：警惕估值泡沫（参考 WeWork）")
    
    if "AI 替代" in idea or "AI 取代" in idea or "AI 代替" in idea:
        signals.append("⚠️ 'AI 替代专家'叙事：高风险（参考 Watson Health / Babylon）")
    
    if "免费" in idea and "广告" not in idea:
        signals.append("⚠️ 免费模式 + 非广告变现：变现路径不清")
    
    # 行业信号
    if industry in ["医疗", "金融", "教育"] and "监管" not in idea:
        signals.append(f"⚠️ {industry}行业未提及监管：监管风险被低估（参考 Babylon）")
    
    # 模式信号
    if mode == "硬件" and "成本" not in idea:
        signals.append("⚠️ 硬件模式未提成本结构：硬件毛利 < 20% 是死亡线")
    
    return signals


# ============== 模式推荐 ==============

def recommend_mode(idea: str, industry: str, user_scale: str) -> Tuple[str, List[str]]:
    """根据输入推荐模式 + 候选模式"""
    idea_lower = idea.lower()
    
    # 行业默认模式
    if industry in INDUSTRY_TEMPLATES:
        primary = INDUSTRY_TEMPLATES[industry]["default_mode"]
    else:
        primary = "按需选择"
    
    # 候选模式
    candidates = []
    if "ai" in idea_lower or "gpt" in idea_lower or "llm" in idea_lower:
        candidates = ["Freemium", "Token 计费", "按效果付费", "Agent 订阅"]
        primary = "Freemium + Token"
    elif industry == "本地生活":
        candidates = ["平台抽成", "会员订阅", "增值服务"]
    elif industry == "硬件":
        candidates = ["硬件销售", "硬件 + 订阅", "硬件 + 服务"]
    elif industry == "SaaS":
        candidates = ["按席位订阅", "免费 + 增值", "企业版"]
    else:
        candidates = ["订阅制", "买断制", "Freemium"]
    
    # 用户规模调整
    if user_scale == "企业" or user_scale == "B2B":
        candidates = ["按席位", "Enterprise", "私有化"]
        primary = "按席位订阅"
    
    return primary, candidates[:3]


# ============== 模式对比矩阵 ==============

def generate_comparison_matrix(candidates: List[str]) -> Dict:
    """生成模式对比矩阵"""
    comparison = {
        "候选模式": candidates,
        "对比维度": ["用户门槛", "收入可预测", "获客成本", "适用阶段", "毛利"]
    }
    
    matrix_data = {
        "Freemium": ["低", "中", "高", "早期拉新", "高"],
        "Token 计费": ["中", "中", "中", "成长期", "中（边际成本>0）"],
        "按效果付费": ["高", "低", "极高", "成熟期", "高"],
        "按席位订阅": ["中", "高", "中", "成长期", "高"],
        "平台抽成": ["低（商家）", "中", "高", "规模期", "中"],
        "硬件销售": ["中", "中", "高", "全周期", "低（20-40%）"],
        "硬件+订阅": ["中", "高", "高", "全周期", "中"],
        "Enterprise": ["高（需销售）", "极高", "极高", "成熟期", "高"],
        "项目制咨询": ["高", "中", "中", "早期", "极高"]
    }
    
    return {
        "candidates": candidates,
        "matrix": {dim: [matrix_data.get(mode, ["?"] * 5)[i] for mode in candidates] 
                   for i, dim in enumerate(comparison["对比维度"])}
    }


# ============== AI 成本测算 ==============

def calculate_ai_cost(model: str, calls_per_user: int, 
                      avg_input_tokens: int, avg_output_tokens: int) -> Dict:
    """AI 推理成本测算"""
    # 模型单价（人民币/千tok）
    pricing = {
        "GPT-4o": {"input": 0.018, "output": 0.072},
        "GPT-4o-mini": {"input": 0.001, "output": 0.004},
        "Claude 3.5 Sonnet": {"input": 0.022, "output": 0.11},
        "Claude 3 Haiku": {"input": 0.002, "output": 0.009},
        "智谱 GLM-4": {"input": 0.1, "output": 0.1},
        "DeepSeek V2": {"input": 0.001, "output": 0.002},
        "Qwen2.5-72B": {"input": 0.004, "output": 0.012}
    }
    
    if model not in pricing:
        return {"error": f"未知模型: {model}，可选: {list(pricing.keys())}"}
    
    p = pricing[model]
    cost_per_call = (avg_input_tokens * p["input"] / 1000 
                     + avg_output_tokens * p["output"] / 1000)
    monthly_cost_per_user = cost_per_call * calls_per_user
    
    return {
        "model": model,
        "cost_per_call": round(cost_per_call, 4),
        "monthly_cost_per_user": round(monthly_cost_per_user, 2),
        "assumed_pricing": "¥19-99/月",
        "break_even_calls": round(99 / cost_per_call, 0) if cost_per_call > 0 else "∞",
        "warning": monthly_cost_per_user > 50  # 月成本 > 50 报警
    }


# ============== 主函数 ==============

def generate_canvas(idea: str, industry: str = "通用", 
                    user_scale: str = "B2B", 
                    ai_model: str = None) -> Dict:
    """生成完整商业画布"""
    
    # 1. 模式推荐
    primary_mode, candidates = recommend_mode(idea, industry, user_scale)
    
    # 2. 行业模板
    template = INDUSTRY_TEMPLATES.get(industry, {
        "default_mode": "按需选择",
        "common_pricing": "按市场调研",
        "key_resources": "按行业定",
        "key_partners": "按行业定",
        "main_cost": "按行业定",
        "pmf_baseline": {"sean_ellis": 40, "retention": "待定", "conversion": "待定"},
        "case_references": [],
        "warning_signs": []
    })
    
    # 3. 死亡信号检测
    death_signals = detect_death_signals(idea, industry, primary_mode)
    
    # 4. 模式对比矩阵
    comparison = generate_comparison_matrix(candidates)
    
    # 5. AI 成本测算（如果是 AI 行业）
    ai_cost = None
    if industry == "AI" and ai_model:
        ai_cost = calculate_ai_cost(ai_model, calls_per_user=100,
                                     avg_input_tokens=500, avg_output_tokens=1500)
    
    # 6. 组装画布
    canvas = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "version": "2.0.0",
            "based_on": "v1.0.3 AI商业模式设计师"
        },
        "input": {
            "idea": idea,
            "industry": industry,
            "user_scale": user_scale,
            "ai_model": ai_model
        },
        "business_model_canvas": {
            "value_proposition": f"基于'{idea}'的核心价值（待补充）",
            "customer_segments": _infer_customers(user_scale, industry),
            "channels": _infer_channels(industry),
            "customer_relationships": "自助 + 客服 + 社群",
            "revenue_streams": f"主要收入：{template['common_pricing']}",
            "key_resources": template["key_resources"],
            "key_activities": _infer_activities(industry),
            "key_partners": template["key_partners"],
            "cost_structure": template["main_cost"],
            "recommended_mode": primary_mode,
            "alternative_modes": candidates
        },
        "mode_comparison_matrix": comparison,
        "ai_cost_estimate": ai_cost,
        "pmf_baseline": template["pmf_baseline"],
        "case_references": template["case_references"],
        "death_signals": death_signals,
        "next_steps": [
            "1. 完善价值主张（用 1 句话说清楚）",
            "2. 用痛点验证引擎 5 维度框架验证",
            "3. 选择主推模式 + 1-2 个候选模式",
            "4. 用 AI 成本测算（如果是 AI 产品）",
            "5. 参考失败案例深度分析，识别风险"
        ]
    }
    
    return canvas


def _infer_customers(user_scale: str, industry: str) -> List[str]:
    """推断客户群"""
    if user_scale == "B2B":
        return ["中大型企业（决策链长）", "中小企业（自助为主）", "初创公司（PLG）"]
    elif user_scale == "B2C":
        return ["城市白领", "学生 / 年轻人", "下沉市场用户"]
    else:
        return ["待定义"]


def _infer_channels(industry: str) -> List[str]:
    """推断获客渠道"""
    channel_map = {
        "AI": ["AI 社区（ProductHunt/HackerNews）", "Twitter/微博 KOL", "开发者社区"],
        "SaaS": ["内容营销", "SEM", "集成市场（AppExchange 等）"],
        "电商": ["抖音/小红书", "直播带货", "KOL 投放"],
        "本地生活": ["地推", "美团/大众点评", "LBS 投放"],
        "教育": ["家长群", "抖音/快手", "口碑"],
        "金融": ["金融机构 BD", "高净值社群", "财富管理渠道"],
        "医疗": ["医院 BD", "医生社群", "健康 KOL"],
        "硬件": ["众筹", "科技媒体", "渠道代理"]
    }
    return channel_map.get(industry, ["待定义"])


def _infer_activities(industry: str) -> List[str]:
    """推断关键活动"""
    return {
        "AI": ["模型训练/微调", "Prompt 工程", "数据闭环", "推理优化"],
        "SaaS": ["产品开发", "客户成功", "销售", "运维"],
        "电商": ["选品", "供应链", "内容运营", "客服"],
        "本地生活": ["商户拓展", "用户拉新", "配送管理"],
        "教育": ["内容生产", "老师培训", "教研", "招生"],
        "金融": ["风控", "合规", "产品设计"],
        "医疗": ["医生招募", "合规", "数据获取"],
        "硬件": ["硬件设计", "供应链", "软件配套"]
    }.get(industry, ["待定义"])


# ============== CLI ==============

def main():
    parser = argparse.ArgumentParser(description="商业模式画布生成器 v2")
    parser.add_argument("--idea", required=True, help="创业想法")
    parser.add_argument("--industry", default="通用", 
                       choices=list(INDUSTRY_TEMPLATES.keys()) + ["通用"],
                       help="行业")
    parser.add_argument("--user_scale", default="B2B", 
                       choices=["B2B", "B2C", "B2B2C"],
                       help="用户规模")
    parser.add_argument("--ai_model", default=None,
                       help="AI 模型（仅 AI 行业）")
    parser.add_argument("--output", default=None, help="输出文件路径")
    
    args = parser.parse_args()
    
    canvas = generate_canvas(
        idea=args.idea,
        industry=args.industry,
        user_scale=args.user_scale,
        ai_model=args.ai_model
    )
    
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(canvas, f, ensure_ascii=False, indent=2)
        print(f"✅ 画布已保存到 {args.output}")
    else:
        print(json.dumps(canvas, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
