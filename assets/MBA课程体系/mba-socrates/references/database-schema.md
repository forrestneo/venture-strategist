# 数据库架构参考

## 表结构

| 表名 | 行数 | 说明 |
|------|------|------|
| `questions` | 260 | 题库主表（数学132 + 逻辑128） |
| `knowledge_graph` | 16 | 知识点节点（容斥原理、等差数列、充分性判断等） |
| `practice_records` | 0 | 练习记录（需重新积累） |
| `wrong_questions` | 0 | 错题记录（需重新积累） |
| `diagnosis_sessions` | 6 | 诊断会话历史 |
| `socratic_dialogues` | 0 | 苏格拉底对话记录 |
| `user_knowledge_mastery` | 0 | 用户掌握度评分 |

## 验证命令

```bash
# 检查表
sqlite3 ~/.hermes/skills/mba-socrates/data/mba_question_bank.db ".tables"

# 检查题数
sqlite3 ~/.hermes/skills/mba-socrates/data/mba_question_bank.db "SELECT COUNT(*) FROM questions"

# 检查知识点
sqlite3 ~/.hermes/skills/mba-socrates/data/mba_question_bank.db "SELECT * FROM knowledge_graph"

# 运行引擎统计
cd ~/.hermes/skills/mba-socrates && python3 socrates_engine.py stats
```

## 知识点列表

| ID | 知识点 | 领域 |
|----|--------|------|
| 1-12 | 基础数学 | 管综数学 |
| 13-16 | 逻辑基础 | 管综逻辑 |

（完整列表通过 `sqlite3` 查询 `knowledge_graph` 表）

## 恢复历史

- **2026-03-07**: 从飞书导出260道题，首次构建SQLite
- **2026-05-03**: v1.0 完成，包含苏格拉底引擎+诊断+CLI
- **2026-05-28**: 通过 `socrates_mba_v1.0.tar.gz` 恢复到 `~/.hermes/skills/mba-socrates/`
- **2026-06-03**: 引擎新增 `_init_from_seed()` 自动建库机制，支持从 `data/seed.json` 首次初始化

## seed.json 导出（用于发布）

技能市场 等平台拒绝 .db 文件。发布前用以下命令导出为 JSON：

```bash
cd <skill-dir>
sqlite3 data/mba_question_bank.db ".mode json" ".output data/seed.json" "SELECT * FROM questions ORDER BY id" ".output stdout"
sqlite3 data/mba_question_bank.db ".mode json" ".output /tmp/kg.json" "SELECT * FROM knowledge_graph" ".output stdout"

# 合并为一个 seed.json 供 setup_db.py 使用
python3 -c "
import json
with open('data/seed.json') as f: q = json.load(f)
with open('/tmp/kg.json') as f: kg = json.load(f)
seed = {'questions': q, 'knowledge_graph': kg}
with open('data/seed.json','w',encoding='utf-8') as f:
    json.dump(seed, f, ensure_ascii=False, indent=2)
print(f'Exported {len(q)} questions + {len(kg)} knowledge nodes')
"
```

引擎首次运行会自动检测 `.db` 不存在，自动从 `data/seed.json` 建库。
