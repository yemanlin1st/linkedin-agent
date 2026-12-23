import tempfile
import unittest
from pathlib import Path
from core.drafts import create_draft, list_drafts, decide
class DraftTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"drafts.db"
    def tearDown(self):
        self.tmp.cleanup()
    def test_persistence(self):
        d=create_draft("Bonjour",self.path)
        self.assertEqual(list_drafts(self.path)[0]["id"],d["id"])
    def test_approval(self):
        d=create_draft("Draft",self.path)
        self.assertEqual(decide(d["id"],d["digest"],"approved",self.path)["status"],"approved")
    def test_replay(self):
        d=create_draft("Draft",self.path)
        decide(d["id"],d["digest"],"approved",self.path)
        with self.assertRaises(ValueError): decide(d["id"],d["digest"],"approved",self.path)
    def test_wrong_digest(self):
        d=create_draft("Draft",self.path)
        with self.assertRaises(ValueError): decide(d["id"],"bad","approved",self.path)
    def test_skip(self):
        d=create_draft("Draft",self.path)
        self.assertEqual(decide(d["id"],d["digest"],"skipped",self.path)["status"],"skipped")
    def test_empty(self):
        with self.assertRaises(ValueError): create_draft("  ",self.path)
    def test_length(self):
        with self.assertRaises(ValueError): create_draft("x"*3001,self.path)
    def test_wrong_id(self):
        with self.assertRaises(ValueError): decide("missing","bad","approved",self.path)
    def test_invalid_action(self):
        d=create_draft("Draft",self.path)
        with self.assertRaises(ValueError): decide(d["id"],d["digest"],"published",self.path)
if __name__=="__main__": unittest.main()
