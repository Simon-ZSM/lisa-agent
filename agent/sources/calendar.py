"""日历：读取 iCloud（或任何）日历的 ICS 订阅链接。"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import httpx
import icalendar
import recurring_ical_events


def events_on(day: date, calendars: list[dict], timezone: str) -> list[dict]:
    tz = ZoneInfo(timezone)
    start = datetime.combine(day, time.min, tz)
    end = start + timedelta(days=1)
    out = []
    for cal in calendars:
        resp = httpx.get(cal["ics_url"], timeout=20, follow_redirects=True)
        resp.raise_for_status()
        ical = icalendar.Calendar.from_ical(resp.content)
        for ev in recurring_ical_events.of(ical).between(start, end):
            s = ev.get("DTSTART").dt
            all_day = not isinstance(s, datetime)
            out.append(
                {
                    "title": str(ev.get("SUMMARY", "")),
                    "start": "全天" if all_day else s.astimezone(tz).strftime("%H:%M"),
                    "location": str(ev.get("LOCATION", "")) or None,
                    "calendar": cal.get("name", ""),
                }
            )
    return sorted(out, key=lambda e: (e["start"] != "全天", e["start"]))
