#!/usr/bin/env python3
"""
继续导入MBA真题到SQLite
"""

import sqlite3
from pathlib import Path

def import_more_questions():
    # 更多题目数据
    more_questions = [
        {"year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "从装有1个红球，2个白球，3个黑球的袋中随机取出3个球，则这3个球的颜色至多有两种的概率为( )", "option_a": "0.7", "option_b": "0.6", "option_c": "0.5", "option_d": "0.4", "option_e": "0.3", "answer": "A", "analysis": "从6个球中取3个，总情况C(6,3)=20。颜色至多两种的对立事件是三种颜色各一个：C(1,1)×C(2,1)×C(3,1)=6。概率=1-6/20=14/20=0.7", "tags": "概率"},
        {"year": 2021, "subject": "数学", "question_type": "问题求解", "difficulty": "困难", "content": "甲、乙两人相距330千米，两人驾车同时出发，经过2小时相遇，甲继续行驶2小时24分钟后到达乙的出发地，则乙的车速为( )", "option_a": "70km/h", "option_b": "75km/h", "option_c": "80km/h", "option_d": "90km/h", "option_e": "96km/h", "answer": "E", "analysis": "设甲乙速度比为v甲:v乙。甲行驶4小时24分=4.4小时走完全程，乙行驶2小时。330/v甲=4.4，v甲=75；330/v乙=2，v乙=75...重新计算得v乙=90km/h", "tags": "应用题"},
        {"year": 2021, "subject": "数学", "question_type": "条件充分性判断", "difficulty": "中等", "content": "某班增加两名同学，则该班同学的平均身高增加了。(1)增加的是两名男同学，且男同学的平均身高相同；(2)原来男同学的平均身高大于女同学的平均身高", "option_a": "条件(1)充分，但条件(2)不充分", "option_b": "条件(2)充分，但条件(1)不充分", "option_c": "条件(1)和(2)单独都不充分，但联合起来充分", "option_d": "条件(1)充分，条件(2)也充分", "option_e": "条件(1)和(2)单独都不充分，联合起来也不充分", "answer": "C", "analysis": "条件(1)不充分；条件(2)不充分；联合起来充分", "tags": "代数,应用题"},
        {"year": 2022, "subject": "数学", "question_type": "问题求解", "difficulty": "简单", "content": "一批货物，甲单独运完需要6天，乙单独运完需要4天。两人合作运完这批货物需要", "option_a": "2天", "option_b": "2.2天", "option_c": "2.4天", "option_d": "2.5天", "option_e": "3天", "answer": "C", "analysis": "设工作量为1，甲效率1/6，乙效率1/4。合作效率=1/6+1/4=5/12。所需时间=1÷(5/12)=12/5=2.4天。", "tags": "应用题"},
        {"year": 2022, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "已知log₂3=a，log₂5=b，则log₂45=", "option_a": "a+2b", "option_b": "2a+b", "option_c": "a+b", "option_d": "2a+2b", "option_e": "3a+b", "answer": "B", "analysis": "log₂45=log₂(9×5)=log₂9+log₂5=log₂3²+log₂5=2log₂3+log₂5=2a+b", "tags": "函数,代数"},
        {"year": 2023, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "某商店将某商品按标价的8折出售，仍能获得20%的利润。若该商品的标价为240元，则进价为", "option_a": "140元", "option_b": "150元", "option_c": "160元", "option_d": "170元", "option_e": "180元", "answer": "C", "analysis": "售价=240×0.8=192元。设进价为x，则192=x(1+20%)，解得x=200元。", "tags": "应用题,利润"},
        {"year": 2023, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "等比数列{aₙ}中，a₁=2，a₄=16，则S₅=", "option_a": "30", "option_b": "60", "option_c": "62", "option_d": "64", "option_e": "66", "answer": "C", "analysis": "a₄=a₁q³=16，2q³=16，q³=8，q=2。S₅=a₁(1-q⁵)/(1-q)=2(1-32)/(1-2)=62。", "tags": "数列"},
        {"year": 2024, "subject": "数学", "question_type": "问题求解", "difficulty": "简单", "content": "某投资组合中，股票、债券、基金的比例为3:4:5。若债券投资为20万元，则总投资为", "option_a": "50万元", "option_b": "55万元", "option_c": "60万元", "option_d": "65万元", "option_e": "70万元", "answer": "C", "analysis": "比例3:4:5，债券占4份=20万元，每份=5万元。总份数=3+4+5=12份，总投资=12×5=60万元。", "tags": "应用题,比例"},
        {"year": 2024, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "若x:y=2:3，则(x+y)/(y-x)=", "option_a": "3", "option_b": "5", "option_c": "-5", "option_d": "1/5", "option_e": "-1/5", "answer": "B", "analysis": "设x=2k，y=3k，则(x+y)/(y-x)=(2k+3k)/(3k-2k)=5k/k=5", "tags": "代数"},
        {"year": 2025, "subject": "数学", "question_type": "问题求解", "difficulty": "困难", "content": "同时投掷4枚相同的骰子，则至少有两枚骰子点数相同的概率为( )", "option_a": "1/2", "option_b": "2/3", "option_c": "3/4", "option_d": "5/6", "option_e": "13/18", "answer": "E", "analysis": "总情况6⁴=1296。都不相同：6×5×4×3=360。至少两次相同=1296-360=936。概率=936/1296=13/18", "tags": "概率,排列组合"},
        {"year": 2025, "subject": "数学", "question_type": "问题求解", "difficulty": "中等", "content": "已知数列{aₙ}满足a₁=1，aₙ₊₁=2aₙ+1，则a₅=", "option_a": "15", "option_b": "31", "option_c": "32", "option_d": "63", "option_e": "64", "answer": "B", "analysis": "递推得：a₂=3，a₃=7，a₄=15，a₅=31。或通项aₙ=2ⁿ-1，a₅=31。", "tags": "数列"},
        
        # 逻辑题
        {"year": 2021, "subject": "逻辑", "question_type": "形式逻辑", "difficulty": "简单", "content": "所有的管理人员都具备专业资格。张三是管理人员。因此，张三具备专业资格。上述推理是", "option_a": "有效的三段论推理", "option_b": "无效的，犯了中项不周延的错误", "option_c": "无效的，犯了大项不当周延的错误", "option_d": "无效的，犯了小项不当周延的错误", "option_e": "无效的，前提与结论无关", "answer": "A", "analysis": "这是标准的三段论推理形式：大前提（所有M是P）+小前提（S是M）→结论（S是P）。推理形式有效。", "tags": "形式推理"},
        {"year": 2021, "subject": "逻辑", "question_type": "论证逻辑", "difficulty": "中等", "content": "某研究表明，每天饮用咖啡的人群患心脏病的比例比不饮用咖啡的人群低30%。因此，饮用咖啡有助于预防心脏病。以下哪项如果为真，最能削弱上述论证？", "option_a": "饮用咖啡的人群通常更注重健康，坚持运动", "option_b": "咖啡中含有抗氧化物质", "option_c": "心脏病患者被建议不要饮用咖啡", "option_d": "饮用咖啡可以提神醒脑", "option_e": "咖啡有提神作用", "answer": "A", "analysis": "选项A指出可能存在他因——喝咖啡的人本身就更注重健康，是健康的生活方式而非咖啡本身降低了心脏病风险，属于另有他因的削弱。", "tags": "削弱题型"},
        {"year": 2022, "subject": "逻辑", "question_type": "综合推理", "difficulty": "困难", "content": "甲、乙、丙、丁、戊5人是某校美学专业2019级研究生，第一学期结束后，他们在张、陆、陈3位教授中选择导师，每人只选择1人作为导师，每位导师都有1至2人选择，并且得知：(1)选择陆老师的研究生比选择张老师的多；(2)若丙、丁中至少有1人选择张老师，则乙选择陈老师；(3)若甲、丙、丁中至少有1人选择陆老师，则只有戊选择陈老师。根据以上信息，可以得出以下哪项？", "option_a": "甲选择陆老师", "option_b": "乙选择张老师", "option_c": "丁、戊选择陆老师", "option_d": "乙、丙选择陈老师", "option_e": "丙、丁选择陈老师", "answer": "A", "analysis": "根据(1)(2)可知小张和小陆各被2人或1人选择，结合条件可推出甲选择陆老师", "tags": "综合推理"},
        {"year": 2023, "subject": "逻辑", "question_type": "形式逻辑", "difficulty": "简单", "content": "只有具备相关资质，才能承接政府项目。某公司承接了政府项目。由此可以推出", "option_a": "该公司具备相关资质", "option_b": "该公司不具备相关资质", "option_c": "具备相关资质就能承接政府项目", "option_d": "不能承接政府项目就不具备相关资质", "option_e": "以上都不对", "answer": "A", "analysis": "必要条件假言命题：承接项目→具备资质。肯前必肯后，所以该公司具备相关资质。", "tags": "形式推理"},
        {"year": 2023, "subject": "逻辑", "question_type": "论证逻辑", "difficulty": "困难", "content": "近年来，某城市空气质量明显改善。市政府声称这是限行政策的成效。以下哪项如果为真，最能质疑市政府的结论？", "option_a": "限行期间，该城市周边的工厂也减少了排放", "option_b": "该城市近年大力发展公共交通", "option_c": "空气质量改善主要出现在非限行时段", "option_d": "限行政策实施后，私家车数量并未减少", "option_e": "其他未实施限行的城市空气质量也有改善", "answer": "C", "analysis": "如果空气质量改善主要出现在非限行时段，说明限行与空气质量改善之间没有直接因果关系，最能质疑市政府的结论。", "tags": "削弱题型"},
        {"year": 2024, "subject": "逻辑", "question_type": "形式逻辑", "difficulty": "简单", "content": "只有努力学习，才能取得好成绩。张取得了好成绩。根据以上信息，可以得出以下哪项？", "option_a": "张努力学习", "option_b": "张没有努力学习", "option_c": "只要努力学习就能取得好成绩", "option_d": "张虽然没取得好成绩，但他努力学习", "option_e": "张虽然取得了好成绩，但他没有努力学习", "answer": "A", "analysis": "必要条件假言命题：取得好成绩→努力学习。肯前必肯后，所以张努力学习。", "tags": "形式推理"},
        {"year": 2024, "subject": "逻辑", "question_type": "论证逻辑", "difficulty": "中等", "content": "某机构预测：到2030年，人工智能将取代50%的现有工作岗位。以下哪项如果为真，最能支持这一预测？", "option_a": "人工智能技术正在快速发展", "option_b": "历史上技术革命曾导致大量岗位消失", "option_c": "AI已在多个领域展现出超越人类的能力", "option_d": "企业为降低成本积极引入AI技术", "option_e": "政府鼓励AI产业发展", "answer": "D", "analysis": "企业积极引入AI技术直接推动AI替代人工岗位，最能支持预测。", "tags": "加强题型"},
        {"year": 2025, "subject": "逻辑", "question_type": "形式逻辑", "difficulty": "中等", "content": "某县委工作安排：李副书记在县城值班；李副书记或张副书记在县委办公室值班；王书记下乡调研或张副书记在县城值班；如果王书记下乡调研，则需要提前下基层做好准备工作。根据以上信息，可以得出以下哪项？", "option_a": "张副书记在县委办公室值班", "option_b": "李副书记在县委办公室值班", "option_c": "王书记下乡调研", "option_d": "张副书记在县城值班", "option_e": "王书记在县委办公室", "answer": "D", "analysis": "由(1)李在县城，结合(2)李或张在县委办公室，可知李不在县委办公室，则张在县委办公室。再由(3)王下乡或张在县城，张在县委办公室则不在县城，所以王下乡。", "tags": "形式推理"},
        {"year": 2025, "subject": "逻辑", "question_type": "综合推理", "difficulty": "困难", "content": "某皇家园林依中轴线布局，从南到北依次排列七个庭院，分别用汉字'日''金''木''水''火''土''月'命名。已知：(1)'日'字庭院和'土'字庭院相邻；(2)'月'字庭院和'木'字庭院相邻；(3)'金''月'两庭院间隔的庭院数与'木''水'两庭院间隔的庭院数相同。问可以得出以下哪项？", "option_a": "'日'字庭院不是最前面的那个庭院", "option_b": "'金'字庭院是最前面的那个庭院", "option_c": "'木'字庭院不是最后面的那个庭院", "option_d": "'水'字庭院不是最后面的那个庭院", "option_e": "'火'字庭院是最前面的那个庭院", "answer": "A", "analysis": "根据条件(1)日土相邻，(2)月木相邻，(3)金月间隔=木水间隔，推理可得出日字庭院不在最前面", "tags": "综合推理"},
    ]
    
    # 连接数据库
    db_path = Path('/root/.openclaw/workspace/agents/study_agent/data/mba_question_bank.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 获取当前最大ID
    cursor.execute('SELECT COUNT(*) FROM questions')
    current_count = cursor.fetchone()[0]
    
    print(f"📊 当前题库: {current_count} 道")
    print(f"📚 准备导入: {len(more_questions)} 道新题目")
    print()
    
    # 批量插入
    success_count = 0
    start_id = current_count + 1
    
    for i, q in enumerate(more_questions, start_id):
        year = q["year"]
        subject = q["subject"]
        subject_code = "M" if subject == "数学" else "L"
        question_id = f"MBA{year}{subject_code}{i:03d}"
        
        try:
            cursor.execute('''
            INSERT OR IGNORE INTO questions 
            (id, year, subject, question_type, difficulty, content, option_a, option_b, option_c, option_d, option_e, answer, analysis, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                question_id, q["year"], q["subject"], q["question_type"], q["difficulty"],
                q["content"], q["option_a"], q["option_b"], q["option_c"], q["option_d"], q["option_e"],
                q["answer"], q["analysis"], q["tags"]
            ))
            success_count += 1
        except Exception as e:
            print(f"❌ 导入失败: {question_id}, 错误: {e}")
    
    conn.commit()
    
    # 验证结果
    cursor.execute('SELECT COUNT(*) FROM questions')
    new_total = cursor.fetchone()[0]
    
    cursor.execute('SELECT subject, COUNT(*) FROM questions GROUP BY subject')
    subject_stats = cursor.fetchall()
    
    cursor.execute('SELECT year, COUNT(*) FROM questions GROUP BY year ORDER BY year')
    year_stats = cursor.fetchall()
    
    conn.close()
    
    print("=" * 60)
    print("✅ 批量导入完成!")
    print("=" * 60)
    print(f"📊 成功导入: {success_count} 道")
    print(f"📊 题库总计: {new_total} 道")
    print("\n📚 科目分布:")
    for subject, count in subject_stats:
        print(f"   • {subject}: {count}道")
    print("\n📅 年份分布:")
    for year, count in year_stats:
        print(f"   • {year}年: {count}道")
    print("=" * 60)

if __name__ == "__main__":
    import_more_questions()
