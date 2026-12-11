"""Historical observations never substitute for current grant conditions."""
import statistics
from collections import Counter
RESOLVED={"Revisione registrata","Esplicitamente non previsto","Non applicabile","Definito caso per caso","Non pubblicato"}
ABSENCE={"Esplicitamente non previsto","Non applicabile","Definito caso per caso","Non pubblicato"}
def summarize(rows,form=None):
    seen=set();valid=[]
    for r in rows:
        key=(r.get("beneficiary"),r.get("project"),r.get("year"))
        if key in seen or not r.get("source","").startswith("https://") or not r.get("page") or (form and r.get("legalForm")!=form):continue
        if not isinstance(r.get("approved"),(int,float)) or r["approved"]<=0:continue
        seen.add(key);valid.append(r)
    a=[r["approved"] for r in valid]
    return dict(count=len(a),minimum=min(a) if a else None,maximum=max(a) if a else None,mean=statistics.mean(a) if a else None,median=statistics.median(a) if a else None,observations=valid,representative=False,metric="Contributi deliberati; non massimali ufficiali",directCount=sum(r.get("evidenceStatus")=="direct" for r in valid))
def apply(data,ledger):
    counts=Counter();catalog=[x for x in data if x.get("archiveQuality",{}).get("duplicateOf") is None and x.get("archiveQuality",{}).get("kind")!="indice generico"]
    for x in data:
        f=x.get("fascicolo",{}).get("fields",{});h=ledger.get(str(x["id"]),{})
        for k,r in h.get("missing",{}).items():
            if k not in f or f[k].get("value") or f[k].get("status")=="Discordante":continue
            state=r.get("status")
            # An absence determination requires explicit, independently reviewed evidence; absence of extraction never qualifies.
            if state in ABSENCE and r.get("reviewed") and r.get("quote") and r.get("source","").startswith("https://") and r.get("evidenceStatus")=="direct":
                f[k]["status"]=state
                f[k]["references"].insert(0,dict(quote=r["quote"],url=r["source"],checked=r["reviewed"],status=state))
                f[k]["references"]=f[k]["references"][:5]
            f[k]["missingAssessment"]=r
        if h:
            x["historicalFunding"]=dict(issuer=h.get("issuer"),reportIndex=h.get("reportIndex"),projectIndex=h.get("projectIndex"),aggregateEvidence=h.get("aggregateEvidence",[]),statistics=summarize(h.get("observations",[]),"APS"),questions=h.get("questions",[]),contactPage=h.get("contactPage"),missing=h.get("missing",{}))
        x.get("fascicolo",{})["statusCounts"]=dict(Counter(v["status"] for v in f.values()))
    for x in catalog:
        counts.update(v["status"] for v in x.get("fascicolo",{}).get("fields",{}).values())
    n=sum(counts.values());na=counts["Non applicabile"];resolved=sum(counts[k] for k in RESOLVED);app=n-na
    return dict(uniqueRecords=len(catalog),fields=n,statuses=dict(counts),documentedResponsePercent=round(100*resolved/n,2) if n else None,applicableResolvedPercent=round(100*(resolved-na)/app,2) if app else None,historyRecords=sum(bool(x.get("historicalFunding",{}).get("statistics",{}).get("count")) for x in catalog),note="Revisioni registrate non equivalgono a validazione indipendente; storico e stime esclusi dalla copertura ufficiale.")

def discover_reports(ledger,fetch,deadline,max_reports=12):
    """Bounded separate report inventory, not automatic verified awards."""
    import time,hashlib,urllib.parse
    from bs4 import BeautifulSoup
    result={}
    # Fair allocation: each issuer gets an opportunity before the next round.
    per_issuer=max(1,max_reports//max(1,len(ledger)))
    for id_,h in ledger.items():
        urls=list(h.get("reportUrls",[]))
        index=h.get("reportIndex")
        if index and time.monotonic()<deadline:
            try:
                raw,final,mime=fetch(index)
                origin=urllib.parse.urlsplit(final).hostname
                soup=BeautifulSoup(raw,"html.parser")
                for a in soup.select("a[href]"):
                    u=urllib.parse.urljoin(final,a["href"])
                    p=urllib.parse.urlsplit(u)
                    if p.scheme=="https" and p.hostname==origin and p.path.lower().endswith(".pdf") and any(w in u.lower() for w in ("bilanc","report")):urls.append(u)
            except Exception:pass
        inventory=[]
        for u in list(dict.fromkeys(urls))[:per_issuer]:
            if time.monotonic()>=deadline:break
            row=dict(url=u,status="da acquisire")
            try:
                raw,final,mime=fetch(u)
                if not raw.startswith(b"%PDF-"):raise ValueError("non PDF")
                row.update(status="acquisito; contenuto da analizzare",sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),finalUrl=final)
            except Exception as e:row.update(status="non accessibile",error=type(e).__name__)
            inventory.append(row)
        result[id_]=inventory
    return result

def scenarios(cost,rate):
    """User-defined assumptions only; no inferred approval probability or cap."""
    if cost<0 or not 0<=rate<=100:raise ValueError("scenario non valido")
    return dict(cost=cost,requested=round(cost*rate/100,2),otherResources=round(cost*(100-rate)/100,2),status="ipotesi non ufficiale")
