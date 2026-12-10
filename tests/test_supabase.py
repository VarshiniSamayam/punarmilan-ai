import httpx
import pytest
from fastapi import HTTPException

from backend import supabase_store


def test_workspace_uses_revision_and_private_secret(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL","https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SECRET_KEY","server-test-placeholder")
    calls = []

    def respond(method,url,**kwargs):
        assert kwargs["headers"]["apikey"] == "server-test-placeholder"
        assert "server-test-placeholder" not in url
        calls.append((method,kwargs))
        rows = [{"state":{"reports":[]},"revision":2}] if method == "GET" else [{"revision":3}]
        return httpx.Response(200,request=httpx.Request(method,url),json=rows)

    monkeypatch.setattr(supabase_store.httpx,"request",respond)
    with supabase_store.workspace("0123456789abcdef") as state:
        state["reports"].append("bottle")
    assert [method for method,_ in calls] == ["GET","PATCH"]
    assert calls[1][1]["params"]["revision"] == "eq.2"
    assert calls[1][1]["headers"]["Prefer"] == "return=representation"
    assert calls[1][1]["json"]["revision"] == 3


def test_workspace_signals_concurrent_update(monkeypatch):
    replies = iter([httpx.Response(200,json=[{"state":{"reports":[]},"revision":2}]),
                    httpx.Response(200,json=[])])
    monkeypatch.setattr(supabase_store,"request",lambda *_args,**_kwargs:next(replies))
    with pytest.raises(HTTPException) as result:
        with supabase_store.workspace("0123456789abcdef") as state:
            state["reports"].append("bottle")
    assert result.value.status_code == 409


def test_images_use_private_object_route(monkeypatch):
    calls = []
    def request(method,path,**options):
        calls.append((method,path,options))
        return httpx.Response(200,content=b"jpeg")
    monkeypatch.setattr(supabase_store,"request",request)
    supabase_store.image("workspace/photo.jpg",b"jpeg")
    assert supabase_store.image("workspace/photo.jpg") == b"jpeg"
    assert calls[0][1] == "/storage/v1/object/punarmilan-images/workspace/photo.jpg"
    assert calls[1][1] == "/storage/v1/object/authenticated/punarmilan-images/workspace/photo.jpg"
