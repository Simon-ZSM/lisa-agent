import httpx

from agent import llm


class FakeResp:
    def __init__(self, body):
        self._body = body

    def raise_for_status(self):
        pass

    def json(self):
        return self._body


def test_minimax_strips_think_and_sends_group(monkeypatch):
    seen = {}

    def fake_post(url, params=None, headers=None, json=None, timeout=None):
        seen.update(url=url, params=params, headers=headers, json=json)
        return FakeResp({"choices": [{"message": {"content": "<think>想一想</think>\n早安，今天晴。"}}],
                         "base_resp": {"status_code": 0}})

    monkeypatch.setenv("MINIMAX_API_KEY", "k")
    monkeypatch.setenv("MINIMAX_GROUP_ID", "g")
    monkeypatch.setattr(httpx, "post", fake_post)
    out = llm.complete("sys", "hi", provider="minimax", model="MiniMax-M3")
    assert out == "早安，今天晴。"
    assert seen["params"] == {"GroupId": "g"}
    assert seen["json"]["messages"][0] == {"role": "system", "content": "sys"}


def test_minimax_error_status_raises(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResp({"base_resp": {"status_code": 1004, "status_msg": "auth"}}))
    try:
        llm.complete("s", "u", provider="minimax", model="MiniMax-M3")
    except RuntimeError as e:
        assert "1004" in str(e)
    else:
        raise AssertionError("should raise")
