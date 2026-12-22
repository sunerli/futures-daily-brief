"""拉取新浪期货连续合约日线，算出最近一个交易日的涨跌。"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import akshare as ak
import pandas as pd

from config import SYMBOLS, TREND_DAYS

_BEIJING = timezone(timedelta(hours=8))

# akshare 返回的列名 → 统一成英文（中英文列名都兼容，防止库升级后列名变化）
_COLUMN_MAP = {
    "日期": "date", "date": "date",
    "开盘价": "open", "open": "open",
    "最高价": "high", "high": "high",
    "最低价": "low", "low": "low",
    "收盘价": "close", "close": "close",
    "成交量": "volume", "volume": "volume",
    "持仓量": "hold", "hold": "hold",
    "动态结算价": "settle", "settle": "settle",
}

_NUM_COLS = ("open", "high", "low", "close", "volume", "hold", "settle")


def fetch_history(code: str) -> pd.DataFrame:
    """拉取单个品种的日线历史，返回按日期升序排列的 DataFrame。"""
    df = ak.futures_main_sina(symbol=code)
    df = df.rename(columns=_COLUMN_MAP)
    if "date" not in df.columns or "close" not in df.columns:
        raise ValueError(f"数据列名和预期不符：{list(df.columns)}")

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").drop_duplicates("date").reset_index(drop=True)
    for col in _NUM_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _num(row, key):
    """从一行数据里安全地取数字，取不到就返回 None。"""
    if key not in row.index:
        return None
    value = row[key]
    if pd.isna(value):
        return None
    return float(value)


def build_brief() -> dict:
    """拉取所有品种，计算最近一个交易日的涨跌。

    返回 dict：
        date   : 数据日期（各品种里最新的那个交易日）
        items  : 每个品种一条明细，字段见下方 append 处
        errors : 拉取失败的品种说明（单个失败不影响其他品种）
    """
    items: list[dict] = []
    errors: list[str] = []

    for cfg in SYMBOLS:
        try:
            df = fetch_history(cfg["code"])
            if len(df) < 2:
                raise ValueError("历史数据不足 2 个交易日，没法计算涨跌")

            today = df.iloc[-1]
            prev = df.iloc[-2]
            close = float(today["close"])
            prev_close = float(prev["close"])
            if pd.isna(close) or pd.isna(prev_close) or prev_close == 0:
                raise ValueError("收盘价数据缺失")

            change = close - prev_close
            pct = change / prev_close * 100.0

            trend = [
                {"date": row["date"], "close": float(row["close"])}
                for _, row in df.tail(TREND_DAYS).iterrows()
                if not pd.isna(row["close"])
            ]

            items.append({
                "code": cfg["code"],
                "name": cfg["name"],
                "digits": cfg.get("digits", 0),
                "date": today["date"],
                "close": close,
                "prev_close": prev_close,
                "change": change,
                "pct": pct,
                "open": _num(today, "open"),
                "high": _num(today, "high"),
                "low": _num(today, "low"),
                "volume": _num(today, "volume"),
                "hold": _num(today, "hold"),
                "trend": trend,
            })
        except Exception as exc:  # 单个品种失败只记录，不中断整体
            errors.append(f"{cfg['name']}({cfg['code']}) 获取失败：{exc}")

    latest = max((it["date"] for it in items), default=None)
    return {"date": latest, "items": items, "errors": errors}


def beijing_today() -> date:
    """今天的北京日期（GitHub Actions 的机器是 UTC 时区，不能直接用 date.today()）。"""
    return datetime.now(_BEIJING).date()


def is_trading_day(day: date) -> bool:
    """判断 day 是不是交易日（用 A 股交易日历，期货节假日休市和 A 股一致）。

    拉不到日历、或日期超出日历范围时，一律按"是交易日"处理（宁可多推一次，不要漏推）。
    """
    try:
        func = getattr(ak, "calendar_trade_date_hist_sina", None) or getattr(
            ak, "tool_trade_date_hist_sina", None
        )
        if func is None:
            return True
        df = func()
        col = "trade_date" if "trade_date" in df.columns else df.columns[0]
        days = set(pd.to_datetime(df[col]).dt.date)
        if not days:
            return True
        if day < min(days) or day > max(days):
            return True  # 日历还没覆盖到这一天，没法判断，按交易日处理
        return day in days
    except Exception as exc:
        print(f"[警告] 交易日历获取失败（{exc}），按交易日处理")
        return True
