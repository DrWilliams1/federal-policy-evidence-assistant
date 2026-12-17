"""Numerical checks for the evaluation measures, independent of real model scores."""

import json
from pathlib import Path
import tempfile
import unittest

from federal_policy.evaluation import corpus_fingerprint, metrics_at_k, run_evaluation, validate_fixture


class EvaluationMetricsTests(unittest.TestCase):
    def test_partial_recall_and_rank(self):
        scores = metrics_at_k(["x", "a", "y"], ["a", "b"], 5)
        self.assertEqual(scores, {"hit_at_5": 1.0, "recall_at_5": 0.5, "mrr_at_5": 0.5})

    def test_beyond_cutoff_is_a_miss(self):
        scores = metrics_at_k(["a", "b", "c", "d", "e", "answer"], ["answer"], 5)
        self.assertEqual(scores, {"hit_at_5": 0.0, "recall_at_5": 0.0, "mrr_at_5": 0.0})

    def test_duplicates_do_not_inflate_recall(self):
        scores = metrics_at_k(["a", "a", "a"], ["a", "b"], 5)
        self.assertEqual(scores["recall_at_5"], 0.5)

    def test_unanswerable_items_are_not_scored_as_recall(self):
        with self.assertRaises(ValueError):
            metrics_at_k([], [], 5)

    def test_missing_gold_document_is_rejected(self):
        fixture = {"queries": [{
            "id": "q1", "query": "example", "answerability": "answerable",
            "relevant_documents": ["missing"],
            "relevance_basis": [{"document_number": "missing", "evidence": "Example"}],
        }]}
        with self.assertRaisesRegex(ValueError, "missing documents"):
            validate_fixture(fixture, [{"document_number": "present"}])

    def test_fabricated_supporting_excerpt_is_rejected(self):
        fixture = {"queries": [{
            "id": "q1", "query": "example", "answerability": "answerable",
            "relevant_documents": ["present"],
            "relevance_basis": [{
                "document_number": "present", "evidence": "This was never in the document",
                "source_url": "https://example.test/source",
            }],
        }]}
        docs = [{"document_number": "present", "title": "Actual source title", "abstract": "Actual text.",
                 "html_url": "https://example.test/source"}]
        with self.assertRaisesRegex(ValueError, "evidence is not present"):
            validate_fixture(fixture, docs)

    def test_reference_corpus_change_stops_scoring(self):
        docs = [{"document_number": "present", "title": "Actual source title", "abstract": "Original text.",
                 "html_url": "https://example.test/source"}]
        fixture = {"metadata": {"reference_corpus_sha256": corpus_fingerprint(docs)}, "queries": [{
            "id": "q1", "query": "source title", "answerability": "answerable",
            "relevant_documents": ["present"],
            "relevance_basis": [{
                "document_number": "present", "evidence": "Actual source title",
                "source_url": "https://example.test/source",
            }],
        }]}
        changed = [{**docs[0], "abstract": "Altered retrieval content."}]
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            fixture_path = base / "queries.json"
            fixture_path.write_text(json.dumps(fixture))
            with self.assertRaisesRegex(ValueError, "frozen reference corpus"):
                run_evaluation(changed, base / "out", fixture_path)
            self.assertFalse((base / "out" / "evaluation.json").exists())


if __name__ == "__main__":
    unittest.main()
