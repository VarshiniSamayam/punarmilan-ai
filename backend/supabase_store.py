import json
import logging
import os
import re
from contextlib import contextmanager
from urllib.parse import quote, urlsplit

import httpx
from fastapi import HTTPException

logger = logging.getLogger(__name__)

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
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        logger.warning("Supabase %s returned HTTP %s.",method,status)
        if status == 409:
            raise HTTPException(409,"The workspace changed. Refresh and try again.") from None
        if status in (401,403):
            raise HTTPException(503,"Supabase rejected the server credentials. Check the project URL and secret key in the hosting settings.") from None
        if status == 404:
            raise HTTPException(503,"Supabase could not find the workspace table or image bucket. Check the project URL and run the setup SQL.") from None
        raise HTTPException(503,"Supabase storage is unavailable. Try again shortly.") from None
    except httpx.RequestError:
        logger.warning("Supabase %s failed to connect.",method)
        raise HTTPException(503,"The server could not connect to Supabase. Check the project URL and network.") from None

@contextmanager
def workspace(key):
    endpoint = "/rest/v1/punarmilan_workspaces"
    query = {"id":"eq."+key}
    rows = request("GET",endpoint,params={**query,"select":"state,revision"}).json()
    row = rows[0] if rows else None
    state = row["state"] if row else {}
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
