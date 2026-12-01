"""Scansione prudente delle fonti pubbliche: nessuna data o ammissibilità inventata."""
import json,re,time,hashlib,datetime,urllib.parse,urllib.robotparser
from pathlib import Path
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
def fetch(u):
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
    r=S.get(u,timeout=18)
    r.raise_for_status()
    if "html" not in r.headers.get("Content-Type","").lower(): raise ValueError("non HTML")
    return BeautifulSoup(r.text,"html.parser")
KEY=re.compile(r"\b(band[oi]|avvis[oi]|call for proposals|call for ideas|finanziament[oi]|contribut[oi])\b",re.I)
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
    for a in soup.select("main a[href], article a[href], .entry-content a[href]"):
        title=" ".join(a.stripped_strings)
        u=urllib.parse.urljoin(url,a["href"]); p=urllib.parse.urlsplit(u)
        if p.scheme!="https" or not p.hostname or p.hostname.removeprefix("www.")!=host or p.query or p.fragment: continue
        if canonical(u)==canonical(url) or canonical(u) in seen or len(title)<18 or len(title)>220 or not KEY.search(title) or BAD.search(title): continue
        if re.search(r"\.(pdf|docx?|xlsx?|zip)$",p.path,re.I): continue
        seen.add(canonical(u))
        yield title,u
def run():
    data=json.loads((ROOT/"bandi.json").read_text())
    sources=json.loads((ROOT/"sources.json").read_text())
    checked=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    known={canonical(x[k]):x for x in data for k in ("official","url") if x.get(k)}
    titles={re.sub(r"\W+"," ",x["title"].lower()).strip() for x in data}
    logs=[]
    for src in sources:
        log={"name":src["name"],"status":"non verificata","found":0,"errors":0}
        try:
            soup=fetch(src["url"])
            links=list(candidates(soup,src["url"]))[:8]
            log["status"]="nessun candidato nel campione" if not links else "campione esaminato"
            for title,url in links:
                try:
                    if canonical(url) in known: continue
                    norm=re.sub(r"\W+"," ",title.lower()).strip()
                    if norm in titles: continue
                    page=fetch(url)
                    body=page.select_one("article") or page.select_one("main")
                    if not body: continue
                    txt=" ".join(body.stripped_strings)
                    if len(txt)<150: continue
                    d=deadline(txt)
                    if not d: continue
                    # These are leads, not verified open grants. Do not copy article text.
                    item=dict(id="auto-"+hashlib.sha256(canonical(url).encode()).hexdigest()[:20],title=title,source=src["name"],funder=src["name"],date="",candidateDate=d,category="Da classificare",priority="Media",description="Segnalazione automatica di un possibile avviso. Data rilevata: "+d+". Finalità, attività e destinatari richiedono lettura dell'avviso originale.",note="Non classificato come aperto: data, eventuali proroghe, requisiti RUNTS e anzianità da verificare manualmente.",funding="Non verificato",idea="Da valutare dopo verifica dell'avviso",statuto="Da verificare",amm="Da verificare",official="",url=url,sourceStatus="Pagina individuata; natura dell'avviso da verificare",acquisition=src["name"]+" (scansione)",verified=checked+" · pagina consultata, contenuto non validato",report="Segnalazione automatica",page=0)
                    data.append(item);known[canonical(url)]=item;titles.add(norm);log["found"]+=1
                except Exception: log["errors"]+=1
        except Exception as e: log["status"]="accesso non riuscito: "+type(e).__name__
        logs.append(log)
    (ROOT/"bandi.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"source-status.json").write_text(json.dumps(dict(checked=checked,sources=logs),ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(logs,ensure_ascii=False))
if __name__=="__main__": run()
