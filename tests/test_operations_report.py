import json
import tempfile
import unittest
from pathlib import Path
from core.operations_report import report
from core.drafts import create_draft
from core.news_watch import store

class OperationsReportTests(unittest.TestCase):
    def test_status_privacy_and_counts(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"status.sqlite3"
            create_draft("private editorial material",path)
            store([("nist-standards","https://www.nist.gov/synthetic-only","Private test headline","",1)],path)
            r=report(path)
            self.assertEqual(r["draft_counts"],{"pending":1})
            self.assertEqual(r["reference_counts"],{"nist-standards":1})
            self.assertFalse(r["publication_enabled"])
            self.assertNotIn("private editorial material",json.dumps(r))
            self.assertNotIn("synthetic-only",json.dumps(r))
    def test_empty_queue(self):
        with tempfile.TemporaryDirectory() as td:
            r=report(Path(td)/"empty.sqlite3")
            self.assertEqual(r["draft_counts"],{})
            self.assertEqual(r["reference_counts"],{})
            self.assertIsNone(r["last_new_reference_unix"])
