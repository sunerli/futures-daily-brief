"""把简报数据渲染成手机友好的网页（dist/index.html）。

页面不依赖任何外部资源（不引 CDN、不引 JS 库），微信里点开就能看。
"""
from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

from config import DIST_DIR

_WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

_COLORS = {"up": "#d92d20", "down": "#0b8a5f", "flat": "#6b7280"}

_CSS = """
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  background: #f2f3f5;
  color: #111827;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "HarmonyOS Sans SC",
    "Microsoft YaHei", "Helvetica Neue", Arial, sans-serif;
  line-height: 1.5;
  -webkit-tap-highlight-color: transparent;
}
.wrap { max-width: 560px; margin: 0 auto; padding: 26px 14px 36px; }

/* 顶部标题区 */
.top { padding: 2px 6px 18px; }
.eyebrow { margin: 0; font-size: 13px; font-weight: 600; letter-spacing: .12em; color: #6b7280; }
.date {
  margin: 2px 0 6px;
  font-size: 40px; font-weight: 800; line-height: 1.1; letter-spacing: -.02em;
  font-variant-numeric: tabular-nums;
}
.date .weekday { margin-left: 8px; font-size: 15px; font-weight: 600; letter-spacing: 0; color: #6b7280; }
.sub { margin: 0; font-size: 13px; color: #6b7280; }

/* 品种卡片 */
.card {
  position: relative;
  background: #fff;
  border-radius: 18px;
  padding: 16px 16px 14px 20px;
  margin-bottom: 14px;
  box-shadow: 0 1px 2px rgba(16, 24, 40, .05), 0 4px 14px rgba(16, 24, 40, .05);
  overflow: hidden;
}
.card::before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px;
  background: var(--accent);
}
.card.up   { --accent: #d92d20; --soft: #fef3f2; }
.card.down { --accent: #0b8a5f; --soft: #eaf7f1; }
.card.flat { --accent: #6b7280; --soft: #f3f4f6; }

.head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.name { font-size: 18px; font-weight: 700; }
.name .code { margin-left: 6px; font-size: 12px; font-weight: 600; color: #9ca3af; letter-spacing: .04em; }
.badge {
  flex: none; padding: 4px 10px; border-radius: 999px;
  font-size: 14px; font-weight: 700; font-variant-numeric: tabular-nums;
  color: var(--accent); background: var(--soft);
}

.price-row { display: flex; align-items: baseline; gap: 10px; margin-top: 8px; }
.price {
  font-size: 42px; font-weight: 800; line-height: 1.1; letter-spacing: -.02em;
  font-variant-numeric: tabular-nums;
}
.chg { font-size: 17px; font-weight: 700; color: var(--accent); font-variant-numeric: tabular-nums; }

.meta {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px 8px;
  margin-top: 14px; padding-top: 12px; border-top: 1px solid #f0f1f3;
}
.meta div { display: flex; flex-direction: column; gap: 1px; }
.meta span { font-size: 12px; color: #9ca3af; }
.meta b { font-size: 15px; font-weight: 600; font-variant-numeric: tabular-nums; }

/* 走势图 */
.trend { margin-top: 14px; padding-top: 12px; border-top: 1px solid #f0f1f3; }
.trend-head {
  display: flex; justify-content: space-between; align-items: baseline; gap: 8px;
  margin-bottom: 6px; font-size: 12px; color: #6b7280;
}
.trend-head .range { color: #9ca3af; font-variant-numeric: tabular-nums; }
.trend svg { display: block; width: 100%; height: auto; }
.trend-axis {
  display: flex; justify-content: space-between; margin-top: 2px;
  font-size: 11px; color: #9ca3af; font-variant-numeric: tabular-nums;
}

.foot { padding: 10px 0 0; text-align: center; font-size: 12px; line-height: 1.9; color: #9ca3af; }
.foot p { margin: 0; }
"""


# ---------------- 小工具 ----------------

def _cls(change: float) -> str:
    if change > 0:
        return "up"
    if change < 0:
        return "down"
    return "flat"


def _fmt_price(value, digits: int = 0) -> str:
    if value is None:
        return "—"
    return f"{value:,.{digits}f}"


def _fmt_change(change: float) -> str:
    rounded = round(change)
    if rounded == 0:
        return "0"
    return f"{rounded:+,d}"


def _fmt_pct(pct: float) -> str:
    if round(pct, 2) == 0:
        return "0.00%"
    return f"{pct:+.2f}%"


def _fmt_vol(value) -> str:
    if value is None:
        return "—"
    if value >= 10000:
        return f"{value / 10000:.1f} 万手"
    return f"{value:,.0f} 手"


def _month_day(value) -> str:
    if hasattr(value, "strftime"):
        return value.strftime("%m-%d")
    return str(value)[5:10]


def _trend_svg(trend: list[dict], cls: str, uid: str) -> str:
    """把最近 N 个交易日收盘价画成一条 SVG 折线（带渐变填充）。"""
    width, height = 320, 88
    pad_x, pad_y = 6, 10
    closes = [p["close"] for p in trend]
    n = len(closes)
    lo, hi = min(closes), max(closes)
    color = _COLORS[cls]

    xs = [pad_x + (width - 2 * pad_x) * (i / (n - 1) if n > 1 else 0.5) for i in range(n)]
    if hi == lo:
        ys = [height / 2] * n
    else:
        ys = [pad_y + (height - 2 * pad_y) * (1 - (v - lo) / (hi - lo)) for v in closes]

    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    area = f"{xs[0]:.1f},{height} {line} {xs[-1]:.1f},{height}"

    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="近 {n} 日收盘走势">'
        f'<defs><linearGradient id="grad-{uid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{color}" stop-opacity="0.20"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/>'
        f'</linearGradient></defs>'
        f'<polygon points="{area}" fill="url(#grad-{uid})"/>'
        f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="3.2" fill="{color}" stroke="#fff" stroke-width="1.5"/>'
        f'</svg>'
    )


def _card(item: dict) -> str:
    cls = _cls(item["change"])
    arrow = {"up": "▲", "down": "▼", "flat": "—"}[cls]
    digits = item.get("digits", 0)
    name = html.escape(item["name"])
    code = html.escape(item["code"])

    meta = [
        ("昨收", _fmt_price(item.get("prev_close"), digits)),
        ("开盘", _fmt_price(item.get("open"), digits)),
        ("最高", _fmt_price(item.get("high"), digits)),
        ("最低", _fmt_price(item.get("low"), digits)),
        ("成交量", _fmt_vol(item.get("volume"))),
        ("持仓量", _fmt_vol(item.get("hold"))),
    ]
    meta_html = "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in meta)

    trend = item.get("trend") or []
    if len(trend) >= 2:
        closes = [p["close"] for p in trend]
        trend_html = f"""
      <div class="trend">
        <div class="trend-head"><span>近 {len(trend)} 个交易日走势</span><span class="range">{_fmt_price(min(closes), digits)} – {_fmt_price(max(closes), digits)}</span></div>
        {_trend_svg(trend, cls, code)}
        <div class="trend-axis"><span>{_month_day(trend[0]["date"])}</span><span>{_month_day(trend[-1]["date"])}</span></div>
      </div>"""
    else:
        trend_html = ""

    return f"""
    <section class="card {cls}">
      <div class="head">
        <div class="name">{name}<span class="code">{code}</span></div>
        <div class="badge">{arrow} {_fmt_pct(item["pct"])}</div>
      </div>
      <div class="price-row">
        <div class="price">{_fmt_price(item["close"], digits)}</div>
        <div class="chg">{_fmt_change(item["change"])} 点</div>
      </div>
      <div class="meta">{meta_html}</div>{trend_html}
    </section>"""


def render_report(brief: dict) -> Path:
    """生成 dist/index.html，返回文件路径。"""
    date = brief["date"]
    weekday = _WEEKDAYS[date.weekday()]
    cards = "\n".join(_card(it) for it in brief["items"])
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    title = f"期货日报 {date:%m-%d}"

    page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="format-detection" content="telephone=no">
<title>{title}</title>
<style>{_CSS}</style>
</head>
<body>
<main class="wrap">
  <header class="top">
    <p class="eyebrow">期货每日简报</p>
    <h1 class="date">{date:%m-%d}<span class="weekday">{weekday} · 收盘</span></h1>
    <p class="sub">{date:%Y} 年 · 上期所主力连续合约 · 数据来源：新浪财经</p>
  </header>
{cards}
  <footer class="foot">
    <p>数据来源：新浪财经（AKShare）· 生成于 {generated}</p>
    <p>本页仅供个人参考，不构成投资建议</p>
  </footer>
</main>
</body>
</html>
"""

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out = DIST_DIR / "index.html"
    out.write_text(page, encoding="utf-8")
    return out
