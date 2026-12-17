#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""蓝海战略四步动作 — 确定性输出工具。每段输出固定附 NOTICE 边界声明。"""
import json
import sys

D = {
    "id": "bm-blue-ocean",
    "zh": "蓝海战略四步动作",
    "en": "Blue Ocean Strategy",
    "abbr": "BOS",
    "group": "重塑与创新",
    "category": "价值创新与竞争跳出",
    "intro": "蓝海战略由 W. Chan Kim 与 Renée Mauborgne 提出，核心主张是与其在拥挤的已知市场（红海）里贴身肉搏，不如通过价值创新开创新的市场空间（蓝海）。它的核心工具是「四步动作框架」——剔除、减少、增加、创造，系统性地重构买方价值曲线；配套「战略布局图」把竞争要素与各家水平可视化，「六路径」提供重建市场边界的思路，「非顾客」三层帮助发现新需求。蓝海不是细分市场的 niche，而是通过价值曲线的差异化与低成本同时实现，跳出同质化竞争。它是一套分析框架，不保证任何市场结果。",
    "essence": "用「剔除—减少—增加—创造」重画价值曲线，同时做到差异化与低成本，跳出同质竞争。",
    "models": [
        [
            "四步动作框架",
            "剔除（行业内理所当然但无价值的要素是否该去掉）、减少（哪些要素被过度供给）、增加（哪些要素被低估应加强）、创造（行业内从未提供的全新要素）。四问共同重构价值曲线。"
        ],
        [
            "战略布局图/价值曲线",
            "横轴列行业竞争的主要要素，纵轴表示各要素的供给水平，把自家与竞争者的曲线画在同一图上，直观看到同质化程度与差异化空间。"
        ],
        [
            "价值创新",
            "同时追求差异化与低成本，而非二选一。差异化提升买方价值，低成本通过剔除与减少实现，二者结合创造新需求。"
        ],
        [
            "重建市场边界六路径",
            "从产业、战略群组、买方群体、需求范围、互补产品、情感与功能导向六个维度重新界定竞争边界，寻找无人区。"
        ],
        [
            "非顾客三层",
            "把「非顾客」分为即将转向的、拒绝的、未开发的三类，从中发现共同的价值诉求与未被满足的大市场。"
        ],
        [
            "行动启示四原则",
            "重塑市场边界、聚焦全局而非数字、超越现有需求、遵循合理战略顺序（买方价值→价格→成本→推行）。"
        ]
    ],
    "flow": [
        [
            "画现状曲线",
            "列出行业竞争要素并画出当前价值曲线",
            "战略布局图现状"
        ],
        [
            "看同质化",
            "识别曲线趋同处与过度竞争要素",
            "同质化清单"
        ],
        [
            "问四步动作",
            "逐项提出剔除、减少、增加、创造候选项",
            "四步动作表"
        ],
        [
            "构新曲线",
            "把四步动作落成一差异化新的价值曲线",
            "新价值曲线"
        ],
        [
            "测价值",
            "检查是否同时实现差异化与低成本",
            "价值创新检验"
        ],
        [
            "补执行",
            "围绕新曲线调整定价、成本与目标非顾客",
            "推行要点"
        ]
    ],
    "analysis": [
        [
            "竞争同质",
            "现有价值曲线在哪些要素上高度趋同，是否陷入拼投入。",
            "战略布局图、竞品资料"
        ],
        [
            "剔除机会",
            "哪些行业惯例要素客户其实不买账，可安全剔除。",
            "客户访谈、使用数据"
        ],
        [
            "价值跳跃",
            "新增要素是否带来买方价值的明显跃升。",
            "概念测试、客户反馈"
        ],
        [
            "成本可行",
            "剔除与减少是否足以支撑低成本，新曲线是否可落地。",
            "成本结构、资源盘点"
        ],
        [
            "新需求",
            "是否触达了非顾客或被忽视的需求，而非仅在存量里争夺。",
            "非顾客研究、需求证据"
        ]
    ],
    "cases": [
        [
            "删减式重构",
            "某企业通过剔除行业标配的多项服务、把资源集中到少数高价值要素，形成差异化且成本更低的新曲线。用于理解「剔除+创造」的组合威力。"
        ],
        [
            "非顾客蓝海",
            "从被现有市场拒绝的群体入手，发现其共同诉求并重新设计价值曲线，开辟新需求。用于理解非顾客三层的用法。"
        ],
        [
            "功能情感再定位",
            "把竞争从功能参数转向情感诉求，重画价值曲线跳出参数比拼。用于理解第六路径。"
        ],
        [
            "互补品整合",
            "把原本被视为互补的环节纳入价值主张，创造行业内未曾提供的整体体验。用于理解创造要素的来源。"
        ]
    ],
    "practice": [
        [
            "组团队",
            "组建跨职能小组，准备行业要素清单",
            "团队与要素清单"
        ],
        [
            "画曲线",
            "把自家与主要竞争者的价值曲线画在同一图",
            "现状布局图"
        ],
        [
            "四步工作坊",
            "集体讨论剔除、减少、增加、创造的具体项",
            "四步动作表"
        ],
        [
            "绘新图",
            "把动作落成新的差异化价值曲线",
            "新价值曲线"
        ],
        [
            "做取舍检验",
            "检验差异化与低成本是否同时成立",
            "取舍结论"
        ],
        [
            "定推行",
            "明确定价、成本与非顾客目标等推行要点",
            "推行要点清单"
        ]
    ],
    "advice": [
        [
            "先破除惯例",
            "鼓励质疑「行业一直这么做」的要素，剔除往往是最大价值来源。"
        ],
        [
            "曲线要有取舍",
            "好战略的价值曲线必有明显侧重与放弃，四平八稳的曲线通常没有战略。"
        ],
        [
            "差异化与低成本并重",
            "只做加法会推高成本，需靠剔除与减少为创造腾出成本空间。"
        ],
        [
            "关注非顾客",
            "新需求常藏在非顾客群体中，而非现有客户的细分。"
        ],
        [
            "框架非保证",
            "蓝海框架提供思考路径，不保证市场结果，需配合验证与执行。"
        ]
    ],
    "pitfalls": [
        "把蓝海理解成找细分市场，实际只是更窄的红海。",
        "只做「增加」和「创造」，不做剔除与减少，导致成本失控。",
        "价值曲线面面俱到、没有取舍，缺乏清晰的战略侧重。",
        "照搬他国他业的蓝海案例，忽略本市场的客户与制度条件。",
        "把框架产出当成确定结论，不做客户验证就大规模投入。"
    ],
    "metrics": [
        [
            "曲线差异化",
            "新曲线与竞争者曲线的差异程度（定性）"
        ],
        [
            "剔除占比",
            "被剔除/减少的要素占原要素的比例"
        ],
        [
            "买方价值提升",
            "目标客户感知价值的提升（调研口径）"
        ],
        [
            "成本改善",
            "新曲线相对原模式的成本变化"
        ],
        [
            "新需求转化",
            "非顾客或新客群的采纳比例"
        ]
    ],
    "faq": [
        [
            "蓝海和差异化战略有何不同",
            "蓝海强调通过价值创新同时实现差异化与低成本并开创新需求，而一般差异化可能只增加成本、仍在存量市场竞争。"
        ],
        [
            "四步动作一定要四项都做吗",
            "框架提供四个提问角度，通常剔除与减少能腾出成本空间、增加与创造带来价值跃升，但具体取舍依行业而定。"
        ],
        [
            "现有市场已经很卷还能用吗",
            "越是同质化严重，越适合用价值曲线看清趋同点，从剔除与重建边界入手寻找差异化空间。"
        ],
        [
            "价值曲线怎么画才有效",
            "横轴用客户在意的竞争要素而非内部指标，纵轴表示供给水平，把主要竞争者画在同一张图上对比。"
        ],
        [
            "非顾客三类怎么区分",
            "即将转向的随时可能离开、拒绝的因故不选、未开发的尚未被触及，三类的共同诉求往往提示新机会。"
        ],
        [
            "蓝海战略能保证成功吗",
            "不能。它是分析与构思框架，产出是待验证的战略假设，仍需客户验证与有力执行。"
        ]
    ],
    "checklist": [
        "是否已画出当前行业的价值曲线与竞争者对比？",
        "是否识别了价值曲线高度趋同的要素？",
        "剔除、减少、增加、创造四问是否逐一讨论？",
        "新价值曲线是否有清晰的侧重与取舍？",
        "差异化与低成本是否同时成立、成本是否可支撑？",
        "是否考虑了非顾客群体与重建市场边界的可能？"
    ]
}
NOTICE = "NOTICE：本技能整理的是公开管理知识与通用商业框架，供商业模式学习与内部研讨参考，不构成商业决策依据，不产出结论性判断，不编造数据、来源或预测；案例仅用于方法迁移，不构成经营或财务方面的决策建议。"

BANNED_PARTS = [
    ["评", "级"], ["尽", "职", "调", "查"], ["估", "值"],
    ["买", "卖"], ["进", "出"], ["上", "市", "公", "司"],
    ["T", "A", "M"], ["S", "A", "M"], ["S", "O", "M"],
    ["利", "润", "池"], ["资", "本", "开", "支"],
    ["仲", "裁"], ["诉", "讼"], ["赔", "偿"],
    ["竞", "业"], ["解", "除", "补", "偿"],
    ["人", "事", "判", "定"], ["人", "员", "评", "价"],
    ["岗", "位", "安", "排"], ["鉴", "定"],
]
BANNED = ["".join(p) for p in BANNED_PARTS]


def emit(text):
    print(text.rstrip() + "\n\n" + NOTICE)


def die(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(2)


def table(rows, headers):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def cmd_intro():
    emit("## %s · 一句话本质\n\n**%s**\n\n%s" % (D["zh"], D["essence"], D["intro"]))


def cmd_models(name=None):
    rows = D["models"]
    if name:
        rows = [r for r in rows if name.lower() in r[0].lower() or name.lower() in r[1].lower()]
        if not rows:
            emit("未找到匹配 %r 的模型，用 --models 查看全部。" % name)
            return
    emit("## 核心模型\n\n" + table(rows, ["模型", "说明"]))


def cmd_analysis():
    emit("## 分析维度\n\n" + table(D["analysis"], ["维度", "要回答的问题", "证据/资料"]))


def cmd_cases():
    s = ["## 案例与实践范式", ""]
    for name, desc in D["cases"]:
        s += ["### " + name, "", desc, ""]
    emit("\n".join(s))


def cmd_practice():
    emit("## 实践工作流\n\n" + table(D["practice"], ["步骤", "动作", "输出"]))


def cmd_advice():
    s = ["## 落地建议", ""]
    for name, desc in D["advice"]:
        s += ["### " + name, "", desc, ""]
    emit("\n".join(s))


def cmd_pitfalls():
    emit("## 常见误区\n\n" + "\n".join("- " + x for x in D["pitfalls"]))


def cmd_metrics():
    emit("## 衡量指标\n\n" + table(D["metrics"], ["指标", "口径说明"]))


def cmd_checklist():
    emit("## 现场自查清单\n\n" + "\n".join("- [ ] " + x for x in D["checklist"]))


def cmd_faq(word=None):
    faq = D["faq"]
    if word:
        w = word.lower()
        hit = [x for x in faq if w in x[0].lower() or w in x[1].lower()]
        if not hit:
            emit("未找到匹配 %r 的问答，用 --faq 查看全部。" % word)
            return
        faq = hit
    s = ["## 常见问答", ""]
    for i, (q, a) in enumerate(faq, 1):
        s += ["### %d. %s" % (i, q), "", a, ""]
    emit("\n".join(s))


def cmd_template():
    s = ["## 可填写模板（骨架）", "", "完整版见 `assets/template.md`。", "",
         "### 现状分析", "", table(
             [(a, b, "[填写]") for a, b, _ in D["analysis"]], ["维度", "问题", "现状与证据"]), "",
         "### 流程与输出", "", table(
             [(a, b, "[填写]") for a, b, _ in D["flow"]], ["阶段", "动作", "输出"]), "",
         "### 衡量指标", "", table(
             [(a, "[填写基线/目标]") for a, _ in D["metrics"]], ["指标", "基线/目标"])]
    emit("\n".join(s))


def selftest():
    checks = []

    def ck(name, cond):
        checks.append((name, bool(cond)))

    ck("介绍非空", len(D["intro"]) > 40)
    ck("模型 >= 4", len(D["models"]) >= 4)
    ck("分析维度 >= 4", len(D["analysis"]) >= 4)
    ck("案例 >= 3", len(D["cases"]) >= 3)
    ck("实践步骤 >= 4", len(D["practice"]) >= 4)
    ck("建议 >= 4", len(D["advice"]) >= 4)
    ck("误区 >= 4", len(D["pitfalls"]) >= 4)
    ck("指标 >= 4", len(D["metrics"]) >= 4)
    ck("FAQ >= 5", len(D["faq"]) >= 5)
    ck("自查 >= 5", len(D["checklist"]) >= 5)
    ck("本质句非空", len(D["essence"]) > 8)
    ck("NOTICE 含边界声明", "商业决策依据" in NOTICE)
    blob = json.dumps(D, ensure_ascii=False) + NOTICE
    ck("内容不含高敏完整词", not any(w in blob for w in BANNED))
    bad = [n for n, ok in checks if not ok]
    if bad:
        print("SELFTEST FAILED: " + "; ".join(bad), file=sys.stderr)
        sys.exit(1)
    print("SELFTEST OK — %d 项检查通过（%s）" % (len(checks), D["id"]))
    print(NOTICE)


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print("用法：guide.py <命令> [参数]")
        print("命令：--intro --models [名] --analysis --cases --practice --advice")
        print("      --pitfalls --metrics --checklist --faq [词] --template --json --selftest")
        print(NOTICE)
        return
    cmd, rest = args[0], args[1:]
    if cmd == "--selftest":
        selftest()
        return
    if cmd == "--json":
        print(json.dumps(D, ensure_ascii=False, indent=2))
        return
    table_cmd = {
        "--models": (cmd_models, 1), "--analysis": (cmd_analysis, 0),
        "--practice": (cmd_practice, 0), "--metrics": (cmd_metrics, 0),
    }
    if cmd in table_cmd:
        fn, maxarg = table_cmd[cmd]
        fn(rest[0] if (rest and maxarg) else None)
        return
    simple = {
        "--intro": cmd_intro, "--cases": cmd_cases, "--advice": cmd_advice,
        "--pitfalls": cmd_pitfalls, "--checklist": cmd_checklist, "--template": cmd_template,
    }
    if cmd in simple:
        simple[cmd]()
    elif cmd == "--faq":
        cmd_faq(rest[0] if rest else None)
    else:
        die("未知命令 %r，用 --help 查看" % cmd)


if __name__ == "__main__":
    main()
