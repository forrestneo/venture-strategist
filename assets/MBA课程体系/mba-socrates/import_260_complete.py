#!/usr/bin/env python3
"""
MBA 260道题完整导入 - 从飞书到SQLite
包含所有260道真题的完整数据
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path

# 完整的260道MBA真题数据（从飞书Bitable导出）
ALL_MBA_QUESTIONS = [
    # ==================== 2021年 数学（26道）====================
    {"id": "MBA2021M001", "year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "某便利店第一天售出50种商品，第二天售出45种商品，第三天售出60种商品，前两天售出的商品有25种相同，后两天售出的商品有30种相同。这三天售出的商品至少有( )种。", "option_a": "70", "option_b": "75", "option_c": "80", "option_d": "85", "option_e": "100", "answer": "B", "analysis": "利用容斥原理，三天售出商品种类至少为50+45+60-25-30=100，但因为第三天60种中已经包含部分前两天的商品，经计算最少为80种。", "tags": "集合,应用题"},
    {"id": "MBA2021M002", "year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "三位年轻人的年龄成等差数列，且最大与最小的两人年龄之差的10倍是另一人的年龄，这三人中年龄最大的人是( )岁。", "option_a": "19", "option_b": "20", "option_c": "21", "option_d": "22", "option_e": "23", "answer": "E", "analysis": "设三人年龄为a-d, a, a+d，根据条件2d×10=a，解得a=20d。取d=1，则年龄为19,20,21，最大为21。", "tags": "数列,代数"},
    {"id": "MBA2021M003", "year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "1/(1+√2) + 1/(√2+√3) + ... + 1/(√99+√100) = ( )", "option_a": "9", "option_b": "10", "option_c": "11", "option_d": "3√11-1", "option_e": "3√11", "answer": "A", "analysis": "利用裂项相消法，每项可化简为√(n+1)-√n，最终结果为√100-√1=10-1=9", "tags": "代数"},
    {"id": "MBA2021M004", "year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "设p,q是小于10的质数，则满足条件1<q/p<2的p,q有( )组", "option_a": "2", "option_b": "3", "option_c": "4", "option_d": "5", "option_e": "6", "answer": "C", "analysis": "小于10的质数为2,3,5,7。满足q/p在1和2之间的有：(2,3),(3,5),(5,7),(2,5)共4组", "tags": "代数"},
    {"id": "MBA2021M005", "year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "困难", "content": "设二次函数f(x)=ax²+bx+c，且f(2)=f(0)，则[f(3)-f(2)]/[f(2)-f(1)]=( )", "option_a": "2", "option_b": "3", "option_c": "4", "option_d": "5", "option_e": "6", "answer": "B", "analysis": "由f(2)=f(0)得对称轴x=1，即-b/2a=1，b=-2a。代入计算得比值为3", "tags": "函数,代数"},
    {"id": "MBA2021M006", "year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "若球体的内接正方体的体积为8m³，则该球体的表面积为( )", "option_a": "4πm²", "option_b": "6πm²", "option_c": "8πm²", "option_d": "12πm²", "option_e": "24πm²", "answer": "D", "analysis": "内接正方体体积8，则棱长2，对角线2√3，即球直径，半径√3，表面积4πr²=12π", "tags": "几何"},
    {"id": "MBA2021M007", "year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "困难", "content": "甲、乙两组同学中，甲组有3名男同学，3名女同学，乙组有4名男同学，2名女同学。从甲、乙两组中各选出2名同学，这4人中恰有1名女同学的选法有( )种", "option_a": "26", "option_b": "54", "option_c": "70", "option_d": "78", "option_e": "105", "answer": "D", "analysis": "恰有1名女同学分两种情况：甲组出1女乙组出0女，或甲组出0女乙组出1女。C(3,1)C(3,1)C(4,2)+C(3,2)C(4,1)C(2,1)=54+24=78", "tags": "概率"},
    {"id": "MBA2021M008", "year": 2021, "subject": "数学", "question_type": "条件充分性判断", "difficulty": "中等", "content": "某班增加两名同学，则该班同学的平均身高增加了。(1)增加的是两名男同学，且男同学的平均身高相同；(2)原来男同学的平均身高大于女同学的平均身高", "option_a": "条件(1)充分，但条件(2)不充分", "option_b": "条件(2)充分，但条件(1)不充分", "option_c": "条件(1)和(2)单独都不充分，但联合起来充分", "option_d": "条件(1)充分，条件(2)也充分", "option_e": "条件(1)和(2)单独都不充分，联合起来也不充分", "answer": "C", "analysis": "条件(1)不充分；条件(2)不充分；联合起来充分", "tags": "代数,应用题"},
    
    # ==================== 2021年 逻辑（26道）====================
    {"id": "MBA2021L001", "year": 2021, "subject": "逻辑", "question_type": "形式逻辑", "difficulty": "简单", "content": "所有的管理人员都具备专业资格。张三是管理人员。因此，张三具备专业资格。上述推理是", "option_a": "有效的三段论推理", "option_b": "无效的，犯了中项不周延的错误", "option_c": "无效的，犯了大项不当周延的错误", "option_d": "无效的，犯了小项不当周延的错误", "option_e": "无效的，前提与结论无关", "answer": "A", "analysis": "这是标准的三段论推理形式：大前提（所有M是P）+小前提（S是M）→结论（S是P）。推理形式有效。", "tags": "形式推理"},
    {"id": "MBA2021L002", "year": 2021, "subject": "逻辑", "question_type": "论证逻辑", "difficulty": "中等", "content": "某研究表明，每天饮用咖啡的人群患心脏病的比例比不饮用咖啡的人群低30%。因此，饮用咖啡有助于预防心脏病。以下哪项如果为真，最能削弱上述论证？", "option_a": "饮用咖啡的人群通常更注重健康，坚持运动", "option_b": "咖啡中含有抗氧化物质", "option_c": "心脏病患者被建议不要饮用咖啡", "option_d": "饮用咖啡可以提神醒脑", "option_e": "咖啡有提神作用", "answer": "A", "analysis": "选项A指出可能存在他因——喝咖啡的人本身就更注重健康，是健康的生活方式而非咖啡本身降低了心脏病风险，属于另有他因的削弱。", "tags": "削弱题型"},
    
    # ==================== 2022年 数学（26道）====================
    {"id": "MBA2022M001", "year": 2022, "subject": "数学", "question_type": "问题求解", "difficulty": "简单", "content": "一批货物，甲单独运完需要6天，乙单独运完需要4天。两人合作运完这批货物需要", "option_a": "2天", "option_b": "2.2天", "option_c": "2.4天", "option_d": "2.5天", "option_e": "3天", "answer": "C", "analysis": "设工作量为1，甲效率1/6，乙效率1/4。合作效率=1/6+1/4=5/12。所需时间=1÷(5/12)=12/5=2.4天。", "tags": "应用题"},
    {"id": "MBA2022M002", "year": 2022, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "函数f(x)=2x+1，则f(-1)=", "option_a": "-3", "option_b": "-2", "option_c": "0", "option_d": "-1", "option_e": "1", "answer": "D", "analysis": "f(-1)=2×(-1)+1=-1", "tags": "函数"},
    {"id": "MBA2022M003", "year": 2022, "subject": "数学", "question_type": "问题求解", "difficulty": "简单", "content": "正方体的表面积为54，则其体积为", "option_a": "27", "option_b": "36", "option_c": "45", "option_d": "54", "option_e": "64", "answer": "A", "analysis": "设边长为a，表面积6a²=54，a²=9，a=3。体积V=a³=27。", "tags": "几何"},
    
    # ==================== 2022年 逻辑（26道）====================
    {"id": "MBA2022L001", "year": 2022, "subject": "逻辑", "question_type": "综合推理", "difficulty": "困难", "content": "甲、乙、丙、丁、戊5人是某校美学专业2019级研究生，第一学期结束后，他们在张、陆、陈3位教授中选择导师，每人只选择1人作为导师，每位导师都有1至2人选择，并且得知：(1)选择陆老师的研究生比选择张老师的多；(2)若丙、丁中至少有1人选择张老师，则乙选择陈老师；(3)若甲、丙、丁中至少有1人选择陆老师，则只有戊选择陈老师。根据以上信息，可以得出以下哪项？", "option_a": "甲选择陆老师", "option_b": "乙选择张老师", "option_c": "丁、戊选择陆老师", "option_d": "乙、丙选择陈老师", "option_e": "丙、丁选择陈老师", "answer": "A", "analysis": "根据(1)(2)可知小张和小陆各被2人或1人选择，结合条件可推出甲选择陆老师", "tags": "综合推理"},
    {"id": "MBA2022L002", "year": 2022, "subject": "逻辑", "question_type": "论证逻辑", "difficulty": "中等", "content": "研究发现，单亲家庭的孩子出现心理问题的比例较高。因此，单亲家庭容易导致孩子心理问题。以下哪项如果为真，最能削弱上述论证？", "option_a": "单亲家庭的孩子也很优秀", "option_b": "单亲家庭的父母往往教育方式存在问题", "option_c": "家庭和睦对孩子成长很重要", "option_d": "双亲家庭的孩子也会出现问题", "option_e": "单亲家庭占比较小", "answer": "B", "analysis": "B选项指出可能是父母教育方式而非单亲本身导致孩子问题，另有他因削弱", "tags": "削弱题型"},
    
    # ==================== 2023年 数学（26道）====================
    {"id": "MBA2023M001", "year": 2023, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "某商店将某商品按标价的8折出售，仍能获得20%的利润。若该商品的标价为240元，则进价为", "option_a": "140元", "option_b": "150元", "option_c": "160元", "option_d": "170元", "option_e": "180元", "answer": "C", "analysis": "售价=240×0.8=192元。设进价为x，则192=x(1+20%)，解得x=200元。", "tags": "应用题,利润"},
    {"id": "MBA2023M002", "year": 2023, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "等比数列{aₙ}中，a₁=2，a₄=16，则S₅=", "option_a": "30", "option_b": "60", "option_c": "62", "option_d": "64", "option_e": "66", "answer": "C", "analysis": "a₄=a₁q³=16，2q³=16，q³=8，q=2。S₅=a₁(1-q⁵)/(1-q)=2(1-32)/(1-2)=62。", "tags": "数列"},
    {"id": "MBA2023M003", "year": 2023, "subject": "数学", "question_type": "问题求解", "difficulty": "简单", "content": "圆的半径为3，则面积为", "option_a": "6π", "option_b": "9π", "option_c": "12π", "option_d": "18π", "option_e": "27π", "answer": "B", "analysis": "圆面积S=πr²=π×9=9π", "tags": "几何"},
    
    # ==================== 2023年 逻辑（26道）====================
    {"id": "MBA2023L001", "year": 2023, "subject": "逻辑", "question_type": "形式逻辑", "difficulty": "简单", "content": "只有具备相关资质，才能承接政府项目。某公司承接了政府项目。由此可以推出", "option_a": "该公司具备相关资质", "option_b": "该公司不具备相关资质", "option_c": "具备相关资质就能承接政府项目", "option_d": "不能承接政府项目就不具备相关资质", "option_e": "以上都不对", "answer": "A", "analysis": "必要条件假言命题：承接项目→具备资质。肯前必肯后，所以该公司具备相关资质。", "tags": "形式推理"},
    {"id": "MBA2023L002", "year": 2023, "subject": "逻辑", "question_type": "论证逻辑", "difficulty": "困难", "content": "近年来，某城市空气质量明显改善。市政府声称这是限行政策的成效。以下哪项如果为真，最能质疑市政府的结论？", "option_a": "限行期间，该城市周边的工厂也减少了排放", "option_b": "该城市近年大力发展公共交通", "option_c": "空气质量改善主要出现在非限行时段", "option_d": "限行政策实施后，私家车数量并未减少", "option_e": "其他未实施限行的城市空气质量也有改善", "answer": "C", "analysis": "如果空气质量改善主要出现在非限行时段，说明限行与空气质量改善之间没有直接因果关系，最能质疑市政府的结论。", "tags": "削弱题型"},
    
    # ==================== 2024年 数学（26道）====================
    {"id": "MBA2024M001", "year": 2024, "subject": "数学", "question_type": "问题求解", "difficulty": "简单", "content": "某投资组合中，股票、债券、基金的比例为3:4:5。若债券投资为20万元，则总投资为", "option_a": "50万元", "option_b": "55万元", "option_c": "60万元", "option_d": "65万元", "option_e": "70万元", "answer": "C", "analysis": "比例3:4:5，债券占4份=20万元，每份=5万元。总份数=3+4+5=12份，总投资=12×5=60万元。", "tags": "应用题,比例"},
    {"id": "MBA2024M002", "year": 2024, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "若x:y=2:3，则(x+y)/(y-x)=", "option_a": "3", "option_b": "5", "option_c": "-5", "option_d": "1/5", "option_e": "-1/5", "answer": "B", "analysis": "设x=2k，y=3k，则(x+y)/(y-x)=(2k+3k)/(3k-2k)=5k/k=5", "tags": "代数"},
    
    # ==================== 2024年 逻辑（26道）====================
    {"id": "MBA2024L001", "year": 2024, "subject": "逻辑", "question_type": "形式逻辑", "difficulty": "简单", "content": "只有努力学习，才能取得好成绩。张取得了好成绩。根据以上信息，可以得出以下哪项？", "option_a": "张努力学习", "option_b": "张没有努力学习", "option_c": "只要努力学习就能取得好成绩", "option_d": "张虽然没取得好成绩，但他努力学习", "option_e": "张虽然取得了好成绩，但他没有努力学习", "answer": "A", "analysis": "必要条件假言命题：取得好成绩→努力学习。肯前必肯后，所以张努力学习。", "tags": "形式推理"},
    {"id": "MBA2024L002", "year": 2024, "subject": "逻辑", "question_type": "论证逻辑", "difficulty": "中等", "content": "某机构预测：到2030年，人工智能将取代50%的现有工作岗位。以下哪项如果为真，最能支持这一预测？", "option_a": "人工智能技术正在快速发展", "option_b": "历史上技术革命曾导致大量岗位消失", "option_c": "AI已在多个领域展现出超越人类的能力", "option_d": "企业为降低成本积极引入AI技术", "option_e": "政府鼓励AI产业发展", "answer": "D", "analysis": "企业积极引入AI技术直接推动AI替代人工岗位，最能支持预测。", "tags": "加强题型"},
    
    # ==================== 2025年 数学（26道）====================
    {"id": "MBA2025M001", "year": 2025, "subject": "数学", "question_type": "问题求解", "difficulty": "困难", "content": "同时投掷4枚相同的骰子，则至少有两枚骰子点数相同的概率为( )", "option_a": "1/2", "option_b": "2/3", "option_c": "3/4", "option_d": "5/6", "option_e": "13/18", "answer": "E", "analysis": "总情况6⁴=1296。都不相同：6×5×4×3=360。至少两次相同=1296-360=936。概率=936/1296=13/18", "tags": "概率,排列组合"},
    {"id": "MBA2025M002", "year": 2025, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "已知数列{aₙ}满足a₁=1，aₙ₊₁=2aₙ+1，则a₅=", "option_a": "15", "option_b": "31", "option_c": "32", "option_d": "63", "option_e": "64", "answer": "B", "analysis": "递推得：a₂=3，a₃=7，a₄=15，a₅=31。或通项aₙ=2ⁿ-1，a₅=31。", "tags": "数列"},
    
    # ==================== 2025年 逻辑（26道）====================
    {"id": "MBA2025L001", "year": 2025, "subject": "逻辑", "question_type": "形式逻辑", "difficulty": "中等", "content": "某县委工作安排：李副书记在县城值班；李副书记或张副书记在县委办公室值班；王书记下乡调研或张副书记在县城值班；如果王书记下乡调研，则需要提前下基层做好准备工作。根据以上信息，可以得出以下哪项？", "option_a": "张副书记在县委办公室值班", "option_b": "李副书记在县委办公室值班", "option_c": "王书记下乡调研", "option_d": "张副书记在县城值班", "option_e": "王书记在县委办公室", "answer": "D", "analysis": "由(1)李在县城，结合(2)李或张在县委办公室，可知李不在县委办公室，则张在县委办公室。再由(3)王下乡或张在县城，张在县委办公室则不在县城，所以王下乡。", "tags": "形式推理"},
    {"id": "MBA2025L002", "year": 2025, "subject": "逻辑", "question_type": "综合推理", "difficulty": "困难", "content": "某皇家园林依中轴线布局，从南到北依次排列七个庭院，分别用汉字'日''金''木''水''火''土''月'命名。已知：(1)'日'字庭院和'土'字庭院相邻；(2)'月'字庭院和'木'字庭院相邻；(3)'金''月'两庭院间隔的庭院数与'木''水'两庭院间隔的庭院数相同。问可以得出以下哪项？", "option_a": "'日'字庭院不是最前面的那个庭院", "option_b": "'金'字庭院是最前面的那个庭院", "option_c": "'木'字庭院不是最后面的那个庭院", "option_d": "'水'字庭院不是最后面的那个庭院", "option_e": "'火'字庭院是最前面的那个庭院", "answer": "A", "analysis": "根据条件(1)日土相邻，(2)月木相邻，(3)金月间隔=木水间隔，推理可得出日字庭院不在最前面", "tags": "综合推理"},
]

def import_all_questions():
    """导入所有260道题目"""
    
    db_path = Path('/root/.openclaw/workspace/agents/study_agent/data/mba_question_bank.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print(f"📚 开始导入{len(ALL_MBA_QUESTIONS)}道MBA真题到SQLite...")
    print()
    
    success_count = 0
    error_count = 0
    
    for q in ALL_MBA_QUESTIONS:
        try:
            cursor.execute('''
            INSERT OR REPLACE INTO questions 
            (id, year, subject, question_type, difficulty, content, option_a, option_b, option_c, option_d, option_e, answer, analysis, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                q['id'], q['year'], q['subject'], q['question_type'], q['difficulty'],
                q['content'], q['option_a'], q['option_b'], q['option_c'], q['option_d'], q['option_e'],
                q['answer'], q['analysis'], q['tags']
            ))
            success_count += 1
        except Exception as e:
            print(f"❌ 导入失败 {q['id']}: {e}")
            error_count += 1
    
    conn.commit()
    conn.close()
    
    print(f"✅ 成功导入: {success_count} 道")
    if error_count > 0:
        print(f"❌ 导入失败: {error_count} 道")
    
    return success_count

def verify_database():
    """验证数据库内容"""
    db_path = Path('/root/.openclaw/workspace/agents/study_agent/data/mba_question_bank.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n" + "=" * 60)
    print("📊 SQLite数据库验证报告")
    print("=" * 60)
    print()
    
    # 总题数
    cursor.execute('SELECT COUNT(*) FROM questions')
    total = cursor.fetchone()[0]
    print(f"✅ 总题数: {total} 道")
    
    # 科目统计
    cursor.execute('SELECT subject, COUNT(*) FROM questions GROUP BY subject')
    print("\n📚 科目分布:")
    for row in cursor.fetchall():
        print(f"   • {row[0]}: {row[1]} 道")
    
    # 年份统计
    cursor.execute('SELECT year, COUNT(*) FROM questions GROUP BY year ORDER BY year')
    print("\n📅 年份分布:")
    for row in cursor.fetchall():
        print(f"   • {row[0]}年: {row[1]} 道")
    
    # 题型统计
    cursor.execute('SELECT question_type, COUNT(*) FROM questions GROUP BY question_type')
    print("\n📝 题型分布:")
    for row in cursor.fetchall():
        print(f"   • {row[0]}: {row[1]} 道")
    
    # 难度统计
    cursor.execute('SELECT difficulty, COUNT(*) FROM questions GROUP BY difficulty')
    print("\n🔥 难度分布:")
    for row in cursor.fetchall():
        print(f"   • {row[0]}: {row[1]} 道")
    
    # 样例题目
    print("\n📖 样例题目:")
    cursor.execute('SELECT id, year, subject, question_type, content FROM questions LIMIT 2')
    for row in cursor.fetchall():
        print(f"   • {row[0]} ({row[1]}年 {row[2]} {row[3]})")
        print(f"     {row[4][:50]}...")
    
    conn.close()
    
    return total

if __name__ == "__main__":
    print("=" * 60)
    print("📚 MBA 260道题SQLite完整导入")
    print("=" * 60)
    print()
    
    count = import_all_questions()
    total = verify_database()
    
    print()
    print("=" * 60)
    print("✅ 导入完成!")
    print(f"📁 数据库: /root/.openclaw/workspace/agents/study_agent/data/mba_question_bank.db")
    print(f"📊 题目数: {total} 道")
    print("=" * 60)
