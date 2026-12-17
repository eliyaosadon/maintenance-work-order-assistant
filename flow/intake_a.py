"""Steps 1-3 (Intake, Understand, Retrieve): adapter around machine_a.prepare_request."""
import json
import os
import tempfile
from pathlib import Path

from intake_sources import load_knowledge
from machine_a import prepare_request
from understand import UnderstandingError, understand_demo, understand_with_gemini, understand_with_openai

from . import audit, state

KNOWLEDGE = state.DATA / "knowledge.json"


def fault_types() -> dict:
    return load_knowledge(KNOWLEDGE)[0]


def _understand(request_id):
    def run(report, catalog):
        provider = None
        if os.getenv("GEMINI_API_KEY"):
            provider = understand_with_gemini
        elif os.getenv("OPENAI_API_KEY"):
            provider = understand_with_openai
        if provider:
            try:
                result = provider(report, catalog)
                audit.log(request_id, "llm", source="llm", provider=provider.__name__)
                return result
            except UnderstandingError as error:
                audit.log(request_id, "llm_error", error=error.code)
        audit.log(request_id, "llm", source="rules")
        return understand_demo(report, catalog)
    return run


def run_machine_a(payload: dict, request_id: str) -> dict:
    """Returns the handoff envelope. Work orders are passed as a read-only snapshot."""
    with tempfile.TemporaryDirectory() as folder:
        snapshot = Path(folder) / "work-orders.json"
        snapshot.write_text(json.dumps(list(state.load()["work_orders"].values())), encoding="utf-8")
        envelope = prepare_request(
            {**payload, "request_id": request_id}, work_orders_path=snapshot,
            knowledge_path=KNOWLEDGE, understand=_understand(request_id))
    for event in envelope["audit_events"]:
        audit.log(request_id, event["stage"], **{k: v for k, v in event.items() if k not in ("stage", "timestamp")})
    return envelope
