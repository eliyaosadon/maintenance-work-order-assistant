"""3. Retrieve: local knowledge records, each with its id as the source."""
import json

from .state import DATA


def knowledge() -> list[dict]:
    return json.loads((DATA / "knowledge.json").read_text(encoding="utf-8"))


def keyword_match(text: str, category: str = "") -> dict | None:
    words = text.lower()
    scored = [
        (sum(k in words for k in doc["keywords"]), doc)
        for doc in knowledge()
        if not category or doc["category"] == category
    ]
    best = max(scored, key=lambda s: s[0], default=(0, None))
    return best[1] if best[0] else None


def retrieve(kb_id: str | None) -> dict | None:
    return next((d for d in knowledge() if d["id"] == kb_id), None)
