#!/usr/bin/env python3
"""彻底修复 socrates_engine.py：添加 is_placeholder 过滤。"""
import os
import sys
import re

# 自动推导 skill 根目录（相对于脚本所在目录）
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(SKILL_DIR, "socrates_engine.py")

with open(FILE, 'r') as f:
    content = f.read()

print(f"原始: {len(content)} 字符, {content.count(chr(10))} 行")
print(f"目标文件: {FILE}")


def add_placeholder_filter(sql_block):
    """给 SQL 查询块添加 is_placeholder = 0 过滤。"""
    if 'is_placeholder' in sql_block:
        return sql_block

    lines = sql_block.split('\n')
    has_where = any('WHERE' in l for l in lines)

    if has_where:
        insert_idx = -1
        for i, l in enumerate(lines):
            if 'ORDER BY' in l or ('LIMIT' in l and i > 0):
                insert_idx = i
                break
        if insert_idx > 0:
            indent = ' ' * (len(lines[insert_idx-1]) - len(lines[insert_idx-1].lstrip()))
            lines.insert(insert_idx, f'{indent}AND is_placeholder = 0\n')
            return '\n'.join(lines)
        else:
            for i in range(len(lines)-1, -1, -1):
                if lines[i].strip():
                    indent = ' ' * (len(lines[i]) - len(lines[i].lstrip()))
                    lines.insert(i+1, f'{indent}AND is_placeholder = 0\n')
                    break
            return '\n'.join(lines)
    else:
        insert_idx = -1
        for i, l in enumerate(lines):
            if 'ORDER BY' in l or 'LIMIT' in l:
                insert_idx = i
                break
        if insert_idx > 0:
            indent = ' ' * (len(lines[insert_idx]) - len(lines[insert_idx].lstrip()))
            lines.insert(insert_idx, f'{indent}WHERE is_placeholder = 0\n')
            return '\n'.join(lines)

    return sql_block


lines = content.split('\n')
new_lines = []
i = 0
changes = 0

while i < len(lines):
    line = lines[i]
    if 'SELECT * FROM questions' in line and 'is_placeholder' not in line:
        sql_lines = [line]
        i += 1
        depth = 1
        while i < len(lines) and depth > 0:
            cl = lines[i]
            sql_lines.append(cl)
            if "'''" in cl:
                depth -= 1
            i += 1

        fixed = add_placeholder_filter('\n'.join(sql_lines))
        new_lines.append(fixed)
        changes += 1
    else:
        new_lines.append(line)
        i += 1

output = '\n'.join(new_lines)

with open(FILE, 'w') as f:
    f.write(output)

print(f"修改: {changes} 处 SQL 查询")
print(f"输出: {len(output)} 字符")

select_count = output.count("SELECT * FROM questions")
filter_count = output.count("is_placeholder = 0")
print(f"\n验证:")
print(f"  SELECT 查询数: {select_count}")
print(f"  is_placeholder 过滤数: {filter_count}")
print(f"  {'✅ 全部已过滤' if select_count == filter_count else f'❌ 还有 {select_count - filter_count} 处未过滤'}")

try:
    compile(output, FILE, 'exec')
    print(f"  ✅ 语法检查通过")
except SyntaxError as e:
    print(f"  ❌ 语法错误: {e}")
