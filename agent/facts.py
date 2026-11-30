"""把各数据源整理成播报用的“事实”。数字全部由代码算，模型只负责组织语言。"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta


def health(conn: sqlite3.Connection, today: date) -> dict | None:
    y = (today - timedelta(days=1)).isoformat()
    row_y = conn.execute("SELECT * FROM health_daily WHERE date = ?", (y,)).fetchone()
    row_t = conn.execute("SELECT * FROM health_daily WHERE date = ?", (today.isoformat(),)).fetchone()
    if not row_y and not row_t:
        return None
    week = conn.execute(
        "SELECT AVG(sleep_minutes) s, AVG(steps) st FROM health_daily WHERE date BETWEEN ? AND ?",
        ((today - timedelta(days=7)).isoformat(), y),
    ).fetchone()
    return {
        "last_night_sleep_minutes": row_t["sleep_minutes"] if row_t else None,
        "yesterday_steps": row_y["steps"] if row_y else None,
        "yesterday_resting_hr": row_y["resting_hr"] if row_y else None,
        "avg_sleep_minutes_7d": round(week["s"]) if week["s"] else None,
        "avg_steps_7d": round(week["st"]) if week["st"] else None,
    }


def spending(conn: sqlite3.Connection, today: date, anomaly_ratio: float, big_item: float) -> dict | None:
    y = today - timedelta(days=1)
    lo, hi = y.isoformat(), today.isoformat()
    total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) t, COUNT(*) n FROM transactions "
        "WHERE direction = 'expense' AND ts >= ? AND ts < ?",
        (lo, hi),
    ).fetchone()
    last_tx = conn.execute("SELECT MAX(ts) m FROM transactions").fetchone()["m"]
    if last_tx is None:
        return None
    week_total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) t FROM transactions "
        "WHERE direction = 'expense' AND ts >= ? AND ts < ?",
        ((y - timedelta(days=7)).isoformat(), lo),
    ).fetchone()["t"]
    avg = week_total / 7
    big = conn.execute(
        "SELECT counterparty, description, amount FROM transactions "
        "WHERE direction = 'expense' AND ts >= ? AND ts < ? AND amount >= ? ORDER BY amount DESC LIMIT 3",
        (lo, hi, big_item),
    ).fetchall()
    return {
        "yesterday_total_yuan": round(total["t"], 2),
        "yesterday_count": total["n"],
        "avg_daily_7d_yuan": round(avg, 2),
        "is_unusual": bool(avg and total["t"] > avg * anomaly_ratio),
        "big_items": [dict(r) for r in big],
        "data_up_to": last_tx[:10],  # 账单是手动导出的，告诉模型数据截止到哪天
    }
