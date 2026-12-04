import unittest
import hybrid_research as h
class HybridResearchTests(unittest.TestCase):
    def test_lump_sums(self):
        r=h.contextual("There are three pre-defined lump sums grants available: EUR 120 000, EUR 250 000 and EUR 400 000.")
        self.assertEqual({x["field"]:x["value"] for x in r},{"min":"€ 120.000","max":"€ 400.000"})
    def test_coordinator(self):
        r=h.contextual("applicant/coordinator organisations must have been legally established at least 2 years before the application deadline.")
        self.assertEqual(r[0]["value"],"2 anni per il coordinatore")
    def test_no_manual_leak(self):
        d=[{"id":1,"verifiedFields":{"max":{"value":"€ 100"}},"documentReview":{"fields":{}}}]
        self.assertEqual(h.evaluate(d,{"1":{"max":{"value":"€ 100"}}})["counts"],{"missing":1})
    def test_conflict(self):
        d=[{"id":1,"documentReview":{"fields":{"max":{"conflict":True,"value":"€ 100"}}}}]
        self.assertEqual(h.evaluate(d,{"1":{"max":{"value":"€ 100"}}})["counts"],{"conflict":1})
    def test_queue(self):
        d=[{"id":1,"title":"Bando A","priority":"Alta","fascicolo":{"fields":{}}}]
        self.assertEqual(len(h.queue(d)[0]["missing"]),60)
