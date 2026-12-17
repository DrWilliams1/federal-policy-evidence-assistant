"""Reproducible retrieval evaluation against an explicitly provisional judgment set.

The fixture is never used by the retrieval runtime. An out-of-scope query returning
search results is reported as a diagnostic, not as a generated factual error.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import statistics
import time
from typing import Any, Iterable


DEFAULT_QUERIES = Path(__file__).resolve().parents[2] / "evaluation" / "queries.json"
METHODS = ("bm25", "tfidf", "lsa")


def corpus_fingerprint(documents: list[dict[str, Any]]) -> str:
    """Hash retrieval content, excluding fetch timestamps and local run state."""
    rows = []
    for doc in documents:
        rows.append({
            "document_number": str(doc["document_number"]),
            "title": doc.get("title", ""),
            "abstract": doc.get("abstract", ""),
            "retrieval_text": doc.get("retrieval_text", ""),
            "passages": [
                {"passage_id": p.get("passage_id", ""), "text": p.get("text", "")}
                for p in doc.get("passages", [])
            ],
        })
    rows.sort(key=lambda row: row["document_number"])
    encoded = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def metrics_at_k(
    result_ids: Iterable[str], relevant_ids: Iterable[str], k: int = 5
) -> dict[str, float]:
    """Compute hit, judged-set recall and reciprocal rank, with unique results.

    Recall concerns only the supplied judged-relevant set. It is not an estimate
    of recall across every potentially relevant federal document.
    """
    if k < 1:
        raise ValueError("k must be positive")
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("Answerable retrieval tasks need at least one relevant document")
    unique = list(dict.fromkeys(str(item) for item in result_ids))[:k]
    hits = [index + 1 for index, item in enumerate(unique) if item in relevant]
    return {
        f"hit_at_{k}": float(bool(hits)),
        f"recall_at_{k}": len(set(unique) & relevant) / len(relevant),
        f"mrr_at_{k}": 1.0 / hits[0] if hits else 0.0,
    }


def validate_fixture(fixture: dict[str, Any], documents: list[dict[str, Any]]) -> None:
    """Prevent silently scoring against missing labels or an invalid fixture."""
    queries = fixture.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("Evaluation fixture requires a nonempty queries list")
    by_id = {str(doc["document_number"]): doc for doc in documents}
    doc_ids = set(by_id)
    seen: set[str] = set()
    for query in queries:
        query_id = query.get("id")
        if not isinstance(query_id, str) or not query_id or query_id in seen:
            raise ValueError("Each evaluation query must have a unique nonempty id")
        seen.add(query_id)
        if not isinstance(query.get("query"), str) or not query["query"].strip():
            raise ValueError(f"Query {query_id} has no text")
        kind = query.get("answerability")
        relevant = query.get("relevant_documents", [])
        if kind == "answerable":
            if not relevant:
                raise ValueError(f"Query {query_id} has no judged relevant documents")
            missing = set(relevant) - doc_ids
            if missing:
                raise ValueError(f"Query {query_id} refers to missing documents: {sorted(missing)}")
            basis = query.get("relevance_basis", [])
            if {b.get("document_number") for b in basis} != set(relevant):
                raise ValueError(f"Query {query_id} must document the relevance basis for every label")
            for annotation in basis:
                doc = by_id[annotation["document_number"]]
                evidence = annotation.get("evidence")
                if not isinstance(evidence, str) or not evidence.strip():
                    raise ValueError(f"Query {query_id} has no supporting source excerpt")
                source_text = " ".join([
                    doc.get("title") or "", doc.get("abstract") or "",
                    *[p.get("text", "") for p in doc.get("passages", [])],
                ])
                if " ".join(evidence.split()) not in " ".join(source_text.split()):
                    raise ValueError(f"Query {query_id} evidence is not present in its source document")
                if annotation.get("source_url") != doc.get("html_url"):
                    raise ValueError(f"Query {query_id} source URL does not match its document")
        elif kind == "out_of_scope":
            if relevant:
                raise ValueError(f"Out-of-scope query {query_id} must not have positive labels")
        else:
            raise ValueError(f"Query {query_id} has an unsupported answerability value")


def run_evaluation(
    documents: list[dict[str, Any]],
    output_dir: Path,
    queries_path: Path | None = None,
) -> dict[str, Any]:
    """Run the frozen pilot for each supported retrieval method and write reports."""
    from .retrieval import Retriever

    fixture_path = Path(queries_path or DEFAULT_QUERIES)
    fixture_bytes = fixture_path.read_bytes()
    fixture = json.loads(fixture_bytes)
    validate_fixture(fixture, documents)
    queries = fixture["queries"]
    answerable = [q for q in queries if q["answerability"] == "answerable"]
    scope_probes = [q for q in queries if q["answerability"] == "out_of_scope"]
    if not answerable:
        raise ValueError("Evaluation fixture has no answerable tasks")
    fingerprint = corpus_fingerprint(documents)
    reference = fixture.get("metadata", {}).get("reference_corpus_sha256")
    if reference and reference != fingerprint:
        raise ValueError(
            "Evaluation corpus does not match the frozen reference corpus SHA-256. "
            "Use the preserved seed snapshot or create an explicitly versioned new evaluation."
        )
    method_summaries: list[dict[str, Any]] = []
    per_query: list[dict[str, Any]] = []

    for method in METHODS:
        engine = Retriever(documents, method=method)
        scores: list[dict[str, float]] = []
        timings: list[float] = []
        scope_nonempty = 0
        for query in queries:
            before = time.perf_counter()
            results = engine.search(query["query"], limit=5)
            elapsed_ms = (time.perf_counter() - before) * 1000
            timings.append(elapsed_ms)
            ids = [str(row["document_number"]) for row in results]
            row: dict[str, Any] = {
                "method": method,
                "id": query["id"],
                "query": query["query"],
                "answerability": query["answerability"],
                "relevant_documents": query.get("relevant_documents", []),
                "retrieved_documents": ids,
                "latency_ms": round(elapsed_ms, 4),
            }
            if query["answerability"] == "answerable":
                metrics = metrics_at_k(ids, query["relevant_documents"], k=5)
                row.update(metrics)
                scores.append(metrics)
            else:
                row["returned_any_results"] = bool(ids)
                scope_nonempty += bool(ids)
            per_query.append(row)
        summary: dict[str, Any] = {
            "method": method,
            "answerable_queries": len(answerable),
            "out_of_scope_queries": len(scope_probes),
            "hit_at_5": statistics.mean(s["hit_at_5"] for s in scores),
            "recall_at_5": statistics.mean(s["recall_at_5"] for s in scores),
            "mrr_at_5": statistics.mean(s["mrr_at_5"] for s in scores),
            "out_of_scope_nonempty_rate": scope_nonempty / len(scope_probes) if scope_probes else None,
            "out_of_scope_empty_rate": 1 - scope_nonempty / len(scope_probes) if scope_probes else None,
            "median_query_latency_ms": round(statistics.median(timings), 4),
        }
        method_summaries.append(summary)

    report: dict[str, Any] = {
        "schema_version": 1,
        "evaluation_kind": "AI-authored provisional retrieval pilot",
        "independent_human_validation": False,
        "corpus_documents": len(documents),
        "corpus_sha256": fingerprint,
        "reference_corpus_sha256": reference,
        "matches_reference_corpus": reference == fingerprint if reference else None,
        "queries_sha256": hashlib.sha256(fixture_bytes).hexdigest(),
        "query_count": len(queries),
        "summary": (
            "Initial AI-authored pilot judgments; no independent human relevance review. "
            "Results describe this fixture and corpus only. Out-of-scope result rates "
            "measure search behavior, not generated-answer correctness."
        ),
        "limitations": [
            "Query authors and relevance judges are AI assistants, not independent human reviewers.",
            "Relevance labels are a small selected set, not exhaustive relevance judgments.",
            "Query writing had access to the sampled source documents.",
            "No claims about legal correctness, complete policy coverage, or production readiness.",
            "An empty search result is not proof that no relevant policy exists.",
            "A nonempty result for an out-of-scope query is not itself a hallucination.",
            "Changing the corpus or fixture affects comparability; hashes identify both.",
        ],
        "fixture_metadata": fixture.get("metadata", {}),
        "methods": method_summaries,
        "per_query": per_query,
    }
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "evaluation.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    (out / "evaluation.md").write_text(render_markdown(report))
    return report


def render_markdown(report: dict[str, Any]) -> str:
    """Render a reviewable report without presenting pilot scores as validation."""
    lines = [
        "# Federal Policy Evidence Assistant: retrieval pilot",
        "",
        "**Status: provisional, AI-authored evaluation. Independent human review has not been performed.**",
        "",
        report["summary"],
        "",
        f"Corpus documents: {report['corpus_documents']}. Queries: {report['query_count']}.",
        "",
        "| Method | Hit@5 | Judged-set recall@5 | MRR@5 | Out-of-scope empty results | Median query time (ms) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report["methods"]:
        empty = row.get("out_of_scope_empty_rate")
        empty_text = f"{empty:.1%}" if empty is not None else "Not measured"
        lines.append(
            f"| {row['method']} | {row['hit_at_5']:.3f} | {row['recall_at_5']:.3f} | "
            f"{row['mrr_at_5']:.3f} | {empty_text} | {row['median_query_latency_ms']:.4f} |"
        )
    lines.extend([
        "",
        "## Reading the measures",
        "",
        "Hit@5 is the fraction of answerable queries with at least one judged relevant document in the first five results. "
        "Judged-set recall@5 averages the fraction of each query's labeled relevant documents retrieved. "
        "MRR@5 averages the reciprocal rank of the first labeled relevant result, counting a miss as zero. "
        "Out-of-scope empty results is a diagnostic: returning source records does not amount to generating an unsupported answer.",
        "",
        "## Limitations",
        "",
    ])
    lines.extend(f"- {limitation}" for limitation in report["limitations"])
    lines.extend([
        "",
        "## Reproducibility",
        "",
        f"- Corpus SHA-256: `{report['corpus_sha256']}`",
        f"- Query fixture SHA-256: `{report['queries_sha256']}`",
        f"- Matches reference corpus: `{report['matches_reference_corpus']}`",
        "",
        "Per-query rankings and metrics are saved in `evaluation.json`. Runtime retrieval does not load the evaluation answer keys.",
        "",
    ])
    return "\n".join(lines)
