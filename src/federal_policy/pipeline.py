"""Daily bounded ingestion. Search failures never overwrite a successful snapshot."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from uuid import uuid4
from urllib.parse import urlencode

from .client import FederalRegisterClient
from .config import API_BASE, FIELDS, TOPICS
from .io import atomic_json, digest, load_snapshot, read_json
from .text import html_text, make_passages, normalize_space, xml_text


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def validate_record(record: dict) -> None:
    if not isinstance(record, dict):
        raise ValueError("A Federal Register result must be an object")
    if not re.fullmatch(r"(?:\d{4}|[A-Z]\d?)-\d+", str(record.get("document_number", ""))):
        raise ValueError("Missing or malformed Federal Register document number")
    if not record.get("title") or not record.get("type"):
        raise ValueError("Missing required title/document type")
    date.fromisoformat(record["publication_date"])


def round_robin_records(groups: list[list[dict]], max_documents: int) -> list[dict]:
    """A bounded, topic-balanced discovery sample, not an exhaustive federal index."""
    selected, seen = [], set()
    for i in range(max((len(group) for group in groups), default=0)):
        for group in groups:
            if i < len(group):
                item = group[i]
                if item["document_number"] not in seen:
                    seen.add(item["document_number"])
                    selected.append(item)
                    if len(selected) == max_documents:
                        return selected
    return selected


def refresh(output: Path, lookback_days: int = 365, max_documents: int = 120,
            as_of: str | None = None, client=None, history_path: Path | None = None) -> dict:
    output = Path(output)
    if not 1 <= lookback_days <= 3650 or not 1 <= max_documents <= 500:
        raise ValueError("lookback_days must be 1..3650; max_documents 1..500")
    today = date.fromisoformat(as_of) if as_of else datetime.now(timezone.utc).date()
    since = today - timedelta(days=lookback_days)
    started = utc_now()
    observed_date = datetime.fromisoformat(started.replace("Z", "+00:00")).date()
    run_id = started.replace(":", "").replace("-", "") + "-" + uuid4().hex[:8]
    history_path = Path(history_path or output.parent / "reports" / "run-history.json")
    previous = load_snapshot(output / "documents.json") if (output / "documents.json").exists() else {"meta": {}, "documents": []}
    old = {item["document_number"]: item for item in previous["documents"]}
    history = read_json(history_path, [])
    if not isinstance(history, list):
        raise ValueError("run-history.json must be an array")
    client = client or FederalRegisterClient()
    queries, groups, raw_responses, memberships = [], [], [], {}
    try:
        for topic in TOPICS:
            parameters = [("per_page", str(min(max_documents, 100))), ("order", "newest"),
                          ("conditions[term]", topic["query"]),
                          ("conditions[publication_date][gte]", since.isoformat()),
                          ("conditions[publication_date][lte]", today.isoformat())]
            parameters.extend(("fields[]", field) for field in FIELDS)
            url = API_BASE + "/documents.json?" + urlencode(parameters)
            response = client.get_json(url)
            if not isinstance(response.get("results"), list) or not isinstance(response.get("count"), int):
                raise ValueError("Source returned an invalid search-response schema")
            results = response["results"]
            for item in results:
                validate_record(item)
                if not since <= date.fromisoformat(item["publication_date"]) <= today:
                    raise ValueError("Source returned a document outside the requested date window")
                memberships.setdefault(item["document_number"], []).append(topic["id"])
            queries.append({"topic": topic["id"], "query": topic["query"], "url": url,
                            "reported_matches": response["count"], "downloaded_candidates": len(results),
                            "truncated": response["count"] > len(results)})
            groups.append(results)
            raw_responses.append({"request_url": url, "response": response})
        selected = round_robin_records(groups, max_documents)
        if not selected:
            raise ValueError("No matching documents; prior successful snapshot retained")
        print(f"Discovered {len(selected)} unique documents across {len(queries)} searches", flush=True)
        documents, errors = [], []
        new_count = updated_count = 0
        for index, record in enumerate(selected, 1):
            number = record["document_number"]
            previous_doc = old.get(number, {})
            source_fingerprint = digest({field: record.get(field) for field in FIELDS})
            # Reuse unchanged content for at most seven days, then revalidate it.
            refreshed_at = previous_doc.get("content_refreshed_at")
            recent = False
            if refreshed_at:
                refreshed_date = datetime.fromisoformat(refreshed_at.replace("Z", "+00:00")).date()
                recent = 0 <= (observed_date - refreshed_date).days < 7
            cache_ok = (recent and previous_doc.get("source_fingerprint") == source_fingerprint
                        and previous_doc.get("content_source") in {"full_text_xml", "body_html"})
            passages, content_source, content_hash, content_error = [], "metadata_only", None, None
            truncated = False
            if cache_ok:
                passages = previous_doc["passages"]
                content_source = previous_doc["content_source"]
                content_hash = previous_doc.get("source_content_sha256")
                truncated = previous_doc.get("text_truncated", False)
                content_refreshed_at = previous_doc["content_refreshed_at"]
            else:
                content_refreshed_at = None
                for field, kind, parser in [("full_text_xml_url", "full_text_xml", xml_text),
                                             ("body_html_url", "body_html", lambda b: html_text(b.decode("utf-8")))]:
                    if not record.get(field):
                        continue
                    try:
                        raw = client.get(record[field])
                        body = parser(raw)
                        if len(body) < 50:
                            raise ValueError("Source body is empty or too short")
                        passages, truncated = make_passages(number, body)
                        content_hash = hashlib.sha256(raw).hexdigest()
                        content_source = kind
                        content_refreshed_at = utc_now()
                        content_error = None
                        break
                    except Exception as error:
                        content_error = f"{type(error).__name__}: {str(error)[:180]}"
                if content_source == "metadata_only":
                    abstract = normalize_space(record.get("abstract") or "")
                    passages, _ = make_passages(number, abstract)
                    errors.append({"document_number": number, "error": content_error or "No full-text URL"})
            document = {field: record.get(field) for field in FIELDS}
            document.update({"abstract": normalize_space(record.get("abstract") or ""),
                             "agencies": [{"id": a.get("id"), "name": a.get("name") or a.get("raw_name", "Unknown agency"),
                                           "slug": a.get("slug", "")} for a in record.get("agencies", [])],
                             "topics": sorted(set(memberships[number])),
                             "topic_method": "Configured discovery-query membership; not a learned classifier",
                             "passages": passages, "content_source": content_source,
                             "full_text_url": record.get("full_text_xml_url") or record.get("body_html_url"),
                             "source_content_sha256": content_hash, "source_fingerprint": source_fingerprint,
                             "content_refreshed_at": content_refreshed_at, "content_error": content_error,
                             "text_truncated": truncated,
                             "first_seen_at": previous_doc.get("first_seen_at", started),
                             "last_seen_at": started})
            stable_fields = {key: value for key, value in document.items() if key not in
                             {"first_seen_at", "last_seen_at", "content_refreshed_at", "content_error"}}
            document["record_sha256"] = digest(stable_fields)
            document["updated"] = bool(previous_doc and previous_doc.get("record_sha256") != document["record_sha256"])
            new_count += not bool(previous_doc)
            updated_count += document["updated"]
            documents.append(document)
            if index % 10 == 0 or index == len(selected):
                print(f"Processed {index}/{len(selected)} documents; full text {sum(d['content_source'] != 'metadata_only' for d in documents)}", flush=True)
        documents.sort(key=lambda doc: (doc["publication_date"], doc["document_number"]), reverse=True)
        completed = utc_now()
        full_text = sum(item["content_source"] != "metadata_only" for item in documents)
        meta = {"project_title": "Federal Policy Evidence Assistant", "schema_version": 1,
                "generated_at": completed, "last_success_at": completed, "mode": "live_api_snapshot",
                "run_id": run_id, "as_of": today.isoformat(), "lookback_days": lookback_days,
                "window_start": since.isoformat(), "document_count": len(documents),
                "source": "Federal Register API", "retrieval_method": "BM25 baseline",
                "topics": [{"id": x["id"], "label": x["label"]} for x in TOPICS],
                "agencies": sorted({a["slug"]: {"id": a["slug"], "label": a["name"]}
                                     for d in documents for a in d["agencies"]}.values(), key=lambda a: a["label"]),
                "queries": queries,
                "selection": "Topic-balanced bounded sample from the newest page of each query; not exhaustive",
                "max_documents": max_documents, "candidate_count": len(memberships),
                "selection_capped": len(memberships) > len(documents),
                "content_coverage": {"full_text_documents": full_text, "metadata_only_documents": len(documents)-full_text,
                                     "truncated_documents": sum(bool(d["text_truncated"]) for d in documents)},
                "new_documents": new_count, "changed_documents": updated_count,
                "corpus_sha256": digest(documents), "api_requests": getattr(client, "request_count", None),
                "warnings": errors,
                "legal_status": "Research aid. Verify against the linked official PDF. Publication type is not a legal applicability decision."}
        snapshot = {"meta": meta, "documents": documents}
        # Retain only the latest search-response bundle; history remains bounded.
        atomic_json(output / "raw" / "latest_search_responses.json", raw_responses)
        atomic_json(output / "documents.json", snapshot)
        atomic_json(output / "state.json", {"schema_version": 1, "last_success_at": completed,
                                           "run_id": run_id, "corpus_sha256": meta["corpus_sha256"],
                                           "as_of": today.isoformat(), "document_count": len(documents)})
        history.append({"run_id": run_id, "started_at": started, "completed_at": completed, "status": "success",
                        "document_count": len(documents), "new_documents": new_count,
                        "changed_documents": updated_count, "full_text_documents": full_text,
                        "corpus_sha256": meta["corpus_sha256"], "warning_count": len(errors)})
        atomic_json(history_path, history[-30:])
        return snapshot
    except Exception as error:
        history.append({"run_id": run_id, "started_at": started, "completed_at": utc_now(),
                        "status": "failed", "error": f"{type(error).__name__}: {str(error)[:240]}"})
        atomic_json(history_path, history[-30:])
        raise
