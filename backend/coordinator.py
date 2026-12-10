import secrets
from datetime import datetime, timezone
from .match import score
from .guardian import seal

def uid():
    return secrets.token_hex(8)

def event(state, report, agent, text):
    state["events"].append({"report":report,"agent":agent,"text":text,"time":datetime.now(timezone.utc).isoformat()})

def notify(state, user, text, match):
    state["notifications"].append({"id":uid(),"user":user,"text":text,"match":match,"read":False})

def investigate(state, report):
    state["reports"].append(report)
    event(state,report["id"],"Coordinator","Report filed and clues indexed.")
    if report["vision"] == "Gemini":
        event(state,report["id"],"Vision","Image analyzed with Gemini.")
    candidates = []
    for other in state["reports"]:
        if other["kind"] == report["kind"] or other["owner"] == report["owner"] or other["status"] != "open":
            continue
        lost, found = (report,other) if report["kind"] == "lost" else (other,report)
        result = score(lost,found)
        if result is not None:
            candidates.append((result,lost,found))
    best = sorted(candidates,key=lambda row:row[0]["score"],reverse=True)[:8]
    for result,lost,found in best:
        match = dict(result,id=uid(),lost=lost["id"],found=found["id"],status="potential")
        state["matches"].append(match)
        for item in (lost,found):
            notify(state,item["owner"],"Milo found a potential match for "+item["name"],match["id"])
            event(state,item["id"],"Match","A candidate cleared the similarity threshold.")
    event(state,report["id"],"Match",f"Candidate scan complete. {len(best)} potential matches.")

def seed(state):
    examples = [
        ("Bottle","Blue water bottle","matte blue bottle silver cap","Library",{"color":"blue","material":"steel"},"silver cap",""),
        ("Bottle","Blue sports bottle","glossy blue bottle plastic straw","Sports Hall",{"color":"blue","material":"plastic"},"flip straw",""),
        ("Bag","Black backpack","black canvas backpack","Cafeteria",{"color":"black"},"padded straps",""),
        ("Electronics","Wireless earbuds","white earbuds charging case","Auditorium",{"color":"white"},"",""),
        ("Umbrella","Yellow umbrella","yellow folding umbrella","Main Gate",{"color":"yellow"},"",""),
        ("Notebook","Green notebook","green spiral notebook","Classroom",{"color":"green"},"",""),
        ("ID holder","Clear ID holder","clear plastic sleeve","Main Gate",{},"",""),
        ("Calculator","Scientific calculator","gray scientific calculator","Classroom",{"color":"gray"},"",""),
        ("Keys","Key ring","three brass keys","Cafeteria",{},"",""),
        ("Bottle","Earlier blue bottle","matte blue bottle silver cap","Library",{"color":"blue"},"silver cap","2024-01-01T10:00"),
    ]
    for index,(category,name,description,location,dna,distinctive,when) in enumerate(examples):
        investigate(state,dict(id=uid(),kind="found",owner="finder",category=category,name=name,description=description,location=location,dna=dna,distinctive=distinctive,when=when,memory=[],status="open",vision="Manual",image=None,ghost=category=="ID holder",private=seal("crescent sticker under base") if index==0 else None,handover="Campus library reception",demo=True))
