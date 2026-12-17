"""Command-line entry point. Live refresh is always an explicit command."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .io import load_snapshot


def main(argv=None):
    parser = argparse.ArgumentParser(description="Federal Policy Evidence Assistant")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("refresh", help="Fetch a bounded live Federal Register snapshot")
    p.add_argument("--output", type=Path, default=Path("data"))
    p.add_argument("--lookback-days", type=int, default=365)
    p.add_argument("--max-documents", type=int, default=120)
    p.add_argument("--as-of", help="Inclusive YYYY-MM-DD end of source-publication window")
    p = commands.add_parser("build", help="Build a standalone dashboard from saved data")
    p.add_argument("--data", type=Path, default=Path("data/documents.json"))
    p.add_argument("--output", type=Path, default=Path("site"))
    p.add_argument("--evaluation", type=Path)
    p = commands.add_parser("evaluate", help="Evaluate only the fixed pilot corpus")
    p.add_argument("--data", type=Path, default=Path("data/seed/documents.json"))
    p.add_argument("--output", type=Path, default=Path("reports/evaluation"))
    p.add_argument("--queries", type=Path)
    p = commands.add_parser("search", help="Return source excerpts, never a generated legal conclusion")
    p.add_argument("query")
    p.add_argument("--data", type=Path, default=Path("data/documents.json"))
    p.add_argument("--method", choices=["bm25", "tfidf", "lsa"], default="bm25")
    p.add_argument("--limit", type=int, default=5)
    p = commands.add_parser("serve", help="Run the local read-only API and dashboard")
    p.add_argument("--data", type=Path, default=Path("data/documents.json"))
    p.add_argument("--site", type=Path, default=Path("site"))
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    try:
        if args.command == "refresh":
            from .pipeline import refresh
            snapshot = refresh(args.output, args.lookback_days, args.max_documents, args.as_of)
            print(json.dumps(snapshot["meta"], indent=2))
        elif args.command == "build":
            from .build import build_dashboard
            print(json.dumps(build_dashboard(args.data, args.output, args.evaluation), indent=2))
        elif args.command == "evaluate":
            from .evaluation import run_evaluation
            result = run_evaluation(load_snapshot(args.data)["documents"], args.output, args.queries)
            print(json.dumps(result["summary"], indent=2))
        elif args.command == "search":
            from .retrieval import Retriever
            results = Retriever(load_snapshot(args.data)["documents"], args.method).search(args.query, args.limit)
            print(json.dumps({"query": args.query, "results": results,
                              "evidence_status": "matches_require_review" if results else "no_matching_evidence"}, indent=2))
        elif args.command == "serve":
            from .server import serve
            serve(args.data, args.site, args.host, args.port)
        return 0
    except (ValueError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

