"""Conservative temporal reconciliation; never choose the latest date just because it is latest."""
import re
from urllib.parse import urlsplit
import financial_temporal as ft

def canonical(url):
    p=urlsplit(url or "")
    return (p.hostname or "").removeprefix("www."),p.path.rstrip("/")
def extension_candidates(text,article=""):
    t=" ".join(text.split())
    pattern=r"(?:\b(?:scadenza|termine(?: (?:di|per la) presentazione)?(?: delle domande)?|application deadline|deadline)\s+(?:è |è |viene |has been |is |was )?(?:stat[oa] |been )?(?:prorogat[oa]|posticipat[oa]|extended)\s+(?:al|fino al|to|until)|\b(?:nuova scadenza(?: delle domande)?|nuovo termine(?: di presentazione)?|new application deadline|new deadline)\s*(?:[:è]|is|al|il)?)\s*("+ft.DATE+r")"
    out=[]
    for m in re.finditer(pattern,t,re.I):
        d=ft.iso(m[1])
        if d:out.append(dict(field="deadlineDate",value=d,quote=m.group(),article=article,extractionMethod="proroga esplicita",revisionKind="extension"))
    return out

def scope(item,e):
    # Only explicit edition markers in the path can establish a possible mismatch.
    # A publication year is not a deadline year, and a bare year never excludes evidence.
    title=item.get("title","")
    years=re.findall(r"\b20\d{2}\b",title)
    path=urlsplit(e.get("url","")).path
    explicit=re.findall(r"(?:edizione|edition|volontariato|call)[-_](20\d{2})(?:\b|[-_/])",path,re.I)
    if len(set(years))==1 and explicit and years[0] not in explicit:
        return "possible-other-edition"
    return "undetermined"

def reconcile(item,key,matches):
    """Retain excluded evidence in audit. Prefer explicit amendments only on the exact official page."""
    if key not in ("openingDate","deadlineDate","closingTime","budget"):return matches,[]
    audit=[];active=[]
    for e in matches:
        if scope(item,e)=="possible-other-edition":
            audit.append(dict(e,reconciliation="possible-other-edition"))
        else:active.append(e)
    # A distinct grant landing page is not an attachment establishing the current call.
    official=canonical(item.get("official"))
    if official[0] and "/bandi/" in official[1]:
        kept=[]
        for e in active:
            target=canonical(e.get("url"))
            if target[0]==official[0] and target[1].startswith("/bandi/") and target[1].count("/")==2 and target[1]!=official[1] and not target[1].lower().endswith(".pdf"):
                audit.append(dict(e,reconciliation="distinct-grant-page"))
            else:kept.append(e)
        active=kept
    # Explicit title year is not a deadline year: allow next-year submission,
    # but quarantine clearly older/newer dates unless separately reviewed.
    years=set(re.findall(r"\b20\d{2}\b",item.get("title","")))
    if key in ("openingDate","deadlineDate") and len(years)==1:
        year=int(next(iter(years)))
        kept=[]
        for e in active:
            v=str(e.get("value",""))
            if re.fullmatch(r"20\d{2}-\d{2}-\d{2}",v) and abs(int(v[:4])-year)>1:
                audit.append(dict(e,reconciliation="date-outside-edition-window"))
            else:kept.append(e)
        active=kept
    # A different edition is never automatically substituted for the current one.
    if audit and not active:return [],audit
    if key!="deadlineDate":return active,audit
    official=canonical(item.get("official"))
    if not official[0] or not official[1]:return active,audit
    amendments=[e for e in active if e.get("revisionKind")=="extension" and canonical(e.get("url"))==official]
    vals={e.get("value") for e in amendments if e.get("value")}
    if len(vals)!=1:return active,audit
    value=next(iter(vals))
    # Other sources may contain another amendment or a separate phase. Do not resolve those conflicts.
    if any(e.get("value")!=value and (canonical(e.get("url"))!=official or e.get("revisionKind")=="extension" or re.search(r"\b(?:fase|phase|round|finestra|seconda|second)\b",e.get("quote",""),re.I)) for e in active if e.get("value")):return active,audit
    for e in active:
        if e.get("value") and e["value"]!=value:audit.append(dict(e,reconciliation="superseded-on-same-official-page"))
    return [e for e in active if e.get("value")==value],audit
