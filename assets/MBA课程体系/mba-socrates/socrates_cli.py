#!/usr/bin/env python3
"""
苏格拉底教练 - OpenClaw集成接口
供洁洁（主Agent）调用，处理对话式MBA训练
"""

import json
import sys
from pathlib import Path

# 添加socrates_engine到路径
sys.path.insert(0, str(Path(__file__).parent))
from socrates_engine import SocratesCoach, UnderstandingLevel


class SocratesSessionManager:
    """会话管理器 - 维护当前用户的苏格拉底对话状态"""
    
    def __init__(self):
        self.coach = SocratesCoach()
        self.current_session = None
        self.current_question = None
        self.current_dialogue_step = 0
        self.dialogue_chain = []
        self.user_understanding = 50.0
        self.no_clue_level = 0  # 认知脚手架层级 0-5
        self.is_no_clue_mode = False  # 是否处于"卡壳引导"模式
        
    def start_training(self, session_type: str = 'daily', count: int = 10):
        """开始训练"""
        result = self.coach.start_session(session_type, count)
        self.current_session = result
        
        # 构建回复
        questions = result['questions']
        diagnosis = result['diagnosis']
        
        reply = f"""🎯 **苏格拉底MBA教练已启动**

📊 **你的诊断报告**：
• 预测准确率：{diagnosis['predicted_accuracy']:.0f}%
• 薄弱点：{len(diagnosis['weak_points'])} 个
• 盲区：{len(diagnosis['blind_spots'])} 个
• 策略：**{diagnosis['strategy']}**

⚠️ **重要规则**：
1. 我不会直接给你答案
2. 每道题先问你思路
3. 我会追问，直到你真的懂了
4. 说"懂了"不算，要能讲出来

准备好了吗？第一题来了——

"""
        
        # 显示第一题
        if questions:
            self.current_question = questions[0]
            self.no_clue_level = 0
            self.is_no_clue_mode = False
            reply += self._format_question(questions[0])
        
        return reply
    
    def _format_question(self, q: dict) -> str:
        """格式化题目显示"""
        options = []
        for opt in ['A', 'B', 'C', 'D', 'E']:
            key = f'option_{opt.lower()}'
            if q.get(key):
                options.append(f"{opt}. {q[key]}")
        
        return f"""📖 **【{q['subject']}】{q['question_type']}** （难度：{q['difficulty']}）

{q['content']}

{'\n'.join(options)}

💡 **先不要选答案！告诉我你的思路。**
"""
    
    def process_user_response(self, user_message: str) -> str:
        """处理用户回复，生成苏格拉底式追问"""
        
        if not self.current_question:
            return "请先开始训练（发送：开始MBA训练）"
        
        # 检查是否是答案选择
        if user_message.upper() in ['A', 'B', 'C', 'D', 'E'] and len(user_message) <= 2:
            return self._handle_answer_submission(user_message.upper())
        
        # 苏格拉底式回应
        return self._generate_socratic_response(user_message)
    
    def _handle_answer_submission(self, answer: str) -> str:
        """处理答案提交"""
        q = self.current_question
        correct = answer == q['answer']
        
        if correct:
            return f"""✅ **答案正确！**

但这只是开始。现在进入**苏格拉底拷问环节**——

请回答：你是怎么想到这个答案的？用了什么方法？

（如果只是蒙的，如实说）
"""
        else:
            return f"""❌ **答案错误。正确答案：{q['answer']}**

**重点来了：不要看解析！**

先告诉我：
1. 你当时怎么想的？
2. 觉得哪个条件迷惑了你？
3. 如果让你重新做，你会改变什么？

（诚实说，这是学习的关键）
"""
    
    def _generate_socratic_response(self, user_message: str) -> str:
        """生成苏格拉底式回应"""
        q = self.current_question
        q_type = q.get('question_type', '')
        tags = q.get('tags', '')
        
        user_lower = user_message.lower()
        
        # ========== 检测"完全没思路"信号 ==========
        no_clue_signals = [
            '没思路', '不知道', '不会', '完全不懂', '一脸懵', '懵逼',
            '没想法', '毫无头绪', '不知道从哪', '不会写', '不会算',
            '看不懂', '完全不会', '没头绪', '懵', '不会啊', '没看懂',
            '毫无思路', '不知道怎么做', '不会做', '没有思路', '没有想法',
            '晕', '太难了', '直接给答案', '跳过', '放弃', '下一题',
            '没学过', '没见过', '这是什么', '没见过这种'
        ]
        
        if any(signal in user_lower for signal in no_clue_signals):
            return self._handle_no_clue()
        
        # 如果之前在no_clue模式，用户现在给出了一些回应，退出该模式继续正常追问
        if self.is_no_clue_mode:
            self.is_no_clue_mode = False
            self.no_clue_level = 0
        
        # 检测用户是否说"懂了"
        if any(word in user_lower for word in ['懂了', '明白', '会了', '清楚']):
            return self._test_real_understanding()
        
        # 检测用户是否要求看答案/解析
        if any(word in user_lower for word in ['答案', '解析', '怎么做', '告诉我']):
            return f"""🚫 **不行，现在不能给你答案。**

苏格拉底式训练的核心就是：**你自己把答案逼出来**。

我再问你一次：
{self._get_probe_question(q)}
"""
        
        # 生成追问
        return self._get_next_question(q, user_message)
    
    def _handle_no_clue(self) -> str:
        """认知脚手架 - 完全卡壳时的阶梯式引导"""
        q = self.current_question
        self.is_no_clue_mode = True
        self.no_clue_level += 1
        level = self.no_clue_level
        
        # 第0层：安抚+降低预期
        if level == 1:
            return f"""🤝 **没关系，完全卡壳是正常的。**

这道题确实{q['difficulty']}。我们不解题，先做一个**侦察兵**——

**只看题干，告诉我**：
1. 这是什么科目？（数学/逻辑）
2. 题目里出现了什么关键词？
3. 题目问的是"求什么"？

（不要求你解，只要把题目"翻译"成大白话）
"""
        
        # 第1层：识别题型
        elif level == 2:
            return f"""🔍 **很好，现在我们进入第2层。**

这道题是**{q['question_type']}**。你对这个题型有印象吗？

**不用想具体解法，回答我**：
• 这种题型通常第一步要做什么？
• 是列公式？画图？还是列条件？
• 哪怕只记得一点点套路，说出来。

（说"完全没印象"也行，我继续降难度）
"""
        
        # 第2层：条件拆解
        elif level == 3:
            content = q['content']
            # 截断过长的内容
            if len(content) > 150:
                content = content[:150] + "..."
            
            return f"""📋 **第3层：拆零件。**

我们不解题，只拆题。看这道题：

"{content}"

**回答我3个简单问题**：
1. **已知条件**有哪些？（数字、限制、前提）
2. **要求的东西**是什么？（最后要算出啥？）
3. 条件和问题之间，**差了什么**？

（就像拼乐高，先搞清楚手里有哪些积木）
"""
        
        # 第3层：选项分析（逆向思维）
        elif level == 4:
            options = []
            for opt in ['A', 'B', 'C', 'D', 'E']:
                key = f'option_{opt.lower()}'
                if q.get(key) and q.get(key) not in ['选项A', '选项B', '选项C', '选项D', '选项E']:
                    options.append(f"{opt}. {q[key]}")
            
            opts_text = '\n'.join(options) if options else "（选项信息暂缺）"
            
            return f"""🎯 **第4层：逆向工程。**

还是解不出来？那我们不从题干出发，**从选项倒推**。

选项：
{opts_text}

**回答我**：
1. 哪个选项看起来"最合理"？为什么？
2. 哪个选项看起来"最离谱"？为什么？
3. 如果让你猜，你猜哪个？（凭直觉）

（这不是让你蒙，是训练你的"题感"）
"""
        
        # 第4层：最小提示（仍然不给答案）
        elif level == 5:
            # 根据题型给最小提示
            if '充分性判断' in q.get('question_type', ''):
                hint = "提示：先单独看条件（1），不要管条件（2）。条件（1）成立时，结论一定成立吗？"
            elif '综合推理' in q.get('question_type', '') or '综合推理' in q.get('tags', ''):
                hint = "提示：把每个人、每个条件列成表格，一行行填，不要空想。"
            elif '排列组合' in q.get('tags', ''):
                hint = "提示：分类讨论。把所有情况分成2-3类，分别计算。"
            elif '概率' in q.get('tags', ''):
                hint = "提示：先算'总情况数'，再算'符合条件的情况数'，相除。"
            elif '集合' in q.get('tags', ''):
                hint = "提示：画韦恩图。几个集合，画几个圈，把数字填进去。"
            elif '数列' in q.get('tags', ''):
                hint = "提示：写出前几项，找规律。等差数列的首项和公差是多少？"
            else:
                hint = "提示：把题目中的文字'翻译'成数学式子。未知数设为x，条件写成等式或不等式。"
            
            return f"""💡 **第5层：最小提示（最后一步脚手架）**

{hint}

**这是最后一次提示。**现在请你：
1. 按这个提示试着写一步
2. 哪怕写错了也没关系
3. 写出来，我们继续

（如果这步之后还是完全不会，这道题我们标记为"超纲盲区"，跳过，回头专门练这个知识点）
"""
        
        # 超过5层：标记盲区，跳过
        else:
            # 记录为盲区
            return f"""⏭️ **这道题我们先跳过。**

这不是放弃，是**战略撤退**。这道题暴露了一个重要盲区：
• 题型：{q['question_type']}
• 知识点：{q.get('tags', '未知')}
• 难度：{q['difficulty']}

**已标记为你的"超级盲区"**，后续会重点安排这个知识点的基础训练。

---

**现在进入下一题——**
{self._finish_or_next()}
"""
    
    
    def _get_probe_question(self, q: dict) -> str:
        """获取探测问题"""
        q_type = q.get('question_type', '')
        
        if '充分性判断' in q_type:
            return "这道题的条件（1）和（2），你觉得哪个更像'充分'的？为什么？"
        elif '问题求解' in q_type:
            return "这道题你最想用什么公式/方法？说出来，哪怕不确定。"
        else:
            return "先别急着算。告诉我：这道题在考什么知识点？"
    
    def _get_next_question(self, q: dict, user_response: str) -> str:
        """根据用户回答生成下一个问题"""
        self.current_dialogue_step += 1
        
        # 基于深度生成不同追问
        step = self.current_dialogue_step
        
        if step == 1:
            return f"""🤔 **追问 1/4 - 思路探测**

你说"{user_response[:30]}..."

如果这个方法是对的，那如果题目中的数字翻倍，方法还适用吗？为什么？
"""
        elif step == 2:
            return f"""🔍 **追问 2/4 - 边界测试**

很好，继续。这道题的"陷阱"在哪里？
哪个地方最容易让人掉进去？

（想不出来就说"想不出来"，没关系）
"""
        elif step == 3:
            return f"""⚡ **追问 3/4 - 变式挑战**

假设我把题目条件改一下：
“如果...（加一个限制条件）...，答案会变吗？怎么变？”

这是检验真理解的试金石。
"""
        else:
            # 生成新的题目或结束
            return self._finish_or_next()
    
    def _test_real_understanding(self) -> str:
        """测试用户是否真的懂了"""
        return f"""🧐 **别急着说懂了，接受最终测试：**

请用**一句话**说出这道题的本质考点。
然后告诉我：这类题通用的"防错 checklist"是什么？

（说不出来 = 还没真懂，我们继续）
"""
    
    def _finish_or_next(self) -> str:
        """结束当前题或进入下一题"""
        # 重置卡壳状态
        self.no_clue_level = 0
        self.is_no_clue_mode = False
        
        if self.current_session and self.current_session['questions']:
            # 移除当前题
            self.current_session['questions'].pop(0)
            
            if self.current_session['questions']:
                self.current_question = self.current_session['questions'][0]
                self.current_dialogue_step = 0
                
                return f"""✅ **这题拷问结束。**

---

下一题——

{self._format_question(self.current_question)}"""
            else:
                return "🎉 **训练完成！**\n\n今天的苏格拉底拷问结束了。复盘一下今天暴露的盲区，明天继续！"
        
        return "训练已结束。发送'开始MBA训练'重新开始。"
    
    def get_blind_spot_report(self) -> str:
        """生成盲区报告"""
        diagnosis = self.coach.analyze_weak_points()
        
        report = """🔴 **盲区诊断报告**

"""
        if diagnosis.blind_spots:
            report += "**发现的盲区**：\n"
            for i, spot in enumerate(diagnosis.blind_spots, 1):
                report += f"{i}. {spot}\n"
        else:
            report += "暂无明确盲区（数据不足，多练习后会更精准）\n"
        
        report += f"""
📊 **薄弱点统计**：
"""
        for wp in diagnosis.weak_points[:5]:
            tags = ', '.join(wp.get('tags', []))
            report += f"• {tags}\n"
        
        return report
    
    def close(self):
        self.coach.close()


# 快捷命令处理器
def handle_command(command: str) -> str:
    """处理用户命令"""
    manager = SocratesSessionManager()
    
    try:
        if command in ['开始MBA训练', '开始训练', 'mba训练', '苏格拉底']:
            return manager.start_training('daily', 10)
        
        elif command == '盲区报告':
            return manager.get_blind_spot_report()
        
        elif command.startswith('出题'):
            parts = command.split()
            count = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 10
            return manager.start_training('daily', count)
        
        else:
            # 当作对话处理
            return manager.process_user_response(command)
    
    finally:
        manager.close()


if __name__ == '__main__':
    if len(sys.argv) > 1:
        print(handle_command(sys.argv[1]))
    else:
        print("使用方法: python3 socrates_cli.py '开始MBA训练'")
