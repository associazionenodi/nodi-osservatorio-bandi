import unittest
from bs4 import BeautifulSoup
from update_bandi import deadline,candidates,canonical,assess,age_review,finance_evidence
class Tests(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(deadline("Scadenza: 21 gennaio 2027"),"2027-01-21")
        self.assertEqual(deadline("Scadenza: 21 gennaio 2027; scadenza: 22 gennaio 2027"),"")
        self.assertEqual(deadline("Pubblicato il 21 gennaio 2027"),"")
    def test_links(self):
        soup=BeautifulSoup('<main><a href="/bando-giovani">Bando per progetti giovani</a><a href="/esiti">Esiti bando per giovani</a><a href="https://other.example/bando">Bando di altro ente</a></main>',"html.parser")
        self.assertEqual(len(list(candidates(soup,"https://example.org/bandi"))),1)
    def test_application_links_without_deadline(self):
        soup=BeautifulSoup('<main><a href="/presenta">Presenta il tuo progetto</a><a href="/esiti">Esiti bando per giovani</a></main>',"html.parser")
        self.assertEqual(list(candidates(soup,"https://example.org/bandi")),[("Presenta il tuo progetto","https://example.org/presenta")])
    def test_canonical(self):
        self.assertEqual(canonical("https://www.example.org/a/?x=1"),"https://example.org/a")
    def test_assess(self):
        r=assess("Bando cultura e formazione. Beneficiari: APS iscritte al RUNTS.")
        self.assertEqual(r["category"],"Cultura")
        self.assertIn("RUNTS",r["eligibilityEvidence"])
        self.assertIn("d, g",r["statuto"])
    def test_pdf_link(self):
        soup=BeautifulSoup('<main><a href="/avviso.pdf">Avviso pubblico per giovani</a></main>',"html.parser")
        self.assertEqual(len(list(candidates(soup,"https://example.org/bandi"))),1)
    def test_age(self):
        self.assertIn("non è raggiunta",age_review("costituiti da almeno 2 anni","2027-03-09"))
        self.assertIn("è raggiunta",age_review("iscritti al RUNTS da almeno 1 anni","2027-03-09"))
    def test_finance_evidence(self):
        r=finance_evidence("Dotazione complessiva 25 milioni di euro. Il contributo massimo concedibile è di 150.000 euro per progetto. Il contributo copre il 90% dei costi ammissibili. Cofinanziamento minimo del 10%.")
        self.assertEqual(r["max"]["value"],"€ 150.000")
        self.assertEqual(r["grant"]["value"],"90%")
        self.assertEqual(r["co"]["value"],"10%")
        self.assertEqual(finance_evidence("Dotazione complessiva 25 milioni di euro"),{})
        self.assertTrue(finance_evidence("Contributo massimo € 100.000. Contributo massimo € 150.000.")["max"]["conflict"])
if __name__=="__main__": unittest.main()
