from datetime import date

from agent import briefing, db
from agent.config import Settings


def test_collect_survives_failing_source(tmp_path, monkeypatch):
    s = Settings(
        profile="- 称呼：Shimin",
        briefing={"timezone": "Asia/Shanghai", "location": {"name": "上海", "latitude": 0, "longitude": 0},
                  "sections": ["weather", "health", "spending"]},
        data_dir=tmp_path,
    )

    def boom(*a, **k):
        raise ConnectionError("offline")

    monkeypatch.setattr(briefing.weather, "today", boom)
    out = briefing.collect(s, db.connect(tmp_path / "t.db"), date(2026, 11, 30))
    assert out["weather"] is None
    assert "weather" in out["_errors"]
    assert out["health"] is None and out["spending"] is None
    assert out["weekday"] == "一"
