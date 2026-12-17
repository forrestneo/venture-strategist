#!/usr/bin/env python3
"""包内自检入口（薄包装）。

调用外部校验脚本对本包做结构域与安全域 Gate 判定。
本脚本不实现校验逻辑，只负责调用与汇总，避免规则重复维护。

用法：
    python3 scripts/validate-skill.py <skill-dir>
    python3 scripts/validate-skill.py <skill-dir> --depth
    python3 scripts/validate-skill.py <skill-dir> --json

退出码：0 = Gate 通过；1 = Gate 失败；2 = 用法错误。
"""

import subprocess
import sys
from pathlib import Path

# 外部校验脚本位置（本包不自建校验逻辑，复用 creator 包）
CREATOR_SCRIPTS = Path.home() / ".box-agent" / "skills" / "skill-creator-optimized-pro" / "scripts"


def main() -> int:
    skill_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    extra = sys.argv[2:]

    validate = CREATOR_SCRIPTS / "validate-skill.py"
    if not validate.is_file():
        print(f"外部校验脚本不存在：{validate}", file=sys.stderr)
        print("请确认 skill-creator-optimized-pro 已安装。", file=sys.stderr)
        return 2

    cmd = [sys.executable, str(validate), skill_dir] + extra
    result = subprocess.run(cmd)

    # 安全门禁（security_scan）：把安全域接进信任链
    sec = CREATOR_SCRIPTS / "security-scan.py"
    if sec.is_file():
        print("\n--- 安全门禁 ---")
        sec_result = subprocess.run(
            [sys.executable, str(sec), skill_dir, "--scope", "all"]
        )
        if sec_result.returncode != 0:
            return sec_result.returncode
    else:
        print(f"提示：未找到 security_scan 脚本（{sec}），安全门禁未接入。", file=sys.stderr)

    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
