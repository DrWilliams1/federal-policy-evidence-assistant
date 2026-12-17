"""Local read-only JSON API and dashboard for engineering demonstrations."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from threading import Lock

from .io import load_snapshot, read_json
from .retrieval import Retriever


def serve(data_path: Path, site: Path, host: str = "127.0.0.1", port: int = 8000):
    snapshot = load_snapshot(data_path)
    site_path = Path(site) / "index.html"
    status = read_json(Path(site) / "status.json", {})
    source_hash = snapshot.get("meta", {}).get("corpus_sha256")
    if not site_path.exists() or not source_hash or status.get("meta", {}).get("corpus_sha256") != source_hash:
        raise ValueError("Build the dashboard from the same data snapshot before starting the API")
    # Freeze both representations together. Restart after rebuilding/refreshing.
    site_bytes = site_path.read_bytes()
    engines, lock = {}, Lock()
    class Handler(BaseHTTPRequestHandler):
        def respond(self, code, value, content_type="application/json; charset=utf-8"):
            body = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlsplit(self.path)
            parameters = parse_qs(url.query)
            if url.path in {"/", "/index.html"}:
                return self.respond(200, site_bytes, "text/html; charset=utf-8")
            if url.path in {"/api/status", "/health"}:
                return self.respond(200, {"service": "federal-policy-evidence-assistant", "snapshot": snapshot["meta"]})
            if url.path == "/api/search":
                try:
                    query = parameters.get("q", [""])[0]
                    method = parameters.get("method", ["bm25"])[0]
                    limit = int(parameters.get("limit", ["5"])[0])
                    if not 1 <= limit <= 20:
                        raise ValueError("API limit must be 1..20")
                    with lock:
                        if method not in engines:
                            engines[method] = Retriever(snapshot["documents"], method=method)
                        engine = engines[method]
                    results = engine.search(query, limit=limit)
                    return self.respond(200, {"query": query, "method": method, "results": results,
                                             "evidence_status": "matches_require_review" if results else "no_matching_evidence",
                                             "last_success_at": snapshot["meta"].get("last_success_at")})
                except (ValueError, TypeError) as error:
                    return self.respond(400, {"error": str(error)})
            return self.respond(404, {"error": "Route not found"})
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Dashboard: http://{host}:{port}/\nAPI: http://{host}:{port}/api/search?q=AI+oversight", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

