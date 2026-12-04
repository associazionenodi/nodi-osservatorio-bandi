"""Documented status separate from dates and automatic hints."""
import datetime,re
from collections import Counter
def classify(x,today=None):
    today=today or datetime.date.today()
    r=x.get("documentReview",{})
    vf=x.get("verifiedFields",{})
    def date(k):
        try:return datetime.date.fromisoformat(vf[k]["value"])
        except (KeyError,ValueError,TypeError):return None
    temporal_conflicts=[]
    for k in ("openingDate","deadlineDate","closingTime"):
        a=r.get("fields",{}).get(k,{})
        v=vf.get(k,{}).get("value")
        if a.get("conflict") or (v and a.get("value") and not a.get("carriedForward") and a["value"]!=v):
            temporal_conflicts.append(k)
    opening,closing=date("openingDate"),date("deadlineDate")
    status="Da verificare"
    if closing and closing<today:status="Scaduto"
    elif opening and opening>today:status="In apertura"
    elif opening and closing and opening<=today<=closing:status="Aperto"
    if temporal_conflicts or (opening and closing and opening>closing):status="Da verificare"
    years=sorted(set(re.findall(r"\b20\d{2}\b",x.get("title",""))))
    hints=[]
    for field in ("objective","requirements","territory","procedure"):
        for e in r.get("fields",{}).get(field,{}).get("references",[])[:2]:
            if e.get("quote") and e.get("url"):hints.append(dict(field=field,quote=e["quote"],source=e["url"],page=e.get("page")))
    gaps=[k for k in ("max","budget","grant","co","procedure") if not vf.get(k) and not r.get("fields",{}).get(k,{}).get("value")]
    return dict(status=status,temporalConflicts=temporal_conflicts,editionCandidates=years,categoryStatus="indicativa, da validare",procedureStatus="revisionata" if vf.get("procedure") else "automatica, da verificare" if r.get("fields",{}).get("procedure",{}).get("value") else "non rilevata",missing=gaps,evidence=hints,sourceStatus="fonte specifica da verificare" if x.get("official") else "fonte primaria da recuperare")
def apply(data):
    for x in data:x["dataQuality"]=classify(x)
    return dict(availability=dict(Counter(x["dataQuality"]["status"] for x in data)),missingOfficial=sum(not x.get("official") for x in data),classificationIncomplete=sum(bool(x["dataQuality"]["missing"]) for x in data))
