"""Money-first extraction. Candidates are evidence, not certified amounts."""
import re
from decimal import Decimal, InvalidOperation
NUMBER=r"\d+(?:[.,\u00a0\u202f ]\d{3})*(?:[.,]\d{1,2})?"
SCALE=r"(?:\s*(?:milioni|milione|mila|miliardi|million|billion|thousand|millones|mille))?"
CURRENCY=r"(?:€|EUR|euro|USD|US\$|GBP|£|CHF|dollars?|dollari)"
MONEY=re.compile(r"(?<!\w)(?:(?P<pre>"+CURRENCY+r")\s*(?P<n1>"+NUMBER+SCALE+r")|(?P<n2>"+NUMBER+SCALE+r")\s*(?P<post>"+CURRENCY+r"))(?!\w)",re.I)
PERCENT=re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d+)?)\s*(?:%|per cento|percent|pour cent|por ciento)(?!\w)",re.I)
LABELS={
"max":r"(?:contributo|sovvenzione|agevolazione|finanziamento|grant|award|subvención|subvention)\s+(?:pubblico\s+)?(?:massim[oa]|maximum|máxim[oa])|massimale (?:del contributo|per progetto)|maximum (?:grant|award)|grant ceiling|contributo (?:fino a|non superiore a)|(?:contributo|sovvenzione|grant|award)[^;!?\n]{0,55}(?:non potrà superare|non può superare|non potrà eccedere|not exceed|up to)|(?:per (?:ciascun|singolo) progetto|per project)\s+(?:massimo|maximum)",
"min":r"(?:contributo|sovvenzione|grant|award)\s+minim[oa]|minimum (?:grant|award)",
"budget":r"dotazione (?:finanziaria|complessiva|disponibile)|risorse (?:finanziarie )?(?:complessive|disponibili|stanziate)|stanziamento complessivo|budget (?:totale|complessivo|del bando)|total (?:call )?budget|overall budget|indicative budget|total financial allocation|presupuesto total|budget total|enveloppe financière",
"projectCost":r"(?:costo|budget|investimento|spesa) (?:totale |complessiv[oa] )?(?:massim[oa]|minim[oa]|del progetto|ammissibile)|total project cost|maximum project budget|eligible project costs",
"costLimit":r"(?:limite|massimale|tetto) (?:di spesa|per (?:consulenze|personale|attrezzature))|(?:costi|spese) (?:di |per )(?:personale|consulenze|attrezzature|viaggio|comunicazione)|unit cost|daily rate",
"grant":r"fondo perduto|intensità (?:di aiuto|del contributo)|(?:percentuale|tasso) (?:del contributo|di finanziamento)|funding rate|grant rate|(?:contributo|grant|sovvenzione) (?:copre|finanzia|covers|funds|pari al)|taux de financement|tasa de financiación",
"co":r"cofinanziamento|co.financing|cofinancing|cofinancement|cofinanciación|quota (?:a carico|propria)|own contribution",
"advanceRate":r"anticipazione|anticipo|acconto|advance payment|pre.financing",
"balanceRate":r"saldo|pagamento finale|final payment",
}
COMPILED={k:re.compile(v,re.I) for k,v in LABELS.items()}
def normalize(raw,n,currency):
    n=n.strip().replace("\u00a0","").replace("\u202f","").replace(" ","")
    m=re.match(r"[\d.,]+",n)
    if not m:return None
    v=m.group().rstrip(".,")
    if "." in v and "," in v:
        v=v.replace(".","").replace(",",".") if v.rfind(",")>v.rfind(".") else v.replace(",","")
    elif re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+",v):v=v.replace(".","").replace(",","")
    else:v=v.replace(",",".")
    try:
        x=Decimal(v)
        if re.search(r"miliard|billion",raw,re.I):x*=10**9
        elif re.search(r"milion|million|millones",raw,re.I):x*=10**6
        elif re.search(r"mila|thousand|mille",raw,re.I):x*=1000
        c=currency.lower()
        prefix="€" if c in ("€","eur","euro") else "USD" if c in ("usd","us$","dollar","dollars","dollari") else "GBP" if c in ("gbp","£") else "CHF"
        return prefix+" "+format(x,",.2f").replace(",","_").replace(".",",").replace("_",".").removesuffix(",00")
    except InvalidOperation:return None
def classify(text,start,end,kind):
    # Prefer nearest label in the same clause/line. Never assume largest amount = budget.
    left=text[max(0,start-160):start]
    right=text[end:min(len(text),end+100)]
    left=re.split(r"[;\n!?]|\.(?=\s+[A-ZÀ-Ü])",left)[-1]
    right=re.split(r"[;\n!?]|\.(?=\s+[A-ZÀ-Ü])",right)[0]
    allowed=("max","min","budget","projectCost","costLimit") if kind=="money" else ("grant","co","advanceRate","balanceRate","costLimit")
    hits=[]
    for field in allowed:
        for m in COMPILED[field].finditer(left):
            distance=len(left)-m.end()
            if distance<=75 and not re.search(r"€|\bEUR\b|%|\d+\s*euro",left[m.end():],re.I):
                hits.append((distance,field))
        for m in COMPILED[field].finditer(right):
            if m.start()<=30 and not re.search(r"€|\bEUR\b|%|\d+\s*euro",right[:m.start()],re.I):
                hits.append((m.start()+18,field))
    hits.sort()
    if not hits:return "unclassified"
    if len(hits)>1 and hits[0][1]!=hits[1][1] and hits[1][0]-hits[0][0]<12:return "unclassified"
    return hits[0][1]
def scan(text):
    out=[]
    for m in MONEY.finditer(text):
        value=normalize(m.group(),m["n1"] or m["n2"],m["pre"] or m["post"])
        if value:out.append((m.start(),m.end(),value,"money"))
    for m in PERCENT.finditer(text):
        if float(m[1].replace(",","."))<=100:out.append((m.start(),m.end(),m[1].replace(".",",")+"%","percent"))
    results=[]
    for a,b,v,kind in sorted(out):
        field=classify(text,a,b,kind)
        quote=" ".join(text[max(0,a-120):min(len(text),b+100)].split())
        results.append(dict(field=field,value=v,quote=quote,kind=kind,method="importo prima del contesto"))
    return results
