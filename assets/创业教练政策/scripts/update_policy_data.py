#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
update_policy_data.py — 政策数据更新脚本（v1.2）

用途：验证、合并、生成政策数据 changelog

输入：YAML 格式的政策数据文件（可多个）
输出：合并后的 YAML + 自动生成的 changelog

依赖：
  pip install pyyaml

使用：
  # 验证单文件
  python scripts/update_policy_data.py validate data/policy-2026-q3.yaml

  # 合并多个文件
  python scripts/update_policy_data.py merge data/*.yaml -o data/merged.yaml

  # 生成 changelog
  python scripts/update_policy_data.py changelog data/old.yaml data/new.yaml -o CHANGELOG.md
"""

import os
import sys
import glob
import json
import argparse
import hashlib
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    print("请先安装依赖：pip install pyyaml", file=sys.stderr)
    sys.exit(1)


# ============================================================
# 政策数据 Schema（与 references/policy-data-schema.md 保持一致）
# ============================================================
SCHEMA = {
    "policy_id": str,         # 唯一标识，如 "sh-2026-09-yingchuang"
    "title": str,             # 政策名
    "city": str,              # 城市：sh/bj/sz/hz/sz/other
    "level": str,             # 国家级/省级/市级/区级
    "department": str,        # 发文单位
    "publish_date": str,      # 发文日期 YYYY-MM-DD
    "deadline": str,          # 申报截止日期 YYYY-MM-DD 或 "rolling"
    "target": list,           # 适用对象：在校生/应届生/毕业2年内/海归/退伍/科技型/小微/...
    "amount": str,            # 金额：具体数字 或 "以官方公告为准"
    "amount_type": str,       # 一次性/按月/按年/免息贷款/贴息
    "url": str,               # 官方公告 URL
    "tags": list,             # 标签：["创业","补贴","AI"]
    "summary": str,           # 一句话摘要
    "status": str,            # open/closing-soon/closed
}


REQUIRED_FIELDS = [
    "policy_id", "title", "city", "level", "department",
    "publish_date", "deadline", "target", "amount", "url"
]


# ============================================================
# 校验
# ============================================================
def validate_policy(p: dict, file: str, line: int) -> List[str]:
    """校验单条政策数据，返回错误列表"""
    errors = []

    # 必填字段
    for field in REQUIRED_FIELDS:
        if field not in p:
            errors.append(f"{file}:{line} - 缺少必填字段: {field}")

    # 类型校验
    for field, expected_type in SCHEMA.items():
        if field in p:
            actual = type(p[field])
            # list 兼容 tuple
            if expected_type is list and actual is tuple:
                continue
            if actual is not expected_type:
                errors.append(
                    f"{file}:{line} - 字段 {field} 类型错误："
                    f"期望 {expected_type.__name__}，实际 {actual.__name__}"
                )

    # policy_id 格式：只允许小写字母、数字、连字符
    if "policy_id" in p:
        pid = str(p["policy_id"])
        import re
        if not re.match(r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$", pid):
            errors.append(
                f"{file}:{line} - policy_id 格式错误：只允许小写字母/数字/连字符，长度 3-64"
            )

    # city 必须是已知城市
    if "city" in p:
        valid_cities = ["sh", "bj", "sz", "hz", "suzhou", "hf", "wh", "cd", "other"]
        if p["city"] not in valid_cities:
            errors.append(
                f"{file}:{line} - city 必须是 {valid_cities} 之一，当前: {p['city']}"
            )

    # 日期格式
    for date_field in ["publish_date", "deadline"]:
        if date_field in p and p[date_field] != "rolling":
            try:
                datetime.strptime(str(p[date_field]), "%Y-%m-%d")
            except ValueError:
                errors.append(
                    f"{file}:{line} - {date_field} 日期格式错误，应为 YYYY-MM-DD 或 'rolling'"
                )

    return errors


def validate_file(filepath: str) -> Tuple[List[str], List[dict]]:
    """校验整个文件，返回 (错误列表, 政策数据列表)"""
    errors = []
    policies = []

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        return [f"{filepath} - YAML 解析错误: {e}"], []
    except Exception as e:
        return [f"{filepath} - 读取错误: {e}"], []

    if not isinstance(data, list):
        return [f"{filepath} - 根节点必须是 list（多条政策）"], []

    for i, p in enumerate(data, start=1):
        if not isinstance(p, dict):
            errors.append(f"{filepath}:{i} - 政策项必须是 dict")
            continue
        errors.extend(validate_policy(p, filepath, i))
        policies.append(p)

    return errors, policies


# ============================================================
# 合并
# ============================================================
def merge_files(input_files: List[str], output_file: str):
    """合并多个 YAML 文件，按 policy_id 去重"""
    seen_ids = set()
    merged = []

    for filepath in input_files:
        errors, policies = validate_file(filepath)
        if errors:
            print(f"⚠️  {filepath} 校验失败，跳过：", file=sys.stderr)
            for e in errors:
                print(f"  {e}", file=sys.stderr)
            continue

        for p in policies:
            pid = p.get("policy_id", "")
            if pid in seen_ids:
                print(f"⚠️  {filepath} 中 policy_id={pid} 重复，跳过", file=sys.stderr)
                continue
            seen_ids.add(pid)
            merged.append(p)

    with open(output_file, "w", encoding="utf-8") as f:
        yaml.dump(merged, f, allow_unicode=True, sort_keys=False, default_flow_style=False)

    print(f"✓ 合并完成：{len(input_files)} 个文件 → {len(merged)} 条政策 → {output_file}")


# ============================================================
# Changelog
# ============================================================
def generate_changelog(old_file: str, new_file: str, output_file: str):
    """对比新旧文件，生成 changelog"""
    _, old_policies = validate_file(old_file)
    _, new_policies = validate_file(new_file)

    old_map = {p["policy_id"]: p for p in old_policies}
    new_map = {p["policy_id"]: p for p in new_policies}

    added = [p for pid, p in new_map.items() if pid not in old_map]
    removed = [p for pid, p in old_map.items() if pid not in new_map]
    updated = []
    for pid in set(old_map.keys()) & set(new_map.keys()):
        old_hash = _hash_policy(old_map[pid])
        new_hash = _hash_policy(new_map[pid])
        if old_hash != new_hash:
            updated.append((old_map[pid], new_map[pid]))

    lines = [f"# 政策数据更新日志\n"]
    lines.append(f"**生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**对比文件**：{old_file} → {new_file}\n")

    if added:
        lines.append(f"## 新增 ({len(added)})\n")
        for p in added:
            lines.append(f"- **{p['policy_id']}** - {p['title']}（{p['city']}，{p['level']}）")
        lines.append("")

    if removed:
        lines.append(f"## 移除 ({len(removed)})\n")
        for p in removed:
            lines.append(f"- **{p['policy_id']}** - {p['title']}（{p['city']}，{p['level']}）")
        lines.append("")

    if updated:
        lines.append(f"## 更新 ({len(updated)})\n")
        for old, new in updated:
            lines.append(f"- **{new['policy_id']}** - {new['title']}")
            for field in SCHEMA.keys():
                if old.get(field) != new.get(field):
                    lines.append(f"  - {field}: `{old.get(field)}` → `{new.get(field)}`")
        lines.append("")

    if not (added or removed or updated):
        lines.append("## 无变化\n")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"✓ Changelog 已生成：{output_file}（新增 {len(added)}、移除 {len(removed)}、更新 {len(updated)}）")


def _hash_policy(p: dict) -> str:
    """计算政策数据的 hash（忽略 updated_at 等元数据）"""
    content = json.dumps(p, sort_keys=True, ensure_ascii=False)
    return hashlib.md5(content.encode("utf-8")).hexdigest()


# ============================================================
# 主流程
# ============================================================
def main():
    parser = argparse.ArgumentParser(
        description="政策数据更新脚本（v1.2）"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # validate
    p_validate = sub.add_parser("validate", help="校验 YAML 文件")
    p_validate.add_argument("file", help="要校验的文件")

    # merge
    p_merge = sub.add_parser("merge", help="合并多个 YAML 文件")
    p_merge.add_argument("files", nargs="+", help="要合并的文件（支持通配符）")
    p_merge.add_argument("-o", "--output", required=True, help="输出文件")

    # changelog
    p_changelog = sub.add_parser("changelog", help="生成 changelog")
    p_changelog.add_argument("old", help="旧版本文件")
    p_changelog.add_argument("new", help="新版本文件")
    p_changelog.add_argument("-o", "--output", required=True, help="输出 changelog 文件")

    args = parser.parse_args()

    if args.command == "validate":
        errors, policies = validate_file(args.file)
        if errors:
            print(f"✗ 校验失败：{len(errors)} 个错误")
            for e in errors:
                print(f"  {e}")
            sys.exit(1)
        print(f"✓ 校验通过：{args.file} ({len(policies)} 条政策)")

    elif args.command == "merge":
        # 通配符展开
        files = []
        for f in args.files:
            expanded = glob.glob(f)
            files.extend(expanded if expanded else [f])
        merge_files(files, args.output)

    elif args.command == "changelog":
        generate_changelog(args.old, args.new, args.output)


if __name__ == "__main__":
    main()
