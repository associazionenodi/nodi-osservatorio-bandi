"""Conservative decision support. Only reviewed requirements can establish eligibility."""
import datetime,re
from collections import Counter
ALIASES={"auto-0bf6ec0389c15eb0f305":9,"auto-7cd6bf9b22df0c2cfb83":10,"auto-3be6d57883ae27007f8c":21,"auto-6c1771774cd066dcc381":24,"auto-d7ab9541f0514f9e508b":28,"auto-3b2c666d7d33ec702b14":30}
GENERIC={"auto-b11196df812f85a1a6e5"}
PROMPTS={
"financial":"Identify contribution ceiling, total allocation, unit costs, rates and payment timing separately; quote evidence.",
"eligibility":"Identify mandatory requirements, exceptions, reference date and applicant role. Never infer eligibility from missing evidence.",
"statute":"Compare documented requirements to the NODI profile; distinguish statutory purpose from capacity.",
"project":"Suggest a project only as an idea, not an eligible cost or guaranteed outcome.",
"risk":"Identify funding gaps, advance conditions, guarantees and missing evidence.",
"documents":"List mandatory attachments with exact source and page; generic preparation is not a requirement.",
"source":"Check issuer, edition, dates, amendments and whether source is a real call.",
"strategy":"Prioritize only documented eligibility, deadline and financial feasibility; no probability of winning.",
"quality":"Identify conflicts, duplicates and missing fields; preserve previous evidence without claiming freshness."}
def decision(item,reviewed=None,today=None):
    today=today or datetime.date.today()
    reviewed=reviewed or {}
    conditions=reviewed.get("conditions",[])
    valid=[c for c in conditions if c.get("source","").startswith("https://") and c.get("quote") and c.get("reviewed") and c.get("status") in ("met","unmet","conditional")]
    state="DA VERIFICARE"
    if any(c["status"]=="unmet" for c in valid):state="NO GO"
    elif reviewed.get("complete") is True and valid and len(valid)==len(conditions):
        state="GO CONDIZIONATO" if any(c["status"]=="conditional" for c in valid) else "GO"
    deadline="Non confermata"
    try:
        date=datetime.date.fromisoformat(item.get("date") or "")
        deadline="Scadenza censita trascorsa" if date<today else "Scadenza censita futura"
    except ValueError:pass
    if deadline=="Scadenza censita trascorsa" and state in ("GO","GO CONDIZIONATO"):state="DA VERIFICARE"
    r=item.get("documentReview",{}).get("fields",{})
    checks=[]
    for field in ("requirements","partnership","guarantee","payment","costs"):
        for e in r.get(field,{}).get("references",[])[:2]:
            if e.get("quote") and e.get("url"):checks.append(dict(field=field,quote=e["quote"],source=e["url"],page=e.get("page"),status="riscontro da verificare"))
    return dict(state=state,deadline=deadline,conditions=valid,checklist=checks,priority="Approfondire" if state=="DA VERIFICARE" else "Non candidare" if state=="NO GO" else "Valutare sostenibilità",risks=["Verificare liquidità, spese non ammissibili e rettifiche"],reviewComplete=bool(reviewed.get("complete") and valid and len(valid)==len(conditions)))
def apply(data,ledger):
    ids={str(x["id"]) for x in data}
    for x in data:
        k=str(x["id"])
        x["strategicReview"]=decision(x,ledger.get(k))
        x["archiveQuality"]={"duplicateOf":ALIASES.get(k) if str(ALIASES.get(k)) in ids else None,"kind":"indice generico" if k in GENERIC else "segnalazione da confermare" if not x.get("official") else "riferimento specifico da verificare"}
    return dict(decisions=dict(Counter(x["strategicReview"]["state"] for x in data)),duplicates=sum(x["archiveQuality"]["duplicateOf"] is not None for x in data),generic=sum(x["archiveQuality"]["kind"]=="indice generico" for x in data),eligibilityComplete=sum(x["strategicReview"]["reviewComplete"] for x in data))
