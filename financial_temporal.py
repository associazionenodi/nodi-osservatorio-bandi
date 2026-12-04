"""Scoped financial and temporal candidates; no inferred opening or verified dates."""
import re,datetime
import semantic_intelligence as sem
MONTHS="gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
EN="january february march april may june july august september october november december".split()
MONTH={m:i+1 for names in (MONTHS,EN) for i,m in enumerate(names)}
DATE=r"(?:\d{1,2}\s+(?:"+"|".join(MONTH)+r")\s+20\d{2}|\d{1,2}[/-]\d{1,2}[/-]20\d{2}|20\d{2}-\d{2}-\d{2})"
NUMBER=r"\d+(?:[. ,]\d{3})*(?:[.,]\d{1,2})?"
SCALE=r"(?:milion[ei]|million|mila|thousand)"
MONEY=r"(?:(?:€|EUR)\s*"+NUMBER+r"(?:\s*"+SCALE+r")?|"+NUMBER+r"(?:\s*"+SCALE+r"(?:\s+di)?)?\s*(?:euro|EUR|€))(?!\d|[.,]\d)"
def iso(s):
    try:
        if re.fullmatch(r"20\d{2}-\d{2}-\d{2}",s):return datetime.date.fromisoformat(s).isoformat()
        a=re.split(r"[\s/-]+",s.lower())
        return datetime.date(int(a[2]),MONTH[a[1]] if a[1] in MONTH else int(a[1]),int(a[0])).isoformat()
    except (ValueError,KeyError,IndexError):return None
def money(s):
    return sem.normal_money(re.sub(r"(?<=\d) (?=\d{3}\b)","",s))
def extract(text,article=""):
    t=" ".join(text.split())
    out=[]
    def emit(k,v,m,**kw):
        if v:out.append(dict(field=k,value=v,quote=m.group(0),article=article,extractionMethod="contesto 16.2",**kw))
    # Do not infer the year from an adjacent date or a publication year.
    for k,label in [("openingDate",r"(?:apertura ufficiale del bando è fissata per il|apertura(?: delle domande)?|aperto dal|(?:domande|candidature) (?:presentabili|aperte) dal|applications open on|opening date)\s*(?:[:è]|il|dal)?\s*"),("deadlineDate",r"(?:scadenza(?: delle domande)?|termine per la presentazione(?: delle domande)?|scadenza per presentare (?:le )?domande|(?:domande|candidature) (?:presentabili|da presentare) (?:entro il|fino al)|application deadline|deadline for submission)\s*(?:[:è]|il|del|is)?\s*")]:
        for m in re.finditer(label+"("+DATE+")",t,re.I):
            date=iso(m[1])
            emit(k,date,m)
            if k=="deadlineDate" and date:
                tail=t[m.end():m.end()+45]
                clock=re.match(r"\s*(?:alle ore|alle|ore|at)\s*(\d{1,2})[:.](\d{2})",tail,re.I)
                if clock and int(clock[1])<24 and int(clock[2])<60:
                    out.append(dict(field="closingTime",value=f"{int(clock[1]):02}:{clock[2]}",quote=m.group()+clock.group(),article=article,extractionMethod="orario associato a scadenza"))
    for m in re.finditer(r"(?:proposte|candidature|domande|istanze)\s+(?:dovranno|devono) essere (?:inoltrate|presentate|inviate)\s+entro(?: e non oltre)?\s+le ore\s+(\d{1,2})[:.](\d{2})(?:\s+ora di Roma(?:\s*\(UTC\s*[+-]\d{2}\))?)?\s+del\s+("+DATE+")",t,re.I):
        d=iso(m[3])
        if d and int(m[1])<24 and int(m[2])<60:
            emit("deadlineDate",d,m);emit("closingTime",f"{int(m[1]):02}:{m[2]}",m)
    for m in re.finditer(r"(?:hai tempo|è possibile)\s+fino al\s+("+DATE+r")\s+per\s+(?:inviare|presentare)\s+(?:la tua |una |la )?proposta progettuale",t,re.I):
        emit("deadlineDate",iso(m[1]),m)
    for m in re.finditer(r"(?:candidature|domande|istanze)\s+(?:potranno|possono) essere presentate\s+dalle ore\s+(\d{1,2})[:.](\d{2})\s+del\s+(\d{1,2}\s+\w+)\s+alle ore\s+(\d{1,2})[:.](\d{2})\s+del\s+("+DATE+")",t,re.I):
        # Shared year only for a complete explicit interval, same calendar year and chronological order.
        end=iso(m[6]); start=iso(m[3]+" "+m[6][-4:])
        if start and end and start<=end and int(m[4])<24 and int(m[5])<60:
            emit("openingDate",start,m);emit("deadlineDate",end,m);emit("closingTime",f"{int(m[4]):02}:{m[5]}",m)
    for m in re.finditer(r"(?:dotazione complessiva|dotazione finanziaria|risorse stanziate|mette a disposizione|total budget)\s*(?:di|pari a|:|è di|ammonta a)?\s*(circa\s+|approximately\s+|oltre\s+|over\s+)?("+MONEY+")",t,re.I):
        # A labelled budget must not be a per-person, per-day or per-project rate.
        if not re.match(r"\s*(?:per|a)\s+(?:persona|partecipante|giorno|progetto|participant|day|project)\b",t[m.end():m.end()+45],re.I):
            value=money(m[2])
            qualifier=(m[1] or "").strip().lower()
            prefix="Circa " if qualifier in ("circa","approximately") else "Oltre " if qualifier else ""
            if value:emit("budget",prefix+value,m)
    for m in re.finditer(r"(?:finanziamento|contributo)(?: richiesto)?\s+compreso tra\s+("+MONEY+r")\s+e\s+("+MONEY+")",t,re.I):
        if not re.match(r"\s*(?:per|a)\s+(?:persona|partecipante|giorno|participant|day)\b",t[m.end():m.end()+45],re.I):
            emit("min",money(m[1]),m);emit("max",money(m[2]),m)
    for k,label in [("advance",r"anticipo|anticipazione|acconto|pre-financing"),("sal",r"stato di avanzamento|interim payment"),("balance",r"saldo finale|saldo|final payment")]:
        for m in re.finditer(r"\b(?:"+label+r")\s*(?:pari al|del|di|:|of)\s*(\d{1,3}(?:[.,]\d+)?)\s*%",t,re.I):
            if float(m[1].replace(",","."))<=100:emit(k,m[1].replace(".",",")+"%",m)
    for m in re.finditer(r"(?:durata (?:del progetto )?(?:compresa )?tra|(?:project duration|duration of (?:the )?project)[: ]*(?:between )?)\s*(?:i\s+)?(\d{1,2})\s*(?:e|and|to|–|-)\s*(?:i\s+)?(\d{1,2})\s*(?:mesi|months)\b",t,re.I):
        if int(m[1])<=int(m[2]):emit("duration",m[1]+"–"+m[2]+" mesi",m)
    for m in re.finditer(r"(?:contributo unitario|costo unitario finanziato|unit grant|coprendo)\s*(?:di|pari a|:)?\s*("+MONEY+r")\s+(?:per|a)\s+(persona|partecipante|giorno|mese|participant|day|month)\b",t,re.I):
        v=money(m[1])
        if v:emit("unitGrant",v+" per "+("partecipante" if m[2].lower() in ("persona","participant") else m[2].lower()),m)
    for m in re.finditer(r"(?:massimale di spesa|limite di spesa|limite massimo di costo)\s*(?:di|pari a|:)?\s*("+MONEY+")",t,re.I):
        emit("costLimit",money(m[1]),m)
    for m in re.finditer(r"(?:finanziamento agevolato|prestito agevolato|subsidised loan)\s*(?:di|pari a|:)?\s*("+MONEY+")",t,re.I):
        emit("loan",money(m[1]),m)
    return out
