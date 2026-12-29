"""Conservative contextual extraction and independent reference-sample evaluation."""
import re, json, datetime, unicodedata
from collections import Counter
import semantic_intelligence as sem
from traceability import FIELDS
def normalize(v):
    return " ".join(unicodedata.normalize("NFKC",str(v)).casefold().split())
def contextual(text,article=""):
    out=[]
    # Enumerated lump sums are alternatives, not total allocation or cost limits.
    for m in re.finditer(r"(?:pre-defined lump sums grants|predefined lump sum grants|importi forfettari (?:prestabiliti|predefiniti))[^.;]{0,180}",text,re.I):
        values=[sem.normal_money(x.group()) for x in re.finditer(r"(?:EUR|€)\s*\d+(?:[., ]\d{3})*",m.group(),re.I)]
        # Normalizer expects no internal grouping spaces.
        values=[sem.normal_money(re.sub(r"(?<=\d) (?=\d{3}\b)","",x.group())) for x in re.finditer(r"(?:EUR|€)\s*\d+(?:[., ]\d{3})*",m.group(),re.I)]
        values=list(dict.fromkeys(v for v in values if v))
        if len(values)>=2:
            values.sort(key=lambda v:float(v.replace("€","").replace(".","").replace(",",".").strip()))
            for k,v in (("min",values[0]),("max",values[-1])):
                out.append(dict(field=k,value=v,quote=m.group(),article=article,alternatives=values,method="classificazione contestuale"))
    for m in re.finditer(r"(?:applicant/coordinator organisations must have been legally established at least (\d+) years|(?:richiedent[ei]|coordinator[ei]).{0,70}costituit[ioe].{0,30}almeno (\d+) anni)",text,re.I):
        out.append(dict(field="constitutionAge",value=(m.group(1) or m.group(2))+" anni per il coordinatore",quote=m.group(),article=article,method="classificazione contestuale"))
    return out
def evaluate(data,reference):
    counts=Counter();details=[]
    by_id={str(item["id"]):item for item in data}
    for id_,expected in reference.items():
        item=by_id.get(str(id_),{"id":id_})
        for k,r in expected.items():
            f=item.get("documentReview",{}).get("fields",{}).get(k,{})
            value=f.get("value")
            # No manual ledger, carried-forward values, or conflict adjudication in scoring.
            status="missing"
            if f.get("conflict"):status="conflict"
            elif value is not None and not f.get("carriedForward"):
                status="match" if normalize(value)==normalize(r["value"]) else "different"
            counts[status]+=1
            details.append(dict(id=item["id"],field=k,expected=r["value"],automatic=value,status=status,referenceStatus=r.get("referenceStatus","legacy")))
    n=sum(counts.values());pred=counts["match"]+counts["different"]
    return dict(sampleRecords=len(reference),fields=n,counts=dict(counts),exactMatchCoverage=round(100*counts["match"]/n,2) if n else None,precisionOnComparablePredictions=round(100*counts["match"]/pred,2) if pred else None,method="Corrispondenza esatta normalizzata; estrazione fresca prima di conservazione e revisioni; fonti e ambiti da auditare; non stima generalizzabile",details=details)
def queue(data):
    out=[]
    for x in data:
        if x.get("archiveQuality",{}).get("duplicateOf") is not None or x.get("archiveQuality",{}).get("kind")=="indice generico":continue
        f=x.get("fascicolo",{}).get("fields",{})
        gaps=[k for k in FIELDS if f.get(k,{}).get("status") not in ("Revisione registrata","Non applicabile","Esplicitamente non previsto","Non pubblicato","Definito caso per caso")]
        targets=x.get("completeness",{}).get("priorities",[])
        gaps=list(dict.fromkeys(targets+gaps))
        if not gaps:continue
        state=x.get("dataQuality",{}).get("status")
        priority=(0 if state=="Aperto" else 1 if state=="In apertura" else 3 if state=="Scaduto" else 2,0 if x.get("priority")=="Alta" else 1,0 if not x.get("official") else 1)
        out.append(dict(id=x["id"],title=x["title"],official=x.get("official"),url=x.get("url"),issuerCandidate=x.get("issuerCandidate"),status=state,priority=list(priority),missing=gaps,queries=[x["title"]+" "+FIELDS[k][1]+" fonte ufficiale" for k in gaps[:8]]))
    return sorted(out,key=lambda r:(r["priority"],-len(r["missing"]),r["title"]))

def compare_baseline(current,baseline):
    old={(str(r["id"]),r["field"]):r for r in baseline["details"]}
    paired=[(old[(str(r["id"]),r["field"])],r) for r in current["details"] if (str(r["id"]),r["field"]) in old and old[(str(r["id"]),r["field"])]["expected"]==r["expected"]]
    result={}
    for name,pairs in (("all",paired),("legacy10",[p for p in paired if p[0]["baselineMethod"]=="benchmark 16.0"]),("directNew",[p for p in paired if p[1].get("referenceStatus")=="direct"]),("indexedOnly",[p for p in paired if p[1].get("referenceStatus")=="indexed-only"])):
        n=len(pairs);before=sum(a["status"]=="match" for a,b in pairs);after=sum(b["status"]=="match" for a,b in pairs)
        result[name]=dict(fields=n,beforeMatches=before,afterMatches=after,beforePercent=round(100*before/n,2) if n else None,afterPercent=round(100*after/n,2) if n else None)
    return dict(groups=result,note="Baseline campione esteso da indice 16.0; provenienza non integralmente verificabile. Estratti indicizzati e riscontri diretti separati. Campione legacy da rivalidare; corrispondenza non equivale ad accuratezza generale.")
