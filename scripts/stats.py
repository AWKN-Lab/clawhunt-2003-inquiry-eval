#!/usr/bin/env python3
"""stats 命令入口：输出 8 类 category 的分布统计与安全类 urgency 核对。用法：stats <套件目录或 cases.jsonl 路径>"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from evaltools.stats import main

if __name__ == "__main__":
    raise SystemExit(main())
