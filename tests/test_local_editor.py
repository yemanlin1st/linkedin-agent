import io
import json
import tempfile
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from core import local_editor as e

class LocalEditorTests(unittest.TestCase):
    def test_invalid_topic(self):
        with self.assertRaises(ValueError): e.compose("", "facts")
    def test_invalid_language(self):
        with self.assertRaises(ValueError): e.compose("Topic","facts","de")
    def test_invalid_facts(self):
        with self.assertRaises(ValueError): e.compose("Topic","x"*1401)
    def test_local_only(self):
        with patch("urllib.request.urlopen",return_value=io.BytesIO(json.dumps({"done":True,"response":"Draft"}).encode())) as m:
            self.assertEqual(e.compose("Topic","facts"),"Draft")
            self.assertEqual(m.call_args.args[0].full_url,"http://127.0.0.1:11434/api/generate")
    def test_incomplete(self):
        with patch("urllib.request.urlopen",return_value=io.BytesIO(b'{"done":false,"response":"partial"}')):
            with self.assertRaises(RuntimeError): e.compose("Topic","facts")
    def test_no_fallback(self):
        with patch("urllib.request.urlopen",side_effect=TimeoutError) as m:
            with self.assertRaises(TimeoutError): e.compose("Topic","facts")
            self.assertEqual(m.call_count,1)
    def test_busy(self):
        e._LOCK.acquire()
        try:
            with self.assertRaises(RuntimeError): e.compose("Topic","facts")
        finally: e._LOCK.release()
    def test_persistence_pending(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ,{"AGENT_DB_PATH":str(Path(d)/"test.db")}):
                with patch.object(e,"compose",return_value="A draft"):
                    result=e.generate_draft("Topic","facts")
                    self.assertEqual(result["status"],"pending")
