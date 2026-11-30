"""天气：Open-Meteo，免费、无需 key。"""

from __future__ import annotations

import httpx

# WMO 天气代码 → 中文
WMO = {
    0: "晴", 1: "大致晴", 2: "多云", 3: "阴", 45: "雾", 48: "雾凇",
    51: "小毛毛雨", 53: "毛毛雨", 55: "大毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨",
    71: "小雪", 73: "中雪", 75: "大雪", 80: "阵雨", 81: "较强阵雨", 82: "强阵雨",
    95: "雷阵雨", 96: "雷阵雨伴冰雹", 99: "强雷阵雨伴冰雹",
}


def today(latitude: float, longitude: float, timezone: str) -> dict:
    resp = httpx.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone,
            "forecast_days": 1,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        },
        timeout=15,
    )
    resp.raise_for_status()
    d = resp.json()["daily"]
    return {
        "condition": WMO.get(d["weather_code"][0], "未知"),
        "high_c": d["temperature_2m_max"][0],
        "low_c": d["temperature_2m_min"][0],
        "rain_chance_pct": d["precipitation_probability_max"][0],
    }
