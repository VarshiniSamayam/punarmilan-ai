import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from backend.main import app
from backend import vision

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv("SQLITE_PATH",str(tmp_path/"test.db"))
    monkeypatch.setenv("IMAGE_PATH",str(tmp_path/"images"))
    monkeypatch.delenv("STORAGE_BACKEND",raising=False)
    monkeypatch.delenv("IMAGE_BUCKET",raising=False)
    return TestClient(app)

def report(client,**fields):
    data={"kind":"lost","category":"Bottle","name":"Blue water bottle","description":"matte blue bottle silver cap","location":"Library","when":"2026-12-10T09:00","distinctive":"silver cap","dna":{"color":"blue","material":"steel"}}
    return client.post("/api/reports",json=data|fields)

def test_complete_session(client):
    outsider=TestClient(app)
    assert outsider.get("/api/state").status_code==401
    assert client.get("/api/health").json()=={"status":"ok"}
    client.post("/api/start")
    created=report(client,private_clue="ultraviolet initials")
    assert created.status_code==200
    state=client.get("/api/state").json()
    assert "ultraviolet initials" not in json.dumps(state)
    assert "crescent sticker" not in json.dumps(state)
    match=max(state["matches"],key=lambda m:m["score"])
    assert match["found"]["name"]=="Blue water bottle"
    assert state["notifications"]
    action="/api/matches/"+match["id"]+"/"
    outsider.post("/api/start")
    assert outsider.post(action+"claim",json={"value":"anything"}).status_code==404
    assert client.post(action+"approve",json={"value":"Library"}).status_code==409
    assert client.post(action+"claim",json={"value":"crescent sticker under base"}).status_code==200
    assert client.post(action+"claim",json={"value":"duplicate"}).status_code==409
    client.post("/api/role")
    review=next(m for m in client.get("/api/state").json()["matches"] if m["id"]==match["id"])
    assert review["assessment"]=="Clue matched"
    assert client.post(action+"approve",json={"value":"Library reception"}).status_code==200
    assert client.post(action+"issue",json={}).status_code==409
    client.post("/api/role")
    code=client.post(action+"issue",json={}).json()["code"]
    assert code not in client.get("/api/state").text
    assert client.post(action+"redeem",json={"value":code}).status_code==409
    client.post("/api/role")
    assert client.post(action+"redeem",json={"value":"wrong"}).status_code==400
    assert client.post(action+"redeem",json={"value":code}).status_code==200
    assert client.post(action+"redeem",json={"value":code}).status_code==409
    state=client.get("/api/state").json()
    assert any(m["status"]=="recovered" for m in state["matches"])
    assert any(n["text"].startswith("Item recovered") for n in state["notifications"])
    notice=state["notifications"][-1]["id"]
    assert client.post("/api/notifications/"+notice).status_code==200

def test_upload_validation_and_report_ownership(client,monkeypatch):
    monkeypatch.setattr(vision,"analyze",lambda _: [{"attribute":"color","value":"blue","uncertain":False}])
    client.post("/api/start")
    assert report(client,category="bad",private_clue="do not echo").status_code==422
    assert report(client,when="yesterday").status_code==422
    assert client.post("/api/image",files={"file":("bad.jpg",b"bad","image/jpeg")}).status_code==400
    raw=io.BytesIO()
    Image.new("RGB",(5,5),"blue").save(raw,"PNG")
    uploaded=client.post("/api/image?analyze=true&category=Bottle",files={"file":("blue.png",raw.getvalue(),"image/png")}).json()
    assert uploaded["source"]=="Gemini"
    asset=uploaded["id"]
    assert client.get("/api/image/"+asset).headers["content-type"]=="image/jpeg"
    client.post("/api/role")
    assert report(client,kind="found",image=asset).status_code==404
    assert client.get("/api/image/"+asset).status_code==404

def test_private_invite_and_ghost_access(client):
    client.post("/api/start?demo=false")
    assert client.post("/api/role").status_code==403
    invite=client.post("/api/invite").json()["invite"]
    other=TestClient(app)
    assert other.post("/api/join",json={"value":invite}).status_code==200
    assert TestClient(app).post("/api/join",json={"value":invite}).status_code==404
    assert report(other,kind="found",ghost=True,description="matte blue bottle silver cap private address",private_clue="secret made up").status_code==200
    assert report(client).status_code==200
    match=client.get("/api/state").json()["matches"][0]
    assert match["found"]["name"]=="Protected bottle"
    assert "private address" not in str(match)
    assert "secret made up" not in str(match)

def test_workspace_login_rotates_and_revokes_session(client):
    client.post("/api/start?demo=false")
    assert report(client).status_code==200
    password="Long Password 2026!"
    assert client.post("/api/account",json={"password":"tiny"}).status_code==422
    login_id=client.post("/api/account",json={"password":password}).json()["loginId"]
    assert client.get("/api/state").json()["loginId"]==login_id
    assert client.post("/api/account",json={"password":password}).status_code==409
    old_token=client.cookies.get("pm_session")
    assert client.post("/api/logout").status_code==200
    assert client.get("/api/state").status_code==401
    replay=TestClient(app)
    replay.cookies.set("pm_session",old_token)
    assert replay.get("/api/state").status_code==401
    clean=TestClient(app)
    invalid=clean.post("/api/login",json={"login_id":login_id,"password":password.lower()})
    assert invalid.status_code==401
    assert clean.post("/api/login",json={"login_id":login_id,"password":password}).status_code==200
    assert clean.cookies.get("pm_session")!=old_token
    assert clean.get("/api/state").json()["reports"][0]["name"]=="Blue water bottle"
    assert clean.post("/api/logout").status_code==200
    assert clean.post("/api/logout").status_code==200

def test_invited_member_identity_survives_login(client):
    client.post("/api/start?demo=false")
    assert report(client,kind="found").status_code==200
    invite=client.post("/api/invite").json()["invite"]
    member=TestClient(app)
    assert member.post("/api/join",json={"value":invite}).status_code==200
    password="Member Password 2026!"
    login_id=member.post("/api/account",json={"password":password}).json()["loginId"]
    assert report(member).status_code==200
    match=member.get("/api/state").json()["matches"][0]
    member.post("/api/logout")
    assert member.post("/api/login",json={"login_id":login_id,"password":password}).status_code==200
    restored=member.get("/api/state").json()
    assert len(restored["reports"])==1
    assert restored["reports"][0]["kind"]=="lost"
    assert restored["matches"][0]["id"]==match["id"]
    assert restored["matches"][0]["lost"]["mine"]
    assert not restored["matches"][0]["found"]["mine"]

def test_photo_analysis_requires_explicit_opt_in_and_rejects_protected_uploads(client,monkeypatch):
    calls=[]
    def analyze(image):
        calls.append(image)
        return [{"attribute":"color","value":"blue","uncertain":False}]
    monkeypatch.setattr(vision,"analyze",analyze)
    client.post("/api/start?demo=false")
    raw=io.BytesIO()
    Image.new("RGB",(5,5),"blue").save(raw,"PNG")
    files={"file":("blue.png",raw.getvalue(),"image/png")}
    plain=client.post("/api/image",files=files)
    assert plain.json()["source"]=="Manual"
    for params in ("category=Wallet","category=Bottle&ghost=true","category=unknown"):
        assert client.post("/api/image?analyze=true&"+params,files=files).status_code==400
    assert not calls
    approved=client.post("/api/image?analyze=true&category=Bottle",files=files)
    assert approved.json()["source"]=="Gemini"
    assert len(calls)==1
    assert report(client,image=approved.json()["id"],ghost=True).status_code==400
    assert report(client,image=plain.json()["id"],ghost=True).status_code==200


def test_report_save_never_waits_for_gemini(client,monkeypatch):
    from backend import detective
    calls=[]
    def keywords(description):
        calls.append(description)
        return "blue bottle"
    monkeypatch.setattr(detective,"keywords",keywords)
    client.post("/api/start?demo=false")
    assert report(client).status_code==200
    assert not calls
    body={"category":"Bottle","description":"blue bottle"}
    assert client.post("/api/description-analysis",json=body|{"ghost":True}).status_code==400
    assert not calls
    assert client.post("/api/description-analysis",json=body).json()["keywords"]=="blue bottle"
    assert calls==["blue bottle"]


def test_expired_cookie_is_rejected_even_if_manually_retained(client,monkeypatch):
    from backend import main
    from backend.store import workspace
    client.post("/api/start?demo=false")
    cookie=client.cookies.get("pm_session")
    key,token=cookie.split(".")
    with workspace(key) as state:
        state["tokens"][main.token_hash(token)]["expires"]=int(main.time.time())-1
    assert client.cookies.get("pm_session")==cookie
    assert client.get("/api/state").status_code==401
    with workspace(key) as state:
        assert main.token_hash(token) not in state["tokens"]


def test_demo_has_its_own_cookie_and_keeps_private_workspace(client):
    client.post("/api/start?demo=false")
    private=report(client).json()["id"]
    original=client.cookies.get("pm_session")
    assert client.post("/api/start?mode=demo").status_code==200
    assert client.cookies.get("pm_session")==original
    demo=client.get("/api/state?mode=demo").json()
    assert demo["demo"] and not demo["reports"]
    assert client.post("/api/role?mode=demo").status_code==200
    assert client.get("/api/state?mode=demo").json()["user"]=="finder"
    assert client.get("/api/state").json()["reports"][0]["id"]==private
    assert client.post("/api/logout?mode=demo").status_code==200
    assert client.get("/api/state?mode=demo").status_code==401
    assert client.get("/api/state").status_code==200
