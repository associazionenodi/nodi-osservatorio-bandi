"""Role-scoped eligibility candidates; profile dates are declared, not certified."""
import re,datetime,calendar
from collections import Counter
import smart_funding as smart
WORDS={"un":1,"uno":1,"una":1,"due":2,"tre":3,"quattro":4,"cinque":5,"sei":6,"dodici":12,"one":1,"two":2,"three":3,"four":4,"five":5}
NUM=r"(?:\d{1,2}|un[oa]?|due|tre|quattro|cinque|sei|dodici|one|two|three|four|five)"
def number(s):return int(s) if s.isdigit() else WORDS.get(s.lower())
def anniversary(d,n,unit):
    month=d.month-1+(n*12 if unit=="years" else n)
    y=d.year+month//12;m=month%12+1
    return datetime.date(y,m,min(d.day,calendar.monthrange(y,m)[1]))
def age_result(start,n,unit,reference):
    try:
        threshold=anniversary(datetime.date.fromisoformat(start),n,unit)
        return ("compatibile con profilo dichiarato" if datetime.date.fromisoformat(reference)>=threshold else "possibile requisito ostativo",threshold.isoformat())
    except (ValueError,TypeError,OverflowError):return ("data di riferimento da verificare",None)
def clauses(text):
    t=" ".join(text.split())
    patterns=[
      ("runtsAge",r"(?:iscritt[ieoa]|iscrizione).{0,65}(?:RUNTS|Registro unico nazionale del terzo settore).{0,35}?(?:da almeno|da non meno di)\s+("+NUM+r")\s+(anni|mesi)"),
      ("constitutionAge",r"(?:costituit[ieoa]|legally established|established).{0,45}?(?:da almeno|da non meno di|at least)\s+("+NUM+r")\s+(anni|mesi|years?|months?)")]
    for k,p in patterns:
        for m in re.finditer(p,t,re.I):
            n=number(m[1].lower())
            if not n:continue
            context=t[max(0,m.start()-100):min(len(t),m.end()+130)]
            if re.search(r"\b(?:non richiesto|non si applica|salvo|eccetto|except|unless|exempt|premial[ei]|punteggio)\b",context,re.I):
                yield dict(field=k,quote=context,role="da verificare",status="eccezione o criterio premiale da interpretare")
                continue
            role="capofila" if re.search(r"capofila|coordinator|soggetto responsabile",context,re.I) else "richiedente" if re.search(r"richiedent|proponent|applicant",context,re.I) else "ruolo da verificare"
            anchor="scadenza" if re.search(r"application deadline|scadenza|termine di presentazione",context,re.I) else "presentazione" if re.search(r"all.atto della presentazione|at the time of application",context,re.I) else "non determinata"
            yield dict(field=k,quote=context,role=role,anchor=anchor,amount=n,unit="years" if m[2].lower() in ("anni","year","years") else "months")
THEMES={"a":r"servizi sociali|fragilit[aà]|disabilit[aà]|social services","b":r"educazione|istruzione|formazione|education|training","c":r"ambiente|biodiversit[aà]|economia circolare|environment","d":r"patrimonio culturale|beni culturali|cultural heritage","e":r"formazione universitaria|higher education","f":r"ricerca scientifica|social research","g":r"cultura|arte|ricreativ|culture|arts","h":r"turismo sociale|turismo culturale","i":r"povert[aà] educativa|dispersione scolastica","l":r"cooperazione allo sviluppo|development cooperation","m":r"sport dilettantistic|amateur sport","n":r"legalit[aà]|nonviolenza|peace","o":r"pari opportunit[aà]|diritti umani|human rights","p":r"beni confiscati|beni pubblici inutilizzati","q":r"inserimento lavorativo|inserimento socio.lavorativo","r":r"migranti|rifugiat|refugees"}
def assess(item,reviewed,today=None):
    today=today or datetime.date.today()
    r=item.get("documentReview",{})
    vf=item.get("verifiedFields",{})
    candidates=[];themes=[];seen=set()
    fields=("requirements","runts","runtsAge","constitutionAge","legalForm","legalSeat","operatingSeat","experience","capacity","exclusions","partnership","partnerCount","partnerType","lead")
    for k in fields:
        refs=r.get("protocolHits",{}).get(k,[])+r.get("fields",{}).get(k,{}).get("references",[])
        for e in refs:
            q=e.get("quote","");u=e.get("url","")
            if not q or not u or (q,u) in seen:continue
            seen.add((q,u))
            for c in clauses(q):
                c.update(source=u,page=e.get("page"),provenance="automatico; verificare annualità e clausola integrale")
                ref=vf.get("deadlineDate",{}).get("value") if c.get("anchor")=="scadenza" else today.isoformat() if c.get("anchor")=="presentazione" else None
                if r.get("fields",{}).get("deadlineDate",{}).get("conflict"):ref=None
                if c.get("amount"):
                    c["status"],c["eligibleFrom"]=age_result(smart.PROFILE["runts" if c["field"]=="runtsAge" else "constitution"],c["amount"],c["unit"],ref)
                    c["referenceDate"]=ref
                candidates.append(c)
            if re.search(r"(?:esclusivamente|soltanto|riservat[oa])\s+(?:ai |alle |a )?(?:comuni|enti locali|universit[aà]|imprese for profit)",q,re.I):
                candidates.append(dict(field="legalForm",quote=q,source=u,role="da verificare",status="possibile requisito ostativo; verificare eccezioni e ruolo"))
    for k in ("objective","activities","sector"):
        for e in r.get("protocolHits",{}).get(k,[])+r.get("fields",{}).get(k,{}).get("references",[]):
            for letter,p in THEMES.items():
                if e.get("url") and re.search(p,e.get("quote",""),re.I) and not any(x["letter"]==letter for x in themes):
                    themes.append(dict(letter=letter,activity=smart.PROFILE["activities"][letter],source=e["url"],quote=e["quote"],status="affinità tematica da verificare"))
    roles={role:{"status":"DA VERIFICARE","conditions":[]} for role in ("capofila","partner")}
    for c in reviewed.get("conditions",[]):
        if not(c.get("source","").startswith("https://") and c.get("quote") and c.get("reviewed")):continue
        for role in roles:
            if c.get("role") not in (role,"entrambi"):continue
            entry=dict(c)
            if c.get("amount") and c.get("field") in ("constitutionAge","runtsAge"):
                ref=c.get("referenceDate") if c.get("anchor")=="scadenza" else today.isoformat() if c.get("anchor")=="presentazione" else None
                entry["calculation"],entry["eligibleFrom"]=age_result(smart.PROFILE["runts" if c["field"]=="runtsAge" else "constitution"],c["amount"],c["unit"],ref)
                entry["referenceDate"]=ref
                if entry["calculation"]=="possibile requisito ostativo":roles[role]["status"]="OSTACOLO DOCUMENTATO SU PROFILO DICHIARATO"
            roles[role]["conditions"].append(entry)
    return dict(version="16.3",profileSource=smart.PROFILE["source"],roles=roles,candidates=candidates[:40],statutoryThemes=themes,unknown=smart.PROFILE["unknown"],complete=False)
def apply(data,ledger):
    for x in data:x["legalReview"]=assess(x,ledger.get(str(x["id"]),{}))
    return dict(legalAssessed=len(data),legalWithCandidates=sum(bool(x["legalReview"]["candidates"]) for x in data),legalWithThemes=sum(bool(x["legalReview"]["statutoryThemes"]) for x in data),legalRoleObstacles=sum(any(v["status"].startswith("OSTACOLO") for v in x["legalReview"]["roles"].values()) for x in data),legalComplete=0)
