import time
import secrets
from .guardian import seal,verify

def issue(location):
    code = secrets.token_urlsafe(12)
    return code,{"sealed":seal(code),"expires":int(time.time())+1800,"tries":0,"location":location}

def redeem(record,code):
    if not record.get("sealed") or record["expires"] <= time.time() or record["tries"] >= 5:
        return False
    record["tries"] += 1
    if verify(code,record["sealed"]):
        record.pop("sealed")
        return True
    return False
