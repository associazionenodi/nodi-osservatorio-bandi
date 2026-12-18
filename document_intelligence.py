"""Document Intelligence: bounded public-source review, page-level evidence, no legal certification."""
import re, json, time, hashlib, datetime, urllib.parse
import os
from io import BytesIO
from pathlib import Path
import pdfplumber
import pytesseract
from bs4 import BeautifulSoup
import update_bandi as core
import semantic_intelligence as sem
import smart_funding as smart
import financial_deep as deep
import hybrid_funding as hybrid
import strategic_funding as strategic
import data_quality as quality
import traceability as trace
import universal_acquisition as universal
import hybrid_research as research
import legal_intelligence as legal
import historical_funding as historical
import financial_temporal as ft
import temporal_recovery as temporal
import accuracy
from difflib import SequenceMatcher
from docx import Document
ROOT=Path(__file__).resolve().parent
LIMIT=120
def pdf_pages(raw, budget=16, offset=0, deadline=float('inf')):
    result=[]
    with pdfplumber.open(BytesIO(raw)) as pdf:
        total=len(pdf.pages)
        for i,p in enumerate(pdf.pages[offset:offset+LIMIT],offset+1):
            if time.monotonic()>=deadline:break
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

def extract(page,url=""):
    page=dict(page,text=accuracy.paired_dates(page["text"]))
    t=" ".join(page["text"].split())
    # Tables may separate labels and values by vertical bars.
    t=t.replace(" | "," ")
    out=procedure_evidence(t)+accuracy.clauses(t,url)
    for article,part in sem.chunks(page["text"]):
        out.extend(sem.extract_rules(part,article))
        out.extend(research.contextual(part,article))
        out.extend(ft.extract(part,article))
        out.extend(temporal.extension_candidates(part,article))
    for field,v in core.finance_evidence(t).items():
        if v.get("value"):
            val=sem.normal_money(v["value"]) if field=="max" else v["value"]
            if val: out.append(dict(field=field,value=val,quote=v["evidence"]))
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
        val=sem.normal_money(quote) if field in ("min","budget") else quote[:300]
        if val: out.append(dict(field=field,value=val,quote=quote[:300]))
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
            if len(data)>universal.MAX_BYTES: raise ValueError("limite 40 MB")
        return bytes(data),r.url,r.headers.get("Content-Type","")
def specific(u):
    p=urllib.parse.urlsplit(u)
    return p.scheme=="https" and bool(p.hostname) and p.path.strip("/") not in ("","home/bandi-attivi","bandi","screen/home")
def links(raw,url):
    soup=BeautifulSoup(raw,"html.parser")
    body=accuracy.notice(soup,url)
    if not body: return "",[]
    for n in body.select("nav,footer,script,style"): n.decompose()
    docs=[]
    for a in body.select("a[href]"):
        u=urllib.parse.urljoin(url,a["href"])
        if (u.startswith("http://") and temporal.canonical(u)[0]==temporal.canonical(url)[0]
                and urllib.parse.urlsplit(u).path.lower().endswith(".pdf")):
            u="https://"+u[7:]
        if not specific(u) or u in docs or accuracy.sibling(url,u): continue
        label=u+" "+a.get_text(" ",strip=True)
        if (urllib.parse.urlsplit(u).hostname!=urllib.parse.urlsplit(url).hostname and re.search(r"official|sito (?:ufficiale|web)|ente erogatore",label,re.I)) or re.search(r"\.(pdf|docx|xlsx|xls|zip|p7m|png|jpe?g|tiff?|webp)$",urllib.parse.urlsplit(u).path,re.I) or re.search(r"bando|avviso|regolamento|proroga|rettifica|decreto|call|guideline|allegato|notice|faq|formulario|piano economico",a.get_text(" ",strip=True),re.I):
            docs.append(u)
    docs.sort(key=lambda u:0 if re.search(r"bando|avviso|call",u,re.I) else 1)
    return " ".join(body.stripped_strings),docs[:40]
def title_tokens(t):
    return set(re.findall(r"\w{4,}",t.lower()))-{"bando","avviso","progetto","progetti","della","delle","anno"}
def title_score(a,b):
    x,y=title_tokens(a),title_tokens(b)
    return len(x&y)/max(1,len(x|y))
def discover(item,data,cache):
    # Reuse specific links from near-identical records; never silently promote them to official.
    found=[]
    for other in data:
        if other is item:continue
        if title_score(item["title"],other["title"])>=.70:
            found.extend(u for u in (other.get("official"),other.get("url")) if u and specific(u))
    seed=item.get("url","")
    if seed and not specific(seed):
        try:
            if seed not in cache:
                raw,final,kind=fetch_bytes(seed)
                soup=BeautifulSoup(raw,"html.parser")
                cache[seed]=[(a.get_text(" ",strip=True),urllib.parse.urljoin(final,a["href"])) for a in soup.select("a[href]")]
            ranked=sorted(((title_score(item["title"],t),u) for t,u in cache[seed] if specific(u)),reverse=True)
            found.extend(u for score,u in ranked[:3] if score>=.55)
        except Exception:pass
    return list(dict.fromkeys(found))[:3]
def review(item,cache,deadline,discovered=(),persistent=None):
    if persistent is None:persistent={}
    evidence=[]; records=[]; attempted=set(); passages=[]; monetary=[]; protocol={}; checked=trace.now(); old=item.get('documentReview',{}); pending=[]; metadata={}
    # Do not treat portal indexes as the actual call.
    queue=[(u,"riferimento ufficiale riportato" if k=="official" else "segnalazione") for k in ("official","url") if (u:=item.get(k)) and specific(u)]
    if temporal.canonical(item.get("official"))==("politichegiovanili.pcm.gov.it","/comunicazione/avvisi-e-bandi/politiche-giovanili/fabbrica"):
        queue.append(("https://www.politichegiovanili.gov.it/comunicazione/avvisi-e-bandi/politiche-giovanili/fabbrica/","pagina ufficiale aggiornata"))
    queue += [(u,"riferimento candidato da ricerca titolo") for u in discovered]
    queue += [(u,"allegato già censito") for u in item.get("documents",[]) if specific(u)]
    # Resume previously queued URLs before repeated links; never interpret a failed fetch as completion.
    queue=[(v["url"],v["role"]) for v in old.get("pendingDocuments",[]) if v.get("url") and specific(v["url"])]+queue
    official=item.get("official")
    excluded=[]
    edition=accuracy.guide_context(item,cache,fetch_bytes)
    if official and specific(official):
        queue.insert(0,(official,"riferimento ufficiale riportato"))
    queue=list(dict.fromkeys(queue))
    while queue and len(attempted)<16 and time.monotonic()<deadline:
        url,role=queue.pop(0)
        if url in attempted: continue
        attempted.add(url)
        if accuracy.sibling(official,url):
            excluded.append(dict(url=url,role=role,reconciliation="distinct-grant-page"))
            continue
        try:
            if url not in cache:
                raw,final,kind=fetch_bytes(url)
                digest=hashlib.sha256(raw).hexdigest()
                prior=persistent.get(url,{})
                fmt=universal.detect(raw,final,kind)
                metadata[url]=dict(format=fmt,inventory=[],dynamic=False)
                if prior.get("sha256")==digest and prior.get("complete") and prior.get("version")==2 and fmt!="HTML":
                    cache[url]=(final,digest,prior["pages"],prior["total"],prior["links"])
                    metadata[url].update(prior.get("metadata",{}))
                elif fmt=="PDF":
                    previous=prior.get("pages",[]) if prior.get("sha256")==digest and prior.get("version")==2 else []
                    offset=len(previous)
                    pages,total=pdf_pages(raw,offset=offset,deadline=deadline)
                    pages=previous+pages
                    # Revisit scanned pages in bounded groups after reaching the final page.
                    if len(pages)>=total and previous:
                        missing=[i for i,p in enumerate(pages) if len(p["text"].strip())<70 and not p.get("ocrRetried")]
                        if missing and time.monotonic()<deadline:
                            with pdfplumber.open(BytesIO(raw)) as pdf:
                                for i in missing[:16]:
                                    if time.monotonic()>=deadline:break
                                    try:
                                        t=pytesseract.image_to_string(pdf.pages[i].to_image(resolution=150).original,lang="ita+eng",timeout=15)
                                        if len(t.strip())>len(pages[i]["text"].strip()):pages[i].update(text=t,method="OCR")
                                        pages[i]["ocrRetried"]=True
                                    except Exception:pass
                    cache[url]=(final,digest,pages,total,[])
                elif fmt in ("DOCX","XLSX","XLS","ZIP","P7M","IMAGE"):
                    pages,total,inventory=universal.unpack(raw,final,fmt,pdf_pages,deadline)
                    metadata[url]["inventory"]=inventory
                    cache[url]=(final,digest,pages,total,[])
                elif fmt=="HTML":
                    text,docs=links(raw,final)
                    if (not docs or len(text)<500) and time.monotonic()+15<deadline:
                        rendered=universal.render_public(final,core.UA,core.robots,deadline)
                        if rendered:
                            more_text,more_docs=links(rendered,final)
                            if len(more_text)>len(text):text=more_text
                            docs=list(dict.fromkeys(docs+more_docs))[:50]
                            metadata[url]["dynamic"]=True
                            metadata[url]["renderedSha256"]=hashlib.sha256(rendered).hexdigest()
                    cache[url]=(final,digest,[dict(page=None,text=text,method="HTML",tables=0)],1,docs)
                else: raise ValueError("formato non supportato")
            final,digest,pages,total,docs=cache[url]
            if accuracy.sibling(official,final):
                excluded.append(dict(url=final,role=role,reconciliation="redirect-other-grant"))
                continue
            meta=metadata.get(url) or persistent.get(url,{}).get("metadata",{})
            incomplete=any(m.get("partial") for m in meta.get("inventory",[]))
            # Store extracted public text locally across runs via Actions cache, never in the published site.
            persistent[url]=dict(version=2,sha256=digest,pages=pages,total=total,links=docs,metadata=meta,complete=bool(pages) and len(pages)>=total and not incomplete and all((len(p["text"].strip())>=70 or p.get("ocrRetried")) and not p.get("partial") for p in pages))
            queue.extend((u,role if role.startswith("riferimento candidato") else "allegato collegato") for u in docs if not accuracy.sibling(official,u))
            method=pages[0]["method"] if pages else ""
            records.append(dict(url=final,role=role,**meta,kind=trace.doc_kind(final,role,method),sha256=digest,checked=checked,pagesRead=len(pages),pagesTotal=total,ocrPages=sum(p["method"]=="OCR" for p in pages),tableRows=sum(p["tables"] for p in pages),unreadPages=[p["page"] for p in pages if len(p["text"].strip())<70],status="letto" if any(p["text"].strip() for p in pages) else "testo assente",partial=incomplete or len(pages)<total or any(len(p["text"].strip())<70 or p.get("partial") for p in pages)))
            if records[-1]["partial"]:pending.append(dict(url=url,role=role))
            for p in pages:
                for article,part in sem.chunks(p["text"]):
                    passages.append((article,part,final,p["page"],role))
                    for key,refs in trace.scan(part,article,final,p["page"],role,digest,checked).items():
                        target=protocol.setdefault(key,[])
                        for ref in refs:
                            if len(target)<12 and not any(v["quote"]==ref["quote"] and v["url"]==ref["url"] for v in target):target.append(dict(ref,member=p.get("member"),locator=p.get("locator"),contentSha256=p.get("contentSha256")))
                for e in deep.scan(p["text"])+hybrid.extract(p["text"],final):
                    monetary.append(dict(e,noticeScoped=True,url=final,page=p["page"],role=role,documentMethod=p["method"],sha256=digest,member=p.get("member"),locator=p.get("locator"),contentSha256=p.get("contentSha256")))
                candidates=extract(p,final)
                if edition and temporal.canonical(final)==temporal.canonical(official):
                    candidates.extend(accuracy.guide_deadlines(" ".join(p["text"].split()),edition))
                if (temporal.canonical(final)[0]=="youth.europa.eu" and
                        re.search(r"squadre in aree prioritarie|teams in high priority areas",item.get("title",""),re.I)):
                    section=" ".join(p["text"].split())
                    if re.match(r"Part B\s*[-–]\s*Volunteering Teams in High Priority Areas",section,re.I):
                        for m in re.finditer(r"Proposals must be submitted by ("+ft.DATE+r") at ([01]?\d|2[0-3])[.:]([0-5]\d) \(Brussels time\)",section,re.I):
                            date=ft.iso(m[1])
                            if date and date[:4] in urllib.parse.urlsplit(final).path:
                                candidates.append(dict(field="deadlineDate",value=date,quote=m[0],extractionMethod="clausola esplicita"))
                for e in candidates:
                    if e.get("field")=="closingTime" and not e.get("associatedDate"):
                        dates=re.findall(ft.DATE,e.get("quote",""),re.I)
                        if dates:e["associatedDate"]=ft.iso(dates[-1])
                    evidence.append(dict(e,noticeScoped=True,url=final,page=p["page"],method=p["method"],role=role,sha256=digest,checked=checked,member=p.get("member"),locator=p.get("locator"),contentSha256=p.get("contentSha256")))
        except Exception as e:
            records.append(dict(url=url,role=role,checked=checked,status="errore: "+type(e).__name__))
            pending.append(dict(url=url,role=role))
    # Promote only unambiguous contextual matches; keep all other numbers as candidates.
    for e in monetary:
        if e["field"] in ("max","min","budget","grant","co") and not e["role"].startswith("riferimento candidato"):
            evidence.append(e)
    fields={}; temporal_audit=excluded
    structured={"target","submission","legalForm","requirements","territory","partnership"}
    for key in ("target","submission","legalForm","max","grant","co","min","budget","costs","excludedCosts","requirements","territory","duration","objective","deadline","payment","procedure","opening","advance","guarantee","partnership","exhaustion","constitutionAge","openingDate","deadlineDate","closingTime","sal","balance","unitGrant","costLimit","loan"):
        matches=[e for e in evidence if e["field"]==key]
        if key in structured:
            explicit=[e for e in matches if e.get("extractionMethod")=="clausola esplicita"]
            if not explicit:
                if matches:fields[key]={"references":matches[:4]}
                continue
            matches=explicit
        matches=[e for e in matches if not e.get("role","").startswith("riferimento candidato")]
        if key=="budget":
            matches,filtered=temporal.reconcile(item,key,matches)
            temporal_audit.extend(filtered)
            matches,audit=accuracy.budget_scope(item,matches)
            temporal_audit.extend(audit)
        if key=="closingTime":
            closing=fields.get("deadlineDate",{}).get("value")
            matches=[e for e in matches if closing and e.get("associatedDate",closing)==closing]
        # Multiple values are not silently resolved; prefer no numeric value to a wrong one.
        if key in structured or key in ("max","grant","co","min","budget","procedure","constitutionAge","openingDate","deadlineDate","closingTime","duration","advance","sal","balance","unitGrant","costLimit","loan"):
            if key in ("duration","advance","sal","balance","openingDate","deadlineDate","closingTime","unitGrant","costLimit","loan"):
                typed=[e for e in matches if e.get("extractionMethod") in ("clausola esplicita","contesto 16.2","orario associato a scadenza","proroga esplicita")]
                if not typed:
                    if matches:fields[key]={"references":matches[:4]}
                    continue
                matches=typed
            if key in ("openingDate","deadlineDate","closingTime","duration","advance","sal","balance","unitGrant","costLimit","loan"):
                matches=[e for e in matches if not e.get("role","").startswith("riferimento candidato")]
            matches,audit=temporal.reconcile(item,key,matches) if key!="budget" else (matches,[])
            temporal_audit.extend(audit)
            vals={e.get("value") for e in matches if e.get("value")}
            conflict=any(e.get("conflict") for e in matches) or len(vals)>1
            fields[key]={"conflict":True,"references":matches[:6]} if conflict else {"value":next(iter(vals)),"references":matches[:6]} if vals else {}
        elif matches: fields[key]={"references":matches[:4]}
    semantic=[]
    try:
        # Bounded retrieval; never promotes a similarity hit into a verified value.
        selected=passages if len(passages)<=160 else [passages[i*len(passages)//160] for i in range(160)]
        for hit in sem.semantic_passages([(a,t) for a,t,_,_,_ in selected]):
            match=next((p for p in selected if p[1].startswith(hit["quote"])),None)
            if match: semantic.append(dict(hit,url=match[2],page=match[3],role=match[4]))
    except Exception as e:
        semantic=[dict(error=type(e).__name__)]
    unique={}
    for e in monetary:
        unique.setdefault((e["field"],e["value"],e["url"],e["page"],e["quote"]),e)
    candidates=list(unique.values())
    pending=[dict(url=u,role=r) for u,r in queue if u not in attempted]+pending
    pending=list({v["url"]:v for v in pending}.values())
    return dict(temporalAudit=temporal_audit,versionChanges=universal.versions(old.get("documents",[]),records),protocolHits=protocol,pendingDocuments=pending,financialCandidates=candidates[:160],financialCandidateCount=len(candidates),financialCandidatesTruncated=len(candidates)>160,semanticCandidates=semantic,checked=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),status="riesame tentato" if attempted else "nessun riferimento specifico",documents=records,fields=fields,partial=bool(pending) or any(d.get("partial") for d in records),validation="estrazione automatica da verificare")
def run():
    data=json.loads((ROOT/"bandi.json").read_text())
    ledger=json.loads((ROOT/"verified-fields.json").read_text())
    source_map=json.loads((ROOT/"official-sources.json").read_text())
    experiment_done=False
    cache={}; discovery_cache={}; end=time.monotonic()+1800
    cachefile=ROOT/".nodi-cache"/"documents.json"
    try:persistent=json.loads(cachefile.read_text())
    except (OSError,ValueError):persistent={}
    # Bound persistent cache size; old entries may be reacquired.
    if len(persistent)>1200:persistent=dict(list(persistent.items())[-1200:])
    # Oldest unreviewed first, then least recently reviewed; no record silently omitted.
    today=datetime.date.today().isoformat()
    order=sorted(data,key=lambda x:(x.get("documentReview",{}).get("checked","")[:10], not bool(x.get("date") and x["date"]>=today), x.get("priority")!="Alta", x.get("documentReview",{}).get("checked","")))
    reviewed=0
    fresh_automatic={}
    for x in order:
        if time.monotonic()>=end: break
        if str(x["id"]) in source_map and not x.get("official"):x["official"]=source_map[str(x["id"])]
        fresh=review(x,cache,end,discover(x,data,discovery_cache) if not x.get("official") else [],persistent)
        fresh_automatic[str(x["id"])]=json.loads(json.dumps(fresh.get("fields",{})))
        old=x.get("documentReview",{})
        if old.get("fields") and not any(d.get("status")=="letto" for d in fresh["documents"]):
            fresh["fields"]={k:dict(v,carriedForward=True) for k,v in old["fields"].items()}
            fresh["status"]+="; riscontri precedenti conservati"
        if not fresh.get("financialCandidates") and old.get("financialCandidates"):
            fresh["financialCandidates"]=[dict(e,carriedForward=True) for e in old["financialCandidates"]]
            fresh["financialCandidateCount"]=old.get("financialCandidateCount",len(fresh["financialCandidates"]))
        # Preserve evidence from earlier batches with its original acquisition date.
        previous=accuracy.prior_fields(old,fresh,x)
        for k,refs in old.get("protocolHits",{}).items():
            target=fresh["protocolHits"].setdefault(k,[])
            for ref in refs:
                if accuracy.sibling(x.get("official"),ref.get("url")):continue
                if previous is not old and temporal.canonical(ref.get("url"))==temporal.canonical(x.get("official")):continue
                if len(target)<12 and not any(v["quote"]==ref["quote"] and v["url"]==ref["url"] for v in target):target.append(dict(ref,carriedForward=True))
        # Retain previously inventoried documents separately from the current scan.
        previous_docs={d.get("url"):dict(d,carriedForward=True) for d in old.get("documents",[]) if d.get("url")}
        previous_docs.update({d.get("url"):d for d in fresh["documents"] if d.get("url")})
        fresh["documents"]=list(previous_docs.values())
        x["documentReview"]=smart.preserve(previous,fresh)
        x["profileAssessment"]=smart.assess(x)
        smart.apply_verified(x,ledger)
        x["documentReview"]["financialQuestionnaire"]=hybrid.questionnaire(x["documentReview"])
        if not experiment_done and x["documentReview"].get("financialCandidates"):
            experiment_done=True
            try:x["documentReview"]["generativeExperiment"]=hybrid.experiment(x["documentReview"]["financialCandidates"])
            except Exception as e:x["documentReview"]["generativeExperiment"]=[{"error":type(e).__name__}]
        reviewed+=1
        print("Review",x["id"],x["documentReview"]["status"],flush=True)
    stats=dict(checked=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),total=len(data),reviewedThisRun=reviewed,everReviewed=sum("documentReview" in x for x in data),fields={k:sum(bool(x.get("documentReview",{}).get("fields",{}).get(k,{}).get("value")) for x in data) for k in ("max","grant","co","min","budget","procedure")},readable=sum(any(d.get("status")=="letto" for d in x.get("documentReview",{}).get("documents",[])) for x in data))
    stats["semanticReviewed"]=sum(any("similarity" in v for v in x.get("documentReview",{}).get("semanticCandidates",[])) for x in data)
    stats["coveragePercent"]={k:round(v*100/max(1,len(data)),2) for k,v in stats["fields"].items()}
    stats["operationalCoverage"]={k:sum(bool(x.get("documentReview",{}).get("fields",{}).get(k,{}).get("references")) for x in data) for k in ("requirements","costs","opening","duration","advance","guarantee","partnership")}
    stats["moneyCandidateCoverage"]=sum(any(e.get("kind")=="money" for e in x.get("documentReview",{}).get("financialCandidates",[])) for x in data)
    stats["percentageCandidateCoverage"]=sum(any(e.get("kind")=="percent" for e in x.get("documentReview",{}).get("financialCandidates",[])) for x in data)
    stats["financialAnyClassified"]=sum(any(x.get("documentReview",{}).get("fields",{}).get(k,{}).get("value") for k in ("max","budget","min","grant","co")) for x in data)
    stats["questionnaireCoverage"]=sum(bool(x.get("documentReview",{}).get("financialQuestionnaire")) for x in data)
    stats["generativeExperiments"]=sum(any("suggestion" in e for e in x.get("documentReview",{}).get("generativeExperiment",[])) for x in data)
    stats.update(strategic.apply(data,json.loads((ROOT/"eligibility-ledger.json").read_text())))
    stats.update(quality.apply(data))
    stats.update(legal.apply(data,json.loads((ROOT/"eligibility-ledger.json").read_text())))
    indexed=json.loads((ROOT/"reference-indexed-candidates.json").read_text())
    for x in data:
        x["fascicolo"]=trace.build(x,x.get("documentReview",{}),ledger.get(str(x["id"]),{}))
        for k,r in indexed.get(str(x["id"]),{}).items():
            field=x["fascicolo"]["fields"].get(k)
            if field is not None:
                field["references"].insert(0,dict(value=r["value"],quote=r["quote"],url=r["source"],checked=r["reviewed"],scope=r.get("scope"),status="Fonte ufficiale indicizzata; verifica integrale necessaria"))
                field["references"]=field["references"][:5]
    history_ledger=json.loads((ROOT/"historical-funding.json").read_text())
    stats["informationQuality"]=historical.apply(data,history_ledger)
    report_inventory=historical.discover_reports(history_ledger,fetch_bytes,time.monotonic()+120)
    for x in data:
        if str(x["id"]) in report_inventory and x.get("historicalFunding"):
            x["historicalFunding"]["reportInventory"]=report_inventory[str(x["id"])]
    stats["historicalReports"]={k:len(v) for k,v in report_inventory.items()}
    stats.update(trace.stats(data))
    stats.update(universal.metrics(data))
    reference=json.loads((ROOT/"reference-sample.json").read_text())
    evaluation=research.evaluate([dict(id=x["id"],documentReview={"fields":fresh_automatic.get(str(x["id"]),{})}) for x in data],reference)
    baseline=json.loads((ROOT/"benchmark-baseline-160.json").read_text())
    evaluation["comparison"]=research.compare_baseline(evaluation,baseline)
    (ROOT/"benchmark-results.json").write_text(json.dumps(evaluation,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"research-queue.json").write_text(json.dumps(research.queue(data),ensure_ascii=False,indent=2)+"\n")
    stats["benchmark"]={k:v for k,v in evaluation.items() if k!="details"}
    stats["profileAssessed"]=sum("profileAssessment" in x for x in data)
    stats["verifiedFields"]=sum(len(x.get("verifiedFields",{})) for x in data)
    stats["possibleBlocks"]=sum(any(a.get("status")=="possibile vincolo ostativo" for a in x.get("profileAssessment",{}).get("alerts",[])) for x in data)
    (ROOT/"bandi.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"document-status.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n")
    # Small public review index, avoids oversized full archive in manual review tools.
    compact=[dict(id=x["id"],title=x["title"],funder=x.get("funder"),official=x.get("official"),url=x.get("url"),funding=x.get("funding"),documents=[d.get("url") for d in x.get("documentReview",{}).get("documents",[]) if d.get("status")=="letto"],fields={k:v.get("value") for k,v in x.get("documentReview",{}).get("fields",{}).items() if v.get("value")},candidates=x.get("documentReview",{}).get("financialCandidates",[])[:3]) for x in data]
    (ROOT/"review-index.json").write_text(json.dumps(compact,ensure_ascii=False,indent=2)+"\n")
    cachefile.parent.mkdir(exist_ok=True)
    cachefile.write_text(json.dumps(persistent,ensure_ascii=False))
    print(json.dumps(stats,ensure_ascii=False))
if __name__=="__main__": run()
