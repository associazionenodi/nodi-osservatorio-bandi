"""NODI 16.5. Evidence, bounded document retries and field-level reporting."""
import datetime as dt
import re
from collections import Counter
import financial_temporal as ft

PRIORITY = ('deadlineDate','openingDate','requirements','partnerCount','partnership',
            'budget','max','grant','co','excludedCosts','advance','guarantee','reporting','submission')
TARGETS = {
    'prorog|rettific|amendment': ('deadlineDate','openingDate'),
    'regolament|avviso|guideline|bando': ('requirements','partnership','partnerCount'),
    'budget|piano.econom|finanz|costi': ('budget','max','grant','co','excludedCosts'),
    'faq|chiariment|rendicont': ('reporting','guarantee','advance'),
    'formular|candidat|application': ('submission',),
}
STATES = {'Revisione registrata':'Verificato','Esplicitamente non previsto':'Non previsto',
          'Non applicabile':'Non applicabile','Non pubblicato':'Non specificato',
          'Discordante':'In conflitto','Fonte non accessibile':'Non accessibile',
          'Definito caso per caso':'Definito caso per caso'}

def rank(url, gaps):
    return min((i for i,(rx,keys) in enumerate(TARGETS.items())
                if gaps.intersection(keys) and re.search(rx,url,re.I)),default=len(TARGETS))

def next_attempt(entry, old, today):
    n=old.get('attempts',0)+1
    if n>=3:
        return dict(entry,attempts=3,manual=True)
    return dict(entry,attempts=n,retryOn=(today+dt.timedelta(days=2**(n-1))).isoformat())

def blocked(entry,today):
    return entry.get('manual') or entry.get('retryOn','')>today.isoformat()

def explicit(text):
    """Keep the EU share separate from the applicant's own contribution."""
    t=' '.join(text.split())
    out=[]
    def emit(field,value,m):
        if value:
            out.append(dict(field=field,value=value,quote=m[0],extractionMethod='clausola 16.5'))
    for m in re.finditer(r'\bOpening:\s*('+ft.DATE+r')\s+(?:[*•]\s*)?Closing:\s*('+ft.DATE+r')',t,re.I):
        start,end=ft.iso(m[1]),ft.iso(m[2])
        if start and end and start<=end:
            emit('openingDate',start,m)
            emit('deadlineDate',end,m)
    for m in re.finditer(r'possono essere presentate dal \d{1,2} [a-z]+ al ('+ft.DATE+r')',t,re.I):
        emit('deadlineDate',ft.iso(m[1]),m)
    for m in re.finditer(r'applications will close [^.]{1,120}\. They will re-?open on ([a-z]+) (\d{1,2})(?:st|nd|rd|th)?, (20\d\d)',t,re.I):
        emit('openingDate',ft.iso(f'{m[2]} {m[1]} {m[3]}'),m)
    for k,label in [('budget','The available budget is'),('max','Each project can apply for up to')]:
        for m in re.finditer(r'\b'+label+r' (EUR \d{1,3}(?: \d{3})+)(?![\d., ]*\d)(?=\.(?: |$)| for |$)',t,re.I):
            emit(k,ft.money(m[1]),m)
    for m in re.finditer(r'\bThe maximum co-financing rate is (100|[1-9]\d?)% of the total eligible costs',t,re.I):
        emit('grant',m[1]+'%',m)
    for m in re.finditer(r'consortia composed of at least (two|three|[2-9]) entities from a minimum of (two|three|[2-9]) different (?:eligible )?countries',t,re.I):
        a,b=[{'two':'2','three':'3'}.get(v.lower(),v) for v in m.groups()]
        if a==b:
            emit('partnerCount','Almeno '+a+' enti di altrettanti Paesi distinti',m)
    return out

def describe(x,ledger):
    fields=x['fascicolo']['fields']
    review=x.get('documentReview',{})
    statuses={}
    for k,f in fields.items():
        state=STATES.get(f['status'],'Da recuperare')
        if f['status']=='Estratto automaticamente' or (f['references'] and state=='Da recuperare'):
            state='Da verificare'
        if k in x.get('dataQuality',{}).get('temporalConflicts',[]):
            state='In conflitto'
        statuses[k]=state
    decision=x.get('strategicReview',{})
    label={'NO GO':'Non ammissibile','GO':'Ammissibile','GO CONDIZIONATO':'Ammissibile con condizioni'}.get(decision.get('state'),'Informazioni insufficienti')
    roles=ledger.get('roles',{})
    if roles and label!='Non ammissibile':
        import strategic_funding as strategic
        lead,partner=[strategic.decision(x,roles.get(r))['state'] for r in ('capofila','partner')]
        if lead=='NO GO' and partner=='GO':
            label='Solo partner'
        elif lead!='GO' or partner=='NO GO':
            label='Informazioni insufficienti'
    if label!='Non ammissibile' and ('In conflitto' in statuses.values() or
            x.get('dataQuality',{}).get('status') not in ('Aperto','In apertura')):
        label='Informazioni insufficienti'
    x['completeness']=dict(status=statuses,eligibility=label,
        manualDocuments=sum(bool(p.get('manual')) for p in review.get('pendingDocuments',[])),
        priorities=[k for k in PRIORITY if statuses.get(k) in
                    ('Da recuperare','In conflitto','Non accessibile','Da verificare')])

def metrics(data):
    unique=[x for x in data if x['archiveQuality'].get('duplicateOf') is None
            and x['archiveQuality']['kind']!='indice generico']
    return dict(version='16.5',records=len(unique),officialLinks=sum(bool(x.get('official')) for x in unique),
        eligibility=dict(Counter(x['completeness']['eligibility'] for x in unique)),
        manualDocuments=sum(x['completeness']['manualDocuments'] for x in unique),
        fields={k:dict(Counter(x['completeness']['status'][k] for x in unique)) for k in PRIORITY})

def edition_index(data):
    """Only group clearly dated titles from the same issuer. Never transfer terms."""
    groups={}
    for x in data:
        x.pop('previousEditions',None)
        if x.get('archiveQuality',{}).get('duplicateOf') is not None or not x.get('official'):
            continue
        years=re.findall(r'\b20\d\d\b',x['title'])
        name=' '.join(re.findall(r'[a-zà-ÿ]+',x['title'].casefold()))
        issuer=(x.get('funder') or '').strip().casefold()
        if len(years)==1 and len(name.split())>=4 and issuer:
            groups.setdefault((issuer,name),[]).append((years[0],x))
    for rows in groups.values():
        for year,x in rows:
            older=[dict(year=y,source=v['official'],id=v['id']) for y,v in rows
                   if y<year and v['official']!=x['official']]
            if older:
                x['previousEditions']=sorted(older,key=lambda a:a['year'],reverse=True)

def candidate(item, sources):
    """Link the issuer's own notice only when the configured domain and title agree."""
    from urllib.parse import urlsplit
    url=item.get('url') or ''
    p=urlsplit(url)
    if not str(item.get('id','')).startswith('auto-') or p.scheme!='https' or p.query or p.fragment:
        return None
    if not any(s['name']==item.get('source') and s['name']!='CSVnet'
               and urlsplit(s['url']).netloc==p.netloc for s in sources):
        return None
    slug=p.path.strip('/').split('/')[-1].casefold()
    if not re.search(r'\b(?:bando|avviso|proroga)\b',slug):
        return None
    words=set(re.findall(r'[a-z0-9]{4,}',item['title'].casefold()))-{'bando','avviso','della','delle','alla','degli'}
    matches=words.intersection(slug.split('-'))
    if len(matches)>=4 and len(matches)>=.65*len(words):
        return url

def eu_share(e):
    from urllib.parse import urlsplit
    return ((urlsplit(e.get('url') or '').hostname or '')=='digital-strategy.ec.europa.eu'
            and e.get('field')=='co' and e.get('value') and
            re.search(r'maximum co-financing rate is '+re.escape(e['value'])+
                      r' of the total eligible costs',e.get('quote',''),re.I))

def prior(review):
    fields=review.get('fields',{})
    refs=fields.get('co',{}).get('references',[])
    if refs and all(eu_share(r) for r in refs):
        return dict(review,fields={k:v for k,v in fields.items() if k!='co'})
    return review
