#!/usr/bin/env python3
"""清洗MBA题库：标记占位题，更新引擎排除逻辑。"""
import sqlite3

DB = "/Users/lisy/.hermes/skills/mba-socrates/data/mba_question_bank.db"

conn = sqlite3.connect(DB)
c = conn.cursor()

# 先检查有没有 is_placeholder 列
c.execute("PRAGMA table_info(questions)")
cols = [r[1] for r in c.fetchall()]

if 'is_placeholder' not in cols:
    print("新增 is_placeholder 列...")
    c.execute("ALTER TABLE questions ADD COLUMN is_placeholder INTEGER DEFAULT 0")
    conn.commit()
else:
    print("is_placeholder 列已存在，跳过")

# 标记占位题
placeholders = []

# 规则1: content包含"补充题目"
c.execute("SELECT id FROM questions WHERE content LIKE '%补充题目%'")
for r in c.fetchall():
    placeholders.append(r[0])

# 规则2: content包含"-补充题"
c.execute("SELECT id FROM questions WHERE content LIKE 'MBA真题%补充题%'")
for r in c.fetchall():
    if r[0] not in placeholders:
        placeholders.append(r[0])

# 规则3: 至少3个选项是占位格式
c.execute("""
    SELECT id, option_a, option_b, option_c, option_d, option_e 
    FROM questions
""")
for r in c.fetchall():
    if r[0] not in placeholders:
        opts = [r[1], r[2], r[3], r[4], r[5]]
        placeholders_count = sum(1 for o in opts if o in ['选项A','选项B','选项C','选项D','选项E','A','B','C','D','E','选项 A','选项 B','选项 C','选项 D','选项 E'])
        if placeholders_count >= 3:
            placeholders.append(r[0])

placeholders = sorted(set(placeholders))
print(f"待标记占位题: {len(placeholders)} 道")

# 执行标记
c.execute("UPDATE questions SET is_placeholder = 0")
placeholders_str = ','.join(['?']*len(placeholders))
c.execute(f"UPDATE questions SET is_placeholder = 1 WHERE id IN ({placeholders_str})", placeholders)
conn.commit()

# 验证
c.execute("SELECT COUNT(*) FROM questions WHERE is_placeholder = 1")
marked = c.fetchone()[0]
c.execute("SELECT COUNT(*) FROM questions WHERE is_placeholder = 0")
available = c.fetchone()[0]
c.execute("SELECT COUNT(*) FROM questions")
total = c.fetchone()[0]

print(f"\n✅ 清洗完成!")
print(f"   总题数: {total}")
print(f"   占位题: {marked} (已标记, 出题时会跳过)")
print(f"   可用题: {available}")

# 检查2022M002是否被误标记
c.execute("SELECT id, content, is_placeholder FROM questions WHERE id='MBA2022M002'")
r = c.fetchone()
print(f"\n   检查 MBA2022M002 ({r[1][:30]}...): is_placeholder={r[2]} → {'✅ 正常' if r[2]==0 else '❌ 误杀'}")

conn.close()
