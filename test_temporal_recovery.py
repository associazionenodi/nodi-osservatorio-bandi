import unittest
import temporal_recovery as t
class TemporalRecoveryTests(unittest.TestCase):
    def test_explicit_extension(self):
        self.assertEqual(t.extension_candidates("La scadenza è stata prorogata al 21 dicembre 2026.")[0]["value"],"2026-12-21")
    def test_same_page(self):
        url="https://example.org/call"
        item={"official":url,"title":"Bando 2026"}
        a={"url":url,"value":"2026-12-07","quote":"Scadenza 7 dicembre 2026"}
        b=dict(t.extension_candidates("La scadenza è prorogata al 21 dicembre 2026")[0],url=url)
        active,audit=t.reconcile(item,"deadlineDate",[a,b])
        self.assertEqual(active,[b])
        self.assertEqual(len(audit),1)
    def test_distinct_phase(self):
        url="https://example.org/call"
        a={"url":url,"value":"2026-12-07","quote":"Prima fase"}
        b=dict(t.extension_candidates("La scadenza è prorogata al 21 dicembre 2026")[0],url=url)
        self.assertEqual(len(t.reconcile({"official":url},"deadlineDate",[a,b])[0]),2)
    def test_edition_warning(self):
        a={"url":"https://example.org/volontariato-2024","value":"2024-12-07"}
        b={"url":"https://example.org/volontariato-2026","value":"2026-09-30"}
        active,audit=t.reconcile({"title":"Volontariato 2026"},"deadlineDate",[a,b])
        self.assertEqual(active,[b])
        self.assertEqual(audit[0]["reconciliation"],"possible-other-edition")
    def test_no_extension_inferred(self):
        self.assertEqual(t.extension_candidates("Pubblicato il 3 novembre 2025"),[])
    def test_new_deadline_english(self):
        self.assertEqual(t.extension_candidates("The new application deadline is 7 December 2026.")[0]["value"],"2026-12-07")
    def test_new_deadline_italian(self):
        self.assertEqual(t.extension_candidates("Nuova scadenza delle domande: 31 gennaio 2027.")[0]["value"],"2027-01-31")
    def test_other_date_not_extension(self):
        self.assertEqual(t.extension_candidates("Termine di rendicontazione prorogato al 21 dicembre 2026"),[])
    def test_related_grant_page_quarantined(self):
        official="https://example.org/bandi/circolare/"
        a={"url":official,"value":"2024-07-19"}
        b={"url":"https://example.org/bandi/sofigreen/","value":"2024-11-29"}
        active,audit=t.reconcile({"official":official},"deadlineDate",[a,b])
        self.assertEqual(active,[a])
        self.assertEqual(audit[0]["reconciliation"],"distinct-grant-page")
    def test_impossible_edition_date(self):
        a={"url":"https://example.org/bandi/beni","value":"2026-12-10"}
        active,audit=t.reconcile({"title":"Bando beni confiscati 2023","official":a["url"]},"deadlineDate",[a])
        self.assertEqual(active,[])
        self.assertEqual(audit[0]["reconciliation"],"date-outside-edition-window")
    def test_next_year_deadline_retained(self):
        a={"url":"https://example.org/bandi/cultura","value":"2027-01-31"}
        self.assertEqual(t.reconcile({"title":"Bando 2026","official":a["url"]},"deadlineDate",[a])[0],[a])
