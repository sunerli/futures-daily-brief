"""品种与推送配置。

每天要看哪些品种，写在项目目录的 symbols.txt 里（一行一个代码）。
要增删品种：运行 `python symbols.py`，跟着菜单选就行，不用改代码。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录（本文件所在目录）
BASE_DIR = Path(__file__).resolve().parent

# 读取同目录下的 .env 文件（文件不存在也不会报错）
load_dotenv(BASE_DIR / ".env")

# ---------------- 品种目录（所有可选的品种）----------------
# 格式：代码: (中文名, 价格小数位)
# 都是新浪财经的期货连续合约代码，下面 70 个品种在 2026-12-22 全部实测能拉到数据。
# 想加目录里没有的品种：可以在 symbols.txt 里直接写代码（名称会显示成代码本身，小数位按 0）。

# 上期所 / 能源中心
_SHFE = {
    "CU0": ("沪铜", 0),
    "AL0": ("沪铝", 0),
    "SS0": ("不锈钢", 0),
    "ZN0": ("沪锌", 0),
    "PB0": ("沪铅", 0),
    "NI0": ("沪镍", 0),
    "SN0": ("沪锡", 0),
    "AU0": ("沪金", 2),
    "AG0": ("沪银", 0),
    "RB0": ("螺纹钢", 0),
    "HC0": ("热轧卷板", 0),
    "RU0": ("橡胶", 0),
    "BR0": ("丁二烯橡胶", 0),
    "BU0": ("沥青", 0),
    "FU0": ("燃料油", 0),
    "SP0": ("纸浆", 0),
    "AO0": ("氧化铝", 0),
    "BC0": ("国际铜", 0),
    "NR0": ("20号胶", 0),
    "SC0": ("原油", 1),
    "LU0": ("低硫燃料油", 0),
    "EC0": ("集运指数", 1),
}

# 大商所
_DCE = {
    "M0": ("豆粕", 0),
    "Y0": ("豆油", 0),
    "P0": ("棕榈油", 0),
    "C0": ("玉米", 0),
    "CS0": ("玉米淀粉", 0),
    "A0": ("豆一", 0),
    "B0": ("豆二", 0),
    "JD0": ("鸡蛋", 0),
    "L0": ("塑料", 0),
    "V0": ("PVC", 0),
    "PP0": ("聚丙烯", 0),
    "EG0": ("乙二醇", 0),
    "EB0": ("苯乙烯", 0),
    "PG0": ("液化石油气", 0),
    "J0": ("焦炭", 1),
    "JM0": ("焦煤", 1),
    "I0": ("铁矿石", 1),
    "LH0": ("生猪", 0),
    "LG0": ("原木", 1),
}

# 郑商所
_CZCE = {
    "TA0": ("PTA", 0),
    "MA0": ("甲醇", 0),
    "FG0": ("玻璃", 0),
    "SA0": ("纯碱", 0),
    "UR0": ("尿素", 0),
    "CF0": ("棉花", 0),
    "SR0": ("白糖", 0),
    "OI0": ("菜油", 0),
    "RM0": ("菜粕", 0),
    "AP0": ("苹果", 0),
    "CJ0": ("红枣", 0),
    "PK0": ("花生", 0),
    "PF0": ("短纤", 0),
    "PX0": ("对二甲苯", 0),
    "SH0": ("烧碱", 0),
    "PR0": ("瓶片", 0),
    "SF0": ("硅铁", 0),
    "SM0": ("锰硅", 0),
}

# 广期所
_GFEX = {
    "SI0": ("工业硅", 0),
    "LC0": ("碳酸锂", 0),
    "PS0": ("多晶硅", 0),
}

# 中金所
_CFFEX = {
    "IF0": ("沪深300", 1),
    "IH0": ("上证50", 1),
    "IC0": ("中证500", 1),
    "IM0": ("中证1000", 1),
    "T0": ("10年期国债", 3),
    "TF0": ("5年期国债", 3),
    "TS0": ("2年期国债", 3),
    "TL0": ("30年期国债", 3),
}

# 全部品种（代码 → (名称, 小数位)）
CATALOG = {**_SHFE, **_DCE, **_CZCE, **_GFEX, **_CFFEX}

# 菜单分组（只影响 symbols.py 里怎么显示）
GROUPS = [
    ("上期所 / 能源中心", _SHFE),
    ("大商所", _DCE),
    ("郑商所", _CZCE),
    ("广期所", _GFEX),
    ("中金所", _CFFEX),
]

# symbols.txt 不存在时，默认启用这三个
DEFAULT_CODES = ["CU0", "AL0", "SS0"]

# 启用的品种清单文件（一行一个代码）
SYMBOLS_FILE = BASE_DIR / "symbols.txt"


def load_symbol_codes() -> list[str]:
    """读取 symbols.txt 里启用的品种代码（一行一个；# 后面是注释，空行忽略）。"""
    if not SYMBOLS_FILE.exists():
        return list(DEFAULT_CODES)
    codes: list[str] = []
    for line in SYMBOLS_FILE.read_text(encoding="utf-8").splitlines():
        code = line.split("#")[0].strip().upper()
        if code and code not in codes:
            codes.append(code)
    return codes


def build_symbols(codes: list[str] | None = None) -> list[dict]:
    """把品种代码列表变成程序用的配置（补上中文名和小数位）。"""
    if codes is None:
        codes = load_symbol_codes()
    result = []
    for code in codes:
        name, digits = CATALOG.get(code, (code, 0))
        result.append({"code": code, "name": name, "digits": digits})
    return result


# 当前启用的品种（程序启动时从 symbols.txt 读）
SYMBOLS = build_symbols()

# 网页走势图展示最近多少个交易日
TREND_DAYS = 10

# ---------------- 推送配置 ----------------
# Server酱 Turbo 的 SendKey，写在 .env 里，不进 Git
SENDKEY = os.getenv("SENDKEY", "").strip()

# 网页版日报的公网地址（部署好之后填在 .env 里；没填时消息里就不带链接）
WEB_URL = os.getenv("WEB_URL", "").strip()

# 网页输出目录
DIST_DIR = BASE_DIR / "dist"
