#!/bin/bash
# 学习管家启动脚本

echo "📚 启动学习管家子Agent..."

# 检查工作目录
WORK_DIR="/root/.openclaw/workspace/agents/study_agent"
if [ ! -d "$WORK_DIR" ]; then
    echo "❌ 工作目录不存在: $WORK_DIR"
    exit 1
fi

# 检查必要文件
if [ ! -f "$WORK_DIR/IDENTITY.md" ]; then
    echo "❌ IDENTITY.md 不存在"
    exit 1
fi

if [ ! -f "$WORK_DIR/SOUL.md" ]; then
    echo "❌ SOUL.md 不存在"
    exit 1
fi

# 初始化数据目录
if [ ! -d "$WORK_DIR/data" ]; then
    echo "📦 初始化数据目录..."
    mkdir -p "$WORK_DIR/data"
    mkdir -p "$WORK_DIR/data/knowledge_base"
fi

echo "✅ 学习管家子Agent已就绪"
echo ""
echo "使用方法:"
echo "  python3 $WORK_DIR/study_agent.py [命令] [参数]"
echo ""
echo "可用命令:"
echo "  add_knowledge [分类] [标题] [内容] [标签]  - 添加知识点"
echo "  get_knowledge [知识ID]                     - 查询知识点"
echo "  get_knowledge_by_category [分类]           - 按分类查询"
echo "  list_categories                            - 列出分类"
echo "  create_plan [目标日期] [科目列表]          - 创建学习计划"
echo "  get_plan                                   - 查看学习计划"
echo "  record_progress [科目] [内容] [分钟]       - 记录学习进度"
echo "  get_progress [天数]                        - 查看学习进度"
