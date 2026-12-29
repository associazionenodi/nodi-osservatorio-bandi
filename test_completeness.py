import datetime as dt
import unittest
from unittest.mock import patch
import completeness as c
import document_intelligence as d

class CompletenessTests(unittest.TestCase):
    def test_share(self):
        text='The maximum co-financing rate is 65% of the total eligible costs.'
        self.assertEqual([(x['field'],x['value']) for x in c.explicit(text)],[('grant','65%')])

    def test_money(self):
        text='The available budget is EUR 1 800 000. Each project can apply for up to EUR 120 000.'
        self.assertEqual([x['value'] for x in c.explicit(text)],['€ 1.800.000','€ 120.000'])
        self.assertFalse(c.explicit('The available budget is EUR 1 200 million.'))

    def test_dates(self):
        self.assertFalse(c.explicit('Opening: 22 October 2026 Closing: 12 January 2026'))
        self.assertEqual(len(c.explicit('Opening: 22 October 2026 • Closing: 12 January 2027')),2)
        self.assertFalse(c.explicit('They will reopen on January 1st, 2027'))

    def test_retry(self):
        today=dt.date(2026,12,29)
        state={}
        for i in range(3):
            state=c.next_attempt({'url':'https://example.org/a'},state,today)
            self.assertTrue(c.blocked(state,today))
            today+=dt.timedelta(days=2**i)
        self.assertTrue(c.blocked(state,today))

    def test_rediscovered_blocked_attachment(self):
        url='https://example.org/call'
        pdf=url+'.pdf'
        item=dict(official=url,documentReview={'pendingDocuments':[dict(url=pdf,role='allegato',manual=True,attempts=3)]})
        cache={url:(url,'abc',[dict(text='x '*100,method='HTML',page=None,tables=0)],1,[pdf])}
        with patch.object(d,'fetch_bytes') as fetch:
            result=d.review(item,cache,float('inf'))
        fetch.assert_not_called()
        self.assertTrue(result['pendingDocuments'][0]['manual'])

    def test_other_issuer(self):
        x=dict(id='auto-a',source='Ente',title='Bando sostegno alle giovani imprese locali',url='https://example.org/bando-sostegno-alle-giovani-imprese-locali')
        self.assertIsNone(c.candidate(x,[dict(name='Ente',url='https://altro.org')]))
        self.assertEqual(c.candidate(x,[dict(name='Ente',url='https://example.org')]),x['url'])

    def test_edition(self):
        rows=[dict(id=y,official='https://issuer.org/'+y,title='Bando sport per tutti '+y,funder='E') for y in ('2025','2026')]
        c.edition_index(rows)
        self.assertEqual(rows[1]['previousEditions'][0]['year'],'2025')
        self.assertNotIn('previousEditions',rows[0])

    def test_unknown(self):
        x={'fascicolo':{'fields':{'max':dict(status='Non individuato',references=[])}}}
        c.describe(x,{})
        self.assertEqual(x['completeness']['status']['max'],'Da recuperare')
        self.assertEqual(x['completeness']['eligibility'],'Informazioni insufficienti')

    def test_role(self):
        def proof(status):
            return dict(complete=True,conditions=[dict(source='https://issuer.org/call',quote='test',reviewed='2026-12-29',status=status)])
        x=dict(fascicolo=dict(fields={}),dataQuality=dict(status='Aperto'))
        c.describe(x,dict(roles=dict(capofila=proof('unmet'),partner=proof('met'))))
        self.assertEqual(x['completeness']['eligibility'],'Solo partner')

    def test_eu_share_end_to_end(self):
        url='https://digital-strategy.ec.europa.eu/en/funding/call'
        text='The maximum co-financing rate is 65% of the total eligible costs. This means that applicants need to co-finance their projects.'
        cache={url:(url,'abc',[dict(text=text,method='HTML',page=None,tables=0)],1,[])}
        review=d.review(dict(official=url),cache,float('inf'))
        self.assertEqual(review['fields']['grant']['value'],'65%')
        self.assertFalse(review['fields']['co'].get('value'))
        old=dict(fields=dict(co=dict(value='65%',references=[dict(url=url,quote=text,field='co',value='65%')])))
        self.assertNotIn('co',c.prior(old)['fields'])
        self.assertIn('co',old['fields'])
