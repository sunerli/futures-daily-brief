"""品种与推送配置。

以后要加品种（比如沪镍 NI0），只需要在 SYMBOLS 里加一行，其他地方不用动。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录（本文件所在目录）
BASE_DIR = Path(__file__).resolve().parent

# 读取同目录下的 .env 文件（文件不存在也不会报错）
load_dotenv(BASE_DIR / ".env")

# ---------------- 品种配置 ----------------
# code   : 新浪期货连续合约代码（CU0 沪铜 / AL0 沪铝 / SS0 不锈钢 / NI0 沪镍 ...）
# name   : 页面上显示的名称
# digits : 价格保留几位小数（这几个品种报价都是整数，所以填 0）
SYMBOLS = [
    {"code": "CU0", "name": "沪铜", "digits": 0},
    {"code": "AL0", "name": "沪铝", "digits": 0},
    {"code": "SS0", "name": "不锈钢", "digits": 0},
]

# 网页走势图展示最近多少个交易日
TREND_DAYS = 10

# ---------------- 推送配置 ----------------
# Server酱 Turbo 的 SendKey，写在 .env 里，不进 Git
SENDKEY = os.getenv("SENDKEY", "").strip()

# 网页版日报的公网地址（部署好之后填在 .env 里；没填时消息里就不带链接）
WEB_URL = os.getenv("WEB_URL", "").strip()

# 网页输出目录
DIST_DIR = BASE_DIR / "dist"
