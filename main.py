"""期货每日涨跌简报 —— 主入口。

用法（在项目目录里执行）：
    python main.py             # 拉数据 → 打印到终端 → 生成 dist/index.html → 微信推送
    python main.py --no-push   # 只拉数据、生成网页，不推送
    python main.py --force     # 忽略"非交易日跳过"（周末/节假日也想跑时用）
"""
from __future__ import annotations

import sys

from config import SYMBOLS, WEB_URL
from fetcher import beijing_today, build_brief, is_trading_day
from notifier import push
from render import render_report

_WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def _safe_console() -> None:
    """Windows 终端编码不一定是 UTF-8，这里兜个底，防止打印中文时报错。"""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _change_word(change: float) -> str:
    if change > 0:
        return "涨"
    if change < 0:
        return "跌"
    return "平"


def _pct_text(pct: float) -> str:
    if round(pct, 2) == 0:
        return "0.00%"
    return f"{pct:+.2f}%"


def _date_short(brief: dict) -> str:
    return brief["date"].strftime("%m-%d")


def build_title(brief: dict) -> str:
    """推送标题（短）：【期货日报 12-19】沪铜+0.56% 沪铝+0.26% 不锈钢-0.26%"""
    parts = [f"{it['name']}{_pct_text(it['pct'])}" for it in brief["items"]]
    return f"【期货日报 {_date_short(brief)}】" + " ".join(parts)


def build_body(brief: dict) -> str:
    """推送正文（Server酱 Markdown）：每品种一行 + 网页链接。"""
    lines = []
    for it in brief["items"]:
        word = _change_word(it["change"])
        if word == "平":
            lines.append(f"{it['name']}昨平，昨收 {it['close']:.0f}")
        else:
            lines.append(
                f"{it['name']}昨{word} {abs(it['pct']):.2f}%（{it['change']:+.0f} 点），昨收 {it['close']:.0f}"
            )

    parts = [f"**{_date_short(brief)} 收盘速览（上期所）**", "\n\n".join(lines)]
    if WEB_URL:
        parts.append(f"[👉 查看网页版日报（含近 10 日走势图）]({WEB_URL})")
    if brief["errors"]:
        parts.append("\n".join(f"⚠️ {err}" for err in brief["errors"]))
    return "\n\n".join(parts)


def print_brief(brief: dict) -> None:
    """在终端里把简报打印成三行。"""
    date = brief["date"]
    print()
    print(f"  期货每日简报 · {date.strftime('%Y-%m-%d')}（{_WEEKDAYS[date.weekday()]}）")
    print("  " + "-" * 52)
    for it in brief["items"]:
        word = _change_word(it["change"])
        if word == "平":
            chg = "平 0.00%（0 点）"
        else:
            chg = f"{word} {abs(it['pct']):.2f}%（{it['change']:+.0f} 点）"
        print(
            f"  {it['name']}（{it['code']}）  昨收 {it['prev_close']:.0f} → 收 {it['close']:.0f}   {chg}"
        )
    print("  " + "-" * 52)


def main() -> int:
    _safe_console()
    args = set(sys.argv[1:])
    no_push = "--no-push" in args
    force = "--force" in args

    today = beijing_today()
    if not force and not is_trading_day(today):
        print(f"今天是 {today:%Y-%m-%d}，不是交易日，今天不推送。")
        return 0

    names = " / ".join(s["name"] for s in SYMBOLS)
    print(f"正在从新浪财经拉取数据（{names}）……")
    brief = build_brief()

    for err in brief["errors"]:
        print(f"[警告] {err}", file=sys.stderr)

    if not brief["items"]:
        if brief["errors"]:
            print("[失败] 所有品种都没拉到数据，请检查网络后重试。", file=sys.stderr)
        else:
            print("[提示] 一个品种都没启用。先在项目目录运行 python symbols.py 选几个品种。", file=sys.stderr)
        return 1

    print_brief(brief)

    out = render_report(brief)
    print(f"\n  网页已生成：{out}")

    title = build_title(brief)
    body = build_body(brief)
    if no_push:
        print("\n  （--no-push：跳过微信推送）")
    else:
        try:
            push(title, body)
        except Exception as exc:
            print(f"\n[推送失败] {exc}", file=sys.stderr)
            print("  提示：数据和网页都已经生成好了，只是微信没推出去。请检查 .env 里的 SENDKEY 是否填对。", file=sys.stderr)
            return 1

    print("\n  完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
