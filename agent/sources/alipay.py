"""导入支付宝账单 CSV。

支付宝没有个人账单 API。做法：支付宝 App → 我的 → 账单 → 右上角 … → 开具交易流水证明
→ 用于个人对账 → 发到邮箱。解压后把 CSV 放进 data/inbox/，运行 `agent import`。

支付宝导出的 CSV 版本较多：编码可能是 GBK 或 UTF-8，表头前有若干说明行，
金额列可能叫“金额”或“金额（元）”。这里按表头名找列，不依赖固定位置。
"""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import datetime
from pathlib import Path

DIRECTION = {"支出": "expense", "收入": "income"}


def _decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("无法识别账单文件编码")


def _find(header: list[str], *names: str) -> int | None:
    for i, col in enumerate(header):
        col = col.strip()
        if any(col == n or col.startswith(n) for n in names):
            return i
    return None


def parse(raw: bytes) -> list[dict]:
    """把支付宝 CSV 解析成统一的交易记录列表。"""
    rows = list(csv.reader(io.StringIO(_decode(raw))))
    start = next(
        (i for i, r in enumerate(rows) if any(c.strip().startswith("交易时间") for c in r)),
        None,
    )
    if start is None:
        raise ValueError("没找到“交易时间”表头，这可能不是支付宝账单 CSV")
    header = rows[start]
    col = {
        "ts": _find(header, "交易时间"),
        "category": _find(header, "交易分类"),
        "counterparty": _find(header, "交易对方"),
        "description": _find(header, "商品说明", "商品名称"),
        "direction": _find(header, "收/支"),
        "amount": _find(header, "金额"),
        "method": _find(header, "收/付款方式"),
        "status": _find(header, "交易状态"),
        "order": _find(header, "交易订单号"),
    }
    for key in ("ts", "amount", "direction"):
        if col[key] is None:
            raise ValueError(f"账单缺少必需的列：{key}")

    def get(r: list[str], key: str) -> str:
        i = col[key]
        return r[i].strip() if i is not None and i < len(r) else ""

    out = []
    for r in rows[start + 1 :]:
        if not r or len(r) < len(header) // 2 or not get(r, "ts")[:1].isdigit():
            continue  # 跳过表尾说明、空行
        status = get(r, "status")
        if "关闭" in status or "失败" in status:
            continue
        ts = datetime.strptime(get(r, "ts")[:19], "%Y-%m-%d %H:%M:%S")
        order = get(r, "order") or f"{ts.isoformat()}-{get(r, 'amount')}-{get(r, 'counterparty')}"
        out.append(
            {
                "id": f"alipay:{order}",
                "source": "alipay",
                "ts": ts.isoformat(),
                "direction": DIRECTION.get(get(r, "direction"), "neutral"),
                "amount": abs(float(get(r, "amount").replace(",", "") or 0)),
                "category": get(r, "category"),
                "counterparty": get(r, "counterparty"),
                "description": get(r, "description"),
                "method": get(r, "method"),
                "status": status,
            }
        )
    return out


def import_file(conn: sqlite3.Connection, path: Path) -> int:
    """导入一个 CSV，返回新增条数（重复导入不会产生重复记录）。"""
    records = parse(path.read_bytes())
    before = conn.total_changes
    conn.executemany(
        """INSERT OR IGNORE INTO transactions
           (id, source, ts, direction, amount, category, counterparty, description, method, status)
           VALUES (:id, :source, :ts, :direction, :amount, :category, :counterparty,
                   :description, :method, :status)""",
        records,
    )
    conn.commit()
    return conn.total_changes - before


def import_inbox(conn: sqlite3.Connection, inbox: Path) -> dict[str, int]:
    """导入 inbox 里所有 CSV，导入成功的移到 inbox/done/。"""
    done = inbox / "done"
    done.mkdir(exist_ok=True)
    result = {}
    for path in sorted(inbox.glob("*.csv")):
        result[path.name] = import_file(conn, path)
        path.rename(done / path.name)
    return result
