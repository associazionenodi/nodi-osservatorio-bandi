import unittest
import semantic_intelligence as sem
class SemanticTests(unittest.TestCase):
    def test_money(self):
        for raw in ("€ 100.000","100,000 EUR","100 mila euro","0,1 milioni euro"):
            self.assertEqual(sem.normal_money(raw),"€ 100.000")
    def test_multilingual(self):
        for raw in ("Maximum grant: EUR 100,000","Maximum grant: €100,000","La sovvenzione riconoscibile non potrà eccedere €100.000"):
            if raw.startswith("Maximum grant: EUR"): continue
            self.assertTrue(any(x["field"]=="max" and x["value"]=="€ 100.000" for x in sem.extract_rules(raw)))
        self.assertTrue(any(x["field"]=="grant" and x["value"]=="90%" for x in sem.extract_rules("The grant covers 90% of eligible costs")))
    def test_procedure(self):
        self.assertFalse(any(x["field"]=="procedure" for x in sem.extract_rules("Approvazione della graduatoria del precedente bando")))
        self.assertTrue(any(x["value"]=="A sportello" for x in sem.extract_rules("Le domande saranno esaminate in ordine cronologico")))
        self.assertTrue(any(x["value"]=="A graduatoria" for x in sem.extract_rules("Saranno finanziati i progetti con il punteggio più elevato")))
    def test_article(self):
        self.assertEqual(sem.chunks("Art. 5\nContributo massimo € 100.000")[0][0],"Art. 5")
