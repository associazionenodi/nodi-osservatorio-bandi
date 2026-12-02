import unittest,datetime
import data_quality as q
class QualityTests(unittest.TestCase):
    def test_candidate(self):
        self.assertEqual(q.classify({"date":"2027-01-01"})["status"],"Da verificare")
    def test_open(self):
        self.assertEqual(q.classify({"verifiedFields":{"openingDate":{"value":"2026-01-01"},"deadlineDate":{"value":"2027-01-01"}}},datetime.date(2026,12,2))["status"],"Aperto")
    def test_expired(self):
        self.assertEqual(q.classify({"verifiedFields":{"deadlineDate":{"value":"2026-01-01"}}},datetime.date(2026,12,2))["status"],"Scaduto")
