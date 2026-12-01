"""Source-aware extractors and evidence questionnaire. No generated value is verified."""
import re, json, os
from urllib.parse import urlsplit
from functools import lru_cache
import financial_deep as deep
QUESTIONS={"max":"Contributo massimo per progetto","min":"Contributo minimo","budget":"Dotazione complessiva","grant":"Percentuale finanziata","co":"Cofinanziamento","advanceRate":"Anticipazione","projectCost":"Costo del progetto","costLimit":"Limiti di spesa","unitGrant":"Contributo unitario","lumpSum":"Importi forfettari"}
def adapter(url):
    h=(urlsplit(url).hostname or "").lower()
    for domain,label in [("ec.europa.eu","UE"),("regione.campania.it","Campania"),("sportesalute.eu","Sport e Salute"),("fondazioneconilsud.it","CON IL SUD"),("csvnet.it","CSVnet"),("fondorepubblicadigitale.it","FRD"),("compagniadisanpaolo.it","San Paolo"),("invitalia.it","Invitalia"),("puntosud.org","PuntoSud")]:
        if h==domain or h.endswith("."+domain):return label
    return "generico"
def extract(text,url):
    typ=adapter(url)
    t=" ".join(text.split())
    patterns=[]
    if typ=="Sport e Salute":
        patterns.append(("range",r"(?:finanziamento|contributo)[^.;]{0,100}?minimo di\s+(.{1,35}?(?:euro|EUR|€))\s+e\s+un massimo di\s+(.{1,35}?(?:euro|EUR|€))"))
    if typ=="UE":
        patterns.append(("lumpSum",r"(?:pre-defined lump sums grants|lump sum grants available)[^.!?]{0,180}"))
        patterns.append(("max",r"Maximum grant awarded per project[^:]{0,80}:\s*(?:EUR\s*)?[\d., ]+\s*(?:EUR|€)"))
    if typ in ("Campania","FRD","PuntoSud","CSVnet","CON IL SUD","San Paolo","Invitalia"):
        patterns.extend([("grant",r"(?:contributo pubblico massimo pari all[’']|finanziamento\s+|contributo pari al\s*)(\d{1,3}\s*%)"),("budget",r"(?:dotazione finanziaria(?: del bando)?|risorse complessive)\s*(?:[:–-]|pari a|di)?\s*(?:€\s*)?[\d., ]+(?:\s*(?:milioni|mila))?\s*(?:euro|EUR|€)")])
    out=[]
    for field,pat in patterns:
        for m in re.finditer(pat,t,re.I):
            vals=deep.scan(m.group())
            if field=="range" and len(vals)==2:
                for k,v in zip(("min","max"),vals):out.append(dict(v,field=k,quote=m.group(),adapter=typ))
            elif field=="lumpSum" and vals:
                out.extend(dict(v,field=field,quote=m.group(),adapter=typ) for v in vals if v["kind"]=="money")
            elif len(vals)==1:out.append(dict(vals[0],field=field,quote=m.group(),adapter=typ))
    return out
def questionnaire(review):
    candidates=review.get("financialCandidates",[])
    return {k:{"question":q,"status":"estratto" if review.get("fields",{}).get(k,{}).get("value") else "candidato" if any(e.get("field")==k for e in candidates) else "non rilevato","candidates":sum(e.get("field")==k for e in candidates)} for k,q in QUESTIONS.items()}
@lru_cache(maxsize=1)
def generator():
    from transformers import pipeline
    return pipeline("text-generation",model="Qwen/Qwen2.5-0.5B-Instruct",device=-1)
def experiment(candidates):
    if os.getenv("NODI_GENERATIVE")!="1" or not candidates:return []
    # One short bounded experiment; suggestions never become extracted or validated data.
    evidence=candidates[0].get("quote","")[:500]
    prompt="Classify the monetary amounts in this passage as grant, budget, cost or unknown. Do not invent amounts. Passage: "+evidence
    result=generator()(prompt,max_new_tokens=64,do_sample=False,return_full_text=False)[0]["generated_text"]
    return [{"suggestion":result[:500],"source":candidates[0].get("url"),"status":"experimental, not verified"}]
