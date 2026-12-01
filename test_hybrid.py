import unittest
import hybrid_funding as h
class HybridTests(unittest.TestCase):
    def test_domain(self):
        self.assertEqual(h.adapter("https://bandi.sportesalute.eu/bandi/1"),"Sport e Salute")
        self.assertEqual(h.adapter("https://sportesalute.eu.example.org"),"generico")
    def test_range(self):
        rows=h.extract("L'importo del finanziamento richiesto deve essere compreso tra un minimo di 150.000 euro e un massimo di 250.000 euro.","https://bandi.sportesalute.eu")
        self.assertEqual([(x["field"],x["value"]) for x in rows],[("min","€ 150.000"),("max","€ 250.000")])
    def test_questionnaire(self):
        self.assertEqual(h.questionnaire({"fields":{}})["max"]["status"],"non rilevato")
