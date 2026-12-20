"""Server酱 Turbo 微信推送。"""
from __future__ import annotations

import requests

from config import SENDKEY

_API = "https://sctapi.ftqq.com/{sendkey}.send"


def push(title: str, body: str) -> bool:
    """发一条微信消息。

    - 配了 SENDKEY：真正推送，成功返回 True，失败抛异常；
    - 没配 SENDKEY：只在终端把消息内容打印出来，返回 False（方便本地先跑通）。
    """
    if not SENDKEY:
        print()
        print("[未推送] .env 里还没填 SENDKEY，先把消息内容打印给你看：")
        print(f"  标题：{title}")
        print("  正文：")
        for line in body.splitlines():
            print(f"    {line}")
        return False

    resp = requests.post(
        _API.format(sendkey=SENDKEY),
        data={"title": title, "desp": body},
        timeout=20,
    )
    resp.raise_for_status()
    result = resp.json()
    if result.get("code") != 0:
        raise RuntimeError(f"Server酱返回错误：{result}")

    print(f"\n[推送成功] 微信消息已发出：{title}")
    return True
