import unittest
import traceability as t
class TraceTests(unittest.TestCase):
    def test_protocol(self):
        self.assertEqual(len(t.FIELDS),60)
        f=t.build({}, {}, {})
        self.assertEqual(len(f["fields"]),60)
        self.assertFalse(f["complete"])
        self.assertEqual(f["fields"]["max"]["status"],"Da analizzare")
    def test_evidence(self):
        r=t.scan("Contributo massimo € 150.000. Cofinanziamento minimo 20%.","Art. 7","https://example.org/bando.pdf",12,"allegato","abc","2026-12-02")
        self.assertEqual(r["max"][0]["page"],12)
        self.assertIn("150.000",r["max"][0]["quote"])
        self.assertEqual(r["max"][0]["status"],"Estratto automaticamente")
        f=t.build({},{"protocolHits":r,"checked":"2026-12-02"}, {})
        self.assertEqual(f["fields"]["max"]["status"],"Estratto automaticamente")
    def test_conflict(self):
        f=t.build({},{"fields":{"max":{"conflict":True}}}, {})
        self.assertEqual(f["fields"]["max"]["status"],"Discordante")
    def test_source_error(self):
        f=t.build({},{"checked":"2026-12-02","documents":[{"status":"errore"}]}, {})
        self.assertEqual(f["fields"]["max"]["status"],"Fonte non accessibile")
    def test_ledger(self):
        v={"value":"80%","source":"https://example.org/bando.pdf","quote":"Contributo 80%","reviewed":"2026-12-02"}
        f=t.build({}, {}, {"grant":v})
        self.assertEqual(f["fields"]["grant"]["status"],"Revisione registrata")
        self.assertFalse(f["complete"])
    def test_document(self):
        self.assertEqual(t.doc_kind("https://example.org/proroga.pdf","allegato"),"Rettifica / proroga")
