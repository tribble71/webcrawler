import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

import deep_crawl


class CrawlHelpersTests(unittest.TestCase):
    def test_exact_hostname_filter_excludes_subdomains_and_similar_hosts(self):
        hostname_filter = deep_crawl.ExactHostnameFilter("example.com")

        self.assertTrue(hostname_filter.apply("https://example.com/page"))
        self.assertTrue(hostname_filter.apply("https://EXAMPLE.COM.:8443/page"))
        self.assertFalse(hostname_filter.apply("https://www.example.com/page"))
        self.assertFalse(hostname_filter.apply("https://notexample.com/page"))

    def test_output_directory_rejects_non_http_schemes_and_malformed_urls(self):
        with patch.object(deep_crawl, "CRAWLED_DIR", Path("/tmp/crawled")):
            for url in ("ftp://example.com", "https:///missing-host", "http://[::1"):
                with self.subTest(url=url):
                    with self.assertRaises(ValueError):
                        deep_crawl.output_directory(url)

    def test_output_directory_accepts_http_and_https(self):
        with patch.object(deep_crawl, "CRAWLED_DIR", Path("/tmp/crawled")):
            self.assertEqual(
                deep_crawl.output_directory("http://example.com"),
                Path("/tmp/crawled/example.com"),
            )
            self.assertEqual(
                deep_crawl.output_directory("https://example.com"),
                Path("/tmp/crawled/example.com"),
            )

    def test_get_depth_defaults_when_metadata_is_missing_or_none(self):
        self.assertEqual(deep_crawl.get_depth(SimpleNamespace()), 0)
        self.assertEqual(deep_crawl.get_depth(SimpleNamespace(metadata=None)), 0)
        self.assertEqual(deep_crawl.get_depth(SimpleNamespace(metadata={"depth": 2})), 2)


if __name__ == "__main__":
    unittest.main()
