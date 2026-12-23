import unittest
from datetime import datetime,timezone
from core.editorial_intel import rank

NOW=datetime(2026,12,23,tzinfo=timezone.utc)
def item(title,date="2026-12-22T00:00:00Z",url="https://example.org/1"):
    return dict(title=title,published=date,url=url,source="fixture")

class EditorialIntelTests(unittest.TestCase):
    def test_categories_and_gate(self):
        r=rank([item("AI security risk")],NOW)[0]
        self.assertIn("ai",r["topics"])
        self.assertIn("cybersecurity",r["topics"])
        self.assertTrue(r["source_review_required"])
        self.assertFalse(r["published_verified"])
    def test_irrelevant(self):
        self.assertEqual(rank([item("Holiday recipes")],NOW),[])
    def test_word_boundary(self):
        self.assertEqual(rank([item("Chair sales")],NOW),[])
    def test_future_excluded(self):
        self.assertEqual(rank([item("AI","2027-01-01T00:00:00Z")],NOW),[])
    def test_freshness(self):
        r=rank([item("AI","2026-01-01T00:00:00Z","https://example.org/old"),item("AI")],NOW)
        self.assertEqual(r[0]["url"],"https://example.org/1")
    def test_unknown_date(self):
        r=rank([item("AI","unknown")],NOW)[0]
        self.assertIsNone(r["age_days"])
    def test_limit(self):
        with self.assertRaises(ValueError): rank([],NOW,0)
