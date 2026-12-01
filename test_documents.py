import unittest
from document_intelligence import extract,specific
class DocumentTests(unittest.TestCase):
    def test_finance(self):
        r=extract(dict(text="Contributo massimo | € 100.000. Fondo perduto 90%. Cofinanziamento minimo 10%."))
        d={x["field"]:x.get("value") for x in r}
        self.assertEqual(d["max"],"€ 100.000")
        self.assertEqual(d["grant"],"90%")
        self.assertEqual(d["co"],"10%")
    def test_labels(self):
        r=extract(dict(text="Spese ammissibili: personale e attrezzature. Requisiti di partecipazione: ETS."))
        self.assertIn("costs",[x["field"] for x in r])
        self.assertIn("requirements",[x["field"] for x in r])
    def test_general(self):
        self.assertFalse(specific("https://infobandi.csvnet.it/home/bandi-attivi/"))
        self.assertTrue(specific("https://example.org/bando.pdf"))
