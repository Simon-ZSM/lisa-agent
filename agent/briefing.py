"""晨间播报：收集事实 → Claude 写口播稿 → 合成语音 → 播放 / 推送。"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import anthropic

from . import db, facts, notify, tts
from .config import Settings
from .sources import calendar, weather

SYSTEM = """你是 {name} 的私人助理，正在给 TA 做早上的语音播报。

下面是 TA 的个人画像，写播报时要照顾这些偏好：
<profile>
{profile}
</profile>

写作要求：
- 只用 <facts> 里给出的事实和数字，不要编造；某一项是 null 或缺失就跳过，不要提“没有数据”。
- 按 sections 的顺序讲，各部分之间自然过渡。
- 这是要朗读的稿子：口语化，不用列表、标题、表情符号、Markdown；数字用读得顺的写法（例如“七小时二十分钟”）。
- 总长度不超过 {max_chars} 个汉字。
- 异常的情况（支出偏高、睡眠明显偏少）放在该部分的第一句说。
- spending.data_up_to 早于昨天时，说明账单只更新到那天，并提醒导出新账单。
- 直接输出播报稿正文，不要任何前言。"""


def collect(settings: Settings, conn, today) -> dict:
    cfg = settings.briefing
    tz = cfg.get("timezone", "Asia/Shanghai")
    out: dict = {"date": today.isoformat(), "weekday": "一二三四五六日"[today.weekday()],
                 "sections": cfg.get("sections", [])}
    errors = {}
    for section in out["sections"]:
        try:
            if section == "weather":
                loc = cfg["location"]
                out["weather"] = {"city": loc.get("name"), **weather.today(loc["latitude"], loc["longitude"], tz)}
            elif section == "calendar":
                out["calendar"] = calendar.events_on(today, cfg.get("calendars") or [], tz)
            elif section == "health":
                out["health"] = facts.health(conn, today)
            elif section == "spending":
                sp = cfg.get("spending", {})
                out["spending"] = facts.spending(
                    conn, today, sp.get("anomaly_ratio", 1.8), sp.get("big_item_threshold", 500)
                )
        except Exception as e:  # 一个数据源坏了不影响整份播报
            errors[section] = f"{type(e).__name__}: {e}"
            out[section] = None
    if errors:
        out["_errors"] = errors
    return out


def write_script(settings: Settings, fact_sheet: dict) -> str:
    cfg = settings.briefing
    max_chars = int(cfg.get("max_seconds", 90) * 4)
    name = "主人"
    for line in settings.profile.splitlines():
        if "称呼" in line and "：" in line:
            name = line.split("：", 1)[1].strip() or name
    public = {k: v for k, v in fact_sheet.items() if not k.startswith("_")}

    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=cfg.get("model", "claude-opus-5-5"),
        max_tokens=4000,
        output_config={"effort": cfg.get("effort", "medium")},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM.format(name=name, profile=settings.profile, max_chars=max_chars),
        messages=[{
            "role": "user",
            "content": "<facts>\n" + json.dumps(public, ensure_ascii=False, indent=2) + "\n</facts>",
        }],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"模型拒绝生成播报：{resp.stop_details}")
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def run(settings: Settings, *, use_tts: bool | None = None, play: bool | None = None,
        push: bool | None = None, dry_run: bool = False) -> dict:
    cfg = settings.briefing
    outputs = cfg.get("outputs", {})
    use_tts = outputs.get("tts", True) if use_tts is None else use_tts
    play = outputs.get("play_on_mac", True) if play is None else play
    push = outputs.get("push_to_phone", True) if push is None else push

    today = datetime.now(ZoneInfo(cfg.get("timezone", "Asia/Shanghai"))).date()
    conn = db.connect(settings.db_path)
    fact_sheet = collect(settings, conn, today)
    if dry_run:
        return {"facts": fact_sheet}

    text = write_script(settings, fact_sheet)
    md_path = settings.briefings_dir / f"{today.isoformat()}.md"
    md_path.write_text(text + "\n", encoding="utf-8")
    conn.execute(
        "INSERT OR REPLACE INTO briefings (date, text, facts_json) VALUES (?, ?, ?)",
        (today.isoformat(), text, json.dumps(fact_sheet, ensure_ascii=False)),
    )
    conn.commit()

    result = {"facts": fact_sheet, "text": text, "text_path": str(md_path)}
    if use_tts:
        t = cfg.get("tts", {})
        audio = tts.synthesize(text, settings.briefings_dir / f"{today.isoformat()}.mp3",
                               t.get("model", "speech-02-hd"), t.get("voice_id", "female-shaonv"),
                               t.get("speed", 1.0))
        result["audio_path"] = str(audio)
        if play and sys.platform == "darwin":
            subprocess.run(["afplay", str(audio)], check=False)
    if push:
        notify.push(f"早安 · {today.month}月{today.day}日", text)
    return result
