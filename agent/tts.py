"""语音合成：MiniMax 国际版 T2A v2 接口。"""

from __future__ import annotations

from pathlib import Path

import httpx

from .config import env

URL = "https://api.minimax.io/v1/t2a_v2"


def synthesize(text: str, out: Path, model: str, voice_id: str, speed: float = 1.0) -> Path:
    params = {"GroupId": env("MINIMAX_GROUP_ID")} if env("MINIMAX_GROUP_ID") else None
    resp = httpx.post(
        URL,
        params=params,
        headers={"Authorization": f"Bearer {env('MINIMAX_API_KEY')}"},
        json={
            "model": model,
            "text": text,
            "stream": False,
            "voice_setting": {"voice_id": voice_id, "speed": speed, "vol": 1.0, "pitch": 0},
            "audio_setting": {"sample_rate": 32000, "bitrate": 128000, "format": "mp3", "channel": 1},
        },
        timeout=60,
    )
    resp.raise_for_status()
    body = resp.json()
    status = (body.get("base_resp") or {}).get("status_code", 0)
    if status != 0:
        raise RuntimeError(f"MiniMax 合成失败：{body.get('base_resp')}")
    out.write_bytes(bytes.fromhex(body["data"]["audio"]))
    return out
