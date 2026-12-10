import os
import re
import secrets
import hashlib
import time
from collections import OrderedDict
from threading import Lock
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator
from . import coordinator as flow, detective, guardian, reunion, verification, vision
from .store import workspace

app = FastAPI(title="PUNARMILAN.AI", docs_url=None, redoc_url=None)
if os.getenv("K_SERVICE") and (os.getenv("STORAGE_BACKEND") != "firestore" or not os.getenv("IMAGE_BUCKET")):
    raise RuntimeError("Cloud Run requires Firestore and IMAGE_BUCKET")
start_limits = OrderedDict()
start_limit_lock = Lock()
if os.getenv("VERCEL") and os.getenv("STORAGE_BACKEND") != "supabase":
    raise RuntimeError("Vercel requires STORAGE_BACKEND=supabase.")
dist = Path(__file__).resolve().parent.parent / "dist"
CATEGORIES = ("Bottle","Bag","Electronics","Umbrella","Notebook","ID holder","Calculator","Keys","Wallet","Document","Other")
SENSITIVE = {"ID holder","Wallet","Document","Electronics"}
SESSION_SECONDS = 7*24*60*60

@app.middleware("http")
async def headers(request, call_next):
    origin = request.headers.get("origin")
    if request.method not in ("GET","HEAD","OPTIONS") and origin:
        from urllib.parse import urlparse
        if urlparse(origin).netloc != request.headers.get("host") and origin != os.getenv("APP_ORIGIN"):
            return Response(status_code=403)
    limit = 4_300_000 if request.url.path == "/api/image" else 40_000
    length = request.headers.get("content-length")
    if length and (not length.isdecimal() or int(length) > limit):
        return Response(status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
    )
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response

class Memory(BaseModel):
    place: str = Field(min_length=1,max_length=120)
    time: str = Field(default="",max_length=50)
    activity: str = Field(default="",max_length=120)
    confirmed: bool = False

class Coordinates(BaseModel):
    latitude: float = Field(ge=-90,le=90)
    longitude: float = Field(ge=-180,le=180)

class Report(BaseModel):
    kind: Literal["lost","found"]
    category: str
    coordinates: Coordinates | None = None
    name: str = Field(min_length=2,max_length=100)
    description: str = Field(min_length=3,max_length=800)
    location: str = Field(default="",max_length=150)
    when: str = Field(default="",max_length=35)
    distinctive: str = Field(default="",max_length=200)
    private_clue: str = Field(default="",max_length=160)
    handover: str = Field(default="",max_length=150)
    semantic: str = Field(default="",max_length=200)
    dna: dict[str,str] = Field(default_factory=dict,max_length=10)
    memory: list[Memory] = Field(default_factory=list,max_length=10)
    image: str | None = Field(default=None,pattern=r"^[a-f0-9]{16}$")
    ghost: bool = False

    @field_validator("category")
    @classmethod
    def allowed(cls,value):
        if value not in CATEGORIES:
            raise ValueError("Choose an item category.")
        return value

    @field_validator("when")
    @classmethod
    def timestamp(cls,value):
        if not value:
            return ""
        date = datetime.fromisoformat(value)
        return (date.astimezone(timezone.utc).replace(tzinfo=None) if date.tzinfo else date).isoformat()

class DescriptionAnalysis(BaseModel):
    category: str
    ghost: bool = False
    description: str = Field(min_length=3,max_length=800)

class Action(BaseModel):
    value: str = Field(default="",max_length=200)

class Password(BaseModel):
    password: str = Field(min_length=12,max_length=128)

class Login(Password):
    login_id: str = Field(pattern=r"^[a-f0-9]{16}\.(owner|[a-f0-9]{16})$")

class Milo(BaseModel):
    message: str = Field(min_length=1,max_length=2500)
    fields: dict[str,str] = Field(default_factory=dict,max_length=8)
    history: list[dict[str,str]] = Field(default_factory=list,max_length=6)

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    from fastapi.responses import JSONResponse
    return JSONResponse({"detail":"Check the report fields and try again."},status_code=422)

def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()

def session_cookie(request):
    return "pm_demo" if request.query_params.get("mode")=="demo" else "pm_session"

def session_record(user):
    return {"user":user,"expires":int(time.time())+SESSION_SECONDS}

@contextmanager
def session(request):
    key,sep,token = request.cookies.get(session_cookie(request),"").partition(".")
    if not sep or not re.fullmatch("[a-f0-9]{16}",key) or not token or len(token)>100:
        raise HTTPException(401,"Open a workspace first.")
    expired=False
    with workspace(key) as state:
        tokens=state.get("tokens",{})
        hashed=token_hash(token)
        record=tokens.get(hashed)
        if not record or (session_cookie(request)=="pm_demo" and not state.get("demo")):
            raise HTTPException(401,"Session expired.")
        if isinstance(record,str):
            # Existing cookies did not store their issue time. Migrate them on first use.
            record=tokens[hashed]=session_record(record)
        expired=record["expires"]<=time.time()
        if expired:
            tokens.pop(hashed,None)
        else:
            yield state,record["user"],key
    if expired:
        raise HTTPException(401,"Session expired. Sign in again.")

def throttle(state,user,operation,max_attempts):
    now = time.time()
    key = user+operation
    items = [value for value in state["rate"].get(key,[]) if value>now-60]
    if len(items)>=max_attempts:
        raise HTTPException(429,"Please wait a minute before trying again.")
    state["rate"][key] = items+[now]

def cookie_options(request):
    return {"httponly":True,"samesite":"strict","secure":bool(os.getenv("K_SERVICE") or os.getenv("VERCEL") or request.url.scheme=="https")}

def cookie(request,response,key,token):
    response.set_cookie(session_cookie(request),key+"."+token,max_age=SESSION_SECONDS,**cookie_options(request))

def revoke_current(request):
    # Sessions are scoped to a single workspace. Revoke the previous token before switching identities.
    try:
        with session(request) as (state,user,key):
            state["tokens"].pop(token_hash(request.cookies[session_cookie(request)].split(".",1)[1]),None)
    except HTTPException as exc:
        if exc.status_code!=401:
            raise

@app.post("/api/account")
def register_password(request:Request,data:Password):
    with session(request) as (state,user,key):
        if state["demo"]:
            raise HTTPException(403,"Create or join a private workspace to set up sign-in.")
        accounts=state.setdefault("accounts",{})
        if user in accounts:
            raise HTTPException(409,"Workspace sign-in is already set up.")
        accounts[user]=guardian.seal_password(data.password)
    return {"loginId":key+"."+user}

@app.post("/api/login")
def login(request:Request,response:Response,data:Login):
    if session_cookie(request)=="pm_demo":
        raise HTTPException(400,"Return to your private workspace to sign in.")
    key,user=data.login_id.split(".")
    limit_public(request,"login",15)
    with workspace(key) as state:
        account=state.get("accounts",{}).get(user)
        if account:
            throttle(state,user,"login",6)
    if not guardian.verify_password(data.password,account):
        raise HTTPException(401,"Workspace login ID or password is incorrect.")
    revoke_current(request)
    token=secrets.token_urlsafe(32)
    with workspace(key) as state:
        state["tokens"][token_hash(token)]=session_record(user)
    cookie(request,response,key,token)
    return {"ok":True}

@app.post("/api/logout")
def logout(request:Request,response:Response):
    revoke_current(request)
    response.delete_cookie(session_cookie(request),**cookie_options(request))
    return {"ok":True}

@app.get("/api/health")
def health():
    return {"status":"ok"}

def limit_public(request,operation,limit):
    ip=(operation,request.client.host if request.client else "unknown")
    with start_limit_lock:
        now=time.monotonic()
        recent=[attempt for attempt in start_limits.get(ip,[]) if attempt>now-60]
        if len(recent)>=limit:
            raise HTTPException(429,"Please wait a minute before trying again.")
        start_limits[ip]=recent+[now]
        start_limits.move_to_end(ip)
        if len(start_limits)>2048:
            start_limits.popitem(last=False)

@app.post("/api/start")
def start(request:Request,response:Response,demo:bool=True):
    limit_public(request,"start",16)
    if session_cookie(request)=="pm_demo":
        demo=True
        try:
            with session(request) as (state,user,key):
                return {"demo":True}
        except HTTPException as exc:
            if exc.status_code!=401:
                raise
    revoke_current(request)
    key,token = flow.uid(),secrets.token_urlsafe(32)
    with workspace(key) as state:
        state.update(tokens={token_hash(token):session_record("owner")},demo=demo,reports=[],matches=[],events=[],notifications=[],images={},rate={},invites={})
        if demo:
            flow.seed(state)
    cookie(request,response,key,token)
    return {"demo":demo}

@app.post("/api/role")
def role(request:Request,response:Response):
    with session(request) as (state,user,key):
        if not state["demo"]:
            raise HTTPException(403,"Role switching is available in the demo.")
        token = request.cookies[session_cookie(request)].split(".")[1]
        state["tokens"][token_hash(token)]["user"] = "finder" if user=="owner" else "owner"
    return {"ok":True}

@app.post("/api/invite")
def invite(request:Request):
    with session(request) as (state,user,key):
        throttle(state,user,"invite",4)
        secret=secrets.token_urlsafe(22)
        state["invites"][token_hash(secret)] = int(time.time())+86400
        return {"invite":key+"."+secret}

@app.post("/api/join")
def join(request:Request,data:Action,response:Response):
    if session_cookie(request)=="pm_demo":
        raise HTTPException(400,"Join invitations from the private workspace.")
    key,_,secret=data.value.partition(".")
    if not re.fullmatch("[a-f0-9]{16}",key):
        raise HTTPException(404,"Invalid invitation.")
    with workspace(key) as state:
        if state.get("invites",{}).pop(token_hash(secret),0)<time.time():
            raise HTTPException(404,"Invalid or expired invitation.")
        token=secrets.token_urlsafe(32)
        state["tokens"][token_hash(token)]=session_record(flow.uid())
    revoke_current(request)
    cookie(request,response,key,token)
    return {"ok":True}

def exposed(report,user):
    result = {k:v for k,v in report.items() if k not in {"private","owner","handover","semantic","coordinates"}}
    result["mine"] = report["owner"]==user
    if report["ghost"] and not result["mine"]:
        result.update(name="Protected "+report["category"].lower(),description="Details available through private verification.",distinctive="",location="",when="",dna={},memory=[],image=None)
    return result

def paths(state, match):
    return [next(item for item in state["reports"] if item["id"]==match[k]) for k in ("lost","found")]

@app.get("/api/state")
def snapshot(request:Request):
    with session(request) as (state,user,key):
        matches=[]
        for match in state["matches"]:
            lost,found=paths(state,match)
            if user not in (lost["owner"],found["owner"]):
                continue
            safe={k:v for k,v in match.items() if k not in {"pass","answer","assessment"}}
            safe.update(lost=exposed(lost,user),found=exposed(found,user),question=verification.question(found["category"]))
            if match.get("assessment"):
                safe["assessment"]=match["assessment"]
            if found["owner"]==user:
                safe["preferredHandover"]=found["handover"]
            if found["owner"]==user and match.get("answer"):
                safe["claimAnswer"]=match["answer"]
            if match.get("pass"):
                safe["handover"]={k:match["pass"][k] for k in ("location","expires")}
            matches.append(safe)
        reports=[exposed(r,user) for r in state["reports"] if r["owner"]==user]
        ids={r["id"] for r in reports}
        return {"demo":state["demo"],"user":user,"loginId":key+"."+user if user in state.get("accounts",{}) else None,"reports":reports,"matches":matches,"events":[e for e in state["events"] if e["report"] in ids],"notifications":[n for n in state["notifications"] if n["user"]==user],"ai":bool(os.getenv("GEMINI_API_KEY","").strip())}

def image_key(key,identifier):
    return f"{key}/{identifier}.jpg"

def image_storage(name, data=None):
    if os.getenv("STORAGE_BACKEND") == "supabase":
        from .supabase_store import image as supabase_image
        return supabase_image(name,data)
    bucket_name = os.getenv("IMAGE_BUCKET")
    if bucket_name:
        from google.cloud import storage
        blob = storage.Client().bucket(bucket_name).blob(name)
        if data is None:
            return blob.download_as_bytes()
        blob.upload_from_string(data,content_type="image/jpeg")
        return None
    path = Path(os.getenv("IMAGE_PATH","data/images")) / name
    if data is None:
        return path.read_bytes()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)

@app.post("/api/image")
def upload(request:Request,file:UploadFile, analyze:bool=False, category:str="", ghost:bool=False):
    if analyze and (ghost or category in SENSITIVE or category not in CATEGORIES):
        raise HTTPException(400,"Gemini photo analysis requires a shareable item category and Ghost Mode off.")
    with session(request) as (state,user,key):
        throttle(state,user,"image",8)
    try:
        image = vision.sanitize(file.file.read(4_194_305))
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from None
    observations=vision.analyze(image) if analyze else None
    identifier=flow.uid()
    with session(request) as (state,user,active_key):
        if active_key!=key:
            raise HTTPException(409,"Session changed.")
        if len(state["images"])>=70:
            raise HTTPException(409,"This workspace has reached its image limit.")
        image_storage(image_key(key,identifier),image)
        state["images"][identifier]={"owner":user,"observations":observations,"analysis_requested":analyze}
    return {"id":identifier,"observations":observations,"source":"Gemini" if observations is not None else "Manual"}

@app.get("/api/image/{identifier}")
def image(request:Request,identifier:str):
    with session(request) as (state,user,key):
        asset=state["images"].get(identifier)
        if not asset:
            raise HTTPException(404)
        accessible=asset["owner"]==user or any(any(r["image"]==identifier and not r["ghost"] for r in pair) and any(r["owner"]==user for r in pair) for pair in (paths(state,m) for m in state["matches"]))
        if not accessible:
            raise HTTPException(404)
        return Response(image_storage(image_key(key,identifier)),media_type="image/jpeg")

@app.post("/api/reports")
def report(request:Request,data:Report):
    with session(request) as (state,user,key):
        throttle(state,user,"report",8)
    private_text=data.private_clue.strip()
    def public_text(value):
        if private_text:
            value=re.sub(re.escape(private_text), "[private]", value, flags=re.IGNORECASE)
        return guardian.redact(value)
    protected=data.ghost or data.category in SENSITIVE
    semantic="" if protected else public_text(data.semantic)
    with session(request) as (state,user,key):
        if len(state["reports"])>=60:
            raise HTTPException(409,"This workspace has reached its case limit.")
        fields=data.model_dump(exclude={"private_clue"})
        image=state["images"].get(data.image)
        if data.image and (not image or image["owner"]!=user):
            raise HTTPException(404,"Image unavailable.")
        if protected and image and (image.get("analysis_requested") or image.get("observations") is not None):
            raise HTTPException(400,"Upload this photo without AI for Ghost Mode.")
        fields["ghost"]=protected
        for name in ("name","description","location","distinctive","handover"):
            fields[name]=public_text(fields[name]).strip()
        if len(fields["name"])<2 or len(fields["description"])<3:
            raise HTTPException(422,"Add a name and a short description.")
        fields["dna"]={k:public_text(v[:120]) for k,v in data.dna.items() if k in vision.ATTRIBUTES and v.strip()}
        for entry in fields["memory"]:
            for field in ("place","time","activity"):
                entry[field]=public_text(entry[field])
        observations=image["observations"] if image else None
        fields.update(semantic=semantic,id=flow.uid(),owner=user,status="open",private=guardian.seal(data.private_clue) if data.private_clue.strip() else None,vision="Gemini" if observations is not None and not fields["ghost"] else "Manual",demo=state["demo"])
        flow.investigate(state,fields)
        return {"id":fields["id"]}

@app.post("/api/description-analysis")
def analyze_description(request:Request,data:DescriptionAnalysis):
    if data.ghost or data.category in SENSITIVE or data.category not in CATEGORIES:
        raise HTTPException(400,"Gemini description analysis requires Ghost Mode off.")
    with session(request) as (state,user,key):
        throttle(state,user,"description",8)
    return {"keywords":detective.keywords(guardian.redact(data.description))[:200]}

@app.post("/api/milo")
def milo(request:Request,data:Milo):
    with session(request) as (state,user,key):
        throttle(state,user,"milo",10)
    history = [{"text":guardian.redact(row.get("text","")[:800]),"source":row.get("source","")[:15]} for row in data.history]
    return detective.talk(guardian.redact(data.message),data.fields,history)

@app.post("/api/notifications/{identifier}")
def read(request:Request,identifier:str):
    with session(request) as (state,user,key):
        notice=next((n for n in state["notifications"] if n["user"]==user and n["id"]==identifier),None)
        if not notice:
            raise HTTPException(404)
        notice["read"]=True
    return {"ok":True}

@app.post("/api/matches/{identifier}/{operation}")
def transition(request:Request,identifier:str,operation:str,data:Action):
    failed=False
    result={"ok":True}
    with session(request) as (state,user,key):
        throttle(state,user,"transition",15)
        match=next((m for m in state["matches"] if m["id"]==identifier),None)
        if not match:
            raise HTTPException(404)
        lost,found=paths(state,match)
        if user not in (lost["owner"],found["owner"]):
            raise HTTPException(404)
        status=match["status"]
        text=""
        agent="Verification"
        if operation=="claim" and status=="potential" and user==lost["owner"] and len(data.value.strip())>=3:
            attempts=sum(m.get("assessment") is not None and m["found"]==found["id"] and paths(state,m)[0]["owner"]==user for m in state["matches"])
            if attempts>=3:
                raise HTTPException(429,"Claim limit reached.")
            match.update(status="review",answer=guardian.redact(data.value),assessment=verification.assess(data.value,found["private"]))
            flow.notify(state,found["owner"],"Ownership claim received.",identifier)
            flow.notify(state,lost["owner"],"Clue check complete. Finder review is pending.",identifier)
            text="Private claim submitted for finder review."
            flow.event(state,lost["id"],"Guardian","Claim access and attempt limits checked.")
        elif operation in ("approve","decline") and status=="review" and user==found["owner"] and (operation=="decline" or len(data.value.strip())>=3):
            match["status"]="approved" if operation=="approve" else "declined"
            match.pop("answer",None)
            if operation=="approve":
                if any(m is not match and m["status"]=="approved" and (m["found"]==found["id"] or m["lost"]==lost["id"]) for m in state["matches"]):
                    raise HTTPException(409,"Another handover is already approved for this item.")
                match["pass"]={"location":guardian.redact(data.value),"expires":0,"tries":0}
            text="Handover approved." if operation=="approve" else "Ownership claim declined."
            flow.notify(state,lost["owner"],text,identifier)
        elif operation=="issue" and status=="approved" and user==lost["owner"]:
            if match["pass"].get("sealed") and match["pass"]["expires"]>time.time():
                raise HTTPException(409,"An active pass already exists. It expires after 30 minutes.")
            code,match["pass"]=reunion.issue(match["pass"]["location"])
            result["code"]=code
            agent,text="Reunion","One-time pass issued."
        elif operation=="redeem" and status=="approved" and user==found["owner"]:
            if reunion.redeem(match["pass"],data.value):
                match["status"]="recovered"
                lost["status"]=found["status"]="recovered"
                for other in state["matches"]:
                    if other is not match and (other["lost"]==lost["id"] or other["found"]==found["id"]):
                        other["status"]="closed"
                        other.pop("pass",None)
                        other.pop("answer",None)
                agent,text="Reunion","Item recovered. Case closed."
                for item in (lost,found):
                    flow.notify(state,item["owner"],text,identifier)
            else:
                failed=True
        else:
            raise HTTPException(409,"This action is unavailable for your role or case status.")
        if text:
            for item in (lost,found):
                flow.event(state,item["id"],agent,text)
    if failed:
        raise HTTPException(400,"Pass is invalid, expired or locked.")
    return result

def frontend(path:str):
    root=dist.resolve()
    target=(root/path).resolve()
    if target.is_relative_to(root) and target.is_file():
        return FileResponse(target)
    if (root/"index.html").is_file() and not path.startswith("api/"):
        return FileResponse(root/"index.html")
    raise HTTPException(404)


if not os.getenv("VERCEL"):
    app.add_api_route("/{path:path}", frontend, methods=["GET"], include_in_schema=False)
