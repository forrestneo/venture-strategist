#!/usr/bin/env python3
"""
学习管家 - 主入口
接收主Agent（洁洁）的调用，处理学习管理任务
"""

import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

class StudyAgent:
    """学习管家Agent"""
    
    def __init__(self):
        self.data_dir = Path(__file__).parent / "data"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.knowledge_base_dir = self.data_dir / "knowledge_base"
        self.knowledge_base_dir.mkdir(exist_ok=True)
        self.log_file = self.data_dir / "study.log"
        self.plan_file = self.data_dir / "study_plan.json"
        self.progress_file = self.data_dir / "progress.json"
    
    def _log(self, action: str, details: str):
        """记录日志"""
        with open(self.log_file, 'a', encoding='utf-8') as f:
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "action": action,
                "details": details
            }
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    
    def add_knowledge(self, category: str, title: str, content: str, tags: str = "") -> dict:
        """添加知识点到知识库"""
        self._log("add_knowledge", f"添加知识: {category}/{title}")
        
        # 创建分类目录
        category_dir = self.knowledge_base_dir / category
        category_dir.mkdir(exist_ok=True)
        
        knowledge_id = f"K{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        knowledge = {
            "id": knowledge_id,
            "category": category,
            "title": title,
            "content": content,
            "tags": tags,
            "created_at": datetime.now().isoformat(),
            "review_count": 0,
            "last_review": None
        }
        
        # 保存知识点
        file_path = category_dir / f"{knowledge_id}.json"
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(knowledge, f, ensure_ascii=False, indent=2)
        
        return {
            "success": True,
            "knowledge_id": knowledge_id,
            "knowledge": knowledge
        }
    
    def get_knowledge(self, knowledge_id: str = None, category: str = None) -> dict:
        """查询知识点"""
        self._log("get_knowledge", f"查询知识: {knowledge_id or category}")
        
        if knowledge_id:
            # 搜索所有分类
            for cat_dir in self.knowledge_base_dir.iterdir():
                if cat_dir.is_dir():
                    file_path = cat_dir / f"{knowledge_id}.json"
                    if file_path.exists():
                        with open(file_path, 'r', encoding='utf-8') as f:
                            return {"success": True, "knowledge": json.load(f)}
        
        elif category:
            category_dir = self.knowledge_base_dir / category
            if category_dir.exists():
                knowledge_list = []
                for file_path in category_dir.glob("*.json"):
                    with open(file_path, 'r', encoding='utf-8') as f:
                        knowledge_list.append(json.load(f))
                return {"success": True, "knowledge_list": knowledge_list}
        
        return {"error": "未找到知识点"}
    
    def list_categories(self) -> list:
        """列出所有知识分类"""
        self._log("list_categories", "列出知识分类")
        
        categories = []
        for item in self.knowledge_base_dir.iterdir():
            if item.is_dir():
                categories.append(item.name)
        
        return categories
    
    def create_study_plan(self, target_date: str, subjects: list) -> dict:
        """创建学习计划"""
        self._log("create_study_plan", f"创建计划: 目标{target_date}")
        
        plan_id = f"P{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # 计算剩余天数
        target = datetime.fromisoformat(target_date)
        today = datetime.now()
        days_left = (target - today).days
        
        plan = {
            "id": plan_id,
            "target_date": target_date,
            "subjects": subjects,
            "days_left": days_left,
            "phases": [
                {
                    "name": "基础阶段",
                    "duration_days": int(days_left * 0.4),
                    "focus": "全面复习，打牢基础"
                },
                {
                    "name": "强化阶段", 
                    "duration_days": int(days_left * 0.35),
                    "focus": "重点突破，真题训练"
                },
                {
                    "name": "冲刺阶段",
                    "duration_days": int(days_left * 0.25),
                    "focus": "查漏补缺，模拟考试"
                }
            ],
            "created_at": datetime.now().isoformat()
        }
        
        # 保存计划
        with open(self.plan_file, 'w', encoding='utf-8') as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)
        
        return {
            "success": True,
            "plan_id": plan_id,
            "plan": plan
        }
    
    def get_study_plan(self) -> dict:
        """获取学习计划"""
        self._log("get_study_plan", "查询学习计划")
        
        if self.plan_file.exists():
            with open(self.plan_file, 'r', encoding='utf-8') as f:
                return {"success": True, "plan": json.load(f)}
        
        return {"error": "尚未创建学习计划"}
    
    def record_progress(self, subject: str, content: str, duration_minutes: int) -> dict:
        """记录学习进度"""
        self._log("record_progress", f"记录进度: {subject} - {duration_minutes}分钟")
        
        progress = {
            "id": f"R{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "date": datetime.now().isoformat(),
            "subject": subject,
            "content": content,
            "duration_minutes": duration_minutes
        }
        
        # 加载并保存进度
        progress_list = self._load_progress()
        progress_list.append(progress)
        self._save_progress(progress_list)
        
        return {
            "success": True,
            "progress": progress
        }
    
    def get_progress_summary(self, days: int = 7) -> dict:
        """获取学习进度汇总"""
        self._log("get_progress_summary", f"查询最近{days}天进度")
        
        progress_list = self._load_progress()
        
        # 筛选最近days天的记录
        today = datetime.now()
        recent = []
        total_duration = 0
        subject_stats = {}
        
        for p in progress_list:
            record_date = datetime.fromisoformat(p["date"])
            if (today - record_date).days <= days:
                recent.append(p)
                total_duration += p["duration_minutes"]
                
                subject = p["subject"]
                if subject not in subject_stats:
                    subject_stats[subject] = {"count": 0, "duration": 0}
                subject_stats[subject]["count"] += 1
                subject_stats[subject]["duration"] += p["duration_minutes"]
        
        return {
            "success": True,
            "days": days,
            "total_records": len(recent),
            "total_duration_minutes": total_duration,
            "total_duration_hours": round(total_duration / 60, 1),
            "subject_stats": subject_stats,
            "records": recent
        }
    
    def _load_progress(self) -> list:
        """加载进度记录"""
        if self.progress_file.exists():
            with open(self.progress_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def _save_progress(self, progress_list: list):
        """保存进度记录"""
        with open(self.progress_file, 'w', encoding='utf-8') as f:
            json.dump(progress_list, f, ensure_ascii=False, indent=2)


def main():
    """主入口"""
    agent = StudyAgent()
    
    if len(sys.argv) < 2:
        print("""
学习管家 - 使用方法:

1. 添加知识点:
   python3 study_agent.py add_knowledge "分类" "标题" "内容" "标签"

2. 查询知识点:
   python3 study_agent.py get_knowledge "知识ID"
   python3 study_agent.py get_knowledge_by_category "分类"

3. 列出分类:
   python3 study_agent.py list_categories

4. 创建学习计划:
   python3 study_agent.py create_plan "2026-12-25" "政治,英语,数学,专业课"

5. 查看学习计划:
   python3 study_agent.py get_plan

6. 记录学习进度:
   python3 study_agent.py record_progress "数学" "复习高数第一章" 120

7. 查看学习进度:
   python3 study_agent.py get_progress [天数]
""")
        return
    
    command = sys.argv[1]
    
    if command == "add_knowledge" and len(sys.argv) >= 5:
        category = sys.argv[2]
        title = sys.argv[3]
        content = sys.argv[4]
        tags = sys.argv[5] if len(sys.argv) > 5 else ""
        result = agent.add_knowledge(category, title, content, tags)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == "get_knowledge" and len(sys.argv) > 2:
        result = agent.get_knowledge(knowledge_id=sys.argv[2])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == "get_knowledge_by_category" and len(sys.argv) > 2:
        result = agent.get_knowledge(category=sys.argv[2])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == "list_categories":
        result = agent.list_categories()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == "create_plan" and len(sys.argv) > 3:
        target_date = sys.argv[2]
        subjects = sys.argv[3].split(",")
        result = agent.create_study_plan(target_date, subjects)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == "get_plan":
        result = agent.get_study_plan()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == "record_progress" and len(sys.argv) > 4:
        subject = sys.argv[2]
        content = sys.argv[3]
        duration = int(sys.argv[4])
        result = agent.record_progress(subject, content, duration)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == "get_progress":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
        result = agent.get_progress_summary(days)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    else:
        print("未知命令或参数不足")


if __name__ == "__main__":
    main()
