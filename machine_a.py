"""Machine A entry point for intake, understanding, and local retrieval."""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from intake_sources import (
    ACTIVE_STATUSES,
    DEFAULT_KNOWLEDGE,
    FAULT_CODE,
    MACHINE_ID,
    REQUEST_ID,
    load_knowledge,
    load_work_orders,
    matches,
    nonempty_text,
    read_json,
    retrieve_knowledge,
)
from understand import INTENTS, UnderstandingError, understand_demo, understand_with_openai


def new_envelope():
    return {
        "request_id": str(uuid4()),
        "machine_id": None,
        "status": "PENDING_APPROVAL",
        "ready_for_plan": False,
        "plan": None,
        "requires_approval": True,
        "approval": {"approved": False, "decided_by": None, "decided_at": None, "reason": None},
        "execution_result": None,
        "verification": None,
        "context": {
            "description": None,
            "intent": None,
            "fault_code": None,
            "fault_code_source": None,
            "symptoms": [],
            "missing_fields": [],
            "assumptions": [],
            "knowledge_matches": [],
        },
        "duplicate": None,
        "error": None,
        "audit_events": [],
    }


def audit(envelope, stage, result, *, error=None, **details):
    envelope["audit_events"].append(
        {
            "stage": stage,
            "result": result,
            "error": error,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            **details,
        }
    )


def stop(envelope, stage, status, code, message, **details):
    error = {"code": code, "message": message}
    envelope.update(status=status, ready_for_plan=False, error=error)
    audit(envelope, stage, status, error=error, **details)
    return envelope


def normalize(value, *, uppercase=False):
    if not isinstance(value, str):
        return value
    value = value.strip()
    return value.upper() if uppercase else value


def validate(payload, envelope):
    if not isinstance(payload, dict):
        return ["The request must be a JSON object."]

    errors = []
    context = envelope["context"]
    for field in ("machine_id", "description"):
        value = payload.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            context["missing_fields"].append(field)
    if context["missing_fields"]:
        errors.append(f"Missing required fields: {', '.join(context['missing_fields'])}.")

    if payload.keys() - {"machine_id", "description", "fault_code", "request_id"}:
        errors.append("Allowed fields are machine_id, description, fault_code, and request_id.")

    if "request_id" in payload:
        request_id = normalize(payload["request_id"])
        if matches(REQUEST_ID, request_id):
            envelope["request_id"] = request_id
        else:
            errors.append("request_id must be 1–80 letters, digits, dashes, or underscores.")

    machine_id = normalize(payload.get("machine_id"), uppercase=True)
    if matches(MACHINE_ID, machine_id):
        envelope["machine_id"] = machine_id
    elif "machine_id" not in context["missing_fields"]:
        errors.append("machine_id must use the format MCH-104.")

    description = normalize(payload.get("description"))
    if nonempty_text(description) and len(description) <= 2000:
        context["description"] = description
    elif "description" not in context["missing_fields"]:
        errors.append("description must be text of at most 2000 characters.")

    fault_code = normalize(payload.get("fault_code"), uppercase=True)
    if matches(FAULT_CODE, fault_code):
        context.update(fault_code=fault_code, fault_code_source="reported")
    elif fault_code is not None:
        errors.append("fault_code must start with a letter and use letters, digits, or underscores.")
    return errors


def find_duplicate(envelope, rows, stage):
    request_id = envelope["request_id"]
    machine_id = envelope["machine_id"]
    fault_code = envelope["context"]["fault_code"]
    for row in rows:
        if row["request_id"] == request_id:
            if row["machine_id"] != machine_id or (
                fault_code is not None and row["fault_code"] != fault_code
            ):
                return stop(
                    envelope, stage, "BLOCKED", "REQUEST_ID_CONFLICT",
                    "This request_id already belongs to another machine or fault.",
                    tool="work_order_lookup",
                )
            return duplicate_result(envelope, stage, "REQUEST_REPLAY", row)

    if fault_code is None:
        audit(envelope, stage, "DUPLICATE_CHECK_DEFERRED", tool="work_order_lookup")
        return None
    for row in rows:
        if (
            row["machine_id"] == machine_id
            and row["fault_code"] == fault_code
            and row["status"] in ACTIVE_STATUSES
        ):
            return duplicate_result(envelope, stage, "ACTIVE_FAULT_DUPLICATE", row)

    audit(envelope, stage, "NO_DUPLICATE", tool="work_order_lookup")
    return None


def duplicate_result(envelope, stage, reason, row):
    work_order = {
        key: row[key]
        for key in ("work_order_id", "request_id", "machine_id", "fault_code", "status")
    }
    envelope["duplicate"] = {"reason": reason, "work_order": work_order}
    return stop(
        envelope, stage, "BLOCKED", reason,
        f"Work order {work_order['work_order_id']} already exists.",
        tool="work_order_lookup", work_order_id=work_order["work_order_id"],
    )


def validate_extraction(extracted, report, fault_types):
    if not isinstance(extracted, dict) or extracted.keys() != {"intent", "fault_code", "symptoms"}:
        raise UnderstandingError("LLM_INVALID_OUTPUT", "Unexpected extraction fields.")
    intent = extracted["intent"]
    code = extracted["fault_code"]
    quotes = extracted["symptoms"]
    if (
        intent not in INTENTS
        or (code is not None and (not isinstance(code, str) or code not in fault_types))
        or (report["fault_code"] is not None and code != report["fault_code"])
        or not isinstance(quotes, list)
        or len(quotes) > 8
        or any(not nonempty_text(quote) or quote not in report["description"] for quote in quotes)
    ):
        raise UnderstandingError("LLM_INVALID_OUTPUT", "The extraction failed validation.")


def prepare_request(
    payload, *, work_orders_path, knowledge_path=DEFAULT_KNOWLEDGE,
    understand=understand_with_openai,
):
    """Return a JSON-serializable handoff envelope for the planning stage."""
    envelope = new_envelope()
    context = envelope["context"]
    errors = validate(payload, envelope)
    if errors:
        return stop(envelope, "intake", "BLOCKED", "INVALID_INPUT", " ".join(errors))
    audit(envelope, "intake", "VALIDATED")

    try:
        work_orders = load_work_orders(work_orders_path)
    except (OSError, ValueError):
        return stop(
            envelope, "intake", "FAILED", "WORK_ORDER_SOURCE_ERROR",
            "The work-order snapshot is unreadable or invalid.", tool="work_order_lookup",
        )
    duplicate = find_duplicate(envelope, work_orders, "intake")
    if duplicate is not None:
        return duplicate

    try:
        fault_types, records = load_knowledge(knowledge_path)
    except (OSError, ValueError):
        return stop(
            envelope, "understand", "FAILED", "KNOWLEDGE_SOURCE_ERROR",
            "The local knowledge base is unreadable or invalid.", tool="knowledge_catalog",
        )
    supplied_code = context["fault_code"]
    if supplied_code is not None and supplied_code not in fault_types:
        return stop(
            envelope, "understand", "BLOCKED", "UNKNOWN_FAULT_CODE",
            f"Unknown fault_code. Supported codes: {', '.join(sorted(fault_types))}.",
        )

    report = {"description": context["description"], "fault_code": supplied_code}
    provider = "custom"
    if understand is understand_with_openai:
        provider = "openai"
    elif understand is understand_demo:
        provider = "demo"
    try:
        extracted = understand(report, fault_types)
        validate_extraction(extracted, report, fault_types)
    except UnderstandingError as exc:
        return stop(
            envelope, "understand", "FAILED", exc.code, str(exc),
            tool="fault_extraction", provider=provider,
        )

    context.update(intent=extracted["intent"], symptoms=extracted["symptoms"])
    if context["intent"] == "UNCLEAR":
        context["missing_fields"].append("intent")
    if supplied_code is None and (extracted["fault_code"] is None or not context["symptoms"]):
        context["missing_fields"].append("fault_code")
    if context["missing_fields"]:
        return stop(
            envelope, "understand", "BLOCKED", "NEEDS_CLARIFICATION",
            "Describe one specific fault or supply its known fault_code.",
            tool="fault_extraction", provider=provider,
        )

    if supplied_code is None:
        context.update(fault_code=extracted["fault_code"], fault_code_source="inferred")
        context["assumptions"].append("The fault code was inferred from the reported symptoms.")
    audit(envelope, "understand", "EXTRACTED", tool="fault_extraction", provider=provider)

    if supplied_code is None:
        duplicate = find_duplicate(envelope, work_orders, "understand")
        if duplicate is not None:
            return duplicate

    source = "data/knowledge.json" if Path(knowledge_path) == DEFAULT_KNOWLEDGE else str(knowledge_path)
    knowledge = retrieve_knowledge(records, envelope["machine_id"], context["fault_code"], source)
    if not knowledge:
        return stop(
            envelope, "retrieve", "BLOCKED", "KNOWLEDGE_MATCH_NOT_FOUND",
            "No local knowledge record matches this machine and fault.",
            tool="local_knowledge", records_searched=len(records),
        )
    context["knowledge_matches"] = knowledge
    envelope["ready_for_plan"] = True
    audit(
        envelope, "retrieve", "READY_FOR_PLAN", tool="local_knowledge",
        records_searched=len(records), source_ids=[row["id"] for row in knowledge],
    )
    return envelope


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path, help="Intake JSON file")
    parser.add_argument("--work-orders", required=True, type=Path, help="Read-only work-order snapshot")
    parser.add_argument("--knowledge", type=Path, default=DEFAULT_KNOWLEDGE)
    parser.add_argument("--demo", action="store_true", help="Use keyword extraction without OpenAI")
    args = parser.parse_args()

    try:
        payload = read_json(args.request)
    except (OSError, ValueError):
        envelope = stop(
            new_envelope(), "intake", "BLOCKED", "INVALID_REQUEST_FILE",
            "The request file is unreadable or is not valid JSON.",
        )
    else:
        envelope = prepare_request(
            payload, work_orders_path=args.work_orders, knowledge_path=args.knowledge,
            understand=understand_demo if args.demo else understand_with_openai,
        )

    serialized = json.dumps(envelope, ensure_ascii=False, indent=2) + "\n"
    sys.stdout.buffer.write(serialized.encode("utf-8"))
    if envelope["ready_for_plan"]:
        return 0
    return 1 if envelope["status"] == "FAILED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
