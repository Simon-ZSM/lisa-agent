"""命令行入口：agent <命令>。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import briefing, db
from .config import load_settings
from .sources import alipay, garmin


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="agent", description="个人 agent 的大脑")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="创建本地数据库")

    imp = sub.add_parser("import", help="导入支付宝账单 CSV（默认导入 data/inbox/ 里的全部）")
    imp.add_argument("files", nargs="*", type=Path)

    g = sub.add_parser("sync-garmin", help="从佳明拉取最近几天的健康数据")
    g.add_argument("--days", type=int, default=3)

    b = sub.add_parser("brief", help="生成晨间播报")
    b.add_argument("--dry-run", action="store_true", help="只打印收集到的事实，不调用模型")
    b.add_argument("--no-tts", action="store_true")
    b.add_argument("--no-play", action="store_true")
    b.add_argument("--no-push", action="store_true")

    sub.add_parser("morning", help="每天早上定时跑：同步佳明 → 导入账单 → 播报")

    args = p.parse_args(argv)
    s = load_settings()
    conn = db.connect(s.db_path)

    if args.cmd == "init":
        print(f"数据库已就绪：{s.db_path}")
    elif args.cmd == "import":
        if args.files:
            for f in args.files:
                print(f"{f.name}: 新增 {alipay.import_file(conn, f)} 条")
        else:
            res = alipay.import_inbox(conn, s.inbox_dir)
            print(json.dumps(res, ensure_ascii=False) if res else "inbox 里没有 CSV")
    elif args.cmd == "sync-garmin":
        print(f"已同步 {garmin.sync(conn, s.data_dir / 'garmin_tokens', args.days)} 天")
    elif args.cmd == "brief":
        res = briefing.run(s, use_tts=False if args.no_tts else None, play=False if args.no_play else None,
                           push=False if args.no_push else None, dry_run=args.dry_run)
        print(json.dumps(res["facts"], ensure_ascii=False, indent=2) if args.dry_run else res["text"])
    elif args.cmd == "morning":
        for step, fn in (
            ("佳明", lambda: garmin.sync(conn, s.data_dir / "garmin_tokens")),
            ("账单", lambda: alipay.import_inbox(conn, s.inbox_dir)),
        ):
            try:
                fn()
            except Exception as e:
                print(f"[跳过] {step}同步失败：{e}", file=sys.stderr)
        print(briefing.run(s)["text"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
