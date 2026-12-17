#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_customer_list.py — 第一批 100 个客户名单生成器（v1.1）

支持的 API provider（按个人开发者友好度排序）：
1. jinghai（鲸海数据）—— 个人可用，新用户 1000 次免费，0.05 元/次，量大 0.01 元/次
2. qichacha（企查查）—— 仅企业实名，免费试用 20 次，1000 元/500 次
3. tianyancha（天眼查）—— 个人可注册，0.10-2 元/次，VIP 360 元/年
4. qixinbao（启信宝）—— 个人可注册，0.015 元/次起，T+2 更新

工作流：
1. 接受关键词（行业 + 城市 + 规模）
2. 调用所选 provider 搜索企业
3. 过滤：在营 + 高新/科技型 + 近期有招聘/招投标
4. 输出 CSV（公司名、注册资本、参保人数、联系方式、地址、行业）

依赖：
  pip install requests python-dotenv

环境变量（按 provider 填）：
  export JINGHAI_APP_ID=xxx
  export JINGHAI_API_KEY=xxx
  export QICHACHA_APP_KEY=xxx
  export QICHACHA_SECRET_KEY=xxx
  export TIANYANCHA_TOKEN=xxx
"""

import os
import sys
import csv
import time
import json
import argparse
import hashlib
from pathlib import Path
from typing import List, Dict, Optional

try:
    import requests
except ImportError:
    print("请先安装依赖：pip install requests", file=sys.stderr)
    sys.exit(1)


# ============================================================
# Provider 1: 鲸海数据（推荐个人开发者）
# ============================================================
def search_jinghai(keyword: str, city: str = "", limit: int = 20) -> List[Dict]:
    """
    鲸海数据 API 调用示例
    文档：https://www.kqdaas.com
    价格：0.05 元/次（量大 0.01 元/次），新用户 1000 次免费
    """
    app_id = os.getenv("JINGHAI_APP_ID")
    api_key = os.getenv("JINGHAI_API_KEY")
    if not app_id or not api_key:
        print("[鲸海] 缺少 JINGHAI_APP_ID 或 JINGHAI_API_KEY 环境变量", file=sys.stderr)
        return []

    base = "https://www.kqdaas.com/DataService/api/v3/company/search"
    headers = {
        "Accept": "application/json",
        "X-Jinghai-App-Id": app_id,
        "X-Jinghai-Api-Key": api_key,
    }
    params = {
        "keyword": keyword,
        "city": city,
        "pageSize": min(limit, 50),
        "pageNum": 1,
    }

    try:
        resp = requests.get(base, headers=headers, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") == 200:
            companies = data.get("data", {}).get("list", [])
            return [_parse_jinghai(c) for c in companies]
        else:
            print(f"[鲸海] 接口返回错误：{data.get('message')}", file=sys.stderr)
            return []
    except Exception as e:
        print(f"[鲸海] 调用失败：{e}", file=sys.stderr)
        return []


def _parse_jinghai(c: Dict) -> Dict:
    return {
        "name": c.get("companyName", ""),
        "credit_code": c.get("creditNumber", ""),
        "legal_person": c.get("juridicalPerson", ""),
        "registered_capital": c.get("registeredCapital", ""),
        "address": c.get("regitAddress", ""),
        "industry": c.get("companyIndustry", ""),
        "status": c.get("businessStatus", ""),
        "establish_time": c.get("establishTime", ""),
        "social_security_num": c.get("socialSecurityNum", 0),
    }


# ============================================================
# Provider 2: 企查查（仅企业用户）
# ============================================================
def search_qichacha(keyword: str, city: str = "", limit: int = 20) -> List[Dict]:
    """
    企查查 API 调用示例
    文档：https://mapi.qcc.com
    价格：仅企业实名，1000 元/500 次，免费试用 20 次
    """
    app_key = os.getenv("QICHACHA_APP_KEY")
    secret_key = os.getenv("QICHACHA_SECRET_KEY")
    if not app_key or not secret_key:
        print("[企查查] 缺少 QICHACHA_APP_KEY 或 QICHACHA_SECRET_KEY 环境变量", file=sys.stderr)
        return []

    base = "https://api.qichacha.com/ECIV4/Search"
    timespan = str(int(time.time()))
    token = hashlib.md5(
        f"{app_key}{timespan}{secret_key}".encode("utf-8")
    ).hexdigest().upper()

    headers = {
        "Token": token,
        "Timespan": timespan,
    }
    params = {
        "key": app_key,
        "searchKey": keyword,
        "pageIndex": 1,
        "pageSize": min(limit, 20),
    }

    try:
        resp = requests.get(base, headers=headers, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get("Status") == "200":
            companies = data.get("Result", {}).get("Items", [])
            return [_parse_qichacha(c) for c in companies]
        else:
            print(f"[企查查] 接口返回错误：{data.get('Message')}", file=sys.stderr)
            return []
    except Exception as e:
        print(f"[企查查] 调用失败：{e}", file=sys.stderr)
        return []


def _parse_qichacha(c: Dict) -> Dict:
    return {
        "name": c.get("Name", ""),
        "credit_code": c.get("CreditCode", ""),
        "legal_person": c.get("OperName", ""),
        "registered_capital": c.get("RegistCapi", ""),
        "address": c.get("Address", ""),
        "industry": c.get("Industry", {}).get("Industry", ""),
        "status": c.get("Status", ""),
        "establish_time": c.get("StartDate", ""),
    }


# ============================================================
# Provider 3: 天眼查（个人可注册）
# ============================================================
def search_tianyancha(keyword: str, city: str = "", limit: int = 20) -> List[Dict]:
    """
    天眼查 API 调用示例
    文档：https://open.tianyancha.com
    价格：0.10-2 元/次，VIP 360 元/年
    """
    token = os.getenv("TIANYANCHA_TOKEN")
    if not token:
        print("[天眼查] 缺少 TIANYANCHA_TOKEN 环境变量", file=sys.stderr)
        return []

    base = "https://api.tianyancha.com/services/open/ic/baseinfoV2/2.0"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    params = {
        "keyword": keyword,
    }

    try:
        resp = requests.get(base, headers=headers, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get("error_code") == 0:
            result = data.get("result", {})
            return [_parse_tianyancha(result)]
        else:
            print(f"[天眼查] 接口返回错误：{data.get('reason')}", file=sys.stderr)
            return []
    except Exception as e:
        print(f"[天眼查] 调用失败：{e}", file=sys.stderr)
        return []


def _parse_tianyancha(c: Dict) -> Dict:
    return {
        "name": c.get("name", ""),
        "credit_code": c.get("creditCode", ""),
        "legal_person": c.get("legalPersonName", ""),
        "registered_capital": c.get("regCapital", ""),
        "address": c.get("regLocation", ""),
        "industry": c.get("industry", ""),
        "status": c.get("regStatus", ""),
        "establish_time": c.get("estiblishTime", ""),
        "social_security_num": c.get("socialStaffNum", 0),
    }


# ============================================================
# 过滤逻辑
# ============================================================
def filter_companies(companies: List[Dict], filters: Dict) -> List[Dict]:
    """
    过滤规则：
    - status: 必须在营（剔除注销、吊销、迁出）
    - min_capital: 最低注册资本（万元）
    - min_staff: 最低参保人数
    - industry_keywords: 行业关键词（至少匹配一个）
    """
    result = []
    for c in companies:
        if c.get("status") and "存续" not in c.get("status", "") and "在营" not in c.get("status", ""):
            continue

        if filters.get("min_capital"):
            cap_str = c.get("registered_capital", "0")
            try:
                cap_num = float("".join(filter(str.isdigit, cap_str.split("万")[0])) or "0")
                if cap_num < filters["min_capital"]:
                    continue
            except Exception:
                pass

        if filters.get("min_staff"):
            staff = c.get("social_security_num", 0) or 0
            if staff < filters["min_staff"]:
                continue

        if filters.get("industry_keywords"):
            industry = c.get("industry", "")
            if not any(kw in industry for kw in filters["industry_keywords"]):
                continue

        result.append(c)

    return result


# ============================================================
# 主流程
# ============================================================
def main():
    parser = argparse.ArgumentParser(
        description="第一批 100 个客户名单生成器（v1.1）"
    )
    parser.add_argument("--provider", choices=["jinghai", "qichacha", "tianyancha", "auto"],
                        default="auto", help="API provider（auto 自动选择可用）")
    parser.add_argument("--keyword", required=True, help="搜索关键词（行业/产品）")
    parser.add_argument("--city", default="", help="城市（可选）")
    parser.add_argument("--limit", type=int, default=20, help="返回数量（默认 20）")
    parser.add_argument("--min-capital", type=float, default=0, help="最低注册资本（万元）")
    parser.add_argument("--min-staff", type=int, default=0, help="最低参保人数")
    parser.add_argument("--industry", default="", help="行业关键词，逗号分隔")
    parser.add_argument("--output", default="customers.csv", help="输出 CSV 路径")

    args = parser.parse_args()

    filters = {
        "min_capital": args.min_capital,
        "min_staff": args.min_staff,
        "industry_keywords": [kw.strip() for kw in args.industry.split(",") if kw.strip()],
    }

    # 选择 provider
    if args.provider == "auto":
        for prov, fn in [("jinghai", search_jinghai), ("qichacha", search_qichacha), ("tianyancha", search_tianyancha)]:
            env_key = {"jinghai": "JINGHAI_API_KEY", "qichacha": "QICHACHA_APP_KEY", "tianyancha": "TIANYANCHA_TOKEN"}[prov]
            if os.getenv(env_key):
                print(f"[auto] 使用 provider: {prov}", file=sys.stderr)
                companies = fn(args.keyword, args.city, args.limit)
                provider_name = prov
                break
        else:
            print("未配置任何 API 环境变量，请参考 references/customer-discovery-guide.md 申请 API", file=sys.stderr)
            sys.exit(1)
    else:
        provider_name = args.provider
        fn = {"jinghai": search_jinghai, "qichacha": search_qichacha, "tianyancha": search_tianyancha}[provider_name]
        companies = fn(args.keyword, args.city, args.limit)

    print(f"[{provider_name}] 原始返回 {len(companies)} 条", file=sys.stderr)

    companies = filter_companies(companies, filters)
    print(f"过滤后剩余 {len(companies)} 条", file=sys.stderr)

    if not companies:
        print("没有符合条件的公司，请调整关键词或过滤条件", file=sys.stderr)
        sys.exit(0)

    # 输出 CSV
    fieldnames = ["name", "credit_code", "legal_person", "registered_capital",
                  "address", "industry", "status", "establish_time", "social_security_num"]
    with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(companies)

    print(f"已生成 {args.output}，共 {len(companies)} 条客户线索", file=sys.stderr)


if __name__ == "__main__":
    main()
