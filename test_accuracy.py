import unittest
from unittest.mock import patch
import accuracy as a
import document_intelligence as d

HOST = 'https://www.fondazioneconilsud.it'
URL = HOST + '/bandi/ambiente/'
OTHER = HOST + '/bandi/salute/'


class AccuracyTests(unittest.TestCase):
    def test_related_and_attachment(self):
        html = """<body><main class="bando-detail">Bando ambiente
        <section class="bandi-correlati"><article class="bando-card">
        Scadenza 30 giugno 2024 <a href="/altro.pdf">Bando</a></article></section>
        <a href="/ok.pdf">Allegato</a></main></body>"""
        text, links = d.links(html, URL)
        self.assertIn('ambiente',text)
        self.assertNotIn('giugno',text)
        self.assertEqual(links,[HOST+'/ok.pdf'])

    def test_cached_redirect_and_pending(self):
        page = dict(page=None,method='HTML',tables=0,text='Il Bando è scaduto il 9 marzo 2025 '+('x'*80))
        other = dict(page,text='Scadenza 12 gennaio 2025')
        redirect = HOST+'/redirect'
        cache = {URL:(URL,'a',[page],1,[]),redirect:(OTHER,'b',[other],1,[])}
        item = dict(official=URL,documents=[redirect],documentReview=dict(pendingDocuments=[dict(url=OTHER,role='allegato')]))
        with patch.object(d,'fetch_bytes',side_effect=AssertionError):
            review=d.review(item,cache,float('inf'))
        self.assertEqual(review['fields']['deadlineDate']['value'],'2025-03-09')
        self.assertEqual(len(review['temporalAudit']),2)
        self.assertEqual(review['pendingDocuments'],[])

    def test_prior(self):
        old={'fields':{'budget':dict(value='€ 400',references=[dict(url=URL,method='HTML')])}}
        fresh=dict(documents=[],temporalAudit=[])
        self.assertIs(a.prior_fields(old,fresh,dict(official=URL)),old)
        fresh['documents']=[dict(status='letto',url=URL)]
        self.assertFalse(a.prior_fields(old,fresh,dict(official=URL))['fields'])
        self.assertEqual(fresh['temporalAudit'][0]['previous']['value'],'€ 400')

    def test_edition(self):
        raw=b'The Programme Guide is an integral part of the 2028 Erasmus+ Call for Proposals'
        item=dict(official='https://erasmus-plus.ec.europa.eu/programme-guide/part-b/example')
        cache={}
        ctx=a.guide_context(item,cache,lambda u:(raw,u,'text/html'))
        phrase='Application deadline 18 February at 12:00:00 (midday Brussels time)'
        self.assertEqual(list(a.guide_deadlines(phrase,ctx))[0]['value'],'2028-02-18')
        self.assertFalse(a.guide_context(dict(item,title='Erasmus 2026'),cache,None))
        self.assertFalse(list(a.guide_deadlines(phrase,{})))

    def test_dates(self):
        for text, value in [('Le proposte dovranno essere inviate esclusivamente on line , entro il 21 marzo 2026','2026-03-21'),
                            ('Le proposte dovranno essere presentate on line, attraverso il portale A entro il 31 agosto 2025','2025-08-31'),
                            ('Submission Deadline January 14, 2027','2027-01-14')]:
            self.assertEqual(a.clauses(text)[0]['value'],value)
        self.assertFalse(a.clauses('Rendicontazione entro il 28 luglio 2025'))
        self.assertFalse(a.clauses('Il bando scade il 31 aprile 2027'))

    def test_budget(self):
        self.assertEqual(a.clauses('Risorse 7.000.000 € Condividi sui social',URL)[0]['value'],'€ 7.000.000')
        summary=dict(value='Circa € 2.500.000',scope='current-approximate',url=URL,quote='circa 2,5 milioni')
        exact=dict(value='€ 2.480.000',scope='regulation-total',url=HOST+'/bando.pdf')
        self.assertEqual(a.budget_scope(dict(official=URL),[summary,exact])[0],[exact])
        for other in (dict(exact,value='€ 2.100.000'),dict(exact,url='https://example.org/other.pdf')):
            self.assertEqual(len(a.budget_scope(dict(official=URL),[summary,other])[0]),2)

    def test_window(self):
        phrase='Domande dalle ore 12:00 del 1 marzo 2027 fino alle ore 16:00 del 2 aprile 2027'
        self.assertEqual([x['value'] for x in a.clauses(phrase)],['2027-03-01','2027-04-02','16:00'])
        self.assertFalse(a.clauses(phrase.replace('16:00','25:00')))

    def test_requirements(self):
        self.assertFalse(a.clauses('Non è rivolto ad enti erogatori e a soggetti del non profit'))
        self.assertFalse(a.clauses('Partenariato facoltativo'))
        self.assertIn('procedure',[e['field'] for e in d.extract(dict(text='Procedura a sportello'))])
        self.assertEqual(a.clauses('Awards are between $5,000 and $8,000 for up to 6 months'),[])

    def test_table(self):
        text='APERTURA SCADENZA 7 marzo 2026 · ore 12.00 9 giugno 2026 · ore 16.30'
        values={(e['field'],e.get('value')) for e in d.extract(dict(text=text))}
        self.assertIn(('deadlineDate','2026-06-09'),values)
        self.assertNotIn(('deadlineDate','2026-03-07'),values)
        self.assertIn(('closingTime','16:30'),values)

    def test_pdf_https(self):
        text='<body><a href="http://fondazioneconilsud.it/a.pdf">Avviso</a></body>'
        self.assertEqual(d.links(text,URL)[1],['https://fondazioneconilsud.it/a.pdf'])

    def test_procedure(self):
        self.assertFalse(a.clauses('Pubblicazioni in ordine cronologico'))
        phrase="Si procede in ordine cronologico all'esame delle proposte fino ad esaurimento delle risorse"
        self.assertEqual(a.clauses(phrase)[0]['value'],'A sportello')

    def test_participation_window(self):
        phrase='1 ottobre 2026 – 3 gennaio 2027: presentazione delle richieste di partecipazione al bando'
        self.assertEqual([x['value'] for x in a.clauses(phrase)],['2026-10-01','2027-01-03'])

    def test_supplement_priority(self):
        official='https://youth.europa.eu/solidarity/organisations/calls-for-proposals_en/'
        item=dict(id=45,title='Squadre in aree prioritarie',official=official,
                  documentReview=dict(pendingDocuments=[dict(url=official+str(i),role='pending') for i in range(25)]))
        pdf=a.supplement(item)
        self.assertIsNone(a.supplement(dict(item,id=46)))
        self.assertIsNone(a.supplement(dict(item,official=URL)))
        page=dict(page=63,method='testo',tables=0,text='Part B – Volunteering Teams in High Priority Areas Proposals must be submitted by 12 March 2027 at 17.00 (Brussels time)')
        with patch.object(d,'fetch_bytes',side_effect=OSError):
            result=d.review(item,{pdf:(pdf,'abc',[page],1,[])},float('inf'))
        self.assertEqual(result['fields']['deadlineDate']['value'],'2027-03-12')
        self.assertEqual(len(result['documents']),16)
