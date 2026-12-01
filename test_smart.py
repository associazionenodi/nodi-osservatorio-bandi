import unittest
import smart_funding as s
class SmartTests(unittest.TestCase):
    def test_profile(self):
        self.assertEqual(len(s.PROFILE["activities"]),16)
        self.assertEqual(s.PROFILE["activities"]["c"],"Ambiente")
    def test_preserve(self):
        old={"fields":{"max":{"value":"€ 100","references":[{"url":"https://example.org"}]}}}
        self.assertTrue(s.preserve(old,{"fields":{}})["fields"]["max"]["carriedForward"])
        self.assertTrue(s.preserve(old,{"fields":{"max":{"value":"€ 200"}}})["fields"]["max"]["conflict"])
    def test_no_fake_score(self):
        self.assertEqual(s.assess({})["alerts"],[])
        self.assertFalse(s.assess({})["hardBlock"])
    def test_ledger(self):
        self.assertNotIn("verifiedFields",s.apply_verified({"id":1},{"1":{"max":{"value":"100"}}}))
