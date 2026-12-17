#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clean_pack.py —— 发布前包体清洁脚本（F1 的防复发机制）

用途
----
在打包 / 上传前清除各类平台生成的隐藏文件与缓存，保证包级校验
（validate_skill.py）不会因 `.DS_Store`、`__pycache__` 等文件而失败。

为什么不落 .gitignore
----------------------
本包的禁用文件清单（validate_skill.py 的 FORBIDDEN_PATTERNS）本身就包含
`.gitignore`。若为了防复发而在包内新增 `.gitignore`，会立刻触发校验失败。
因此防复发机制落地在本脚本与发布 checklist，不落地 `.gitignore` 文件。

用法
----
    python3 scripts/clean_pack.py            # 实际清理
    python3 scripts/clean_pack.py --dry-run   # 只报告，不删除
    python3 scripts/clean_pack.py --root <路径>  # 指定包根目录

退出码
------
    0  清洁完成，或本来就没有待清理文件
    1  参数错误 / 根目录不存在
    2  清理过程中出现删除失败

作者：小浣熊肖恩
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys

# 需要清理的文件名（精确匹配，任意目录下）
FORBIDDEN_FILES = (
    ".DS_Store",
    "Thumbs.db",
    "desktop.ini",
)

# 需要清理的目录名（精确匹配，任意目录下）
FORBIDDEN_DIRS = (
    "__pycache__",
    ".pytest_cache",
    ".ipynb_checkpoints",
)

# 需要清理的文件后缀
FORBIDDEN_SUFFIXES = (
    ".pyc",
    ".pyo",
    ".log",
    ".tmp",
)

# 网盘同步产生的临时态文件（子串匹配）
# 注意：真实文件名形如 `.SKILL.md.baiduyun.uploading.cfg`，
# 并非以该串开头，因此必须用子串匹配而非前缀匹配。
FORBIDDEN_SUBSTRINGS = (
    "baiduyun.uploading",
)

# 需要清理但只在显式指定时才处理的运行时数据目录
RUNTIME_DATA_DIRS = (
    "data",
)


def _is_runtime_data_dir(name: str, path: str, clean_data: bool) -> bool:
    """判断是否为运行时数据目录。默认不清理，除非显式开启。"""
    if not clean_data:
        return False
    return name in RUNTIME_DATA_DIRS and os.path.isdir(path)


def scan(root: str, clean_data: bool = False):
    """扫描待清理条目，返回 (目录列表, 文件列表)。"""
    dirs_to_remove: list[str] = []
    files_to_remove: list[str] = []

    for current, dirnames, filenames in os.walk(root):
        # 目录：先记录，再从遍历列表移除，避免重复下行
        for dirname in list(dirnames):
            full = os.path.join(current, dirname)
            if dirname in FORBIDDEN_DIRS or _is_runtime_data_dir(dirname, full, clean_data):
                dirs_to_remove.append(full)
                dirnames.remove(dirname)

        for filename in filenames:
            full = os.path.join(current, filename)
            if filename in FORBIDDEN_FILES:
                files_to_remove.append(full)
                continue
            if filename.endswith(FORBIDDEN_SUFFIXES):
                files_to_remove.append(full)
                continue
            if any(marker in filename for marker in FORBIDDEN_SUBSTRINGS):
                files_to_remove.append(full)
                continue

    return dirs_to_remove, files_to_remove


def relpath(path: str, root: str) -> str:
    """输出相对路径，避免日志暴露本地绝对路径。"""
    return os.path.relpath(path, root)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="发布前清理包体隐藏文件与缓存（不落 .gitignore）"
    )
    parser.add_argument("--root", default=".", help="包根目录，默认当前目录")
    parser.add_argument("--dry-run", action="store_true", help="只报告，不执行删除")
    parser.add_argument(
        "--clean-data",
        action="store_true",
        help="一并清理运行时数据目录（默认关闭，避免误删）",
    )
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print(f"[error] 根目录不存在或不是目录：{relpath(root, os.path.dirname(root))}")
        return 1

    dirs_to_remove, files_to_remove = scan(root, args.clean_data)
    total = len(dirs_to_remove) + len(files_to_remove)

    if total == 0:
        print("[ok] 无需清理，包内未发现隐藏文件、缓存或同步临时态文件。")
        return 0

    print(f"[scan] 发现 {total} 项待清理（目录 {len(dirs_to_remove)}，文件 {len(files_to_remove)}）：")
    for item in dirs_to_remove:
        print(f"  [dir ] {relpath(item, root)}")
    for item in files_to_remove:
        print(f"  [file] {relpath(item, root)}")

    if args.dry_run:
        print("[dry-run] 未执行删除。去掉 --dry-run 后才会真正清理。")
        return 0

    failed = 0
    for item in files_to_remove:
        try:
            os.remove(item)
        except OSError as exc:
            failed += 1
            print(f"  [fail] 删除失败 {relpath(item, root)}：{exc}")
    for item in dirs_to_remove:
        try:
            shutil.rmtree(item)
        except OSError as exc:
            failed += 1
            print(f"  [fail] 删除失败 {relpath(item, root)}：{exc}")

    if failed:
        print(f"[error] 清理完成，但有 {failed} 项失败。")
        return 2

    remaining_dirs, remaining_files = scan(root, args.clean_data)
    if remaining_dirs or remaining_files:
        print(f"[warn] 清理后仍有残留 {len(remaining_dirs) + len(remaining_files)} 项，请检查权限。")
        return 2

    print(f"[ok] 已清理 {total} 项。现在可运行：python3 scripts/validate_skill.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
