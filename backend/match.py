import math
import os
import re
from datetime import datetime

WEIGHTS = {"Visual DNA":.35,"Description":.25,"Location":.15,"Timeline":.15,"Distinctive features":.10}

def similarity(a,b):
    left,right = (set(re.findall(r"[^\W_]+",s.casefold()))-{"the","a","my","and","with","at","in","is"} for s in (a,b))
    return len(left & right)/math.sqrt(len(left)*len(right)) if left and right else None

def distance_km(a,b):
    lat_a,lat_b=math.radians(a["latitude"]),math.radians(b["latitude"])
    delta_lon=math.radians(a["longitude"]-b["longitude"])
    half_chord=math.sin((lat_a-lat_b)/2)**2+math.cos(lat_a)*math.cos(lat_b)*math.sin(delta_lon/2)**2
    return 12742*math.asin(math.sqrt(min(1,half_chord)))

def score(lost,found):
    if lost["category"] != found["category"]:
        return None
    hours = None
    if lost["when"] and found["when"]:
        hours = (datetime.fromisoformat(found["when"])-datetime.fromisoformat(lost["when"])).total_seconds()/3600
        if hours < -2 or hours > 1440:
            return None
    visual = [similarity(lost["dna"][k],found["dna"][k]) for k in lost["dna"].keys() & found["dna"].keys()]
    visual = [v for v in visual if v is not None]
    places = [similarity(lost["location"],found["location"])]
    places += [(similarity(entry["place"],found["location"]) or 0)*(1 if entry["confirmed"] else .7) for entry in lost["memory"] if found["location"]]
    places = [v for v in places if v is not None]
    if lost.get("coordinates") and found.get("coordinates"):
        places = [math.exp(-distance_km(lost["coordinates"],found["coordinates"])/2)]
    description=similarity(lost["description"],found["description"])
    semantic=similarity(lost.get("semantic",""),found.get("semantic",""))
    if semantic is not None:
        description=max(description or 0, .9*semantic)
    signals = {"Visual DNA":sum(visual)/len(visual) if visual else None,
               "Description":description,
               "Location":max(places) if places else None,
               "Timeline":max(.1,1-max(0,hours)/336) if hours is not None else None,
               "Distinctive features":similarity(lost["distinctive"],found["distinctive"])}
    available = {k:v for k,v in signals.items() if v is not None}
    if max((signals[k] or 0) for k in ("Visual DNA","Description","Distinctive features")) < .25:
        return None
    weights = {k:float(os.getenv("MATCH_"+k.upper().replace(" ","_")+"_WEIGHT",v)) for k,v in WEIGHTS.items()}
    result = round(100*sum(v*weights[k] for k,v in available.items())/sum(weights[k] for k in available))
    if result < 35:
        return None
    return {"score":result,"signals":{k:None if v is None else round(v*100) for k,v in signals.items()},
            "shared":[k for k,v in available.items() if v>=.55],"conflicts":[k for k,v in available.items() if v<.35],
            "missing":[k for k,v in signals.items() if v is None],"next":"Describe a detail privately for finder review."}
