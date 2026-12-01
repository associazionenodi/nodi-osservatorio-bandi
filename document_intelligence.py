"""Document Intelligence: bounded public-source review, page-level evidence, no legal certification."""
import re, json, time, hashlib, datetime, urllib.parse
from io import BytesIO
from pathlib import Path
import pdfplumber
import pytesseract
from bs4 import BeautifulSoup
import update_bandi as core
ROOT=Path(__file__).resolve().parent
LIMIT=60
def pdf_pages(raw, budget=8):
    result=[]
    with pdfplumber.open(BytesIO(raw)) as pdf:
        total=len(pdf.pages)
        for i,p in enumerate(pdf.pages[:LIMIT],1):
            text=p.extract_text() or ""
            method="testo"
            if len(text.strip())<70 and budget>0:
                budget-=1
                try:
                    text=pytesseract.image_to_string(p.to_image(resolution=150).original,lang="ita+eng",timeout=15)
                    method="OCR"
                except Exception: method="OCR non riuscito"
            tables=[]
            if method=="testo":
                try:
                    for table in p.extract_tables()[:8]:
                        tables.extend(" | ".join(str(c or "").replace("\n"," ") for c in row) for row in table)
                except Exception: pass
            result.append(dict(page=i,text=text+"\n"+"\n".join(tables),method=method,tables=len(tables)))
    return result,total
def procedure_evidence(t):
    patterns=[
        ("A sportello valutativo",r"(?:procedura|modalità|valutazione)\s+(?:valutativa\s+a sportello|a sportello valutativ[ao])"),
        ("Click day",r"\bclick[\s-]*day\b"),
        ("A sportello",r"(?:procedura|modalità|istruttoria|valutazione)\s+(?:a sportello|in ordine cronologico)|\b(?:bando|avviso) a sportello\b"),
        ("A graduatoria",r"(?:procedura|modalità|selezione|valutazione)\s+(?:comparativa|a graduatoria)|(?:formazione|redazione|approvazione)\s+(?:di |della |di una )?graduatoria"),
        ("A invito",r"(?:procedura|modalità|selezione|bando)\s+(?:su invito|a invito|ad invito)")
    ]
    found=[]
    for label,pat in patterns:
        for m in re.finditer(pat,t,re.I):
            prefix=t[max(0,m.start()-45):m.start()]
            if re.search(r"(?:non|esclus[ao]|anziché)\s+(?:una?\s+)?$",prefix,re.I): continue
            found.append(dict(field="procedure",value=label,quote=t[max(0,m.start()-25):m.end()+65]))
    if any(v["value"]=="A sportello valutativo" for v in found):
        found=[v for v in found if v["value"]!="A sportello"]
    return found

def extract(page):
    t=" ".join(page["text"].split())
    # Tables may separate labels and values by vertical bars.
    t=t.replace(" | "," ")
    out=procedure_evidence(t)
    for field,v in core.finance_evidence(t).items():
        if v.get("value"): out.append(dict(field=field,value=v["value"],quote=v["evidence"]))
        elif v.get("conflict"): out.append(dict(field=field,conflict=True))
    for field,pattern in {
      "min":r"(?:contributo minimo|minimo per progetto)\s*(?:di|pari a|:)?\s*(?:€\s*[\d.,]+|[\d.,]+\s*euro)",
      "budget":r"(?:dotazione finanziaria(?: complessiva| disponibile)?|dotazione complessiva|risorse complessive|ammontare complessivo|stanziamento complessivo)\s*(?:di|pari a|:|è di|ammonta a|ammontano a)?\s*(?:€\s*[\d.,]+(?:\s*(?:milioni|mila))?|[\d.,]+(?:\s*(?:milioni|mila))?\s*euro)",
      "costs":r"\b(?:spese ammissibili|costi ammissibili|spese eleggibili|eligible costs)\b",
      "excludedCosts":r"\b(?:spese non ammissibili|costi non ammissibili|ineligible costs)\b",
      "requirements":r"\b(?:soggetti ammissibili|beneficiari|requisiti di partecipazione|RUNTS|eligibility criteria)\b",
      "territory":r"\b(?:ambito territoriale|territori ammissibili|sede operativa|territorialità)\b",
      "duration":r"\b(?:durata del progetto|durata delle attività)\b",
      "objective":r"\b(?:finalità del bando|obiettivi del bando|finalità dell.avviso)\b",
      "deadline":r"\b(?:scadenza|termine per la presentazione)\b",
      "payment":r"\b(?:modalità di erogazione|rendicontazione|anticipo|saldo)\b",
      "opening":r"\b(?:apertura (?:delle )?domande|apertura (?:dello )?sportello|a partire dal|domande (?:possono essere|potranno essere) presentate dal)\b",
      "advance":r"\b(?:anticipazione|anticipo|acconto)\b",
      "guarantee":r"\b(?:fideiussione|fidejussione|garanzia fideiussoria|polizza fideiussoria)\b",
      "partnership":r"\b(?:partenariato|partner obbligatori|soggetto capofila|rete di partner)\b",
      "exhaustion":r"\b(?:esaurimento (?:delle )?risorse|esaurimento (?:dei )?fondi)\b"
    }.items():
        m=re.search(pattern,t,re.I)
        if not m: continue
        quote=m.group(0) if field in ("min","budget") else t[m.start():m.end()+260]
        out.append(dict(field=field,value=quote[:300],quote=quote[:300]))
    return out
def fetch_bytes(url):
    # Reuse the crawler's robots policy, but retrieve PDF bytes instead of flattened text.
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or not p.hostname: raise ValueError("URL non HTTPS")
    origin=p.scheme+"://"+p.netloc
    if origin not in core.robots:
        r=core.S.get(origin+"/robots.txt",timeout=10)
        rp=urllib.robotparser.RobotFileParser()
        if r.status_code==404: rp.parse([])
        elif r.ok: rp.parse(r.text.splitlines())
        else: raise ValueError("robots.txt non disponibile")
        core.robots[origin]=rp
    if not core.robots[origin].can_fetch(core.UA,url): raise ValueError("robots.txt vieta accesso")
    time.sleep(.5)
    with core.S.get(url,timeout=(8,15),stream=True) as r:
        r.raise_for_status()
        data=bytearray()
        for c in r.iter_content(65536):
            data.extend(c)
            if len(data)>20_000_000: raise ValueError("limite 20 MB")
        return bytes(data),r.url,r.headers.get("Content-Type","")
def specific(u):
    p=urllib.parse.urlsplit(u)
    return p.scheme=="https" and bool(p.hostname) and p.path.strip("/") not in ("","home/bandi-attivi","bandi","screen/home")
def links(raw,url):
    soup=BeautifulSoup(raw,"html.parser")
    body=soup.select_one("article") or soup.select_one("main") or soup.body
    if not body: return "",[]
    for n in body.select("nav,footer,script,style"): n.decompose()
    docs=[]
    for a in body.select("a[href]"):
        u=urllib.parse.urljoin(url,a["href"])
        if not specific(u) or u in docs: continue
        label=u+" "+a.get_text(" ",strip=True)
        if urllib.parse.urlsplit(u).path.lower().endswith(".pdf") and re.search(r"bando|avviso|regolamento|proroga|decreto|call|guideline|allegato|notice",label,re.I):
            docs.append(u)
    docs.sort(key=lambda u:0 if re.search(r"bando|avviso|call",u,re.I) else 1)
    return " ".join(body.stripped_strings),docs[:4]
def review(item,cache,deadline):
    evidence=[]; records=[]; attempted=set()
    # Do not treat portal indexes as the actual call.
    queue=[(u,"riferimento ufficiale riportato" if k=="official" else "segnalazione") for k in ("official","url") if (u:=item.get(k)) and specific(u)]
    queue += [(u,"allegato già censito") for u in item.get("documents",[]) if specific(u)]
    while queue and len(attempted)<6 and time.monotonic()<deadline:
        url,role=queue.pop(0)
        if url in attempted: continue
        attempted.add(url)
        try:
            if url not in cache:
                raw,final,kind=fetch_bytes(url)
                digest=hashlib.sha256(raw).hexdigest()
                if raw.startswith(b"%PDF") or "pdf" in kind.lower():
                    pages,total=pdf_pages(raw)
                    cache[url]=(final,digest,pages,total,[])
                elif "html" in kind.lower():
                    text,docs=links(raw,final)
                    cache[url]=(final,digest,[dict(page=None,text=text,method="HTML",tables=0)],1,docs)
                else: raise ValueError("formato non supportato")
            final,digest,pages,total,docs=cache[url]
            queue.extend((u,"allegato collegato") for u in docs)
            records.append(dict(url=final,role=role,sha256=digest,pagesRead=len(pages),pagesTotal=total,ocrPages=sum(p["method"]=="OCR" for p in pages),tableRows=sum(p["tables"] for p in pages),status="letto" if any(p["text"].strip() for p in pages) else "testo assente"))
            for p in pages:
                for e in extract(p):
                    evidence.append(dict(e,url=final,page=p["page"],method=p["method"],role=role))
        except Exception as e:
            records.append(dict(url=url,role=role,status="errore: "+type(e).__name__))
    fields={}
    for key in ("max","grant","co","min","budget","costs","excludedCosts","requirements","territory","duration","objective","deadline","payment","procedure","opening","advance","guarantee","partnership","exhaustion"):
        matches=[e for e in evidence if e["field"]==key]
        # Multiple values are not silently resolved; prefer no numeric value to a wrong one.
        if key in ("max","grant","co","min","budget","procedure"):
            vals={e.get("value") for e in matches if e.get("value")}
            conflict=any(e.get("conflict") for e in matches) or len(vals)>1
            fields[key]={"conflict":True,"references":matches[:6]} if conflict else {"value":next(iter(vals)),"references":matches[:6]} if vals else {}
        elif matches: fields[key]={"references":matches[:4]}
    return dict(checked=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),status="riesame tentato" if attempted else "nessun riferimento specifico",documents=records,fields=fields,partial=bool(queue),validation="estrazione automatica da verificare")
def run():
    data=json.loads((ROOT/"bandi.json").read_text())
    cache={}; end=time.monotonic()+1200
    # Oldest unreviewed first, then least recently reviewed; no record silently omitted.
    order=sorted(data,key=lambda x:(x.get("documentReview",{}).get("checked",""), not bool(x.get("date"))))
    reviewed=0
    for x in order:
        if time.monotonic()>=end: break
        fresh=review(x,cache,end)
        old=x.get("documentReview",{})
        if old.get("fields") and not any(d.get("status")=="letto" for d in fresh["documents"]):
            fresh["fields"]=old["fields"]
            fresh["status"]+="; riscontri precedenti conservati"
        x["documentReview"]=fresh
        reviewed+=1
        print("Review",x["id"],x["documentReview"]["status"],flush=True)
    stats=dict(checked=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),total=len(data),reviewedThisRun=reviewed,everReviewed=sum("documentReview" in x for x in data),fields={k:sum(bool(x.get("documentReview",{}).get("fields",{}).get(k,{}).get("value")) for x in data) for k in ("max","grant","co","min","budget")},readable=sum(any(d.get("status")=="letto" for d in x.get("documentReview",{}).get("documents",[])) for x in data))
    (ROOT/"bandi.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"document-status.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(stats,ensure_ascii=False))
if __name__=="__main__": run()
