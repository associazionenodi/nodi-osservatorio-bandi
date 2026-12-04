import unittest
import financial_temporal as ft
class FinancialTemporalTests(unittest.TestCase):
    def values(self,text):
        return {x["field"]:x["value"] for x in ft.extract(text)}
    def test_deadline_it(self):
        self.assertEqual(self.values("Scadenza: 18 dicembre 2026 alle ore 12:00"),{"deadlineDate":"2026-12-18","closingTime":"12:00"})
    def test_deadline_en(self):
        self.assertEqual(self.values("Application deadline 18 February 2027 at 12:00"),{"deadlineDate":"2027-02-18","closingTime":"12:00"})
    def test_invalid_date(self):
        self.assertEqual(self.values("Scadenza 31 febbraio 2027 alle ore 12:00"),{})
    def test_no_invented_year(self):
        self.assertEqual(self.values("Scadenza 29 gennaio. Pubblicato nel 2026."),{})
    def test_publication_not_deadline(self):
        self.assertEqual(self.values("Pubblicato il 10 dicembre 2026; rendicontazione entro il 9 marzo 2027"),{})
    def test_time_before_date(self):
        self.assertEqual(self.values("le proposte dovranno essere inoltrate entro e non oltre le ore 11.59 ora di Roma (UTC +01) del 29 gennaio 2027"),{"deadlineDate":"2027-01-29","closingTime":"11:59"})
    def test_proposal_deadline(self):
        self.assertEqual(self.values("Hai tempo fino al 7 dicembre 2026 per inviare la tua proposta progettuale"),{"deadlineDate":"2026-12-07"})
    def test_interval(self):
        self.assertEqual(self.values("Le candidature potranno essere presentate dalle ore 12:00 del 4 novembre alle ore 12:00 del 18 dicembre 2026"),{"openingDate":"2026-11-04","deadlineDate":"2026-12-18","closingTime":"12:00"})
    def test_range(self):
        self.assertEqual(self.values("finanziamento compreso tra € 150.000,00 e € 250.000,00"),{"min":"€ 150.000","max":"€ 250.000"})
    def test_millions(self):
        self.assertEqual(self.values("mette a disposizione 25 milioni di euro"),{"budget":"€ 25.000.000"})
        self.assertEqual(self.values("dotazione complessiva circa € 9,5 milioni"),{"budget":"Circa € 9.500.000"})
    def test_unit_not_budget(self):
        self.assertEqual(self.values("mette a disposizione € 900 per partecipante"),{})
        self.assertEqual(self.values("coprendo € 900,00 a persona"),{"unitGrant":"€ 900 per partecipante"})
    def test_payment(self):
        self.assertEqual(self.values("anticipo del 40%; stato di avanzamento del 30%; saldo finale del 30%"),{"advance":"40%","sal":"30%","balance":"30%"})
        self.assertEqual(self.values("anticipo del 140%"),{})
    def test_costs_loans(self):
        self.assertEqual(self.values("massimale di spesa di € 2.000; prestito agevolato di € 10.000"),{"costLimit":"€ 2.000","loan":"€ 10.000"})
    def test_duration(self):
        self.assertEqual(self.values("durata tra i 18 e i 24 mesi"),{"duration":"18–24 mesi"})
        self.assertEqual(self.values("project duration between 12 and 36 months"),{"duration":"12–36 mesi"})
if __name__=="__main__":unittest.main()
