#!/bin/bash
# 冒烟测试：基于 assets 示例数据验证核心脚本可运行
# 用法: bash tests/smoke_test.sh
set -eo pipefail
cd "$(dirname "$0")/.."

echo "=== fin-model-checker 冒烟测试 ==="
python3 scripts/scan_model.py assets/示例_财务模型.xlsx | head -1
echo "✅ 全部冒烟测试通过"
