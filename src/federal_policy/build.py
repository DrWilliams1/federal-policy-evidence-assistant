"""Build one portable HTML dashboard, with no CDN or server requirement."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

from .io import atomic_json, load_snapshot, read_json
from .retrieval import Retriever

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def build_dashboard(data_path: Path, output: Path, evaluation_path: Path | None = None,
                    template_path: Path | None = None) -> dict:
    snapshot = load_snapshot(data_path)
    payload = {"meta": dict(snapshot.get("meta", {})), "documents": snapshot["documents"]}
    payload["meta"]["built_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    payload["index"] = Retriever(snapshot["documents"]).export_index()
    evaluation_path = Path(evaluation_path or PROJECT_ROOT / "reports/evaluation/evaluation.json")
    evaluation = read_json(evaluation_path, {})
    payload["evaluation"] = evaluation
    payload["meta"]["evaluation"] = evaluation.get("summary", {})
    payload["runs"] = read_json(PROJECT_ROOT / "reports/run-history.json", [])
    if "seed" in Path(data_path).parts:
        payload["meta"]["mode"] = "frozen_live_source_snapshot"
    payload["meta"]["retrieval_method"] = "BM25 baseline; scores rank matches, not confidence"
    template = Path(template_path or PROJECT_ROOT / "web/template.html").read_text(encoding="utf-8")
    if template.count("__POLICY_DATA_JSON__") != 1:
        raise ValueError("Dashboard template requires exactly one data placeholder")
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    # Source text is data, never executable HTML or JavaScript.
    encoded = encoded.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    encoded = encoded.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(template.replace("__POLICY_DATA_JSON__", encoded), encoding="utf-8")
    (output / ".nojekyll").write_text("", encoding="utf-8")
    atomic_json(output / "status.json", {"meta": payload["meta"], "run_history": payload["runs"]})
    if evaluation:
        atomic_json(output / "evaluation.json", evaluation)
    with (output / "document-index.csv").open("w", encoding="utf-8", newline="") as stream:
        fields = ["document_number", "title", "publication_date", "type", "content_source", "html_url", "pdf_url"]
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for doc in snapshot["documents"]:
            row = {field: str(doc.get(field) or "") for field in fields}
            for key, value in row.items():
                if value.startswith(("=", "+", "-", "@")):
                    row[key] = "'" + value
            writer.writerow(row)
    return {"output": str(output.resolve()), "document_count": len(snapshot["documents"]),
            "index_html_bytes": (output / "index.html").stat().st_size,
            "data_mode": payload["meta"].get("mode")}

