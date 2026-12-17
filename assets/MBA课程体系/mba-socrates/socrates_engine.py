#!/usr/bin/env python3
"""
苏格拉底式MBA教练引擎
核心能力：认知诊断 + 苏格拉底追问 + 盲区挖掘

Author: 洁洁
Version: 1.0.4
"""

import json
import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

# ============ 数据模型 ============

class UnderstandingLevel(Enum):
    """理解度三级模型"""
    L1_MECHANICAL = 1    # 能做对（机械记忆）
    L2_COMPREHENSION = 2 # 能讲清（理解逻辑）
    L3_TRANSFER = 3      # 能变式（迁移应用）

@dataclass
class KnowledgeNode:
    """知识图谱节点"""
    name: str
    subject: str
    mastery_score: float  # 0-100
    total_attempts: int
    correct_count: int
    wrong_count: int
    last_reviewed: Optional[str]
    related_nodes: List[str]  # 关联知识点
    prerequisite_nodes: List[str]  # 前置知识

@dataclass
class DiagnosisResult:
    """诊断结果"""
    weak_points: List[Dict]  # 薄弱点列表
    blind_spots: List[str]   # 盲区标签
    recommended_strategy: str  # 推荐策略
    predicted_accuracy: float  # 预测准确率

@dataclass
class SocraticQuestion:
    """苏格拉底提问"""
    question_type: str  # 'probe', 'challenge', 'extend', 'transfer'
    content: str
    expected_answer_pattern: str
    follow_up_if_correct: Optional[str]
    follow_up_if_wrong: Optional[str]
    depth_level: int  # 追问深度

@dataclass
class DialogueTurn:
    """对话轮次"""
    turn_number: int
    ai_message: str
    user_response: Optional[str]
    understanding_delta: float  # 理解度变化
    blind_spot_detected: Optional[str]

# ============ 核心引擎 ============

class SocratesCoach:
    """苏格拉底教练"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = str(Path(__file__).parent / 'data' / 'mba_question_bank.db')
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._ensure_tables()
        
    def _ensure_tables(self):
        """确保知识图谱和诊断表存在"""
        cursor = self.conn.cursor()
        
        # 知识图谱表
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
                related_nodes TEXT,  -- JSON array
                prerequisite_nodes TEXT,  -- JSON array
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 诊断会话表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS diagnosis_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_type TEXT,  -- 'daily', 'pre_exam', 'review', 'weak_spot'
                start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                end_time TIMESTAMP,
                questions_count INTEGER,
                weak_points_found TEXT,  -- JSON
                blind_spots_found TEXT,  -- JSON
                overall_understanding_before REAL,
                overall_understanding_after REAL,
                status TEXT DEFAULT 'active'
            )
        ''')
        
        # 苏格拉底对话记录
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS socratic_dialogues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                question_id TEXT,
                turn_number INTEGER,
                ai_message TEXT,
                user_response TEXT,
                understanding_level INTEGER,  -- 1,2,3
                blind_spot_detected TEXT,
                is_breakthrough BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES diagnosis_sessions(id)
            )
        ''')
        
        # 用户知识点掌握度
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_knowledge_mastery (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                node_name TEXT,
                mastery_score REAL DEFAULT 50.0,
                confidence REAL DEFAULT 0.5,  -- 置信度
                last_tested TIMESTAMP,
                streak_correct INTEGER DEFAULT 0,
                streak_wrong INTEGER DEFAULT 0,
                FOREIGN KEY (node_name) REFERENCES knowledge_graph(node_name)
            )
        ''')
        
        self.conn.commit()
        
    def _extract_knowledge_tags(self, tags_str: str) -> List[str]:
        """从标签字符串提取知识点"""
        if not tags_str:
            return []
        return [tag.strip() for tag in tags_str.split(',') if tag.strip()]
    
    def _build_knowledge_graph(self):
        """从题库构建知识图谱"""
        cursor = self.conn.cursor()
        
        # 获取所有题目标签
        cursor.execute('SELECT DISTINCT tags FROM questions WHERE tags IS NOT NULL')
        all_tags = set()
        for row in cursor.fetchall():
            tags = self._extract_knowledge_tags(row[0])
            all_tags.update(tags)
        
        # 插入知识节点（如果不存在）
        for tag in all_tags:
            cursor.execute('''
                INSERT OR IGNORE INTO knowledge_graph (node_name, mastery_score)
                VALUES (?, 50.0)
            ''', (tag,))
        
        self.conn.commit()
        print(f"✅ 知识图谱已构建，共 {len(all_tags)} 个知识点")
        return len(all_tags)
    
    def analyze_weak_points(self, limit: int = 30) -> DiagnosisResult:
        """分析薄弱点"""
        cursor = self.conn.cursor()
        
        # 1. 从错题统计定位薄弱知识点
        cursor.execute('''
            SELECT q.tags, COUNT(*) as wrong_count, 
                   AVG(CASE WHEN pr.is_correct = 1 THEN 1 ELSE 0 END) as accuracy
            FROM practice_records pr
            JOIN questions q ON pr.question_id = q.id
            WHERE pr.is_correct = 0
            GROUP BY q.tags
            ORDER BY wrong_count DESC
            LIMIT ?
        ''', (limit,))
        
        weak_points = []
        for row in cursor.fetchall():
            tags = self._extract_knowledge_tags(row[0])
            weak_points.append({
                'tags': tags,
                'wrong_count': row[1],
                'accuracy': round(row[2] * 100, 1) if row[2] else 0
            })
        
        # 2. 如果没有练习记录，用题目难度分布预测
        if not weak_points:
            weak_points = self._predict_weak_points_from_distribution()
        
        # 3. 生成盲区标签
        blind_spots = self._identify_blind_spots(weak_points)
        
        # 4. 计算预测准确率
        predicted_accuracy = self._calculate_predicted_accuracy(weak_points)
        
        # 5. 推荐策略
        if not weak_points:
            strategy = "全面基础扫描 - 你是新手，先检测知识全貌"
        elif len(weak_points) <= 3:
            strategy = "精准打击 - 集中火力攻克薄弱点"
        else:
            strategy = "分而治之 - 按知识点分组，逐个击破"
        
        return DiagnosisResult(
            weak_points=weak_points,
            blind_spots=blind_spots,
            recommended_strategy=strategy,
            predicted_accuracy=predicted_accuracy
        )
    
    def _predict_weak_points_from_distribution(self) -> List[Dict]:
        """基于题目分布预测薄弱点（无历史数据时使用）"""
        cursor = self.conn.cursor()
        
        # 按题型和难度统计，预测可能的薄弱点
        cursor.execute('''
            SELECT 
                question_type,
                difficulty,
                COUNT(*) as count,
                tags
            FROM questions
            GROUP BY question_type, difficulty
            ORDER BY 
                CASE difficulty 
                    WHEN '困难' THEN 1 
                    WHEN '中等' THEN 2 
                    ELSE 3 
                END,
                count DESC
        ''')
        
        weak_points = []
        for row in cursor.fetchall():
            tags = self._extract_knowledge_tags(row[3])
            # 困难题默认是薄弱点，中等题也可能错
            risk_score = 0.8 if row[1] == '困难' else 0.5
            weak_points.append({
                'tags': tags or [row[0]],
                'question_type': row[0],
                'difficulty': row[1],
                'predicted_risk': risk_score,
                'is_prediction': True  # 标记为预测
            })
        
        return weak_points[:10]
    
    def _identify_blind_spots(self, weak_points: List[Dict]) -> List[str]:
        """识别盲区标签"""
        blind_spots = []
        
        # 常见MBA盲区模式
        blind_patterns = {
            '集合': '容易忽略"至少""至多"的边界情况',
            '充分性判断': '混淆"充分条件"和"必要条件"',
            '排列组合': '重复计数或遗漏情况',
            '概率': '忽略条件概率或独立事件',
            '数列': '忘记检验首项或边界条件',
            '应用题': '读题不仔细，漏掉隐含条件',
            '形式逻辑': '假言命题的逆否等价混淆',
            '论证逻辑': '分不清加强/削弱/假设',
            '综合推理': '信息过载时无法提取关键约束',
        }
        
        for wp in weak_points:
            tags = wp.get('tags', [])
            for tag in tags:
                if tag in blind_patterns:
                    blind_spots.append(f"{tag}: {blind_patterns[tag]}")
        
        return blind_spots[:5]  # 最多返回5个
    
    def _calculate_predicted_accuracy(self, weak_points: List[Dict]) -> float:
        """计算预测准确率"""
        if not weak_points:
            return 50.0  # 默认50%
        
        # 基于薄弱点数量和严重程度计算
        total_risk = sum(wp.get('predicted_risk', 0.3) for wp in weak_points)
        avg_risk = total_risk / len(weak_points)
        
        # 转换成准确率
        return max(20.0, min(95.0, 100 - avg_risk * 50))
    
    def generate_smart_questions(self, count: int = 10, strategy: str = 'adaptive') -> List[Dict]:
        """生成"最可能做错"的题目（核心算法）"""
        cursor = self.conn.cursor()
        questions = []
        
        # 获取诊断结果
        diagnosis = self.analyze_weak_points()
        weak_tags = []
        for wp in diagnosis.weak_points:
            weak_tags.extend(wp.get('tags', []))
        
        # 去重
        weak_tags = list(set(weak_tags))
        
        if strategy == 'adaptive':
            # 自适应策略：薄弱点60% + 关联知识点30% + 挑战题10%
            
            # 1. 薄弱点题目（60%）
            weak_count = int(count * 0.6)
            if weak_tags:
                placeholders = ','.join('?' * len(weak_tags))
                query = f'''
                    SELECT * FROM questions 
                    WHERE tags IN ({placeholders})
                    AND is_placeholder = 0
                    ORDER BY 
                        CASE difficulty 
                            WHEN '困难' THEN 1 
                            WHEN '中等' THEN 2 
                            ELSE 3 
                        END
                    LIMIT ?
                '''
                cursor.execute(query, weak_tags + [weak_count * 2])
                weak_questions = [dict(row) for row in cursor.fetchall()]
                random.shuffle(weak_questions)
                questions.extend(weak_questions[:weak_count])
            
            # 2. 关联知识点题目（30%）
            related_count = int(count * 0.3)
            # 获取薄弱点的关联知识点
            related_tags = self._get_related_tags(weak_tags)
            if related_tags:
                placeholders = ','.join('?' * len(related_tags))
                query = f'''
                    SELECT * FROM questions 
                    WHERE tags IN ({placeholders})
                    AND is_placeholder = 0
                    AND id NOT IN ({','.join('?' * len(questions))})
                    LIMIT ?
                '''
                existing_ids = [q['id'] for q in questions] if questions else ['none']
                cursor.execute(query, related_tags + existing_ids + [related_count * 2])
                related_questions = [dict(row) for row in cursor.fetchall()]
                random.shuffle(related_questions)
                questions.extend(related_questions[:related_count])
            
            # 3. 挑战/陷阱题（10%）
            challenge_count = count - len(questions)
            if challenge_count > 0:
                existing_ids = [q['id'] for q in questions]
                
                if existing_ids:
                    placeholders = ','.join('?' * len(existing_ids))
                    cursor.execute(f'''
                        SELECT * FROM questions 
                        WHERE (difficulty = '困难'
                        OR tags LIKE '%充分性判断%'
                        OR tags LIKE '%排列组合%')
                        AND is_placeholder = 0
                        AND id NOT IN ({placeholders})
                        ORDER BY RANDOM()
                        LIMIT ?
                    ''', existing_ids + [challenge_count])
                else:
                    cursor.execute('''
                        SELECT * FROM questions 
                        WHERE (difficulty = '困难'
                        OR tags LIKE '%充分性判断%'
                        OR tags LIKE '%排列组合%')
                        AND is_placeholder = 0
                        ORDER BY RANDOM()
                        LIMIT ?
                    ''', [challenge_count])
                
                challenge_questions = [dict(row) for row in cursor.fetchall()]
                questions.extend(challenge_questions)
            
            # 补充：如果不够，从全部题库补齐
            remain = count - len(questions)
            if remain > 0:
                existing_ids = [q['id'] for q in questions]
                placeholders = ','.join('?' * len(existing_ids))
                cursor.execute(f'''
                    SELECT * FROM questions 
                    WHERE id NOT IN ({placeholders})
                    AND is_placeholder = 0
                    ORDER BY RANDOM()
                    LIMIT ?
                ''', existing_ids + [remain])
                fill_questions = [dict(row) for row in cursor.fetchall()]
                questions.extend(fill_questions)

        elif strategy == 'exam_simulation':
            # 模拟真实考试分布
            math_count = count // 2
            logic_count = count - math_count

            cursor.execute('''
                SELECT * FROM questions 
                WHERE subject = '数学'
                AND is_placeholder = 0
                ORDER BY RANDOM()
                LIMIT ?
            ''', (math_count,))
            questions = [dict(row) for row in cursor.fetchall()]

            cursor.execute('''
                SELECT * FROM questions 
                WHERE subject = '逻辑'
                AND is_placeholder = 0
                ORDER BY RANDOM()
                LIMIT ?
            ''', (logic_count,))
            questions.extend([dict(row) for row in cursor.fetchall()])

        # 如果数量不够，随机补充
        while len(questions) < count:
            needed = count - len(questions)
            existing_ids = [q['id'] for q in questions]

            if existing_ids:
                placeholders = ','.join('?' * len(existing_ids))
                cursor.execute(f'''
                    SELECT * FROM questions 
                    WHERE id NOT IN ({placeholders})
                    AND is_placeholder = 0
                    ORDER BY RANDOM()
                    LIMIT ?
                ''', existing_ids + [needed])
            else:
                cursor.execute('''
                    SELECT * FROM questions 
                    WHERE is_placeholder = 0
                    ORDER BY RANDOM()
                    LIMIT ?
                ''', (needed,))

            new_questions = [dict(row) for row in cursor.fetchall()]
            if not new_questions:
                break
            questions.extend(new_questions)

        # 打乱顺序
        random.shuffle(questions)

        return questions[:count]
    
    def _get_related_tags(self, tags: List[str]) -> List[str]:
        """获取关联知识点"""
        cursor = self.conn.cursor()
        related = set()
        
        # 从知识图谱查找关联
        for tag in tags:
            cursor.execute('''
                SELECT related_nodes FROM knowledge_graph 
                WHERE node_name = ?
            ''', (tag,))
            row = cursor.fetchone()
            if row and row[0]:
                related.update(json.loads(row[0]))
        
        # 默认关联映射（硬编码的常见关联）
        default_relations = {
            '集合': ['容斥原理', '概率'],
            '概率': ['排列组合', '集合'],
            '排列组合': ['概率', '二项式定理'],
            '数列': ['代数', '应用题'],
            '充分性判断': ['代数', '不等式'],
            '形式逻辑': ['论证逻辑'],
            '论证逻辑': ['形式逻辑', '综合推理'],
            '综合推理': ['形式逻辑', '论证逻辑'],
        }
        
        for tag in tags:
            if tag in default_relations:
                related.update(default_relations[tag])
        
        return list(related - set(tags))  # 排除自身
    
    def discover_relations(self) -> Dict:
        """自动发现知识点关联关系
        
        从两个维度挖掘：
        1. 错题共现：同一会话中同时答错的tags对
        2. 解析引用：analysis字段中提及的其他知识点
        """
        cursor = self.conn.cursor()
        relations = {}
        
        # 维度1：错题共现分析
        cursor.execute('''
            SELECT pr1.question_id, pr2.question_id,
                   q1.tags as tags1, q2.tags as tags2
            FROM practice_records pr1
            JOIN practice_records pr2 
                ON pr1.practice_time = pr2.practice_time 
                AND pr1.question_id < pr2.question_id
            JOIN questions q1 ON pr1.question_id = q1.id
            JOIN questions q2 ON pr2.question_id = q2.id
            WHERE pr1.is_correct = 0 AND pr2.is_correct = 0
        ''')
        
        cooccurrence = {}
        for row in cursor.fetchall():
            tags1 = self._extract_knowledge_tags(row[2])
            tags2 = self._extract_knowledge_tags(row[3])
            for t1 in tags1:
                for t2 in tags2:
                    if t1 != t2:
                        key = tuple(sorted([t1, t2]))
                        cooccurrence[key] = cooccurrence.get(key, 0) + 1
        
        # 维度2：解析中的知识点引用
        cursor.execute("SELECT tags, analysis FROM questions WHERE analysis IS NOT NULL AND analysis != ''")
        for row in cursor.fetchall():
            source_tags = self._extract_knowledge_tags(row[0])
            analysis = row[1] or ''
            for st in source_tags:
                for kt in self.default_knowledge_tags():
                    if kt != st and kt in analysis:
                        key = tuple(sorted([st, kt]))
                        cooccurrence[key] = cooccurrence.get(key, 0) + 0.5
        
        # 筛选：共现>=3次或引用>=2次
        for (t1, t2), score in cooccurrence.items():
            if score >= 2:
                relations[f'{t1}<->{t2}'] = {
                    'tag1': t1, 'tag2': t2,
                    'strength': round(min(score / 5, 1.0), 2),
                    'source': 'auto-discovered'
                }
        
        # 写入 knowledge_graph
        for rel in relations.values():
            for tag in [rel['tag1'], rel['tag2']]:
                other = rel['tag2'] if tag == rel['tag1'] else rel['tag1']
                cursor.execute(
                    'UPDATE knowledge_graph SET related_nodes = ? WHERE node_name = ?',
                    (json.dumps([other]), tag)
                )
        
        self.conn.commit()
        return {
            'relations_found': len(relations),
            'relations': relations
        }
    
    def default_knowledge_tags(self) -> List[str]:
        """返回所有已知知识点标签"""
        return [
            '集合', '容斥原理', '概率', '排列组合', '二项式定理',
            '数列', '代数', '不等式', '函数', '应用题',
            '充分性判断', '形式逻辑', '论证逻辑', '综合推理',
            '削弱题型', '加强题型', '假设题型'
        ]
    
    def generate_learning_path(self) -> Dict:
        """生成有序学习路径
        
        基于拓扑排序：前置知识点 → 当前薄弱点 → 下游应用
        """
        cursor = self.conn.cursor()
        
        # 获取薄弱点
        diagnosis = self.analyze_weak_points()
        weak_tags = set()
        for wp in diagnosis.weak_points:
            weak_tags.update(wp.get('tags', []))
        
        # 获取前置依赖
        prerequisites = {}
        for tag in weak_tags:
            cursor.execute(
                'SELECT prerequisite_nodes FROM knowledge_graph WHERE node_name = ?',
                (tag,)
            )
            row = cursor.fetchone()
            if row and row[0]:
                prerequisites[tag] = json.loads(row[0])
            else:
                prerequisites[tag] = []
        
        # 拓扑排序
        visited = set()
        path = []
        
        def dfs(tag):
            if tag in visited:
                return
            visited.add(tag)
            for pre in prerequisites.get(tag, []):
                if pre not in visited:
                    dfs(pre)
            if tag in weak_tags:
                path.append(tag)
        
        for tag in sorted(weak_tags, key=lambda t: len(prerequisites.get(t, [])), reverse=True):
            dfs(tag)
        
        # 获取下游关联
        downstream = {}
        for tag in path:
            related = self._get_related_tags([tag])
            downstream[tag] = [r for r in related if r not in weak_tags]
        
        # 计算每种类型的题量
        total_questions = len(path) * 3
        plan = []
        for i, tag in enumerate(path):
            plan.append({
                'step': i + 1,
                'knowledge': tag,
                'reason': f'前置依赖: {prerequisites.get(tag, [])}' if prerequisites.get(tag) else '无前置，可直接开始',
                'suggested_questions': 3,
                'downstream': downstream.get(tag, [])
            })
        
        return {
            'total_steps': len(path),
            'path': plan,
            'total_questions': total_questions,
            'strategy': diagnosis.recommended_strategy
        }
    
    def create_socratic_dialogue(self, question: Dict) -> List[SocraticQuestion]:
        """为一道题创建苏格拉底式提问链"""
        dialogues = []
        
        # 第一道：探测思路
        dialogues.append(SocraticQuestion(
            question_type='probe',
            content=f"这道题你打算怎么做？先说说你的思路，**不要急着选答案**。",
            expected_answer_pattern='any',
            follow_up_if_correct=None,
            follow_up_if_wrong=None,
            depth_level=1
        ))
        
        # 第二道：挑战假设（根据题型定制）
        q_type = question.get('question_type', '')
        tags = self._extract_knowledge_tags(question.get('tags', ''))
        
        if '充分性判断' in q_type or '充分性判断' in tags:
            dialogues.append(SocraticQuestion(
                question_type='challenge',
                content='很好。现在仔细想一下：条件（1）单独成立时，能不能**百分之百**推出结论？有没有反例？',
                expected_answer_pattern='analyze',
                follow_up_if_correct='那条件（2）呢？两个条件一起够不够？',
                follow_up_if_wrong='注意："充分"的意思是**只要条件成立，结论就一定成立**。你再想想有没有条件成立但结论不成立的情况？',
                depth_level=2
            ))
        elif '排列组合' in tags or '概率' in tags:
            dialogues.append(SocraticQuestion(
                question_type='challenge',
                content='你的思路方向是对的。现在关键问题：这里有没有**重复计数**或者**遗漏情况**？列举一下所有可能的情形？',
                expected_answer_pattern='enumerate',
                follow_up_if_correct='很好，分类很清晰。那如果题目条件稍微改一下，比如"至少"改成"恰好"，答案会怎样变？',
                follow_up_if_wrong='组合问题最容易错在漏情况。建议你画个树状图，或者分情况讨论：第一类...第二类...',
                depth_level=2
            ))
        else:
            dialogues.append(SocraticQuestion(
                question_type='challenge',
                content='思路有了。现在我问你：如果这道题的某个数字改一下，比如把50改成100，你的方法还适用吗？为什么？',
                expected_answer_pattern='generalize',
                follow_up_if_correct='这说明你真的理解了方法的本质。那还有一个问题：这道题最快的解法是什么？',
                follow_up_if_wrong='没关系，这说明方法还没完全内化。我们回到题目本身，看看有没有更直接的观察角度？',
                depth_level=2
            ))
        
        # 第三道：盲区探测
        dialogues.append(SocraticQuestion(
            question_type='extend',
            content='假设你是对的。那如果题目加一个条件"至少有2种商品三天都售出"，答案会变吗？怎么变？',
            expected_answer_pattern='adapt',
            follow_up_if_correct='优秀！你能举一反三。最后考你一下：这道题属于什么题型？这类题的通用陷阱是什么？',
            follow_up_if_wrong='这是一个很好的思考题。我们先把原题吃透——你觉得原题最容易让考生掉进去的坑是什么？',
            depth_level=3
        ))
        
        # 第四道：元认知
        dialogues.append(SocraticQuestion(
            question_type='transfer',
            content='如果你现在要给一个完全不懂的朋友讲这道题，你会怎么讲？用一句话说出这道题的**本质**。',
            expected_answer_pattern='teach',
            follow_up_if_correct='总结得非常好。今天的对话就到这里，你的理解度已经达标了！',
            follow_up_if_wrong='没关系，能说出来"容斥原理"或者"找重叠部分"就已经摸到本质了。',
            depth_level=3
        ))
        
        return dialogues
    
    def start_session(self, session_type: str = 'daily', question_count: int = 10) -> Dict:
        """开始一个新的苏格拉底训练会话"""
        cursor = self.conn.cursor()
        
        # 创建会话记录
        cursor.execute('''
            INSERT INTO diagnosis_sessions (session_type, questions_count, status)
            VALUES (?, ?, 'active')
        ''', (session_type, question_count))
        
        session_id = cursor.lastrowid
        self.conn.commit()
        
        # 生成题目
        questions = self.generate_smart_questions(question_count, strategy='adaptive')
        
        # 获取诊断信息
        diagnosis = self.analyze_weak_points()
        
        return {
            'session_id': session_id,
            'session_type': session_type,
            'questions': questions,
            'diagnosis': {
                'weak_points': diagnosis.weak_points[:5],
                'blind_spots': diagnosis.blind_spots,
                'strategy': diagnosis.recommended_strategy,
                'predicted_accuracy': diagnosis.predicted_accuracy
            },
            'instruction': '这是你的专属训练。每道题我不会直接给答案，而是先问你思路。准备好了吗？'
        }
    
    def record_answer(self, session_id: int, question_id: str, 
                      user_answer: str, is_correct: bool,
                      duration_seconds: int = 0) -> Dict:
        """记录答题结果"""
        cursor = self.conn.cursor()
        
        # 记录到practice_records
        cursor.execute('''
            INSERT INTO practice_records 
            (question_id, user_answer, is_correct, practice_time, duration_seconds)
            VALUES (?, ?, ?, datetime('now'), ?)
        ''', (question_id, user_answer, 1 if is_correct else 0, duration_seconds))
        
        # 更新错题记录
        if not is_correct:
            cursor.execute('''
                INSERT INTO wrong_questions (question_id, wrong_count, last_wrong_time, is_mastered)
                VALUES (?, 1, datetime('now'), 0)
                ON CONFLICT(question_id) DO UPDATE SET
                wrong_count = wrong_count + 1,
                last_wrong_time = datetime('now')
            ''')
            # SQLite不支持ON CONFLICT的复杂语法，用简单方式
            cursor.execute('SELECT id FROM wrong_questions WHERE question_id = ?', (question_id,))
            if cursor.fetchone():
                cursor.execute('''
                    UPDATE wrong_questions 
                    SET wrong_count = wrong_count + 1, 
                        last_wrong_time = datetime('now')
                    WHERE question_id = ?
                ''', (question_id,))
            else:
                cursor.execute('''
                    INSERT INTO wrong_questions (question_id, wrong_count, last_wrong_time, is_mastered)
                    VALUES (?, 1, datetime('now'), 0)
                ''', (question_id,))
        
        self.conn.commit()
        
        return {
            'success': True,
            'is_correct': is_correct,
            'next_step': 'socratic_dialogue' if not is_correct else 'next_question'
        }
    
    def get_question_by_id(self, question_id: str) -> Optional[Dict]:
        """获取题目详情"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM questions WHERE id = ?', (question_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None
    
    def get_statistics(self) -> Dict:
        """获取学习统计"""
        cursor = self.conn.cursor()
        
        # 总体统计
        cursor.execute('SELECT COUNT(*) FROM practice_records')
        total_attempts = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM practice_records WHERE is_correct = 1')
        correct_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT question_id) FROM wrong_questions WHERE is_mastered = 0')
        unresolved_wrongs = cursor.fetchone()[0]
        
        # 最近7天活跃度
        cursor.execute('''
            SELECT DATE(practice_time) as date, COUNT(*) as count
            FROM practice_records
            WHERE practice_time >= date('now', '-7 days')
            GROUP BY DATE(practice_time)
            ORDER BY date
        ''')
        weekly_activity = [dict(row) for row in cursor.fetchall()]
        
        return {
            'total_attempts': total_attempts,
            'correct_count': correct_count,
            'accuracy': round(correct_count / total_attempts * 100, 1) if total_attempts > 0 else 0,
            'unresolved_wrongs': unresolved_wrongs,
            'weekly_activity': weekly_activity,
            'knowledge_nodes': self._build_knowledge_graph()
        }
    
    def close(self):
        """关闭连接"""
        self.conn.close()


# ============ CLI入口 ============

def main():
    """命令行入口"""
    import sys
    
    coach = SocratesCoach()
    
    if len(sys.argv) < 2:
        print("""
苏格拉底MBA教练 - 使用方法:

1. 初始化知识图谱:
   python3 socrates_engine.py init

2. 开始训练会话:
   python3 socrates_engine.py start [daily|pre_exam|review] [题目数]

3. 获取题目详情:
   python3 socrates_engine.py get_question <题目ID>

4. 记录答题:
   python3 socrates_engine.py answer <session_id> <question_id> <答案> <是否正确>

5. 查看统计:
   python3 socrates_engine.py stats

6. 分析薄弱点:
   python3 socrates_engine.py diagnose

7. 自动发现知识点关联:
   python3 socrates_engine.py discover

8. 生成学习路径:
   python3 socrates_engine.py path
""")
        return
    
    command = sys.argv[1]
    
    if command == 'init':
        count = coach._build_knowledge_graph()
        print(f"✅ 知识图谱初始化完成，共 {count} 个知识点")
    
    elif command == 'start':
        session_type = sys.argv[2] if len(sys.argv) > 2 else 'daily'
        count = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        
        result = coach.start_session(session_type, count)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == 'get_question' and len(sys.argv) > 2:
        q = coach.get_question_by_id(sys.argv[2])
        if q:
            print(json.dumps(q, ensure_ascii=False, indent=2))
        else:
            print("❌ 题目未找到")
    
    elif command == 'answer' and len(sys.argv) > 5:
        result = coach.record_answer(
            int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5] == '1'
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == 'stats':
        stats = coach.get_statistics()
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    
    elif command == 'diagnose':
        diagnosis = coach.analyze_weak_points()
        print(json.dumps({
            'weak_points': diagnosis.weak_points,
            'blind_spots': diagnosis.blind_spots,
            'strategy': diagnosis.recommended_strategy,
            'predicted_accuracy': diagnosis.predicted_accuracy
        }, ensure_ascii=False, indent=2))
    
    elif command == 'discover':
        result = coach.discover_relations()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == 'path':
        path = coach.generate_learning_path()
        print(json.dumps(path, ensure_ascii=False, indent=2))
    
    else:
        print("❌ 未知命令")
    
    coach.close()


if __name__ == '__main__':
    main()
