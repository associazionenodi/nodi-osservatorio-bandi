import unittest,datetime
import strategic_funding as s
class StrategicTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(s.decision({})["state"],"DA VERIFICARE")
    def test_block(self):
        c={"source":"https://example.org","quote":"required","reviewed":"2026-12-01","status":"unmet"}
        self.assertEqual(s.decision({},{"conditions":[c]})["state"],"NO GO")
    def test_partial(self):
        c={"source":"https://example.org","quote":"required","reviewed":"2026-12-01","status":"met"}
        self.assertEqual(s.decision({},{"conditions":[c]})["state"],"DA VERIFICARE")
    def test_alias(self):
        data=[{"id":10},{"id":"auto-7cd6bf9b22df0c2cfb83"}]
        self.assertEqual(s.apply(data,{})["duplicates"],1)
