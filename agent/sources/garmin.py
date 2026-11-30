"""佳明：用非官方库 garminconnect 从 Garmin Connect 拉每日数据。

佳明没有面向个人的官方 API，这个库模拟网页登录，偶尔会因为佳明改版失效。
失效时的备选：佳明 App 同步到 Apple 健康，再用 iPhone 导出（见 README）。
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from ..config import env


def _client(token_dir: Path):
    from garminconnect import Garmin

    token_dir.mkdir(parents=True, exist_ok=True)
    try:
        g = Garmin()
        g.login(str(token_dir))  # 复用缓存的 token
    except Exception:
        g = Garmin(env("GARMIN_EMAIL"), env("GARMIN_PASSWORD"))
        g.login()
        g.garth.dump(str(token_dir))
    return g


def sync(conn: sqlite3.Connection, token_dir: Path, days: int = 3) -> int:
    """拉取最近几天的步数、静息心率、睡眠，写入 health_daily。"""
    g = _client(token_dir)
    n = 0
    # 佳明把“昨晚的睡眠”记在今天的日期下，所以从今天开始拉（今天的步数还不完整）。
    for i in range(0, days):
        d = (date.today() - timedelta(days=i)).isoformat()
        stats = g.get_stats(d) or {}
        sleep = (g.get_sleep_data(d) or {}).get("dailySleepDTO") or {}
        sleep_sec = sleep.get("sleepTimeSeconds")
        conn.execute(
            """INSERT OR REPLACE INTO health_daily
               (date, source, steps, resting_hr, sleep_minutes, raw_json)
               VALUES (?, 'garmin', ?, ?, ?, ?)""",
            (
                d,
                stats.get("totalSteps"),
                stats.get("restingHeartRate"),
                round(sleep_sec / 60) if sleep_sec else None,
                json.dumps({"stats": stats, "sleep": sleep}, ensure_ascii=False, default=str),
            ),
        )
        n += 1
    conn.commit()
    return n
