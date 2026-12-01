"""Conservative NODI profile comparison and persistent reviewed evidence."""
import re,json,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROFILE=json.loads((ROOT/"nodi-profile.json").read_text())
WEIGHTS={"statuto":25,"requisiti":25,"anzianita":15,"territorio":10,"finanza":10,"capacita":10,"tempo":5}
def preserve(old,fresh):
    for k,v in old.get("fields",{}).items():
        if not v.get("value") or not v.get("references"):continue
        n=fresh["fields"].get(k,{})
        if n.get("conflict"):continue
        if not n.get("value"):
            fresh["fields"][k]=dict(v,carriedForward=True)
        elif n["value"]!=v["value"]:
            fresh["fields"][k]={"conflict":True,"references":n.get("references",[])+v["references"],"previousValue":v["value"]}
    return fresh
def assess(item):
    r=item.get("documentReview",{})
    out={"profileSource":PROFILE["source"],"hardBlock":False,"alerts":[]}
    # Only explicit eligibility restrictions; no automatic score from a keyword.
    for e in r.get("fields",{}).get("requirements",{}).get("references",[]):
        q=e.get("quote","")
        if re.search(r"(?:esclusivamente|soltanto|riservat[oa])\s+(?:ai |alle |a )?(?:comuni|enti locali|università|imprese for profit)",q,re.I):
            out["alerts"].append({"criterion":"requisiti","status":"possibile vincolo ostativo","evidence":q,"source":e.get("url"),"page":e.get("page")})
        if re.search(r"(?:iscritt[ie]|iscrizione).{0,55}RUNTS",q,re.I):
            out["alerts"].append({"criterion":"requisiti","status":"RUNTS menzionato; verificare condizioni complete","evidence":q,"source":e.get("url"),"page":e.get("page")})
        m=re.search(r"(?:iscritt[ie]|iscrizione).{0,45}RUNTS.{0,30}da almeno\s+(\d+|due|tre|quattro|cinque)\s+anni",q,re.I)
        if m:
            n={"due":2,"tre":3,"quattro":4,"cinque":5}.get(m[1].lower(),int(m[1]) if m[1].isdigit() else 0)
            out["alerts"].append({"criterion":"anzianita","status":"Verificare anzianità RUNTS alla data richiesta: "+str(n)+" anni","evidence":q,"source":e.get("url"),"page":e.get("page")})
    return out
def apply_verified(item,ledger):
    # Manual verification requires a source, quotation and review date; never invent verified status.
    for k,v in ledger.get(str(item["id"]),{}).items():
        if not all(v.get(a) for a in ("value","source","quote","reviewed")):continue
        if not v["source"].startswith("https://"):continue
        item.setdefault("verifiedFields",{})[k]=v
    return item
