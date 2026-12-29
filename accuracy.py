"""Extraction rules for explicit clauses. No access to evaluation data."""
import re
import financial_temporal as ft
from temporal_recovery import canonical


def sibling(official, url):
    host, path = canonical(official)
    other, target = canonical(url)
    return bool(host == other == 'fondazioneconilsud.it' and path != target
                and re.fullmatch('/bandi/[^/.]+', path)
                and re.fullmatch('/bandi/[^/.]+', target))


def notice(soup, url):
    if canonical(url)[0] == 'fondazioneconilsud.it':
        for card in soup.select('.bandi-correlati, article.bando-card'):
            card.decompose()
        detail = soup.select_one('.bando-detail')
        if detail:
            return detail
    return soup.select_one('article') or soup.select_one('main') or soup.body


def clauses(text, url=''):
    out = []

    def emit(field, value, m, **extra):
        if value:
            out.append(dict(field=field, value=value, quote=m[0],
                            extractionMethod='clausola esplicita', **extra))

    def find(pattern):
        return re.finditer(pattern, text, re.I)

    date = '(' + ft.DATE + ')'
    for m in find(r"\b(?:il bando (?:è scaduto|scade) il|scade il|per partecipare c[’']è tempo fino al|(?:proposte|domande|candidature) (?:dovranno|potranno|devono) essere (?:presentate|inviate)(?: esclusivamente)?(?: on ?line)?\s*,?\s*(?:attraverso il portale [^;!?]{1,125}? )?entro il) " + date):
        emit('deadlineDate', ft.iso(m[1]), m)
    for m in find(r'\bSubmission deadline\s*:?\s*([a-z]+) (\d{1,2}), (20\d\d)'):
        emit('deadlineDate', ft.iso(f'{m[2]} {m[1]} {m[3]}'), m)
    clock = r'([01]?\d|2[0-3])[:.]([0-5]\d)'
    for m in find('dalle ore '+clock+' del '+date+' (?:e )?(?:fino|sino) alle ore '+clock+' del '+date):
        context = text[max(0, m.start()-115):m.end()+165]
        start, end = ft.iso(m[3]), ft.iso(m[6])
        if (start and end and start <= end and
                re.search(r'domande|candidature|presentazione delle proposte', context, re.I)):
            emit('openingDate', start, m)
            emit('deadlineDate', end, m)
            emit('closingTime', m[4].zfill(2)+':'+m[5], m, associatedDate=end)
    if canonical(url)[0] == 'fondazioneconilsud.it':
        for m in find(r'\bRisorse\s*:?\s*('+ft.MONEY+r')(?=\s+Condividi sui social)'):
            emit('budget', ft.money(m[1]), m)
    for m in find(r'budget complessivo pari a ('+ft.MONEY+r')(?! per progetto)'):
        emit('budget', ft.money(m[1]), m)
    for m in find(r'attualmente mette a disposizione circa ('+ft.MONEY+r')(?! per progetto)'):
        value = ft.money(m[1])
        if value:
            emit('budget', 'Circa '+value, m, scope='current-approximate')
    for m in find(r'sostenuti almeno al (\d{1,2}|100)% da uno o più cofinanziatori'):
        emit('co', m[1]+'% minimo da enti cofinanziatori', m, scope='progetti sostenuti da cofinanziatori')
    for m in find(r'awards are between (USD\s*|\$)([\d,]+) and (?:USD\s*|\$)([\d,]+) for up to (\d+) months'):
        if m[1] == '$' and canonical(url)[0] != 'opentech.fund':
            continue
        if not all(re.fullmatch(r'\d{1,3}(?:,\d{3})*|\d+', v) for v in m.group(2,3)):
            continue
        if int(m[2].replace(',','')) <= int(m[3].replace(',','')):
            emit('min','USD '+m[2].replace(',','.'),m)
            emit('max','USD '+m[3].replace(',','.'),m)
            emit('duration','Fino a '+m[4]+' mesi',m)
    for m in find(r'scadenza\s*:?\s*'+date+' '+clock+r'(?!\d)'):
        if ft.iso(m[1]):
            emit('closingTime',m[2].zfill(2)+':'+m[3],m,associatedDate=ft.iso(m[1]))
    for m in find(r'durata compresa tra un minimo di (\d+) mesi e un massimo di (\d+) mesi'):
        if 0 < int(m[1]) <= int(m[2]):
            emit('duration',m[1]+'–'+m[2]+' mesi',m)
    for m in find(r'(?:manifestazione di interesse|candidatura)[^.;]{0,50}per la fase (\d+) dovrà essere presentata entro le ore '+clock+' del '+date):
        emit('deadlineDate',ft.iso(m[4]),m,phase=m[1])
    for m in find(r'piccoli comuni delle aree interne del Mezzogiorno con popolazione residente non superiore a (\d+) abitanti'):
        emit('territory','Piccoli comuni delle aree interne del Mezzogiorno, massimo '+format(int(m[1]),',').replace(',','.')+' abitanti',m)
    if canonical(url)[0]=='culture.ec.europa.eu':
        for m in find(r'deadlines for the call [^.]{1,120}on a rolling basis as follows: ((?:20\d\d (?:\d{1,2} [a-z]+ )+)+)How to apply'):
            dates=[]
            for year, group in re.findall(r'(20\d\d) ((?:\d{1,2} [a-z]+ )+)',m[1],re.I):
                dates.extend(ft.iso(day+' '+year) for day in re.findall(r'\d{1,2} [a-z]+',group,re.I))
            if dates and all(dates) and dates==sorted(set(dates)):
                emit('deadlineDate',dates[-1],m,scope='final-rolling-deadline',windows=dates)
    if canonical(url)[1].lower().endswith('.pdf'):
        for m in find(r'stanziamento complessivo pari a (\d{1,3}(?:\.\d{3})+) di euro'):
            emit('budget',ft.money(m[1]),m,scope='regulation-total')
    for m in find(date+r'\s*[–-]\s*'+date+r': presentazione delle richieste di partecipazione al bando'):
        start,end=ft.iso(m[1]),ft.iso(m[2])
        if start and end and start<=end:
            emit('openingDate',start,m)
            emit('deadlineDate',end,m)
    for m in find(r"si procede in ordine cronologico all[’']esame delle (?:idee|domande|proposte)[^.;]{0,80}fino ad esaurimento delle risorse"):
        emit('procedure','A sportello',m,scope='ordine cronologico fino a esaurimento')
    rules = [
        ('target',r'persone con disabilità di età inferiore ai? (\d+) anni',r'Persone con disabilità di età inferiore a \1 anni'),
        ('territory',r'comuni italiani con popolazione (?:residente )?inferiore a ([\d.]+) abitanti',r'Comuni italiani con meno di \1 abitanti'),
        ('constitutionAge',r'costituiti da almeno due anni \(vincolo temporale non richiesto per cooperative e imprese sociali\)','2 anni, salvo cooperative e imprese sociali'),
        ('submission',r'piattaforma digitale dedicata alla presentazione dei progetti','Piattaforma digitale dedicata'),
        ('requirements',r'rivolto ad? enti erogatori e a soggetti del non profit','Enti erogatori e soggetti non profit'),
        ('partnership',r'devono obbligatoriamente costituirsi in partenariato','Obbligatorio'),
        ('legalForm',r'rivolto esclusivamente a Organizzazioni di Volontariato \(ODV\), Associazioni di Promozione Sociale \(APS\) e Fondazioni iscritte al Registro Unico Nazionale del Terzo Settore \(RUNTS\)','ODV, APS e Fondazioni iscritte al RUNTS'),
    ]
    for field, pattern, replacement in rules:
        for m in find(pattern):
            if not re.search(r'\b(?:non|esclus[ie]|non è|non sono)\s*$',text[:m.start()][-30:],re.I):
                emit(field,m.expand(replacement),m)
    return out


def budget_scope(item, matches):
    """Keep initial allocations and compatible lower bounds in the audit."""
    current = [e for e in matches if e.get('scope') == 'current-approximate'
               and canonical(e.get('url')) == canonical(item.get('official')) and item.get('official')]
    if len({e['value'] for e in current}) != 1:
        return matches, []
    value = current[0]['value']
    def number(v):
        return int(re.sub(r'\D', '', v.split(',')[0]) or 0)
    # A precise same-issuer total may substantiate the rounded summary.
    # Require explicit precision in millions and the same rounding interval.
    totals = {e['value'] for e in matches if e.get('scope')=='regulation-total'
              and canonical(e.get('url'))[0] == canonical(item['official'])[0]}
    exact = next(iter(totals)) if len(totals)==1 else None
    scale = re.search(r'circa (?:€ *)?[0-9]+[.,]([0-9]{1,2}) milioni',current[0]['quote'],re.I)
    if not (exact and scale and abs(number(exact)-number(value))*2 < 10**(6-len(scale[1]))):
        exact = None
    active, audit = [], []
    for e in matches:
        v = e.get('value') or ''
        if exact and v == value and not e.get('conflict'):
            audit.append(dict(e,reconciliation='rounded-summary'))
        elif (not e.get('conflict') and v and v not in (value,exact) and
            canonical(e.get('url'))[0] == canonical(item['official'])[0] and
            (re.search('stanziamento iniziale',e.get('quote',''),re.I)
             or (v.startswith('Oltre €') and number(v) < number(value)
                 and canonical(e.get('url')) == canonical(item['official'])))):
            audit.append(dict(e,reconciliation='initial-or-lower-bound'))
        else:
            active.append(e)
    return active, audit


GUIDE = 'https://erasmus-plus.ec.europa.eu/erasmus-programme-guide'


def guide_context(item, cache, fetch):
    host, path = canonical(item.get('official'))
    if host != 'erasmus-plus.ec.europa.eu' or not path.startswith('/programme-guide/part-b/'):
        return {}
    if ('edition', GUIDE) not in cache:
        from bs4 import BeautifulSoup
        from hashlib import sha256
        try:
            raw, final, _ = fetch(GUIDE)
            text = ' '.join(BeautifulSoup(raw,'html.parser').stripped_strings)
            match = re.search(r'The Programme Guide is an integral part of the (20\d\d) Erasmus\+ Call for Proposals',text,re.I)
            context = {}
            if match and canonical(final) == canonical(GUIDE):
                context = dict(year=match[1], url=final, quote=match[0], sha256=sha256(raw).hexdigest())
            cache['edition',GUIDE] = context
        except (OSError,ValueError):
            return {}
    context = cache['edition',GUIDE]
    years = set(re.findall(r'\b20\d\d\b',item.get('title','')))
    return context if not years or years == {context.get('year')} else {}


def guide_deadlines(text, context):
    if not context:
        return []
    pattern = (r'(?:submit their grant applications? by(?: the following dates?:)?|'
               r'application deadline|application deadlines round 1 \(for all national agencies\):) '
               r'(\d{1,2} [a-z]+) at \d\d:\d\d:\d\d \([^)]*Brussels time\)')
    for m in re.finditer(pattern,text,re.I):
        value = ft.iso(m[1]+' '+context['year'])
        if value:
            yield dict(field='deadlineDate',value=value,quote=m[0],editionEvidence=context,
                       extractionMethod='clausola esplicita',scope='first-round')


def prior_fields(old, fresh, item):
    """Retire unscoped legacy extractions on migrated pages, retaining evidence."""
    host,path = canonical(item.get('official'))
    if host!='fondazioneconilsud.it' or not path.startswith('/bandi/'):
        return old
    if not any(d.get('status')=='letto' and canonical(d['url'])==(host,path)
               and not d.get('carriedForward') and not d.get('partial') for d in fresh['documents']):
        return old
    fields = dict(old.get('fields',{}))
    for key, field in list(fields.items()):
        refs = field.get('references',[])
        if refs and all(sibling(item['official'],e.get('url')) or
                        (canonical(e.get('url'))==(host,path) and
                         (e.get('method')=='HTML' or e.get('documentMethod')=='HTML')
                         and not e.get('noticeScoped')) for e in refs):
            fresh['temporalAudit'].append(dict(field=key,previous=field,reconciliation='legacy-unscoped-html'))
            del fields[key]
    return dict(old,fields=fields)


def paired_dates(text):
    """Repair a flattened two-column header before matching individual labels."""
    clock = r'([01]?\d|2[0-3])[:.]([0-5]\d)'
    pattern = (r'\bAPERTURA\s+SCADENZA\s+('+ft.DATE+r')\s+·\s+ore\s+'+clock+
               r'\s+('+ft.DATE+r')\s+·\s+ore\s+'+clock)
    def replace(m):
        start,end=ft.iso(m[1]),ft.iso(m[4])
        if not start or not end or start>end:
            return 'Date tabellari da verificare'
        return f'Apertura {m[1]} ore {m[2]}:{m[3]} Scadenza {m[4]} ore {m[5]}:{m[6]}'
    return re.sub(pattern,replace,text,flags=re.I)


# Reviewed source routes, never field values. Keep them ahead of stale pending links.
SUPPLEMENTS = {
    ('10', 'politichegiovanili.pcm.gov.it', '/comunicazione/avvisi-e-bandi/politiche-giovanili/fabbrica'):
        'https://www.politichegiovanili.gov.it/comunicazione/avvisi-e-bandi/politiche-giovanili/fabbrica/',
    ('45', 'youth.europa.eu', '/solidarity/organisations/calls-for-proposals_en'):
        'https://youth.europa.eu/sites/default/files/inline-files/european_solidarity_corps_guide_2027_EN.pdf',
}


def supplement(item):
    return SUPPLEMENTS.get((str(item.get('id')), *canonical(item.get('official'))))
