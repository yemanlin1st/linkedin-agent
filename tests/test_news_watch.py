import tempfile
import unittest
from pathlib import Path
from core.news_watch import parse,store,list_items

RSS=b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Example</title><link>https://www.nist.gov/</link><description>Test</description>
<item><title>Sample update</title><link>https://www.nist.gov/news/example</link><pubDate>Wed, 23 Dec 2026 12:00:00 GMT</pubDate></item>
<item><title>External</title><link>https://example.org/untrusted</link></item>
</channel></rss>"""

class NewsWatchTests(unittest.TestCase):
    def test_source(self):
        with self.assertRaises(ValueError): parse("unknown",RSS)
    def test_domain_filter(self):
        rows=parse("nist-cyber",RSS)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][2],"Sample update")
    def test_no_xml_entities(self):
        with self.assertRaises(ValueError): parse("nist-cyber",b'<!DOCTYPE rss>'+RSS)
    def test_invalid_xml(self):
        with self.assertRaises(ValueError): parse("nist-cyber",b'not a feed')
    def test_size_bound(self):
        with self.assertRaises(ValueError): parse("nist-cyber",b'x'*2000001)
    def test_persistence_and_dedup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.sqlite"
            rows=parse("nist-cyber",RSS)
            self.assertEqual(store(rows,path),1)
            self.assertEqual(store(rows,path),0)
            self.assertEqual(len(list_items(path)),1)

    def test_source_specific_domains(self):
        uk=RSS.replace(b"www.nist.gov",b"www.ncsc.gov.uk")
        self.assertEqual(len(parse("ncsc-uk",uk)),1)
        self.assertEqual(len(parse("nist-cyber",uk)),0)
        self.assertEqual(len(parse("ncsc-uk",RSS)),0)

    def test_transient_retry(self):
        from unittest.mock import patch
        from core.news_watch import fetch_with_retry
        with patch("core.news_watch.fetch",side_effect=[TimeoutError(),[]]) as f, patch("core.news_watch.time.sleep"):
            self.assertEqual(fetch_with_retry("nist-cyber"),[])
            self.assertEqual(f.call_count,2)
    def test_persistent_failure(self):
        from unittest.mock import patch
        from core.news_watch import fetch_with_retry
        with patch("core.news_watch.fetch",side_effect=TimeoutError) as f, patch("core.news_watch.time.sleep"):
            with self.assertRaises(TimeoutError): fetch_with_retry("nist-cyber")
            self.assertEqual(f.call_count,2)
    def test_invalid_feed_not_retried(self):
        from unittest.mock import patch
        from core.news_watch import fetch_with_retry
        with patch("core.news_watch.fetch",side_effect=ValueError) as f:
            with self.assertRaises(ValueError): fetch_with_retry("nist-cyber")
            self.assertEqual(f.call_count,1)
