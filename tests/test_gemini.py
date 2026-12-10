import json

import httpx

from backend import detective, vision


def response(payload):
    return httpx.Response(200, request=httpx.Request("POST", "https://example.test"), json={"candidates": [{"content": {"parts": [
        {"thought": True, "text": "internal reasoning"},
        {"text": json.dumps(payload)},
    ]}}]})


def test_milo_uses_server_key_and_reads_structured_reply(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder")

    def post(url, *, headers, timeout, json):
        assert url == "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
        assert json["generationConfig"]["responseJsonSchema"]["required"] == ["reply","fields"]
        assert "test-placeholder" not in url
        assert headers["x-goog-api-key"] == "test-placeholder"
        assert "fictional bottle" in json["contents"][0]["parts"][0]["text"]
        return response({"reply": "Where was it last seen?", "fields": {"name": "bottle"}})

    monkeypatch.setattr(vision.httpx, "post", post)
    assert detective.talk("I lost a fictional bottle", {})["source"] == "Gemini"


def test_image_can_retry_after_gemini_rejection(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder")
    vision.cached_analysis.cache_clear()
    replies = iter([httpx.Response(429, request=httpx.Request("POST", "https://example.test")),
                    response({"observations": [{"attribute": "color", "value": "blue", "uncertain": False}]})])
    monkeypatch.setattr(vision.httpx, "post", lambda *args, **kwargs: next(replies))
    assert vision.analyze(b"fake JPEG payload") is None
    assert vision.analyze(b"fake JPEG payload")[0]["value"] == "blue"
    vision.cached_analysis.cache_clear()
