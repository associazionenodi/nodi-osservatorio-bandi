import unittest,datetime
import legal_intelligence as l
class LegalTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(l.age_result("2025-05-02",2,"years","2027-03-09"),("possibile requisito ostativo","2027-05-02"))
        self.assertEqual(l.age_result("2025-09-08",12,"months","2026-09-08")[0],"compatibile con profilo dichiarato")
        self.assertEqual(l.anniversary(datetime.date(2024,2,29),1,"years"),datetime.date(2025,2,28))
    def test_missing_anchor(self):
        self.assertEqual(l.age_result("2025-05-02",2,"years",None)[0],"data di riferimento da verificare")
    def test_exception(self):
        c=list(l.clauses("Enti costituiti da almeno due anni, salvo cooperative."))
        self.assertEqual(c[0]["status"],"eccezione o criterio premiale da interpretare")
    def test_role(self):
        c={"field":"constitutionAge","role":"capofila","amount":2,"unit":"years","anchor":"scadenza","referenceDate":"2027-03-09","source":"https://example.org/call","quote":"coordinator age","reviewed":"2026-12-04"}
        r=l.assess({"id":1},{"conditions":[c]})
        self.assertTrue(r["roles"]["capofila"]["status"].startswith("OSTACOLO"))
        self.assertEqual(r["roles"]["partner"]["status"],"DA VERIFICARE")
        self.assertFalse(r["complete"])
    def test_runts(self):
        c=list(l.clauses("Enti iscritti al RUNTS da almeno 12 mesi alla scadenza."))
        self.assertEqual(c[0]["field"],"runtsAge")
        self.assertEqual(c[0]["amount"],12)
