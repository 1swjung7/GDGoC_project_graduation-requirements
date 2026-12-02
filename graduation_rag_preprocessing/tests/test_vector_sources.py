"""Regression coverage for real, flattened Chroma citation metadata."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from source_formatter import SourceFormatter


class VectorSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.formatter = SourceFormatter(ROOT)

    def collect(self, metadata):
        return self.formatter.collect({"vector_evidence": [{"metadata": metadata}]})

    def test_every_preprocessed_url_is_preserved(self):
        tested = 0
        for line in (ROOT / "data/processed/rag_chunks.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            metadata = row.get("metadata") or {}
            urls = [url.strip() for url in metadata.get("source_urls", "").split("|") if url.strip()]
            if not urls:
                continue
            tested += 1
            with self.subTest(chunk=row["id"]):
                actual = {source["url"] for source in self.collect(metadata)}
                self.assertTrue(set(urls).issubset(actual))
        self.assertGreater(tested, 0)

    def test_source_id_resolves_registry_url_without_direct_url(self):
        source_id, registry = next((key, source) for key, source in self.formatter.source_registry.items() if source.get("url"))
        source = self.collect({"source_ids": source_id})[0]
        self.assertEqual(source["url"], registry["url"])
        self.assertEqual(source["source_id"], source_id)

    def test_url_without_title_remains_a_citation(self):
        source = self.collect({"source_urls": "https://example.com/policy"})[0]
        self.assertEqual(source["url"], "https://example.com/policy")
        self.assertIsNone(source["page"])

    def test_single_source_keeps_all_pages(self):
        source = self.collect({"source_titles": "가이드", "source_urls": "https://example.com/guide", "source_pages": "14 | 16"})[0]
        self.assertEqual(source["page"], [14, 16])
        self.assertEqual(source["url"], "https://example.com/guide")

    def test_multiple_sources_do_not_guess_flattened_page_or_url_pairs(self):
        sources = self.collect({"source_titles": "규정 A | 규정 B", "source_urls": "https://example.com/a | https://example.com/b", "source_pages": "14 | 16"})
        self.assertTrue(all(source["page"] is None for source in sources))
        self.assertEqual({source["url"] for source in sources if source["url"]}, {"https://example.com/a", "https://example.com/b"})

    def test_json_and_native_metadata_lists(self):
        for pages in [[14, 16], "[14, 16]"]:
            with self.subTest(pages=pages):
                source = self.collect({"source_titles": ["가이드"], "source_urls": '["https://example.com/guide"]', "source_pages": pages})[0]
                self.assertEqual(source["page"], [14, 16])

    def test_same_document_merges_verified_pages(self):
        sources = self.formatter.collect({"vector_evidence": [
            {"metadata": {"source_titles": "가이드", "source_urls": "https://example.com/guide", "source_pages": "14"}},
            {"metadata": {"source_titles": "가이드", "source_urls": "https://example.com/guide", "source_pages": "16"}},
        ]})
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0]["page"], [14, 16])

    def test_registration_policy_has_recorded_guide_and_all_pages(self):
        chunks = [json.loads(line) for line in (ROOT / "data/processed/rag_chunks.jsonl").read_text(encoding="utf-8").splitlines()]
        metadata = next(row["metadata"] for row in chunks if row["metadata"]["section"] == "graduation_registration_options")
        source = self.collect(metadata)[0]
        self.assertEqual(source["source_id"], "GRAD_GUIDE_2026_10")
        self.assertEqual(source["page"], [42, 43])


if __name__ == "__main__":
    unittest.main()
