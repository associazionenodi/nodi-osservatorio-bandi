"""Multilingual semantic retrieval, not generative extraction. Evidence remains literal."""
import re, os, unicodedata
from decimal import Decimal, InvalidOperation
from functools import lru_cache
MODEL="intfloat/multilingual-e5-small"
MONEY=r"(?:(?:€|EUR)\s*\d[\d.,]*(?:\s*(?:milion[ei]|mila|million|thousand))?|\d[\d.,]*(?:\s*(?:milion[ei]|mila|million|thousand))?\s*(?:euro|EUR|€))"
RULES={
"max":[r"(?:contributo|sovvenzione|finanziamento|agevolazione|grant|award|subvención|subvention)[^.!?;]{0,95}?(?:massimo|non (?:potrà |può )?(?:superare|eccedere)|non superiore|fino a|maximum|up to|not exceed|máximo|maximum de)\s*(?:di|a|of|de|:|pari a|è di)?\s*("+MONEY+r")",r"(?:maximum grant|grant ceiling|contributo massimo|massimale per progetto)\s*[:=]?\s*("+MONEY+r")"],
"budget":[r"(?:dotazione(?: finanziaria)?(?: complessiva| disponibile)?|risorse (?:finanziarie )?complessive|ammontare complessivo|total budget|overall budget|budget total|presupuesto total)[^.!?;]{0,85}?("+MONEY+r")",r"("+MONEY+r")\s+(?:di dotazione complessiva|complessivamente disponibili|total budget)"],
"min":[r"(?:contributo minimo|minimum grant|subvención mínima|subvention minimale)\s*(?:di|of|de|:|pari a|è di)?\s*("+MONEY+r")"],
"grant":[r"(?:contributo|sovvenzione|agevolazione|grant|funding|subvention|subvención)[^.!?;]{0,50}?(?:copre|finanzia|pari al|covers|funds|cubre|couvre|fino al|up to)\s*(?:il|le|el)?\s*(\d{1,3}(?:[.,]\d+)?)\s*%\s*(?:delle spese|dei costi|of (?:eligible )?costs|des coûts|de los costes)",r"(?:fondo perduto|intensità di aiuto|funding rate|taux de financement|tasa de financiación)\s*(?:fino al|pari al|del|:|of)?\s*(\d{1,3}(?:[.,]\d+)?)\s*%"],
"co":[r"(?:cofinanziamento|co-financing|cofinancing|cofinancement|cofinanciación)[^.!?;]{0,45}?(?:almeno|minimo|minimum|at least|del|pari al|:)\s*(?:il)?\s*(\d{1,3}(?:[.,]\d+)?)\s*%"]
}
PROCS=[
("A sportello valutativo",r"(?:istruttoria|valutazione|procedura)[^.!?;]{0,65}(?:ordine cronologico|ordine di arrivo)[^.!?;]{0,100}(?:merito|qualitativ|punteggio)|(?:procedura|modalità) valutativa a sportello|(?:procedura|modalità) a sportello valutativ[ao]"),
("Click day",r"\bclick[\s-]*day\b"),
("A sportello",r"(?:domande|istanze|richieste|applications)[^.!?;]{0,100}(?:ordine cronologico|ordine di (?:arrivo|presentazione)|first come first served|first-come,? first-served)|(?:procedura|modalità|bando|avviso) a sportello"),
("A graduatoria",r"(?:progetti|proposte|domande)[^.!?;]{0,120}(?:punteggio più elevato|valutazione comparativa|ordine decrescente di punteggio)|(?:procedura|modalità|selezione|valutazione) (?:comparativa|a graduatoria)|(?:applications|proposals)[^.!?;]{0,90}(?:ranked by score|competitive selection)|(?:sélection comparative|evaluación comparativa)"),
("A invito",r"(?:procedura|modalità|selezione|bando) (?:su invito|a invito|ad invito)|(?:by invitation only|sur invitation uniquement|solo por invitación)")]
QUERIES={"max":"maximum grant per individual project, massimale contributo per progetto","budget":"total financial allocation for the call, dotazione finanziaria complessiva","min":"minimum grant amount per project","grant":"percentage of eligible costs covered by grant, fondo perduto","co":"minimum cofinancing required from beneficiary","procedure":"selection procedure ranking chronological order invitation","requirements":"eligible applicants and mandatory eligibility criteria","costs":"eligible expenditure and costs","opening":"application opening date","duration":"project duration months","advance":"advance payment percentage","guarantee":"bank guarantee surety","partnership":"mandatory partnership lead applicant"}
def chunks(text):
    # Article headers preserved when detectable; no invented page or article numbers.
    parts=re.split(r"(?im)(?=^\s*(?:art(?:icolo)?\.?\s+\d+|article\s+\d+|artículo\s+\d+|section\s+\d+)\b)",text)
    out=[]
    for part in parts:
        article=re.match(r"(?i)\s*((?:art(?:icolo)?\.?|article|artículo|section)\s+\d+)",part)
        clean=" ".join(part.split()).replace(" | "," ")
        for pos in range(0,len(clean),1000):
            snippet=clean[max(0,pos-180):pos+1000]
            if snippet.strip():out.append((article.group(1) if article else "",snippet))
    return out
def normal_money(s):
    s=s.lower().replace("€","").replace("eur","").strip()
    m=re.search(r"\d[\d.,]*",s)
    if not m:return None
    n=m.group().rstrip(".,")
    if "," in n and "." in n:
        n=n.replace(".","").replace(",",".") if n.rfind(",")>n.rfind(".") else n.replace(",","")
    elif re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+",n):n=n.replace(".","").replace(",","")
    else:n=n.replace(",",".")
    try:
        v=Decimal(n)
        if re.search(r"milion|million",s):v*=1000000
        if re.search(r"mila|thousand",s):v*=1000
        return "€ "+format(v,",.2f").replace(",","_").replace(".",",").replace("_",".").removesuffix(",00")
    except InvalidOperation:return None
def extract_rules(text,article=""):
    out=[]
    for k,patterns in RULES.items():
        for pat in patterns:
            for m in re.finditer(pat,text,re.I):
                value=normal_money(m.group(1)) if k in ("max","budget","min") else m.group(1).replace(".",",")+"%"
                if not value or (k in ("grant","co") and float(m.group(1).replace(",","."))>100):continue
                out.append(dict(field=k,value=value,quote=m.group(0)[:300],article=article))
    for label,pat in PROCS:
        for m in re.finditer(pat,text,re.I):
            prefix=text[max(0,m.start()-45):m.start()]
            if re.search(r"(?:non|not|no|anziché)\s+(?:una?\s+)?$",prefix,re.I):continue
            out.append(dict(field="procedure",value=label,quote=m.group(0)[:300],article=article))
    if any(e["value"]=="A sportello valutativo" for e in out):
        out=[e for e in out if e["value"]!="A sportello"]
    return out
@lru_cache(maxsize=1)
def model():
    if os.getenv("NODI_SEMANTIC","0")!="1":return None
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL,device="cpu")
def semantic_passages(parts):
    """Retrieve literal passages, not values. Similarity is not proof."""
    m=model()
    if not m or not parts:return []
    from traceability import FIELDS
    queries={k:QUERIES.get(k, label+" — condizioni, valori, clausole e requisiti del bando") for k,(_,label,_) in FIELDS.items()}
    q=list(queries)
    a=m.encode(["query: "+queries[k] for k in q],normalize_embeddings=True,show_progress_bar=False)
    b=m.encode(["passage: "+t for _,t in parts],normalize_embeddings=True,show_progress_bar=False,batch_size=16)
    scores=a@b.T
    result=[]
    for i,k in enumerate(q):
        j=int(scores[i].argmax())
        if float(scores[i,j])>=0.78:
            article,t=parts[j]
            result.append(dict(field=k,quote=t[:650],article=article,similarity=round(float(scores[i,j]),3),method="ricerca semantica; da verificare"))
    return result
