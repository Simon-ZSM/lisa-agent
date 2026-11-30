"""本地 SQLite 数据库。所有原始数据只存在这里。"""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id           TEXT PRIMARY KEY,      -- 来源 + 订单号，用于去重
    source       TEXT NOT NULL,         -- alipay / wechat / bank ...
    ts           TEXT NOT NULL,         -- ISO 时间
    direction    TEXT NOT NULL,         -- expense / income / neutral
    amount       REAL NOT NULL,         -- 元，正数
    category     TEXT,
    counterparty TEXT,
    description  TEXT,
    method       TEXT,
    status       TEXT
);
CREATE INDEX IF NOT EXISTS idx_tx_ts ON transactions(ts);

CREATE TABLE IF NOT EXISTS health_daily (
    date          TEXT PRIMARY KEY,     -- YYYY-MM-DD
    source        TEXT NOT NULL,
    steps         INTEGER,
    resting_hr    INTEGER,
    sleep_minutes INTEGER,
    raw_json      TEXT
);

CREATE TABLE IF NOT EXISTS briefings (
    date       TEXT PRIMARY KEY,
    text       TEXT NOT NULL,
    facts_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
