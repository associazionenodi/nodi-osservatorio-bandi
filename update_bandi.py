"""Scansione prudente delle fonti pubbliche: nessuna data o ammissibilità inventata."""
import json,re,time,hashlib,datetime,urllib.parse,urllib.robotparser
from pathlib import Path
from pypdf import PdfReader
from io import BytesIO
import requests
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parent
UA="NODI-Osservatorio/1.0 (public grant monitoring)"
S=requests.Session()
S.headers["User-Agent"]=UA
robots={}
def canonical(u):
    p=urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit(("https",p.netloc.lower().removeprefix("www."),p.path.rstrip("/"),"",""))
def fetch(u, pdf=False):
    p=urllib.parse.urlsplit(u)
    if p.scheme!="https" or not p.hostname: raise ValueError("URL non HTTPS")
    origin=p.scheme+"://"+p.netloc
    if origin not in robots:
        r=S.get(origin+"/robots.txt",timeout=12)
        rp=urllib.robotparser.RobotFileParser()
        if r.status_code==404: rp.parse([])
        elif r.ok: rp.parse(r.text.splitlines())
        else: raise ValueError("robots.txt non disponibile")
        robots[origin]=rp
    if not robots[origin].can_fetch(UA,u): raise ValueError("robots.txt vieta accesso")
    time.sleep(1)
    with S.get(u,timeout=18,stream=True) as r:
        r.raise_for_status()
        kind=r.headers.get("Content-Type","").lower()
        buf=bytearray()
        for chunk in r.iter_content(65536):
            buf.extend(chunk)
            if len(buf)>8_000_000: raise ValueError("documento troppo grande")
        if pdf or "pdf" in kind:
            reader=PdfReader(BytesIO(buf))
            return "\n".join(p.extract_text() or "" for p in reader.pages[:25])
        if "html" not in kind: raise ValueError("non HTML")
        return BeautifulSoup(bytes(buf),"html.parser")
KEY=re.compile(r"\b(band[oi]|avvis[oi]|call for proposals|call for ideas|finanziament[oi]|contribut[oi])\b",re.I)
ONGOING=re.compile(r"\b(?:present(?:a|are|azione|azione di) (?:il tuo |un |una |di )?(?:progett[oi]|proposte progettuali)|richiest[ae] (?:di )?contribut[oi]|richied(?:i|ere) un contributo|proposte progettuali|iniziative in cofinanziamento|erogazioni liberali|submit (?:a |your )?project|apply for funding)\b",re.I)
BAD=re.compile(r"\b(esiti|graduatori[ae]|rettifica|rendicontazione|aggiudicazione|appalto|concors[oi]|privacy|newsletter)\b",re.I)
MONTHS="gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
def deadline(t):
    # Only explicit deadline labels; ambiguous multiple dates remain unclassified.
    found=set()
    for m in re.finditer(r"(?:scadenza|termine per (?:la )?presentazione|entro il)\s*[:–-]?\s*(?:del |il )?(\d{1,2})[ /.-]+("+ "|".join(MONTHS)+r"|\d{1,2})[ /.-]+(\d{4})",t,re.I):
        try:
            d,mo,y=m.groups(); month=int(mo) if mo.isdigit() else MONTHS.index(mo.lower())+1
            found.add(datetime.date(int(y),month,int(d)).isoformat())
        except ValueError: pass
    return next(iter(found)) if len(found)==1 else ""
def candidates(soup,url):
    host=urllib.parse.urlsplit(url).hostname.removeprefix("www.")
    seen=set()
    for a in soup.select("main a[href], article a[href], .entry-content a[href], h2 a[href], h3 a[href]"):
        title=" ".join(a.stripped_strings)
        u=urllib.parse.urljoin(url,a["href"]); p=urllib.parse.urlsplit(u)
        if p.scheme!="https" or not p.hostname or p.hostname.removeprefix("www.")!=host or p.query or p.fragment: continue
        if canonical(u)==canonical(url) or canonical(u) in seen or len(title)<18 or len(title)>220 or not (KEY.search(title) or ONGOING.search(title)) or BAD.search(title): continue
        if re.search(r"\.(docx?|xlsx?|zip)$",p.path,re.I): continue
        seen.add(canonical(u))
        yield title,u
def evidence(t, pattern):
    m=re.search(pattern,t,re.I)
    if not m: return ""
    return " ".join(t[max(0,m.start()-35):m.end()+130].split())[:220]
def anniversary(date, years):
    try: return date.replace(year=date.year+years)
    except ValueError: return date.replace(year=date.year+years,day=28)
def age_review(t, reference):
    # The reference date is a candidate, not necessarily the legally required date.
    if not reference: return ""
    m=re.search(r"(?:iscritt[ioe]\s+(?:al|nel)\s+RUNTS|costituit[ioe])\s+da\s+almeno\s+([1-9])\s+ann[io]",t,re.I)
    if not m: return ""
    base=datetime.date(2025,9,8) if "RUNTS" in m.group(0).upper() else datetime.date(2025,5,2)
    eligible=anniversary(base,int(m.group(1)))
    return ("Soglia di anzianità rilevata: "+eligible.isoformat()+". Alla data candidata "+reference+
            (" la soglia non è raggiunta." if datetime.date.fromisoformat(reference)<eligible else " la soglia è raggiunta.")+
            " Verificare data di riferimento e ruolo nell'avviso; non è un esito di ammissibilità.")
def finance_evidence(t):
    # Extract only explicit labelled values; keep excerpts, not certified amounts.
    t=" ".join(t.split())
    money=r"(?:€\s*([\d][\d.,]*(?:\s*(?:milioni|mila))?)|([\d][\d.,]*(?:\s*(?:milioni|mila))?)\s*(?:euro|€))"
    patterns={
        "max":r"(?:contributo massimo(?: concedibile| erogabile| richiedibile)?|massimale per progetto|massimo per progetto|contributo fino a|contributo[^.;]{0,40}fino ad? un massimo)\s*(?:è|di|pari a|:|\s)*"+money,
        "grant":r"(?:fondo perduto|intensità di aiuto|(?:contributo|sovvenzione)\s+(?:copre(?: il)?|pari al|è pari al|fino al))\s*(?:pari al|del|fino al|:)?\s*(\d{1,3}(?:[.,]\d+)?)\s*%",
        "co":r"cofinanziamento\s*(?:minimo|obbligatorio|richiesto)?\s*(?:pari al|del|di almeno|:)?\s*(\d{1,3}(?:[.,]\d+)?)\s*%"
    }
    out={}
    for key,pattern in patterns.items():
        matches=list(re.finditer(pattern,t,re.I))
        values={}
        for m in matches:
            if key=="max":
                value="€ "+(m.group(1) or m.group(2)).strip().rstrip(".,")
            else:
                if float(m.group(1).replace(",","."))>100: continue
                value=m.group(1)+"%"
            values[value]=m.group(0)
        if len(values)==1:
            val,quote=next(iter(values.items()))
            out[key]={"value":val,"evidence":quote[:180]}
        elif len(values)>1:
            out[key]={"conflict":True}
    return out

def assess(t):
    rules=[("Cultura",r"\b(cultura|culturali|cinema|arte|patrimonio)\b","d, g"),
           ("Giovani",r"\b(giovani|giovanili|adolescenti)\b","g, i"),
           ("Formazione",r"\b(formazione|educazione|competenze)\b","b, i"),
           ("Inclusione",r"\b(inclusione|disabilità|fragilità)\b","a, o"),
           ("Ambiente",r"\b(ambiente|ambientale|sostenibilità)\b","c"),
           ("Lavoro",r"\b(inserimento lavorativo|occupazione)\b","q"),
           ("Sport",r"\b(sport|sportive|sportivi)\b","m"),
           ("Turismo",r"\b(turismo|turistico)\b","h"),
           ("Ricerca",r"\b(ricerca scientifica)\b","f"),
           ("Diritti",r"\b(legalità|pari opportunità|diritti umani)\b","n, o"),
           ("Rigenerazione",r"\b(beni confiscati|rigenerazione)\b","p"),
           ("Cooperazione",r"\b(cooperazione allo sviluppo)\b","l")]
    matches=[(c,a) for c,p,a in rules if re.search(p,t,re.I)]
    return dict(category=matches[0][0] if matches else "Da classificare",
                statuto="; ".join(a for c,a in matches) or "Da verificare",
                priority="Media" if matches else "Bassa",
                eligibilityEvidence=evidence(t,r"\b(RUNTS|APS|enti del terzo settore|beneficiari|soggetti ammissibili)\b"),
                ageEvidence=evidence(t,r"(?:costituit[ioe]|iscritt[ioe])[^.;]{0,80}(?:ann[io]|mes[ei])"),
                fundingEvidence=evidence(t,r"(?:dotazione|contributo massimo|cofinanziamento|massimale)"),
                objectiveEvidence=evidence(t,r"(?:finalità|obiettiv[oi]|attività ammissibili)"),
                costEvidence=evidence(t,r"(?:spese ammissibili|costi ammissibili|spese eleggibili|eligible costs)"),
                financeEvidence=finance_evidence(t))
def inspect(url):
    page=fetch(url,pdf=urllib.parse.urlsplit(url).path.lower().endswith(".pdf"))
    if isinstance(page,str): return page, [url]
    body=page.select_one("article") or page.select_one("main") or page.body
    if not body: return "",[]
    for node in body.select("nav,footer,script,style"): node.decompose()
    t=" ".join(body.stripped_strings)
    docs=[]
    for a in body.select("a[href]"):
        u=urllib.parse.urljoin(url,a["href"])
        if urllib.parse.urlsplit(u).hostname!=urllib.parse.urlsplit(url).hostname: continue
        if not urllib.parse.urlsplit(u).path.lower().endswith(".pdf"): continue
        if not re.search(r"avviso|bando|regolamento|proroga|decreto",u+" "+a.get_text(" "),re.I): continue
        if u in docs: continue
        try:
            t+="\n"+fetch(u,pdf=True)
            docs.append(u)
        except Exception: pass
        if len(docs)>=2: break
    return t,docs
def run():
    data=json.loads((ROOT/"bandi.json").read_text())
    sources=json.loads((ROOT/"sources.json").read_text())
    checked=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    source_map=json.loads((ROOT/"official-sources.json").read_text())
    for x in data:
        if str(x["id"]) in source_map and not x.get("official"):x["official"]=source_map[str(x["id"])]
    known={canonical(x[k]):x for x in data for k in ("official","url") if x.get(k)}
    titles={re.sub(r"\W+"," ",x["title"].lower()).strip() for x in data}
    logs=[]
    cutoff=time.monotonic()+1800
    for src in sources:
        if time.monotonic()>cutoff:
            logs.append(dict(name=src["name"],status="rinviata: limite temporale",found=0,errors=0))
            continue
        log={"name":src["name"],"status":"non verificata","found":0,"errors":0}
        try:
            soup=None
            links=[]
            successful=0
            for seed in src.get("pages",[src["url"]]):
                try:
                    page=fetch(seed)
                    successful+=1
                    if not isinstance(page,str):
                        links.extend(candidates(page,seed))
                        if seed in src.get("applicationPages",[]):
                            links.insert(0,(src["name"]+" – Presentazione progetti e richieste di contributo",seed))
                except Exception: log["errors"]+=1
            if not successful:raise ValueError("nessun seed accessibile")
            log["seedsReached"]=successful
            log["seedsTotal"]=len(src.get("pages",[src["url"]]))
            links=list(dict((canonical(u),(t,u)) for t,u in links).values())[:16]
            log["status"]="nessun candidato nel campione" if not links else "campione esaminato"
            log["candidates"]=len(links)
            for title,url in links:
                if time.monotonic()>cutoff:
                    log["status"]="campione parziale: limite temporale"
                    break
                try:
                    existing=known.get(canonical(url))
                    norm=re.sub(r"\W+"," ",title.lower()).strip()
                    if norm in titles and not existing: continue
                    txt,docs=inspect(url)
                    if len(txt)<150: continue
                    d=deadline(txt)
                    if existing:
                        if d and d!=(existing.get("date") or existing.get("candidateDate")):
                            existing["dateReview"]="Possibile variazione: "+d+" — verificare avviso"
                        existing["lastScan"]=checked
                        existing["documents"]=docs
                        existing["documentEvidence"]=assess(txt)
                        existing["ageReview"]=age_review(txt,d)
                        log["rechecked"]=log.get("rechecked",0)+1
                        continue
                    ongoing=bool(ONGOING.search(title) and (ONGOING.search(txt) or url in src.get("applicationPages",[])))
                    if not d and not ongoing: continue
                    # These are leads, not verified open grants. Do not copy article text.
                    item=dict(id="auto-"+hashlib.sha256(canonical(url).encode()).hexdigest()[:20],title=title,source=src["name"],funder=src["name"],date="",candidateDate=d,category="Da classificare",priority="Media",description="Segnalazione automatica di una possibile opportunità. "+("Data rilevata: "+d+". " if d else "Modalità di presentazione da verificare. ")+"Finalità, attività e destinatari richiedono lettura della fonte originale.",note="Non classificato come aperto: data, eventuali proroghe, requisiti RUNTS e anzianità da verificare manualmente.",funding="Non verificato",idea="Da valutare dopo verifica dell'avviso",statuto="Da verificare",amm="Da verificare",official="",url=url,sourceStatus="Pagina individuata; natura dell'avviso da verificare",acquisition=src["name"]+" (scansione)",verified=checked+" · pagina consultata, contenuto non validato",report="Segnalazione automatica",page=0)
                    info=assess(txt)
                    item.update(category=info["category"],statuto=info["statuto"],priority=info["priority"],documentEvidence=info,documents=docs,lastScan=checked,ageReview=age_review(txt,d))
                    item["opportunityKind"]="Richiesta di contributo / proposta progettuale" if ongoing else "Avviso candidato"
                    data.append(item);known[canonical(url)]=item;titles.add(norm);log["found"]+=1
                except Exception: log["errors"]+=1
        except Exception as e: log["status"]="accesso non riuscito: "+type(e).__name__
        logs.append(log)
    (ROOT/"bandi.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"source-status.json").write_text(json.dumps(dict(checked=checked,sources=logs),ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(logs,ensure_ascii=False))
if __name__=="__main__": run()
