#!/usr/bin/env python3
"""
创业心理学评估引擎
支持量表：ESE（创业自我效能）、PCQ（心理资本）、成就动机、创业韧性、倦怠筛查
用法：python3 assessment_engine.py --scale <量表名> --answers <JSON答案数组>
"""

import argparse
import json
import sys
from typing import List, Dict, Any


# ============================================================
# 量表定义
# ============================================================

SCALES = {
    "ese": {
        "name": "创业自我效能量表 (ESE)",
        "source": "Chen, Greene & Crick (1998), 基于 Bandura 自我效能理论",
        "dimensions": ["搜索", "计划", "财务", "营销", "创新", "团队"],
        "items_per_dim": 4,
        "total_items": 24,
        "scale_range": (1, 5),  # 1=完全没有信心, 5=完全有信心
        "interpretation": {
            "low": (1.0, 2.5, "较低", "在该维度上信心不足，可能需要通过小成功经验、技能学习或导师指导来建立效能感"),
            "medium": (2.5, 3.5, "中等", "在该维度上有一定信心，但面对高难度挑战时可能动摇，建议通过刻意练习强化"),
            "high": (3.5, 5.0, "较高", "在该维度上信心充足，是你的创业心理优势，可作为突破口")
        }
    },
    "pcq": {
        "name": "心理资本问卷 (PCQ-12)",
        "source": "Luthans, Avolio & Avey (2007), 心理资本理论 HERO 模型",
        "dimensions": ["希望", "效能", "韧性", "乐观"],
        "items_per_dim": 3,
        "total_items": 12,
        "scale_range": (1, 6),  # 1=非常不同意, 6=非常同意
        "interpretation": {
            "low": (1.0, 3.0, "较低", "该维度心理资源不足，是当前的心理短板，需要重点关注和提升"),
            "medium": (3.0, 4.5, "中等", "该维度心理资源一般，在高压环境下可能不足，建议有针对性地训练"),
            "high": (4.5, 6.0, "较高", "该维度心理资源充足，是你的核心心理优势，可作为应对挑战的支撑")
        }
    },
    "achievement": {
        "name": "成就动机量表",
        "source": "基于 McClelland (1961) 成就动机理论，三需求结构",
        "dimensions": ["成就需求(n-Ach)", "权力需求(n-Pow)", "亲和需求(n-Affil)"],
        "items_per_dim": 5,
        "total_items": 15,
        "scale_range": (1, 5),
        "interpretation": {
            "low": (1.0, 2.5, "较低", "该需求不是你的主要驱动力"),
            "medium": (2.5, 3.5, "中等", "该需求有一定程度，但非主导"),
            "high": (3.5, 5.0, "较高", "该需求是你的核心驱动力之一")
        }
    },
    "resilience": {
        "name": "创业韧性量表",
        "source": "基于双维创业韧性模型（适应型韧性 + 突破型韧性）",
        "dimensions": ["适应型韧性", "突破型韧性"],
        "items_per_dim": 4,
        "total_items": 8,
        "scale_range": (1, 5),
        "interpretation": {
            "low": (1.0, 2.5, "较低", "在逆境中恢复和适应的能力不足，需要建立恢复系统"),
            "medium": (2.5, 3.5, "中等", "有一定韧性，但在持续高压下可能耗竭"),
            "high": (3.5, 5.0, "较高", "韧性较强，能在逆境中保持功能并寻求突破")
        }
    },
    "burnout": {
        "name": "倦怠风险筛查量表",
        "source": "基于 Maslach 倦怠三维度模型（情绪耗竭、去人格化、个人成就感降低）",
        "dimensions": ["情绪耗竭", "去人格化", "个人成就感降低"],
        "items_per_dim": 3,
        "total_items": 9,
        "scale_range": (1, 5),  # 1=从不, 5=每天
        "interpretation": {
            "low": (1.0, 2.0, "低风险", "当前状态良好，注意保持"),
            "medium": (2.0, 3.5, "中风险", "出现倦怠早期信号，建议主动调整工作节奏和恢复方式"),
            "high": (3.5, 5.0, "高风险", "倦怠风险较高，建议立即减少工作量，寻求专业支持")
        }
    }
}


def calculate_scores(scale_key: str, answers: List[int]) -> Dict[str, Any]:
    """计算量表各维度得分与总分"""
    scale = SCALES[scale_key]
    dims = scale["dimensions"]
    items_per_dim = scale["items_per_dim"]

    if len(answers) != scale["total_items"]:
        return {
            "error": f"答案数量不匹配：期望 {scale['total_items']} 题，实际 {len(answers)} 题"
        }

    # 校验答案范围
    min_s, max_s = scale["scale_range"]
    for i, a in enumerate(answers):
        if not (min_s <= a <= max_s):
            return {"error": f"第 {i+1} 题答案 {a} 超出范围 [{min_s}, {max_s}]"}

    # 计算各维度均分
    dim_scores = {}
    for idx, dim in enumerate(dims):
        start = idx * items_per_dim
        end = start + items_per_dim
        dim_answers = answers[start:end]
        dim_scores[dim] = round(sum(dim_answers) / len(dim_answers), 2)

    total_score = round(sum(answers) / len(answers), 2)

    # 解读各维度
    dim_interpretations = {}
    for dim, score in dim_scores.items():
        for level, (lo, hi, label, advice) in scale["interpretation"].items():
            if lo <= score <= hi:
                dim_interpretations[dim] = {
                    "score": score,
                    "level": label,
                    "advice": advice
                }
                break

    return {
        "scale_name": scale["name"],
        "source": scale["source"],
        "total_score": total_score,
        "dimension_scores": dim_interpretations,
        "raw_answers": answers
    }


def generate_report(result: Dict[str, Any]) -> str:
    """生成结构化评估报告"""
    if "error" in result:
        return f"❌ 评估失败：{result['error']}"

    lines = []
    lines.append(f"# {result['scale_name']} 评估报告")
    lines.append("")
    lines.append(f"> 量表来源：{result['source']}")
    lines.append(f"> 综合得分：{result['total_score']}")
    lines.append("")

    lines.append("## 各维度评估")
    lines.append("")
    lines.append("| 维度 | 得分 | 水平 | 解读与建议 |")
    lines.append("|------|------|------|-----------|")
    for dim, info in result["dimension_scores"].items():
        lines.append(f"| {dim} | {info['score']} | {info['level']} | {info['advice']} |")
    lines.append("")

    # 优势与短板
    dims = result["dimension_scores"]
    sorted_dims = sorted(dims.items(), key=lambda x: x[1]["score"], reverse=True)
    lines.append("## 优势与发展重点")
    lines.append("")
    lines.append(f"**核心优势**：{sorted_dims[0][0]}（{sorted_dims[0][1]['score']}分）")
    lines.append(f"**发展重点**：{sorted_dims[-1][0]}（{sorted_dims[-1][1]['score']}分）")
    lines.append("")

    lines.append("## 综合建议")
    lines.append("")
    lines.append("1. 发挥高分维度的优势，将其作为应对创业挑战的核心心理资源")
    lines.append("2. 针对低分维度制定有针对性的提升计划，可参考知识库中的训练工具")
    lines.append("3. 心理特质是动态可塑的，建议每3-6个月重新评估，追踪变化趋势")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("⚠️ **声明**：以上内容基于创业心理学研究的自我认知与发展参考，**不构成医学诊断或心理治疗建议**。如持续感到严重困扰，请联系专业心理咨询师或精神科医生。")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="创业心理学评估引擎")
    parser.add_argument("--scale", required=True, choices=list(SCALES.keys()),
                        help="量表类型：ese(创业自我效能), pcq(心理资本), achievement(成就动机), resilience(创业韧性), burnout(倦怠筛查)")
    parser.add_argument("--answers", required=True, help="JSON格式的答案数组，如 '[3,4,2,5,...]'")
    parser.add_argument("--json", action="store_true", help="以JSON格式输出结果")

    args = parser.parse_args()

    try:
        answers = json.loads(args.answers)
    except json.JSONDecodeError as e:
        print(f"❌ 答案格式错误：{e}", file=sys.stderr)
        sys.exit(1)

    result = calculate_scores(args.scale, answers)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(generate_report(result))


if __name__ == "__main__":
    main()
