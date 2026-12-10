import os
import re
from contextlib import contextmanager
from urllib.parse import quote, urlsplit

import httpx
from fastapi import HTTPException

def settings():
    origin = os.getenv("SUPABASE_URL","").rstrip("/")
    key = os.getenv("SUPABASE_SECRET_KEY","").strip()
    parsed = urlsplit(origin)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.path or parsed.query or parsed.fragment or not key):
        raise RuntimeError("Configure SUPABASE_URL and SUPABASE_SECRET_KEY on the server.")
    headers = {"apikey": key}
    # Legacy service_role JWTs require a Bearer header. New secret keys use apikey.
    if key.startswith("eyJ"):
        headers["Authorization"] = "Bearer " + key
    return origin, headers

def request(method,path,**options):
    origin,headers = settings()
    headers.update(options.pop("headers",{}))
    try:
        response = httpx.request(method,origin + path,headers=headers,timeout=12,**options)
        response.raise_for_status()
        return response
    except httpx.HTTPError as exc:
        if isinstance(exc,httpx.HTTPStatusError) and exc.response.status_code == 409:
            raise HTTPException(409,"The workspace changed. Refresh and try again.") from None
        raise HTTPException(503,"Supabase storage is unavailable. Try again shortly.") from None

@contextmanager
def workspace(key):
    endpoint = "/rest/v1/punarmilan_workspaces"
    query = {"id":"eq."+key}
    rows = request("GET",endpoint,params={**query,"select":"state,revision"}).json()
    row = rows[0] if rows else None
    state = row["state"] if row else {}
    import json
    before = json.dumps(state,sort_keys=True)
    yield state
    if json.dumps(state,sort_keys=True) == before:
        return
    if row is None:
        request("POST",endpoint,json={"id":key,"state":state})
        return
    revision = row["revision"]
    updated = request("PATCH",endpoint,params={**query,"revision":"eq."+str(revision)},
                      headers={"Prefer":"return=representation"},
                      json={"state":state,"revision":revision+1}).json()
    if not updated:
        raise HTTPException(409,"The workspace changed. Refresh and try again.")

def image(name,data=None):
    bucket = os.getenv("SUPABASE_IMAGE_BUCKET","punarmilan-images")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+",bucket):
        raise RuntimeError("Invalid Supabase image bucket.")
    path = quote(bucket + "/" + name,safe="/")
    if data is None:
        return request("GET","/storage/v1/object/authenticated/"+path).content
    request("POST","/storage/v1/object/"+path,headers={"content-type":"image/jpeg"},content=data)
