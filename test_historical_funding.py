import unittest
import historical_funding as h
class HistoricalTests(unittest.TestCase):
    def test_stats(self):
        rows=[dict(beneficiary=str(i),project="A",year=2024,legalForm="APS",approved=a,paid=0,page=2,source="https://example.org/report") for i,a in enumerate([60000,110000,150000,225000])]
        r=h.summarize(rows+rows,"APS")
        self.assertEqual((r["count"],r["maximum"],r["median"],r["mean"]),(4,225000,130000,136250))
    def test_missing_not_invented(self):
        x={"id":32,"fascicolo":{"fields":{"max":{"status":"Non individuato","references":[],"value":None}}}}
        r=h.apply([x],{"32":{"missing":{"max":{"status":"Non applicabile","source":"https://example.org"}}}})
        self.assertEqual(x["fascicolo"]["fields"]["max"]["status"],"Non individuato")
        self.assertEqual(r["documentedResponsePercent"],0)
    def test_documented_absence(self):
        x={"id":1,"fascicolo":{"fields":{"max":{"status":"Non individuato","references":[],"value":None}}}}
        r=h.apply([x],{"1":{"missing":{"max":{"status":"Esplicitamente non previsto","source":"https://example.org","quote":"Nessun limite massimo","reviewed":"2026-12-04","evidenceStatus":"direct"}}}})
        self.assertEqual(r["documentedResponsePercent"],100)
        self.assertIsNone(x["fascicolo"]["fields"]["max"]["value"])
    def test_inventory_global_limit_and_fairness(self):
        import time
        ledger={str(i):{"reportUrls":[f"https://example.org/{i}/{j}.pdf" for j in range(3)]} for i in range(5)}
        calls=[]
        def fetch(url):
            calls.append(url)
            return b"%PDF-1.4",url,"application/pdf"
        result=h.discover_reports(ledger,fetch,time.monotonic()+10,max_reports=3)
        self.assertEqual(len(calls),3)
        self.assertEqual([len(v) for v in result.values()],[1,1,1,0,0])
    def test_project_index_discovery(self):
        import time
        def fetch(url):
            if url.endswith(".pdf"):return b"%PDF-1.4",url,"application/pdf"
            return b'<a href="/esiti.pdf">Graduatoria</a><a href="https://other.org/esiti.pdf">Esiti</a>',url,"text/html"
        result=h.discover_reports({"1":{"projectIndex":"https://example.org/projects"}},fetch,time.monotonic()+10)
        self.assertEqual(len(result["1"]),1)
        self.assertEqual(result["1"][0]["url"],"https://example.org/esiti.pdf")
