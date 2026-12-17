#!/usr/bin/env python3
"""
心理韧性与压力管理计划生成器
基于心理资本理论（HERO模型）、创业韧性双维模型与MMC恢复框架
用法：python3 resilience_planner.py --assessment <评估结果JSON>
"""

import argparse
import json
import sys
from typing import Dict, Any, List


# ============================================================
# 干预方案库
# ============================================================

INTERVENTIONS = {
    "hope_low": {
        "dimension": "希望",
        "goal": "提升目标导向思维与路径规划能力",
        "actions": [
            "每周一上午花30分钟设定本周3个核心目标，每个目标写出2条达成路径",
            "建立'小赢'日志：每天记录一件当天完成的有成就感的小事",
            "遇到障碍时，使用'如果-那么'计划：如果遇到X障碍，那么我将采取Y行动",
            "每月回顾目标进展，调整路径而非放弃目标"
        ],
        "duration": "4-8周"
    },
    "efficacy_low": {
        "dimension": "效能",
        "goal": "通过成功经验与技能建设提升自我效能感",
        "actions": [
            "将大任务拆解为可完成的小步骤，每完成一步就记录成功体验",
            "每周刻意练习一项创业核心技能（销售、产品、财务等），记录进步",
            "寻找一位创业导师或同行，定期交流，通过替代学习增强效能感",
            "回顾过往成功经历，整理'我的成功证据清单'，自我怀疑时翻阅"
        ],
        "duration": "4-8周"
    },
    "resilience_low": {
        "dimension": "韧性",
        "goal": "增强从逆境中恢复与成长的能力",
        "actions": [
            "建立'挫折复盘'习惯：每次挫折后写下3点：发生了什么、我学到了什么、下一步怎么做",
            "练习认知重构：将'我失败了'重构为'这次尝试没有达到预期，我获得了什么信息'",
            "建立支持系统：至少2位可以倾诉创业压力的朋友或导师，每周至少一次深度交流",
            "培养一项与工作完全无关的爱好，作为心理恢复空间"
        ],
        "duration": "8-12周"
    },
    "optimism_low": {
        "dimension": "乐观",
        "goal": "培养现实乐观主义，而非盲目乐观",
        "actions": [
            "每天睡前写下3件当天值得感恩的事（具体而非笼统）",
            "练习'最佳可能自我'想象：每周花15分钟想象一年后事业顺利的具体场景",
            "关注解释风格：将坏事归因于暂时的、特定的因素，而非永久的、普遍的因素",
            "建立'现实检查'机制：乐观预测时同时列出可能出错的3个因素及应对方案"
        ],
        "duration": "4-8周"
    },
    "adaptive_resilience_low": {
        "dimension": "适应型韧性",
        "goal": "提升从逆境中快速恢复的能力",
        "actions": [
            "建立情绪觉察习惯：每天3次（早/中/晚）自评情绪状态（1-10分），记录触发因素",
            "学习2-3种快速情绪调节技术（深呼吸、正念、身体扫描），压力大时立即使用",
            "建立'恢复仪式'：每天工作结束后有明确的切换仪式（运动、散步、听音乐等）",
            "保证基本生理健康：固定睡眠时间、每周至少3次运动、规律饮食"
        ],
        "duration": "持续进行"
    },
    "breakthrough_resilience_low": {
        "dimension": "突破型韧性",
        "goal": "提升在逆境中寻找机会与突破的能力",
        "actions": [
            "每次重大挫折后，进行'危机中的机会'头脑风暴：列出3个这个挫折可能带来的新机会",
            "建立'反脆弱'思维：问自己'什么情况能让我从波动中受益而非受损'",
            "定期接触不同领域的信息和人，拓展认知边界，为突破提供素材",
            "设置'探索预算'：将5-10%的时间和资源用于尝试不确定但有潜力的新方向"
        ],
        "duration": "持续进行"
    },
    "burnout_medium": {
        "dimension": "倦怠（中风险）",
        "goal": "防止倦怠升级，恢复心理能量",
        "actions": [
            "立即减少20%工作量，将非核心任务委派或推迟",
            "建立严格的工作边界：每天固定停止工作时间，周末至少一天完全不工作",
            "MMC恢复系统：Movement（每周3次运动）、Mindset（每天10分钟正念或冥想）、Connection（每周至少一次深度社交）",
            "重新审视工作意义：写下3个你最初创业的核心动机，检查当前工作是否还在服务这些动机",
            "每两周进行一次'能量审计'：记录哪些工作给你能量、哪些消耗能量，调整工作结构"
        ],
        "duration": "4-6周强化，之后持续维护"
    },
    "burnout_high": {
        "dimension": "倦怠（高风险）",
        "goal": "紧急干预，防止心理崩溃",
        "actions": [
            "【紧急】立即安排至少3-5天完全脱离工作的休息，不处理任何工作事务",
            "【强烈建议】寻求专业心理咨询师或精神科医生的帮助",
            "减少50%以上工作量，将核心运营委托给可信的合伙人或团队",
            "进行全面的生活方式调整：固定8小时睡眠、每天运动、健康饮食、减少咖啡因和酒精",
            "重新评估创业目标：是否需要调整节奏、改变方向或考虑阶段性退出",
            "建立每日'最低维护'模式：只做维持业务运转的最低必要工作，其余全部暂停"
        ],
        "duration": "立即开始，至少8-12周恢复期",
        "warning": "高风险倦怠可能伴随抑郁或焦虑，强烈建议同时寻求专业医疗支持"
    }
}


def generate_plan(assessment: Dict[str, Any]) -> Dict[str, Any]:
    """根据评估结果生成个性化韧性提升计划"""
    plan = {
        "current_state": {},
        "risk_level": "低",
        "interventions": [],
        "weekly_schedule": [],
        "monitoring_metrics": []
    }

    # 分析心理资本各维度
    pcq = assessment.get("pcq", {})
    if pcq:
        dims = pcq.get("dimension_scores", {})
        for dim, info in dims.items():
            score = info.get("score", 0)
            plan["current_state"][dim] = score
            if score < 3.0:
                key_map = {"希望": "hope_low", "效能": "efficacy_low",
                           "韧性": "resilience_low", "乐观": "optimism_low"}
                key = key_map.get(dim)
                if key and key in INTERVENTIONS:
                    plan["interventions"].append(INTERVENTIONS[key])

    # 分析韧性
    resilience = assessment.get("resilience", {})
    if resilience:
        dims = resilience.get("dimension_scores", {})
        for dim, info in dims.items():
            score = info.get("score", 0)
            plan["current_state"][dim] = score
            if score < 3.0:
                key_map = {"适应型韧性": "adaptive_resilience_low",
                           "突破型韧性": "breakthrough_resilience_low"}
                key = key_map.get(dim)
                if key and key in INTERVENTIONS:
                    plan["interventions"].append(INTERVENTIONS[key])

    # 分析倦怠
    burnout = assessment.get("burnout", {})
    if burnout:
        total = burnout.get("total_score", 0)
        plan["current_state"]["倦怠水平"] = total
        if total >= 3.5:
            plan["risk_level"] = "高"
            plan["interventions"].append(INTERVENTIONS["burnout_high"])
        elif total >= 2.0:
            plan["risk_level"] = "中"
            plan["interventions"].append(INTERVENTIONS["burnout_medium"])
        else:
            plan["risk_level"] = "低"

    # 生成每周计划
    all_actions = []
    for interv in plan["interventions"]:
        all_actions.extend(interv.get("actions", []))

    # 去重并限制数量
    seen = set()
    unique_actions = []
    for a in all_actions:
        if a not in seen:
            seen.add(a)
            unique_actions.append(a)

    plan["weekly_schedule"] = unique_actions[:12]  # 最多12项，避免过载

    # 监测指标
    plan["monitoring_metrics"] = [
        "每周自评心理能量水平（1-10分），目标：逐步提升",
        "每周记录情绪状态变化，识别高压力触发因素",
        "每4周重新进行一次简短评估，追踪各维度变化",
        "监测睡眠质量、运动频率、社交连接等恢复指标",
        "关注工作满意度与意义感的变化"
    ]

    return plan


def generate_plan_report(plan: Dict[str, Any]) -> str:
    """生成计划报告"""
    lines = []
    lines.append("# 心理韧性与压力管理提升计划")
    lines.append("")

    # 当前状态
    lines.append("## 当前状态评估")
    lines.append("")
    if plan["current_state"]:
        lines.append("| 维度 | 当前得分 | 状态 |")
        lines.append("|------|---------|------|")
        for dim, score in plan["current_state"].items():
            # 倦怠水平是反向指标：得分越高风险越高
            if "倦怠" in dim:
                if score >= 3.5:
                    status = "🚨 高风险"
                elif score >= 2.0:
                    status = "⚠️ 中风险"
                else:
                    status = "✅ 低风险"
            else:
                if score < 2.5:
                    status = "⚠️ 需重点提升"
                elif score < 3.5:
                    status = "📉 有待加强"
                else:
                    status = "✅ 良好"
            lines.append(f"| {dim} | {score} | {status} |")
    lines.append("")
    lines.append(f"**综合风险等级**：{plan['risk_level']}")
    lines.append("")

    # 干预方案
    if plan["interventions"]:
        lines.append("## 针对性干预方案")
        lines.append("")
        for i, interv in enumerate(plan["interventions"], 1):
            lines.append(f"### {i}. {interv['dimension']}提升")
            lines.append("")
            lines.append(f"**目标**：{interv['goal']}")
            lines.append(f"**建议周期**：{interv['duration']}")
            if "warning" in interv:
                lines.append(f"")
                lines.append(f"🚨 **重要提醒**：{interv['warning']}")
            lines.append("")
            lines.append("**具体行动**：")
            for j, action in enumerate(interv["actions"], 1):
                lines.append(f"{j}. {action}")
            lines.append("")
    else:
        lines.append("## 当前状态")
        lines.append("")
        lines.append("当前各维度状态良好，建议继续保持现有的心理建设习惯。")
        lines.append("")

    # 每周行动计划
    if plan["weekly_schedule"]:
        lines.append("## 每周行动计划（建议选择3-5项开始）")
        lines.append("")
        for i, action in enumerate(plan["weekly_schedule"], 1):
            lines.append(f"- [ ] {action}")
        lines.append("")
        lines.append("> 建议：不要一次尝试所有行动，先选择3-5项最容易开始的，形成习惯后再逐步增加。")
        lines.append("")

    # 监测指标
    lines.append("## 监测与评估")
    lines.append("")
    for metric in plan["monitoring_metrics"]:
        lines.append(f"- {metric}")
    lines.append("")

    # MMC恢复框架
    lines.append("## MMC 恢复系统（基础维护）")
    lines.append("")
    lines.append("无论当前状态如何，建议持续维护以下三大恢复支柱：")
    lines.append("")
    lines.append("### Movement（身体运动）")
    lines.append("- 每周至少3次中等强度运动（快走、跑步、游泳、力量训练等）")
    lines.append("- 每工作1小时起身活动5分钟")
    lines.append("- 保证每天至少7小时睡眠")
    lines.append("")
    lines.append("### Mindset（心态调节）")
    lines.append("- 每天10分钟正念或冥想练习")
    lines.append("- 建立工作与生活的明确边界")
    lines.append("- 定期进行意义感检查：我做的事是否还服务于我的核心价值观")
    lines.append("")
    lines.append("### Connection（社交连接）")
    lines.append("- 每周至少一次与家人或朋友的深度交流（非工作话题）")
    lines.append("- 加入创业者社群或小组，定期交流经验与压力")
    lines.append("- 有至少1位可以随时倾诉的信任对象")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("⚠️ **声明**：以上计划基于积极心理学与创业心理健康研究的自我发展参考，**不构成医学诊断或心理治疗建议**。如持续感到严重困扰或出现高风险倦怠，请立即寻求专业心理咨询师或精神科医生的帮助。")
    lines.append("")
    lines.append("📞 **心理援助热线**：全国心理援助热线 400-161-9995 | 北京心理危机研究与干预中心 010-82951332")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="心理韧性与压力管理计划生成器")
    parser.add_argument("--assessment", required=True, help="JSON格式的评估结果，包含pcq/resilience/burnout等维度")
    parser.add_argument("--json", action="store_true", help="以JSON格式输出")

    args = parser.parse_args()

    try:
        assessment = json.loads(args.assessment)
    except json.JSONDecodeError as e:
        print(f"❌ 评估结果格式错误：{e}", file=sys.stderr)
        sys.exit(1)

    plan = generate_plan(assessment)

    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        print(generate_plan_report(plan))


if __name__ == "__main__":
    main()
