import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core.news_watch import store
from core.drafts import list_drafts
from core.source_drafts import source_draft,provenance
from core.backup import snapshot,verify_restore

class SourceBackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"db.sqlite"
        self.url="https://www.nist.gov/example"
        store([("nist-standards",self.url,"Engineering quality","2026-12-23",1)],self.path)
    def test_review_required(self):
        with self.assertRaises(ValueError): source_draft(self.url,"Notes","fr",False,self.path)
    def test_unknown_source(self):
        with self.assertRaises(ValueError): source_draft("https://unknown.test","Notes","fr",True,self.path)
    @patch("core.source_drafts.compose",return_value="Draft")
    def test_binding(self,mock):
        r=source_draft(self.url,"Reviewed notes","fr",True,self.path)
        self.assertEqual(r["status"],"pending")
        self.assertEqual(provenance(r["id"],self.path)["evidence_sha256"],r["evidence_sha256"])
        self.assertEqual(len(list_drafts(self.path)),1)
    @patch("core.source_drafts.compose",return_value="Draft")
    def test_duplicate(self,mock):
        source_draft(self.url,"Reviewed notes","fr",True,self.path)
        with self.assertRaises(ValueError): source_draft(self.url,"Reviewed notes","fr",True,self.path)
        self.assertEqual(len(list_drafts(self.path)),1)
        self.assertEqual(mock.call_count,1)
    @patch("core.source_drafts.compose",side_effect=RuntimeError)
    def test_generation_failure(self,mock):
        with self.assertRaises(RuntimeError): source_draft(self.url,"Notes","fr",True,self.path)
        self.assertEqual(list_drafts(self.path),[])
    @patch("core.source_drafts.compose",return_value="Draft")
    def test_restore(self,mock):
        source_draft(self.url,"Notes","en",True,self.path)
        b=snapshot(self.path,Path(self.tmp.name)/"backups")
        result=verify_restore(b)
        self.assertEqual(result["counts"],{"drafts":1,"news_items":1,"draft_provenance":1})
        self.assertEqual(b.stat().st_mode & 0o777,0o600)

    def test_backup_limit_preserves_existing(self):
        directory=Path(self.tmp.name)/"bounded"
        first=snapshot(self.path,directory,max_copies=1)
        with self.assertRaises(RuntimeError): snapshot(self.path,directory,max_copies=1)
        self.assertTrue(first.exists())
        self.assertEqual(len(list(directory.glob("drafts-*.sqlite3"))),1)
