"""State management: one JSON file, atomic writes, one lock."""
import json
import os
import threading
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
LOCK = threading.RLock()


def state_file() -> Path:
    return Path(os.getenv("STATE_FILE", DATA / "state.json"))


def load() -> dict:
    path = state_file()
    if not path.exists():
        path = DATA / "seed_state.json"
    return json.loads(path.read_text(encoding="utf-8"))


def save(state: dict) -> None:
    tmp = state_file().with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(state_file())


def save_request(request: dict) -> dict:
    with LOCK:
        state = load()
        state["requests"][request["request_id"]] = request
        save(state)
    return request
