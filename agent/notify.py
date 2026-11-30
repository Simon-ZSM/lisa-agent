"""推送到 iPhone：Bark（App Store 免费 App，一个 HTTP 请求就能推送）。"""

from __future__ import annotations

import httpx

from .config import env


def push(title: str, body: str) -> None:
    key = env("BARK_KEY")
    if not key:
        return
    server = env("BARK_SERVER", "https://api.day.app").rstrip("/")
    httpx.post(
        f"{server}/{key}",
        json={"title": title, "body": body, "group": "晨间播报"},
        timeout=15,
    ).raise_for_status()
