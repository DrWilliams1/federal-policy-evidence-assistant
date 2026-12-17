"""Focused behavioral checks for ingestion, retrieval, and safe static delivery."""
from __future__ import annotations

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from federal_policy.build import build_dashboard
from federal_policy.client import FederalRegisterClient, validate_source_url
from federal_policy.io import atomic_json, read_json
from federal_policy.pipeline import refresh
from federal_policy.retrieval import Retriever
from federal_policy.text import make_passages, xml_text


def doc(number, title, text):
    return {"document_number": number, "title": title, "abstract": text,
            "type": "Notice", "publication_date": "2026-12-16", "topics": ["ai_governance"],
            "html_url": "https://www.federalregister.gov/documents/" + number,
            "pdf_url": "https://www.govinfo.gov/content/" + number + ".pdf",
            "agencies": [{"id": 1, "name": "Example agency", "slug": "example"}],
            "full_text_xml_url": "https://www.federalregister.gov/documents/full_text/" + number + ".xml",
            "passages": [{"passage_id": number + ":p0001", "text": text}], "content_source": "full_text_xml"}


SAMPLE = [doc("2026-00100", "Deepfake forensic evidence", "Forensic laboratories evaluate deepfake video and image evidence."),
          doc("2026-00101", "Acquisition requirements", "Procurement officers review contractor acquisition and purchasing requirements."),
          doc("2026-00102", "Automated benefit decisions", "Automated eligibility decisions require oversight and review of benefit determinations.")]


class FakeClient:
    def __init__(self, fail_search=False, fail_body=False):
        self.fail_search, self.fail_body, self.request_count = fail_search, fail_body, 0

    def get_json(self, url):
        self.request_count += 1
        if self.fail_search:
            raise OSError("Source unavailable")
        return {"count": 3, "results": SAMPLE}

    def get(self, url):
        self.request_count += 1
        if self.fail_body:
            raise OSError("Body unavailable")
        return b"<NOTICE><P>Artificial intelligence evidence and public oversight require a documented review of the source material.</P></NOTICE>"


class RetrievalTests(unittest.TestCase):
    def test_matching_document_ranks_first_for_all_methods(self):
        for method in ("bm25", "tfidf", "lsa"):
            with self.subTest(method=method):
                result = Retriever(SAMPLE, method).search("deepfake forensic laboratories")
                self.assertEqual(result[0]["document_number"], "2026-00100")
                self.assertIn(result[0]["evidence"]["text"], SAMPLE[0]["abstract"])

    def test_unknown_terms_and_stopwords_return_no_arbitrary_document(self):
        for method in ("bm25", "tfidf", "lsa"):
            engine = Retriever(SAMPLE, method)
            self.assertEqual(engine.search("xylophonic zzzquartz"), [])
            self.assertEqual(engine.search("the and which"), [])

    def test_query_repetition_does_not_change_bm25_score(self):
        engine = Retriever(SAMPLE)
        self.assertEqual(engine.search("deepfake")[0]["score"], engine.search("deepfake deepfake")[0]["score"])

    def test_title_only_match_does_not_present_unrelated_body_as_evidence(self):
        record = doc("2026-00200", "Quasar review", "Procurement officers consider the purchasing requirements.")
        result = Retriever([record]).search("quasar")
        self.assertEqual(len(result), 1)
        self.assertIsNone(result[0]["evidence"])

    def test_empty_corpus_and_duplicates(self):
        self.assertEqual(Retriever([]).search("anything"), [])
        with self.assertRaises(ValueError):
            Retriever([SAMPLE[0], SAMPLE[0]])

    def test_exported_index_reconstructs_bm25_score(self):
        engine = Retriever(SAMPLE)
        index = engine.export_index()
        row = index["documents"][0]
        f = row["terms"]["deepfake"]
        expected = index["idf"]["deepfake"] * f * (index["k1"] + 1) / (f + index["k1"] * (1-index["b"]+index["b"]*row["length"]/index["avgdl"]))
        self.assertAlmostEqual(expected, engine.search("deepfake")[0]["score"])

    def test_invalid_query_and_limit_fail_explicitly(self):
        with self.assertRaises(ValueError):
            Retriever(SAMPLE).search("a" * 2001)
        with self.assertRaises(ValueError):
            Retriever(SAMPLE).search("deepfake", 0)


class SourceHandlingTests(unittest.TestCase):
    def test_https_source_allowlist(self):
        self.assertEqual(validate_source_url("https://www.federalregister.gov/api/v1/documents.json"), "https://www.federalregister.gov/api/v1/documents.json")
        for url in ("http://www.federalregister.gov/", "https://evil.example/", "https://www.federalregister.gov.evil.example/", "https://user@www.federalregister.gov/", "https://www.federalregister.gov:444/"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_source_url(url)

    def test_retry_delay_is_bounded(self):
        self.assertEqual(FederalRegisterClient.retry_delay("900", 0), 30)
        self.assertEqual(FederalRegisterClient.retry_delay("-1", 0), 0)
        self.assertEqual(FederalRegisterClient.retry_delay("invalid", 1), 4)

    def test_xml_inline_text_and_entity_rejection(self):
        self.assertEqual(xml_text(b"<NOTICE><P>Human <E>oversight</E> is required.</P></NOTICE>"), "Human oversight is required.")
        with self.assertRaises(ValueError):
            xml_text(b'<!DOCTYPE x [<!ENTITY test SYSTEM "file:///etc/passwd">]><x>&test;</x>')

    def test_passages_have_stable_identifiers_and_declared_truncation(self):
        passages, truncated = make_passages("2026-12345", "Evidence text " * 300, max_chars=2000)
        self.assertTrue(truncated)
        self.assertEqual(passages[0]["passage_id"], "2026-12345:p0001")
        self.assertTrue(all(len(p["text"]) <= 1400 for p in passages))


class PipelineTests(unittest.TestCase):
    def refresh_quiet(self, folder, **kwargs):
        with redirect_stdout(StringIO()):
            return refresh(folder, 365, 3, "2026-12-17", **kwargs)

    def test_repeated_ingestion_deduplicates_and_reuses_recent_content(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "data"
            first = self.refresh_quiet(folder, client=FakeClient())
            client = FakeClient()
            second = self.refresh_quiet(folder, client=client)
            self.assertEqual(first["meta"]["document_count"], 3)
            self.assertEqual(second["meta"]["new_documents"], 0)
            self.assertEqual(second["meta"]["changed_documents"], 0)
            self.assertEqual(client.request_count, 3)

    def test_failed_search_preserves_last_successful_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "data"
            self.refresh_quiet(folder, client=FakeClient())
            before = (folder / "documents.json").read_bytes()
            with self.assertRaises(OSError):
                self.refresh_quiet(folder, client=FakeClient(fail_search=True))
            self.assertEqual(before, (folder / "documents.json").read_bytes())
            self.assertEqual(read_json(Path(directory) / "reports/run-history.json")[-1]["status"], "failed")

    def test_unavailable_full_text_is_labeled_metadata_only(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.refresh_quiet(Path(directory) / "data", client=FakeClient(fail_body=True))
            self.assertEqual(result["meta"]["content_coverage"]["metadata_only_documents"], 3)
            self.assertTrue(all(d["content_source"] == "metadata_only" for d in result["documents"]))


class DashboardBuildTests(unittest.TestCase):
    def test_local_api_rejects_dashboard_from_another_snapshot(self):
        from federal_policy.server import serve
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            atomic_json(folder / "data.json", {"meta": {"corpus_sha256": "one"}, "documents": SAMPLE})
            (folder / "index.html").write_text("<html>Test</html>")
            atomic_json(folder / "status.json", {"meta": {"corpus_sha256": "different"}})
            with self.assertRaisesRegex(ValueError, "same data snapshot"):
                serve(folder / "data.json", folder)

    def test_build_timestamp_preserves_collection_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            original = "2020-01-01T00:00:00Z"
            atomic_json(folder / "data.json", {"meta": {"generated_at": original, "last_success_at": original}, "documents": SAMPLE})
            template = folder / "template.html"
            template.write_text('<script type="application/json">__POLICY_DATA_JSON__</script>')
            build_dashboard(folder / "data.json", folder / "site", folder / "none.json", template)
            meta = read_json(folder / "site/status.json")["meta"]
            self.assertEqual(meta["last_success_at"], original)
            self.assertEqual(meta["generated_at"], original)
            self.assertNotEqual(meta["built_at"], original)

    def test_source_content_cannot_break_out_of_embedded_json(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            malicious = dict(SAMPLE[0], title='</script><script>window.infected=true</script>')
            atomic_json(folder / "data.json", {"meta": {"mode": "test_fixture"}, "documents": [malicious]})
            template = folder / "template.html"
            template.write_text('<html><script id="data" type="application/json">__POLICY_DATA_JSON__</script></html>')
            build_dashboard(folder / "data.json", folder / "site", folder / "none.json", template)
            html = (folder / "site/index.html").read_text()
            self.assertEqual(html.count("</script>"), 1)
            self.assertNotIn("<script>window.infected", html)
            self.assertIn("\\u003c/script\\u003e", html)


if __name__ == "__main__":
    unittest.main()
