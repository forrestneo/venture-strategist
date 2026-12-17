#!/usr/bin/env python3
"""
创业决策审查器
基于12项创业常见认知偏差，对决策情境进行系统性偏差扫描
用法：python3 decision_auditor.py --context "<决策情境描述>"
"""

import argparse
import json
import sys
from typing import List, Dict, Any


# ============================================================
# 12项认知偏差定义
# ============================================================

BIASES = [
    {
        "id": "overconfidence",
        "name": "过度自信",
        "mechanism": "高估自身能力、知识准确性与成功概率，相对于客观基准",
        "triggers": ["首次创业", "过往连续成功", "专业领域自信", "团队一致认可"],
        "entrepreneurial_manifestation": "低估竞争对手、过度承诺交付时间、忽视市场风险、认为自己能克服系统性障碍",
        "consequence": "资源错配、过度扩张、忽视预警信号、失败后难以调整",
        "debiasing_technique": "事前验尸法（假设项目已失败，倒推原因）、参考类预测（看同类项目的基线成功率）、主动寻找反对意见",
        "questions": [
            "这个决策中，我是否高估了自己相对于竞争对手的优势？",
            "如果由一个能力和我相当的人来做，成功概率会是多少？",
            "我是否有具体数据支撑对成功概率的判断，还是主要凭感觉？"
        ]
    },
    {
        "id": "optimism_bias",
        "name": "乐观偏差",
        "mechanism": "系统性高估积极结果的概率，低估消极结果的概率",
        "triggers": ["创业热情高涨期", "获得正面反馈后", "愿景驱动型决策", "团队士气高昂时"],
        "entrepreneurial_manifestation": "财务预测过于乐观、忽视失败基线率、认为坏运气不会发生在自己身上、低估执行难度",
        "consequence": "资金链断裂、里程碑持续延期、团队信心受挫、应对危机准备不足",
        "debiasing_technique": "基线率校准（查同类项目的实际成功率和耗时）、最坏情景规划（如果一切出错会怎样）、设置悲观/中性/乐观三档预测",
        "questions": [
            "行业内同类项目的实际成功率是多少？我的情况有本质不同吗？",
            "如果一切按最坏情况发展，我能承受吗？",
            "我的预测中，有多少是基于数据，多少是基于希望？"
        ]
    },
    {
        "id": "planning_fallacy",
        "name": "计划谬误",
        "mechanism": "系统性低估完成任务所需的时间、成本与风险，即使有历史经验",
        "triggers": ["新项目启动", "产品开发", "融资里程碑", "团队扩张"],
        "entrepreneurial_manifestation": "产品上线持续延期、预算超支、里程碑不断后移、对意外情况缺乏缓冲",
        "consequence": "现金流压力、投资人信任受损、团队疲劳、仓促上线导致质量问题",
        "debiasing_technique": "分解估算法（将任务拆到可估算的最小单元）、历史数据锚定（用过往类似项目的实际耗时）、强制设置20-50%缓冲",
        "questions": [
            "上一个类似规模的项目实际花了多长时间？这次有什么本质不同？",
            "我的估算是否包含了所有可能的延迟因素（人员变动、技术难题、外部依赖）？",
            "如果延期50%，对业务的影响是什么？有预案吗？"
        ]
    },
    {
        "id": "confirmation_bias",
        "name": "确认偏差",
        "mechanism": "主动寻找支持已有信念的信息，忽视或贬低矛盾证据",
        "triggers": ["已有明确观点", "用户访谈", "市场调研", "产品方向判断"],
        "entrepreneurial_manifestation": "用户访谈中提引导性问题、选择性解读数据、只看支持自己观点的指标、忽视负面用户反馈",
        "consequence": "产品与市场需求脱节、在错误方向上持续投入、错失 pivot 时机",
        "debiasing_technique": "红队审查（指定专人专门找反例）、证伪性提问（什么证据会让我改变主意？）、决策日记（记录决策时的信息和判断）",
        "questions": [
            "我是否在主动寻找支持自己观点的证据，而忽视了反面信息？",
            "什么样的证据会让我改变当前的判断？",
            "用户访谈中，我的提问方式是否在引导对方给出我想要的答案？"
        ]
    },
    {
        "id": "sunk_cost",
        "name": "沉没成本谬误",
        "mechanism": "因已投入的不可回收资源（时间、金钱、精力）而继续不合理的项目",
        "triggers": ["项目遇阻", "产品方向存疑", "融资后继续投入", "长期项目评估"],
        "entrepreneurial_manifestation": "坚持已被验证失败的产品线、不及时止损、为证明初始决策正确而加倍投入",
        "consequence": "资源浪费、错过新机会、团队士气低落、最终更大损失",
        "debiasing_technique": "决策重置法（假设今天才开始，是否还会选择这个方向？）、可承受损失原则（只投入能承受损失的部分）、预设退出标准",
        "questions": [
            "如果今天从零开始，知道现在所知道的一切，我还会选择这个方向吗？",
            "我继续投入是因为前景好，还是因为不想承认之前的投入浪费了？",
            "如果把剩余资源投入另一个方向，预期回报会更高吗？"
        ]
    },
    {
        "id": "survivorship_bias",
        "name": "幸存者偏差",
        "mechanism": "仅从成功案例中归纳规律，忽视失败案例（失败者无声）",
        "triggers": ["学习成功经验", "制定战略", "评估市场机会", "创业教育"],
        "entrepreneurial_manifestation": "盲目模仿成功创业者路径、认为成功经验可复制、高估市场机会、忽视失败的常见原因",
        "consequence": "战略偏差、资源错配、对风险认识不足、重复他人已犯过的错误",
        "debiasing_technique": "失败案例研究（主动研究失败项目的原因）、对照分析（成功者和失败者的差异是什么）、基线率思维",
        "questions": [
            "我学习的经验来自成功者，那失败者在同样的做法上为什么失败了？",
            "这个市场中，失败的项目占比多少？它们失败的主要原因是什么？",
            "我看到的成功案例，有多少是因为运气而非可复制的方法？"
        ]
    },
    {
        "id": "anchoring",
        "name": "锚定效应",
        "mechanism": "过度依赖最初获得的信息（锚点）做后续判断，调整不充分",
        "triggers": ["估值谈判", "目标设定", "定价决策", "首轮报价"],
        "entrepreneurial_manifestation": "估值锚定首轮投资人报价、目标设定受初始数字束缚、定价参考竞品而非价值、预算锚定去年数字",
        "consequence": "估值不合理、目标偏离实际、定价错误、资源分配失衡",
        "debiasing_technique": "多锚点法（同时考虑多个参考点）、延迟判断（先独立评估再看锚点）、反向锚定（主动考虑极端低值）",
        "questions": [
            "我的判断是否被某个初始数字锚定了？如果换一个起点，结论会不同吗？",
            "这个数字的依据是什么？是客观价值还是谈判策略？",
            "我是否在没有独立评估的情况下就接受了某个参考点？"
        ]
    },
    {
        "id": "availability_heuristic",
        "name": "可得性启发",
        "mechanism": "依据记忆中容易想起的例子来判断概率，而非客观数据",
        "triggers": ["市场机会评估", "风险判断", "趋势预测", "媒体热议话题"],
        "entrepreneurial_manifestation": "高估媒体热议的市场机会、低估冷门但真实的风险、被近期事件过度影响判断",
        "consequence": "追逐伪风口、忽视真实风险、战略短视",
        "debiasing_technique": "数据驱动决策（查找实际统计数据）、概率清单（列出所有可能结果及概率）、反例搜索（主动寻找不支持判断的案例）",
        "questions": [
            "我的判断是基于实际数据，还是因为某些例子在我记忆中特别鲜明？",
            "这个事件的实际发生概率是多少？有数据支撑吗？",
            "我是否因为最近看到了某个案例，就高估了类似事件的可能性？"
        ]
    },
    {
        "id": "escalation_of_commitment",
        "name": "承诺升级",
        "mechanism": "面对负面反馈仍增加投入，试图证明初始决策正确，而非承认错误",
        "triggers": ["项目持续负面反馈", "公开承诺过的方向", "个人声誉绑定", "融资后压力"],
        "entrepreneurial_manifestation": "融资后加倍投入已被验证失败的方向、不接受 pivot、为维护创始人形象而坚持错误路线",
        "consequence": "灾难性损失、错过转型窗口、团队信任崩塌、创始人声誉受损",
        "debiasing_technique": "阶段性审查（预设里程碑和继续/停止标准）、独立第三方评估、决策与身份解绑（把决策和'我是谁'分开）",
        "questions": [
            "我继续投入是因为新证据支持，还是因为想证明自己当初是对的？",
            "如果这个决策是别人做的，我会建议继续还是停止？",
            "我是否把个人声誉和这个项目的成败过度绑定了？"
        ]
    },
    {
        "id": "illusion_of_control",
        "name": "控制错觉",
        "mechanism": "高估自身对随机或外部事件的控制力，认为努力就能克服系统性障碍",
        "triggers": ["高不确定性环境", "市场系统性风险", "宏观经济变化", "政策变动"],
        "entrepreneurial_manifestation": "认为努力就能克服市场系统性风险、忽视不可控因素、不做情景预案",
        "consequence": "对黑天鹅事件准备不足、在系统性风险面前脆弱、资源分配不合理",
        "debiasing_technique": "区分可控/不可控因素清单、概率思维训练、建立反脆弱性（做多手准备）",
        "questions": [
            "这个决策中，哪些因素是我真正能控制的？哪些是不可控的？",
            "我是否把'努力就能成功'的信念应用到了本质上受随机因素影响的领域？",
            "如果不可控因素朝最坏方向发展，我的业务能存活吗？"
        ]
    },
    {
        "id": "bandwagon_effect",
        "name": "从众效应",
        "mechanism": "因他人都在做而跟随，缺乏独立判断，认为'大家都做肯定对'",
        "triggers": ["风口赛道", "竞品都在做", "投资人热议", "行业趋势"],
        "entrepreneurial_manifestation": "追逐风口、盲目模仿竞品、在红海中挤入、缺乏差异化思考",
        "consequence": "同质化竞争、利润压缩、错失真正适合自己的机会",
        "debiasing_technique": "第一性原理分析（回到问题本质，而非看别人怎么做）、独立价值评估（这个机会对我的独特优势是什么？）、反向思考（如果大家都错了呢？）",
        "questions": [
            "我做这个决策是因为独立判断它有价值，还是因为别人都在做？",
            "如果没有任何人在做这个方向，我还会选择它吗？",
            "我的独特优势在这个方向上能发挥吗？还是我只是在随大流？"
        ]
    },
    {
        "id": "loss_aversion",
        "name": "损失厌恶",
        "mechanism": "对损失的痛苦感约为同等收益快乐的2-2.5倍，导致过度规避风险",
        "triggers": ["高风险决策", "投资判断", "机会选择", "止损决策"],
        "entrepreneurial_manifestation": "过度规避风险错过合理机会、过早止损放弃有潜力项目、因害怕损失而不做必要投入",
        "consequence": "错失增长机会、过度保守、在该坚持时放弃",
        "debiasing_technique": "期望值计算（量化收益和损失的概率与幅度）、可承受损失框架（只投入能承受损失的部分）、长期视角（从3-5年维度看当前决策）",
        "questions": [
            "我回避这个选择是因为期望值为负，还是因为害怕损失的感觉？",
            "如果从3年后回看，这个决策的长期影响是什么？",
            "最坏情况下的损失是我能承受的吗？如果能，期望值是否为正？"
        ]
    }
]


def scan_biases(context: str) -> List[Dict[str, Any]]:
    """根据决策情境描述，扫描可能涉及的认知偏差"""
    context_lower = context.lower()
    triggered = []

    # 关键词匹配规则
    keyword_map = {
        "overconfidence": ["首次", "第一次", "肯定", "一定", "没问题", "我能", "我们肯定", "绝对"],
        "optimism_bias": ["乐观", "预计", "预期", "肯定会", "一定会", "没问题", "很快"],
        "planning_fallacy": ["计划", "时间表", "里程碑", "上线", "交付", "预算", "三个月", "半年"],
        "confirmation_bias": ["用户说", "调研显示", "数据表明", "我认为", "我们发现", "证明了"],
        "sunk_cost": ["已经投入", "花了", "做了这么久", "不能放弃", "之前", "沉没"],
        "survivorship_bias": ["成功案例", "某某也", "他们都成功了", "学习", "模仿"],
        "anchoring": ["估值", "报价", "定价", "目标", "去年", "首轮", "参考"],
        "availability_heuristic": ["最近", "看到", "听说", "新闻", "媒体", "热议", "风口"],
        "escalation_of_commitment": ["坚持", "不能放弃", "证明", "公开说过", "承诺", "加倍投入"],
        "illusion_of_control": ["只要努力", "我们能控制", "没问题", "一定能克服", "掌握"],
        "bandwagon_effect": ["大家都", "都在做", "风口", "热门", "趋势", "竞品都", "同行都"],
        "loss_aversion": ["风险", "害怕", "担心", "不敢", "保守", "万一", "损失"]
    }

    for bias in BIASES:
        bid = bias["id"]
        keywords = keyword_map.get(bid, [])
        matched = [kw for kw in keywords if kw in context_lower]

        # 检查触发器
        trigger_matched = [t for t in bias["triggers"] if t in context]

        if matched or trigger_matched:
            triggered.append({
                "bias": bias,
                "matched_keywords": matched,
                "matched_triggers": trigger_matched,
                "relevance_score": len(matched) + len(trigger_matched)
            })

    # 按相关性排序
    triggered.sort(key=lambda x: x["relevance_score"], reverse=True)
    return triggered


def generate_audit_report(context: str, triggered: List[Dict[str, Any]]) -> str:
    """生成决策审查报告"""
    lines = []
    lines.append("# 创业决策认知偏差审查报告")
    lines.append("")
    lines.append("## 决策情境")
    lines.append("")
    lines.append(f"> {context}")
    lines.append("")

    if not triggered:
        lines.append("## 扫描结果")
        lines.append("")
        lines.append("未检测到明显的认知偏差触发信号。但请注意：")
        lines.append("- 认知偏差是普遍存在的，即使未检测到触发信号也不代表不存在")
        lines.append("- 建议使用下方的通用自检问题进行手动审查")
        lines.append("- 重大决策建议引入外部视角或红队审查")
    else:
        lines.append(f"## 识别到的潜在偏差（共 {len(triggered)} 项）")
        lines.append("")
        lines.append("按相关性从高到低排列：")
        lines.append("")

        for i, item in enumerate(triggered, 1):
            bias = item["bias"]
            lines.append(f"### {i}. {bias['name']}")
            lines.append("")
            lines.append(f"**机制**：{bias['mechanism']}")
            lines.append("")
            lines.append(f"**创业中的典型表现**：{bias['entrepreneurial_manifestation']}")
            lines.append("")
            lines.append(f"**可能后果**：{bias['consequence']}")
            lines.append("")
            lines.append(f"**去偏技术**：{bias['debiasing_technique']}")
            lines.append("")
            lines.append("**自检问题**：")
            for q in bias["questions"]:
                lines.append(f"- {q}")
            lines.append("")

    # 效果推理视角
    lines.append("## 效果推理决策视角")
    lines.append("")
    lines.append("参考 Sarasvathy 效果推理理论，建议从以下五个角度重新审视决策：")
    lines.append("")
    lines.append("1. **手中鸟原则**：从'我是谁、我知道什么、我认识谁'出发，我当前拥有哪些资源和手段？")
    lines.append("2. **可承受损失原则**：这个决策中，我最多能承受多大损失？是否在可承受范围内？")
    lines.append("3. **柠檬水原则**：如果出现意外情况，我能否将其转化为新的机会？")
    lines.append("4. **疯狂被子原则**：有哪些潜在合作伙伴可以共同参与，分散风险并创造更多可能？")
    lines.append("5. **飞行员原则**：聚焦我能控制的行动，通过行动塑造未来，而非试图预测未来。")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("⚠️ **声明**：以上内容基于行为经济学与创业心理学研究的决策参考，**不构成投资建议或专业咨询**。重大决策建议结合多方信息与专业意见。")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="创业决策认知偏差审查器")
    parser.add_argument("--context", required=True, help="决策情境描述")
    parser.add_argument("--json", action="store_true", help="以JSON格式输出")

    args = parser.parse_args()

    triggered = scan_biases(args.context)

    if args.json:
        output = {
            "context": args.context,
            "triggered_biases": [
                {
                    "id": item["bias"]["id"],
                    "name": item["bias"]["name"],
                    "relevance_score": item["relevance_score"],
                    "matched_keywords": item["matched_keywords"],
                    "matched_triggers": item["matched_triggers"]
                }
                for item in triggered
            ]
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        print(generate_audit_report(args.context, triggered))


if __name__ == "__main__":
    main()
