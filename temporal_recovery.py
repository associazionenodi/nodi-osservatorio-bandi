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
    # Scope is only a warning; never discard a possibly different edition and silently resolve.
    if audit:return matches,audit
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
