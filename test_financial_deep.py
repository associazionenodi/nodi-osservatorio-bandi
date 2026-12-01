import unittest
import financial_deep as d
class FinancialTests(unittest.TestCase):
    def test_money(self):
        for raw in ("€ 100.000", "100,000 EUR", "100 mila euro", "EUR 100 000"):
            self.assertEqual(d.scan(raw)[0]["value"],"€ 100.000")
    def test_context(self):
        for raw,field in [("Dotazione finanziaria: 5 milioni euro","budget"),("Contributo massimo: EUR 150000","max"),("Costo massimo del progetto: € 200000","projectCost"),("Anticipo: 40%","advanceRate"),("Cofinanziamento: 20%","co"),("Fondo perduto: 80%","grant")]:
            self.assertEqual(d.scan(raw)[0]["field"],field)
    def test_unknown(self):
        self.assertEqual(d.scan("€ 250000")[0]["field"],"unclassified")
        self.assertEqual(d.scan("USD 500")[0]["value"],"USD 500")
    def test_multiple(self):
        rows=d.scan("Dotazione finanziaria: € 5000000; contributo massimo: € 100000; anticipo: 40%")
        self.assertEqual([x["field"] for x in rows],["budget","max","advanceRate"])
