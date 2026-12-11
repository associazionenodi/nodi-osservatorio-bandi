"""60-field evidence protocol. A lexical hit is a candidate, never a legal verification."""
import re,datetime
from collections import Counter
GROUPS={
"Anagrafica":[("title","Titolo",r"oggetto dell.avviso|titolo del bando|call title"),("issuer","Ente erogatore",r"ente (?:promotore|erogatore|finanziatore)|amministrazione procedente|granting authority"),("programme","Programma",r"programma operativo|programma nazionale|programma regionale|funding programme"),("callId","Codice identificativo",r"codice (?:del bando|avviso|identificativo)|call identifier|topic ID"),("edition","Annualità",r"annualità|edizione\s+20\d{2}|call\s+20\d{2}"),("territory","Territorio",r"ambito territoriale|territori ammissibili|eligible countries|regione campania"),("sector","Ambito",r"ambiti? (?:di intervento|tematic[oi])|settori? ammissibili")],
"Finanziaria":[("budget","Dotazione",r"dotazione finanziaria|risorse complessive|total budget"),("min","Contributo minimo",r"contributo minimo|minimum grant"),("max","Contributo massimo",r"contributo massimo|massimale per progetto|maximum grant"),("grant","Fondo perduto",r"fondo perduto|intensità di aiuto|funding rate"),("loan","Finanziamento agevolato",r"finanziamento agevolato|prestito agevolato|subsidised loan"),("co","Cofinanziamento",r"cofinanziamento|co.financing"),("advance","Anticipo",r"anticipazione|anticipo|acconto|pre.financing"),("sal","SAL",r"stato di avanzamento|stati di avanzamento|\bSAL\b|interim payment"),("balance","Saldo",r"\bsaldo\b|final payment"),("guarantee","Fideiussione",r"fide[i j]?ussione|garanzia fideiussoria|bank guarantee"),("costLimit","Massimali di spesa",r"massimal[ei] di spesa|limite di spesa|limite massimo di costo"),("unitGrant","Contributo unitario",r"contributo unitario|costo unitario|unit cost")],
"Ammissibilità":[("requirements","Beneficiari",r"soggetti (?:ammissibili|beneficiari|proponenti)|beneficiari|eligible applicants"),("runts","RUNTS",r"\bRUNTS\b|registro unico nazionale del terzo settore"),("runtsAge","Anzianità RUNTS",r"(?:RUNTS|registro unico).{0,100}(?:almeno|da)\s+.{1,25}(?:anni|mesi)|iscritt[ioe].{0,90}da almeno.{0,30}anni"),("constitutionAge","Anzianità costituzione",r"costituit[ioe].{0,60}(?:anni|mesi)|anzianità di costituzione"),("legalForm","Forma giuridica",r"forma giuridica|associazioni di promozione sociale|enti del terzo settore|non.profit organisations"),("legalSeat","Sede legale",r"sede legale|registered office"),("operatingSeat","Sede operativa",r"sede operativa|operational headquarters"),("experience","Esperienza",r"esperienza (?:pregressa|documentata|comprovata)|track record"),("capacity","Capacità economica",r"capacità (?:economica|finanziaria)|solidità finanziaria|financial capacity"),("exclusions","Cause di esclusione",r"cause di esclusione|a pena di esclusione|motivi di esclusione|exclusion grounds")],
"Procedura":[("procedure","Procedura",r"procedura (?:a sportello|valutativa|comparativa|a graduatoria)|click.day|graduatoria"),("openingDate","Apertura",r"apertura (?:delle )?domande|presentate dal|opening date"),("deadlineDate","Scadenza",r"scadenza|termine per la presentazione|deadline"),("closingTime","Orario",r"(?:entro|alle|ore)\s+\d{1,2}[:.]\d{2}"),("submission","Piattaforma di presentazione",r"piattaforma (?:telematica|informatica|online)|portale (?:per|di) presentazione|submission portal"),("criteria","Criteri di valutazione",r"criteri di valutazione|griglia di valutazione|award criteria"),("exhaustion","Esaurimento risorse",r"esaurimento (?:delle )?(?:risorse|fondi)")],
"Progettazione":[("objective","Finalità",r"finalità (?:del bando|dell.avviso)|obiettivi (?:del bando|specifici)|objectives"),("activities","Attività",r"attività (?:ammissibili|finanziabili|progettuali)|eligible activities"),("target","Destinatari",r"destinatari (?:finali|delle attività)|target groups"),("duration","Durata",r"durata (?:del progetto|delle attività)|project duration"),("results","Risultati attesi",r"risultati attesi|expected outcomes"),("indicators","Indicatori",r"indicatori (?:di risultato|di realizzazione|di impatto)|performance indicators")],
"Spese":[("personnel","Personale",r"(?:costi|spese) (?:del|di) personale|personnel costs"),("consulting","Consulenze",r"(?:spese|costi|servizi) (?:di|per) consulenz|consulenze (?:specialistiche|esterne)"),("equipment","Attrezzature",r"acquisto (?:di )?attrezzature|costi (?:di|per) attrezzature|equipment costs"),("works","Lavori",r"opere edili|lavori di ristrutturazione|spese per lavori"),("services","Servizi",r"acquisto di servizi|spese (?:per|di) servizi|service costs"),("overhead","Spese generali",r"spese generali|costi indiretti|indirect costs"),("excludedCosts","Spese escluse",r"spese non ammissibili|costi non ammissibili|ineligible costs")],
"Partenariato":[("partnership","Obbligatorietà",r"partenariato (?:obbligatorio|facoltativo)|in partenariato|mandatory partnership"),("partnerCount","Numero partner",r"(?:almeno|minimo|massimo)\s+(?:\d+|due|tre|quattro)\s+(?:partner|enti|soggetti)"),("partnerType","Tipologia partner",r"partner (?:ammissibili|pubblici|privati)|tipologia (?:dei|di) partner"),("lead","Capofila",r"soggetto capofila|ente capofila|lead applicant"),("outsourcing","Affidamenti esterni",r"affidamenti? (?:a terzi|esterni)|subappalto|subcontracting")],
"Rendicontazione":[("reporting","Modalità",r"modalità di rendicontazione|rendicontazione (?:a costi reali|forfettaria)|financial reporting"),("proof","Giustificativi",r"documenti giustificativi|giustificativi di spesa|supporting documents"),("obligations","Obblighi",r"obblighi (?:del beneficiario|dei beneficiari|del soggetto attuatore)"),("monitoring","Monitoraggio",r"monitoraggio (?:del progetto|delle attività)|project monitoring"),("controls","Controlli",r"controlli (?:in loco|amministrativi|documentali)|audit"),("revocation","Revoca",r"revoca (?:del contributo|dell.agevolazione)|decadenza dal beneficio")]
}
FIELDS={k:(g,l,re.compile(p,re.I)) for g,items in GROUPS.items() for k,l,p in items}
assert len(FIELDS)==60
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
def scan(text,article,url,page,role,digest,checked):
    out={}
    for k,(_,_,pat) in FIELDS.items():
        matches=list(pat.finditer(text))
        for m in matches[:2]:
            quote=text[max(0,m.start()-65):m.end()+210].strip()
            out.setdefault(k,[]).append(dict(quote=quote,url=url,page=page,article=article or None,role=role,sha256=digest,checked=checked,status="Estratto automaticamente"))
    return out
def doc_kind(url,role,method=""):
    u=url.lower()
    for name,p in [("Rettifica / proroga",r"rettific|prorog|corrigend|amendment"),("FAQ",r"faq|chiariment"),("Formulario",r"formular|application.form"),("Piano economico",r"budget|piano.econom|piano.finanz"),("Regolamento",r"regolament|guideline"),("Allegato",r"allegat|annex"),("Decreto",r"decret"),("Bando",r"bando|avviso|call.for")]:
        if re.search(p,u) and (method!="HTML" or u.endswith(".pdf")):return name
    return "Pagina web" if method=="HTML" else "Documento da classificare"
def build(item,review,ledger):
    fields={};hits=review.get("protocolHits",{});docs=review.get("documents",[]);checked=review.get("checked")
    for k,(g,label,_) in FIELDS.items():
        refs=list(hits.get(k,[]))
        legacy=review.get("fields",{}).get(k,{})
        for e in legacy.get("references",[]):
            if e.get("quote") and e.get("url"):
                refs.append(dict(e,checked=e.get("checked"),status="Riscontro automatico; data puntuale non disponibile"))
        v=ledger.get(k,{})
        verified=all(v.get(a) for a in ("value","source","quote","reviewed")) and str(v.get("source","")).startswith("https://")
        if verified:
            refs.insert(0,dict(value=v["value"],quote=v["quote"],url=v["source"],checked=v["reviewed"],page=v.get("page"),article=v.get("article"),status="Revisione registrata"))
        state="Discordante" if legacy.get("conflict") else "Revisione registrata" if verified else "Estratto automaticamente" if refs else "Da analizzare" if review.get("partial") or not checked else "Fonte non accessibile" if docs and not any(d.get("status")=="letto" for d in docs) else "Non individuato" if docs else "Da analizzare"
        fields[k]=dict(group=g,label=label,status=state,value=v["value"] if verified and state!="Discordante" else legacy.get("value") if refs and state!="Discordante" else None,references=refs[:5])
    primary=item.get("official") or None
    years=set(re.findall(r"\b20\d{2}\b",item.get("title","")))
    warnings=[]
    for d in docs:
        found=set(re.findall(r"(?<!\d)20\d{2}(?!\d)",d.get("url","")))
        if years and found and not years.intersection(found):warnings.append(dict(url=d.get("url"),warning="Possibile annualità diversa nel percorso URL; verificare"))
    if fields["max"]["value"] and fields["min"]["value"]:
        def amount(v):
            try:return float(str(v).replace("€","").replace(".","").replace(",",".").strip())
            except ValueError:return None
        a,b=amount(fields["max"]["value"]),amount(fields["min"]["value"])
        if a is not None and b is not None and a<b:warnings.append(dict(warning="Massimo inferiore al minimo: verificare classificazione"))
    return dict(version="16.4.1",checked=checked,fields=fields,documents=docs,pending=review.get("pendingDocuments",[]),statusCounts=dict(Counter(v["status"] for v in fields.values())),complete=False,identityStatus="Corrispondenza documentale da verificare",officialPage=primary,identityWarnings=warnings)
def stats(data):
    allfields=[v for x in data for v in x.get("fascicolo",{}).get("fields",{}).values()]
    return dict(protocolFields=len(FIELDS),protocolRecords=sum("fascicolo" in x for x in data),protocolStatuses=dict(Counter(v["status"] for v in allfields)),protocolPending=sum(len(x.get("fascicolo",{}).get("pending",[])) for x in data),protocolComplete=0)
