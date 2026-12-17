#!/usr/bin/env python3
"""
首次使用建库脚本
从 seed.json 创建 SQLite 数据库 mba_question_bank.db
"""

import json
import sqlite3
from pathlib import Path

def setup_database():
    """从 seed.json 创建数据库"""
    skill_dir = Path(__file__).parent.parent
    seed_path = skill_dir / 'data' / 'seed.json'
    db_path = skill_dir / 'data' / 'mba_question_bank.db'
    
    if db_path.exists():
        print(f"✅ 数据库已存在: {db_path}")
        return
    
    if not seed_path.exists():
        print(f"❌ 找不到 seed.json: {seed_path}")
        return
    
    print(f"📦 读取题库数据: {seed_path}")
    with open(seed_path, 'r', encoding='utf-8') as f:
        questions = json.load(f)
    
    print(f"📊 共 {len(questions)} 道题目")
    
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL")
    cursor = conn.cursor()
    
    # 创建 questions 表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id TEXT PRIMARY KEY,
            year INTEGER,
            subject TEXT,
            question_type TEXT,
            difficulty TEXT,
            content TEXT,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            option_e TEXT,
            answer TEXT,
            analysis TEXT,
            tags TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_placeholder INTEGER DEFAULT 0
        )
    ''')
    
    # 插入数据
    for q in questions:
        cursor.execute('''
            INSERT OR IGNORE INTO questions 
            (id, year, subject, question_type, difficulty, content, 
             option_a, option_b, option_c, option_d, option_e, 
             answer, analysis, tags, is_placeholder)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            q.get('id'), q.get('year'), q.get('subject'), 
            q.get('question_type'), q.get('difficulty'), 
            q.get('content'), q.get('option_a'), q.get('option_b'),
            q.get('option_c'), q.get('option_d'), q.get('option_e'),
            q.get('answer'), q.get('analysis'), q.get('tags'),
            q.get('is_placeholder', 0)
        ))
    
    conn.commit()
    
    # 创建知识图谱等辅助表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS knowledge_graph (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_name TEXT UNIQUE NOT NULL,
            subject TEXT,
            mastery_score REAL DEFAULT 50.0,
            total_attempts INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0,
            wrong_count INTEGER DEFAULT 0,
            last_reviewed TIMESTAMP,
            related_nodes TEXT,
            prerequisite_nodes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS practice_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id TEXT,
            user_answer TEXT,
            is_correct INTEGER,
            practice_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            duration_seconds INTEGER DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS wrong_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id TEXT UNIQUE,
            wrong_count INTEGER DEFAULT 1,
            last_wrong_time TIMESTAMP,
            is_mastered INTEGER DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS diagnosis_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_type TEXT DEFAULT 'daily',
            questions_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    
    print(f"✅ 数据库创建完成: {db_path}")
    print(f"   - questions: {len(questions)} 道")
    print(f"   - knowledge_graph / practice_records / wrong_questions / diagnosis_sessions 表已就绪")

if __name__ == '__main__':
    setup_database()
