"""大模型调用。默认用 MiniMax 国际版（与语音合成共用同一个 key），可切换到 Claude。"""

from __future__ import annotations

import re

import httpx

from .config import env

MINIMAX_CHAT_URL = "https://api.minimax.io/v1/text/chatcompletion_v2"
_THINK = re.compile(r"<think>.*?</think>", re.S)


def complete(system: str, user: str, *, provider: str, model: str, max_tokens: int = 4000,
             effort: str = "medium") -> str:
    """发一轮对话，返回纯文本回答。"""
    if provider == "minimax":
        return _minimax(system, user, model, max_tokens)
    if provider == "claude":
        return _claude(system, user, model, max_tokens, effort)
    raise ValueError(f"未知的模型提供方：{provider}")


def _minimax(system: str, user: str, model: str, max_tokens: int) -> str:
    params = {"GroupId": env("MINIMAX_GROUP_ID")} if env("MINIMAX_GROUP_ID") else None
    resp = httpx.post(
        MINIMAX_CHAT_URL,
        params=params,
        headers={"Authorization": f"Bearer {env('MINIMAX_API_KEY')}"},
        json={
            "model": model,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        },
        timeout=120,
    )
    resp.raise_for_status()
    body = resp.json()
    status = (body.get("base_resp") or {}).get("status_code", 0)
    if status != 0:
        raise RuntimeError(f"MiniMax 调用失败：{body.get('base_resp')}")
    text = body["choices"][0]["message"]["content"] or ""
    return _THINK.sub("", text).strip()  # 推理模型可能把思考过程放在 <think> 里


def _claude(system: str, user: str, model: str, max_tokens: int, effort: str) -> str:
    import anthropic

    resp = anthropic.Anthropic().beta.messages.create(
        model=model,
        max_tokens=max_tokens,
        output_config={"effort": effort},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"模型拒绝生成：{resp.stop_details}")
    return "".join(b.text for b in resp.content if b.type == "text").strip()
