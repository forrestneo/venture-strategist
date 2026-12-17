#!/usr/bin/env python3
"""精确查找题库中的占位题，避免误杀短题。"""
import sqlite3

DB = "/Users/lisy/.hermes/skills/mba-socrates/data/mba_question_bank.db"

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
c = conn.cursor()

c.execute("SELECT COUNT(*) FROM questions")
total = c.fetchone()[0]
print(f"总题数: {total}\n")

# 占位题判定规则（严格）
placeholder_ids = []

# 规则1: content包含"补充题目"
c.execute("SELECT * FROM questions WHERE content LIKE '%补充题目%'")
rows = c.fetchall()
print(f"规则1 (content含'补充题目'): {len(rows)} 道")
for r in rows:
    placeholder_ids.append(r[0])

# 规则2: content是纯编号格式如 "MBA真题2021年数学-补充题01"
c.execute("SELECT * FROM questions WHERE content LIKE 'MBA真题%补充题%'")
rows = c.fetchall()
print(f"规则2 (content含'补充题'): {len(rows)} 道")
for r in rows:
    if r[0] not in placeholder_ids:
        placeholder_ids.append(r[0])

# 规则3: 选项A="选项A" (明显占位格式) - 且排除误伤
c.execute("""
    SELECT * FROM questions 
    WHERE option_a = '选项A' OR option_a = 'A' OR option_a = '选项 A'
       OR option_b = '选项B' OR option_b = 'B'
       OR option_c = '选项C' OR option_c = 'C'
       OR option_d = '选项D' OR option_d = 'D'
       OR option_e = '选项E' OR option_e = 'E'
""")
rows = c.fetchall()
for r in rows:
    if r[0] not in placeholder_ids:
        # 检查是否真的是占位 -- 选项A到E至少3个是占位格式
        opts = [r['option_a'], r['option_b'], r['option_c'], r['option_d'], r['option_e']]
        placeholder_opts = sum(1 for o in opts if o in ['选项A','选项B','选项C','选项D','选项E','A','B','C','D','E','选项 A','选项 B','选项 C','选项 D','选项 E'])
        if placeholder_opts >= 3:
            placeholder_ids.append(r[0])

# 去重并排序
placeholder_ids = sorted(set(placeholder_ids))
print(f"\n去重后总占位题: {len(placeholder_ids)}")

# 确认可用题
available_ids = []
c.execute("SELECT * FROM questions ORDER BY id")
all_rows = c.fetchall()
for r in all_rows:
    if r[0] not in placeholder_ids:
        available_ids.append(r[0])

print(f"可用题: {len(available_ids)} 道")
print(f"占比: {len(available_ids)/total*100:.1f}%\n")

# 展示可用题
print("=== 可用题列表 ===")
for qid in available_ids:
    c.execute("SELECT * FROM questions WHERE id=?", (qid,))
    r = c.fetchone()
    print(f"  {r['id']} | {r['subject']} | {r['question_type']} | {r['difficulty']} | {str(r['content'])[:60]}")

# 展示占位题按年份/科目分布
print("\n=== 占位题按年份分布 ===")
c.execute("""
    SELECT year, subject, COUNT(*) as cnt 
    FROM questions 
    WHERE id IN ({})
    GROUP BY year, subject 
    ORDER BY year, subject
""".format(','.join(['?']*len(placeholder_ids))), placeholder_ids)
for r in c.fetchall():
    print(f"  {r['year']} {r['subject']}: {r['cnt']} 道")

# 展示可用题按年份分布
print("\n=== 可用题按年份分布 ===")
if available_ids:
    c.execute("""
        SELECT year, subject, COUNT(*) as cnt 
        FROM questions 
        WHERE id IN ({})
        GROUP BY year, subject 
        ORDER BY year, subject
    """.format(','.join(['?']*len(available_ids))), available_ids)
    for r in c.fetchall():
        print(f"  {r['year']} {r['subject']}: {r['cnt']} 道")

conn.close()
