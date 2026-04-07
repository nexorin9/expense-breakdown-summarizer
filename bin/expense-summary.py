#!/usr/bin/env python3
"""住院费用清单通俗化翻译器 CLI 入口脚本

直接运行此脚本即可使用 CLI 功能，
也可通过 pip install 后全局调用 expense-summary 命令。
"""

import sys
import os

# 将 src 目录添加到路径（支持直接运行脚本时导入）
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)  # expense-breakdown-summarizer/
src_path = os.path.join(project_root, "src")

# 先移除已存在的 src 路径，避免被污染的路径干扰
sys.path = [p for p in sys.path if os.path.normpath(p) != os.path.normpath(src_path)]
# 将当前项目的 src 插入到最前面
sys.path.insert(0, src_path)

# 直接用 runpy 执行 cli 模块
import runpy
runpy.run_module('cli', run_name='__main__')
