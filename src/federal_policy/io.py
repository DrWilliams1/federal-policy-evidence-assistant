"""Atomic files and deterministic JSON encoding used by all components."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def atomic_json(path: Path, value) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=".write-", delete=False) as stream:
            tmp = stream.name
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)


def read_json(path: Path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_snapshot(path: Path) -> dict:
    value = read_json(path)
    if isinstance(value, list):
        return {"meta": {}, "documents": value}
    if not isinstance(value, dict) or not isinstance(value.get("documents"), list):
        raise ValueError(f"Expected a snapshot with a documents array: {path}")
    return value

