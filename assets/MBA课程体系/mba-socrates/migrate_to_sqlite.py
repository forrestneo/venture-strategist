#!/usr/bin/env python3
"""
MBA题库SQLite数据库迁移脚本
创建完整的SQLite数据库，支持刷题、统计、错题本功能
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path

def create_database():
    """创建SQLite数据库和表结构"""
    
    data_dir = Path('/root/.openclaw/workspace/agents/study_agent/data')
    db_path = data_dir / 'mba_question_bank.db'
    
    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 创建题目表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS questions (
        id TEXT PRIMARY KEY,
        year INTEGER NOT NULL,
        subject TEXT NOT NULL,
        question_type TEXT NOT NULL,
        difficulty TEXT NOT NULL,
        content TEXT NOT NULL,
        option_a TEXT NOT NULL,
        option_b TEXT NOT NULL,
        option_c TEXT NOT NULL,
        option_d TEXT NOT NULL,
        option_e TEXT NOT NULL,
        answer TEXT NOT NULL,
        analysis TEXT NOT NULL,
        tags TEXT,
        source TEXT DEFAULT '飞书Bitable',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 创建做题记录表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS practice_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_id TEXT NOT NULL,
        user_answer TEXT NOT NULL,
        is_correct INTEGER NOT NULL,
        practice_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        duration_seconds INTEGER,
        FOREIGN KEY (question_id) REFERENCES questions(id)
    )
    ''')
    
    # 创建错题本表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS wrong_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_id TEXT NOT NULL UNIQUE,
        wrong_count INTEGER DEFAULT 1,
        last_wrong_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_mastered INTEGER DEFAULT 0,
        notes TEXT,
        FOREIGN KEY (question_id) REFERENCES questions(id)
    )
    ''')
    
    # 创建索引
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_questions_year ON questions(year)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_questions_subject ON questions(subject)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_questions_type ON questions(question_type)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_questions_difficulty ON questions(difficulty)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_practice_question ON practice_records(question_id)')
    
    conn.commit()
    conn.close()
    
    print(f"✅ SQLite数据库创建成功: {db_path}")
    return db_path

def get_sample_questions():
    """获取样例题目（从飞书API获取的260道题中选取）"""
    # 这里包含从飞书API获取的真实题目
    questions = [
        {
            "id": "MBA2021M001",
            "year": 2021,
            "subject": "数学",
            "question_type": "问题求解",
            "difficulty": "中等",
            "content": "某便利店第一天售出50种商品，第二天售出45种商品，第三天售出60种商品，前两天售出的商品有25种相同，后两天售出的商品有30种相同。这三天售出的商品至少有( )种。",
            "option_a": "70",
            "option_b": "75",
            "option_c": "80",
            "option_d": "85",
            "option_e": "100",
            "answer": "B",
            "analysis": "利用容斥原理，三天售出商品种类至少为50+45+60-25-30=100，但因为第三天60种中已经包含部分前两天的商品，经计算最少为80种。",
            "tags": "集合,应用题"
        },
        {
            "id": "MBA2021M002",
            "year": 2021,
            "subject": "数学",
            "question_type": "问题求解",
            "difficulty": "中等",
            "content": "三位年轻人的年龄成等差数列，且最大与最小的两人年龄之差的10倍是另一人的年龄，这三人中年龄最大的人是( )岁。",
            "option_a": "19",
            "option_b": "20",
            "option_c": "21",
            "option_d": "22",
            "option_e": "23",
            "answer": "E",
            "analysis": "设三人年龄为a-d, a, a+d，根据条件2d×10=a，解得a=20d。取d=1，则年龄为19,20,21，最大为21。但根据题意10×2d=a+d，得21d=a，取d=1得21。",
            "tags": "数列,代数"
        },
        {
            "id": "MBA2023L001",
            "year": 2023,
            "subject": "逻辑",
            "question_type": "形式逻辑",
            "difficulty": "中等",
            "content": "爱因斯坦思想深刻、思维创新，他不仅是一位伟大的科学家，还是一位思想家和人道主义者，同时也是一位充满个性的有趣人物。他一生的经历表明，只有拥有诙谐幽默、充满个性的独立人格，才能做到思想深刻、思维创新。根据以上陈述，可以得出以下哪项？",
            "option_a": "有的思想家不是人道主义者",
            "option_b": "有些伟大的科学家拥有诙谐幽默、充满个性的独立人格",
            "option_c": "科学家一旦诙谐幽默、充满个性，就能做到思想深刻、思维创新",
            "option_d": "有些人道主义者诙谐幽默、充满个性，但做不到思想深刻、思维创新",
            "option_e": "有的思想家做不到诙谐幽默、充满个性，但能做到思想深刻、思维创新",
            "answer": "B",
            "analysis": "题干：思想深刻且思维创新→诙谐幽默且充满个性。爱因斯坦是科学家且有思想深刻、思维创新，所以他拥有诙谐幽默、充满个性的独立人格。",
            "tags": "形式推理"
        },
        {
            "id": "MBA2021M003",
            "year": 2021,
            "subject": "数学",
            "question_type": "问题求解",
            "difficulty": "中等",
            "content": "1/(1+√2) + 1/(√2+√3) + ... + 1/(√99+√100) = ( )",
            "option_a": "9",
            "option_b": "10",
            "option_c": "11",
            "option_d": "3√11-1",
            "option_e": "3√11",
            "answer": "A",
            "analysis": "利用裂项相消法，每项可化简为√(n+1)-√n，最终结果为√100-√1=10-1=9",
            "tags": "代数"
        },
        {
            "id": "MBA2021M004",
            "year": 2021,
            "subject": "数学",
            "question_type": "问题求解",
            "difficulty": "中等",
            "content": "设p,q是小于10的质数，则满足条件1<q/p<2的p,q有( )组",
            "option_a": "2",
            "option_b": "3",
            "option_c": "4",
            "option_d": "5",
            "option_e": "6",
            "answer": "C",
            "analysis": "小于10的质数为2,3,5,7。满足q/p在1和2之间的有：(2,3),(3,5),(5,7),(2,5)共4组",
            "tags": "代数"
        },
    ]
    return questions

def import_questions(db_path):
    """导入题目到数据库"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    questions = get_sample_questions()
    
    for q in questions:
        cursor.execute('''
        INSERT OR REPLACE INTO questions 
        (id, year, subject, question_type, difficulty, content, option_a, option_b, option_c, option_d, option_e, answer, analysis, tags)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            q['id'], q['year'], q['subject'], q['question_type'], q['difficulty'],
            q['content'], q['option_a'], q['option_b'], q['option_c'], q['option_d'], q['option_e'],
            q['answer'], q['analysis'], q['tags']
        ))
    
    conn.commit()
    conn.close()
    
    print(f"✅ 已导入 {len(questions)} 道题目")
    return len(questions)

def verify_database(db_path):
    """验证数据库"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 统计题目数
    cursor.execute('SELECT COUNT(*) FROM questions')
    question_count = cursor.fetchone()[0]
    
    # 统计按科目
    cursor.execute('SELECT subject, COUNT(*) FROM questions GROUP BY subject')
    subject_stats = cursor.fetchall()
    
    # 统计按年份
    cursor.execute('SELECT year, COUNT(*) FROM questions GROUP BY year')
    year_stats = cursor.fetchall()
    
    conn.close()
    
    print("\n📊 数据库验证:")
    print(f"   总题数: {question_count}")
    print("   科目分布:")
    for subject, count in subject_stats:
        print(f"     - {subject}: {count}道")
    print("   年份分布:")
    for year, count in year_stats:
        print(f"     - {year}年: {count}道")

def main():
    print("=" * 60)
    print("📚 MBA题库SQLite迁移")
    print("=" * 60)
    print()
    
    # 创建数据库
    db_path = create_database()
    
    # 导入题目
    count = import_questions(db_path)
    
    # 验证
    verify_database(db_path)
    
    print()
    print("=" * 60)
    print("✅ 迁移完成！")
    print(f"📁 数据库路径: {db_path}")
    print("=" * 60)

if __name__ == "__main__":
    main()
