import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

class StudioTests(unittest.TestCase):
    def test_static_and_private_boundaries(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{"AGENT_DB_PATH":str(Path(td)/"db.sqlite3"),"AGENT_RUN_TOKEN":secrets.token_urlsafe(48),"ENABLE_GENERATION":"false","ENABLE_SCHEDULER":"false"}):
            from api.main import app
            with TestClient(app) as c:
                r=c.get("/studio")
                self.assertEqual(r.status_code,200)
                self.assertIn("LinkedIn Studio",r.text)
                self.assertIn("frame-ancestors 'none'",r.headers["content-security-policy"])
                self.assertEqual(r.headers["cache-control"],"no-store")
                self.assertNotIn(os.environ["AGENT_RUN_TOKEN"],r.text)
                j=c.get("/studio.js")
                self.assertEqual(j.status_code,200)
                self.assertNotIn("localStorage",j.text)
                self.assertNotIn("sessionStorage",j.text)
                self.assertEqual(c.get("/drafts").status_code,403)
                self.assertEqual(c.get("/watch/candidates").status_code,403)
                auth={"Authorization":"Bearer "+os.environ["AGENT_RUN_TOKEN"]}
                self.assertEqual(c.get("/drafts",headers=auth).json(),[])
                self.assertFalse(c.get("/health").json()["publication_enabled"])
