"""Audit trail: one JSON line per step, tool call, approval, error and final status."""
import json
import os
from datetime import datetime, timezone

from .state import DATA


def _file():
    return os.getenv("AUDIT_FILE", DATA / "audit.jsonl")


def log(request_id: str, stage: str, **details) -> None:
    line = {"at": datetime.now(timezone.utc).isoformat(), "request_id": request_id, "stage": stage, **details}
    with open(_file(), "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def read(request_id: str | None = None) -> list[dict]:
    if not os.path.exists(_file()):
        return []
    with open(_file(), encoding="utf-8") as f:
        lines = [json.loads(x) for x in f if x.strip()]
    return [x for x in lines if request_id in (None, x["request_id"])]
