#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""开店选址评估 · 交付自检脚本 store_check.py

对选址评分表 / 评估报告 / 财务测算做三合一校验：数据字段完整性、红旗一票否决、财务口径。
只读、无网络、纯标准库实现。

退出码约定：
  0 = 通过
  1 = 校验不通过（字段缺项，或命中红旗）
  2 = 输入不足（文件不存在、未提供文件或内容为空）

用法：
  python3 scripts/store_check.py --file 评分表.md --mode report
  python3 scripts/store_check.py --file 评估报告.md --mode redflag --json
  python3 scripts/store_check.py --file 报告.md --ratio 0.28 --mode finance
"""
import argparse
import json
import os
import re
import sys

EXIT_OK, EXIT_FAIL, EXIT_INPUT = 0, 1, 2

DEFAULT_REQUIRED = ["业态", "租金", "面积", "客流", "竞品", "租售比", "保本", "结论"]

REDFLAG_RULES = [
    ("无法办证 / 证照受限", r"(无法办证|不能办证|证照.{0,4}受限|业态限制.{0,6}禁止)"),
    ("产权纠纷 / 权属不明", r"(产权纠纷|权属不明|抵押未解除|二手转租未授权)"),
    ("租售比超阈值", r"租售比[^。；\n]{0,12}(2[6-9]|[3-9]\d)%"),
    ("消防不达标", r"消防[^。；\n]{0,8}(不达标|不合格|无法验收|占用疏散)"),
    ("转让方债权债务未清", r"(债权债务|欠费|欠租)[^。；\n]{0,8}(未清|不明|待核)"),
]

HARD_RED = ["无法办证", "产权纠纷", "一票否决"]


def read_text(path):
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            txt = fh.read()
    except Exception:
        return None
    return txt if txt.strip() else None


def check_fields(text, required):
    missing = [k for k in required if k not in text]
    red = sorted({w for w in HARD_RED if w in text})
    return missing, red


def check_redflag(text):
    return [{"红旗项": n, "判据": p} for n, p in REDFLAG_RULES if re.search(p, text)]


def check_finance(ratio):
    if ratio is None:
        return None
    if ratio > 0.25:
        return {"租售比": round(ratio, 4), "阈值": 0.25, "判定": "超阈值·红旗"}
    return {"租售比": round(ratio, 4), "阈值": 0.25, "判定": "在阈值内"}


def main(argv=None):
    ap = argparse.ArgumentParser(description="开店选址评估 · 交付自检脚本")
    ap.add_argument("--file", required=True, help="待校验的文本或 Markdown 报告路径")
    ap.add_argument("--mode", default="report", choices=["report", "redflag", "finance"])
    ap.add_argument("--required", default="", help="自定义必填字段，逗号分隔")
    ap.add_argument("--ratio", type=float, default=None, help="年租金 / 年营业额，用于租售比判定")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    text = read_text(args.file)
    if text is None:
        detail = "文件不存在或内容为空，请补齐字段后断点续跑，勿重试同一错误输入"
        print(json.dumps({"exit": EXIT_INPUT, "status": "输入不足", "detail": detail},
                         ensure_ascii=False, indent=2) if args.json else detail)
        return EXIT_INPUT

    if args.mode == "redflag":
        hits = check_redflag(text)
        code = EXIT_FAIL if hits else EXIT_OK
        result = {"exit": code, "mode": "redflag", "红旗": hits,
                  "status": "校验不通过" if code else "通过"}
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("[%s] 红旗扫描：命中 %d 项" % (result["status"], len(hits)))
            for h in hits:
                print("  - %s → 一票否决，不得因总分高而放行" % h["红旗项"])
        return code

    if args.mode == "finance":
        fin = check_finance(args.ratio)
        if fin is None:
            detail = "finance 模式需提供 --ratio（年租金 / 年营业额）"
            print(json.dumps({"exit": EXIT_INPUT, "status": "输入不足", "detail": detail},
                             ensure_ascii=False, indent=2) if args.json else detail)
            return EXIT_INPUT
        code = EXIT_FAIL if fin["判定"].startswith("超阈值") else EXIT_OK
        result = {"exit": code, "mode": "finance", "财务": fin,
                  "status": "校验不通过" if code else "通过"}
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("[%s] 租售比 %.2f%%（阈值 25%%）→ %s"
                  % (result["status"], fin["租售比"] * 100, fin["判定"]))
        return code

    required = [s.strip() for s in args.required.split(",") if s.strip()] or DEFAULT_REQUIRED
    missing, red = check_fields(text, required)
    code = EXIT_FAIL if (missing or red) else EXIT_OK
    result = {"exit": code, "mode": "report", "必填字段": required,
              "缺项": missing, "红线命中": red, "status": "校验不通过" if code else "通过"}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("[%s] 数据字段自检：缺项 %d 个，红线命中 %d 个"
              % (result["status"], len(missing), len(red)))
        for m in missing:
            print("  - 缺字段：%s（无来源不落数字，标【待核：说明】）" % m)
        for r in red:
            print("  - 红线：%s（一票否决，不给可签结论）" % r)
    return code


if __name__ == "__main__":
    sys.exit(main())
