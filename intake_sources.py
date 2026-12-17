"""Read-only knowledge and work-order lookups for Machine A."""

import json
import re
from pathlib import Path


DEFAULT_KNOWLEDGE = Path(__file__).with_name("data") / "knowledge.json"
MACHINE_ID = re.compile(r"MCH-[0-9]+")
FAULT_CODE = re.compile(r"[A-Z][A-Z0-9_]{0,39}")
REQUEST_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
SURROGATE = re.compile(r"[\ud800-\udfff]")
ACTIVE_STATUSES = {"OPEN", "PENDING", "IN_PROGRESS", "ON_HOLD"}
CLOSED_STATUSES = {"CLOSED", "COMPLETED", "CANCELLED"}


def read_json(path):
    with Path(path).open(encoding="utf-8-sig") as file:
        return json.load(file)


def nonempty_text(value):
    return isinstance(value, str) and bool(value.strip()) and SURROGATE.search(value) is None


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def load_work_orders(path):
    rows = read_json(path)
    if not isinstance(rows, list):
        raise ValueError("The work-order snapshot must be a JSON array.")

    request_ids = set()
    work_order_ids = set()
    for row in rows:
        if (
            not isinstance(row, dict)
            or not nonempty_text(row.get("work_order_id"))
            or not matches(REQUEST_ID, row.get("request_id"))
            or not matches(MACHINE_ID, row.get("machine_id"))
            or not matches(FAULT_CODE, row.get("fault_code"))
            or not isinstance(row.get("status"), str)
            or row["status"] not in ACTIVE_STATUSES | CLOSED_STATUSES
        ):
            raise ValueError("The work-order snapshot contains an invalid row.")
        if row["request_id"] in request_ids or row["work_order_id"] in work_order_ids:
            raise ValueError("The work-order snapshot contains a repeated identifier.")
        request_ids.add(row["request_id"])
        work_order_ids.add(row["work_order_id"])
    return rows


def load_knowledge(path):
    data = read_json(path)
    if not isinstance(data, dict):
        raise ValueError("The knowledge base must be a JSON object.")
    fault_types = data.get("fault_types")
    records = data.get("records")
    if not isinstance(fault_types, dict) or not fault_types:
        raise ValueError("The knowledge base needs a fault catalog.")

    for code, fault_type in fault_types.items():
        if (
            not matches(FAULT_CODE, code)
            or not isinstance(fault_type, dict)
            or not nonempty_text(fault_type.get("description"))
            or not isinstance(fault_type.get("demo_keywords"), list)
            or not all(nonempty_text(word) for word in fault_type["demo_keywords"])
        ):
            raise ValueError("The knowledge base contains an invalid fault type.")

    if not isinstance(records, list) or len(records) < 3:
        raise ValueError("The knowledge base needs at least three records.")
    ids = set()
    for row in records:
        if (
            not isinstance(row, dict)
            or not all(nonempty_text(row.get(field)) for field in ("id", "title", "summary"))
            or not {"machine_id", "fault_code"} <= row.keys()
            or (row["machine_id"] is not None and not matches(MACHINE_ID, row["machine_id"]))
            or (row["fault_code"] is not None and not matches(FAULT_CODE, row["fault_code"]))
            or (row["fault_code"] is not None and row["fault_code"] not in fault_types)
            or row["id"] in ids
        ):
            raise ValueError("The knowledge base contains an invalid record.")
        ids.add(row["id"])
    return fault_types, records


def retrieve_knowledge(records, machine_id, fault_code, source):
    matching = [
        row
        for row in records
        if row["machine_id"] in (None, machine_id) and row["fault_code"] in (None, fault_code)
    ]
    matching.sort(key=lambda row: (row["fault_code"] is None, row["machine_id"] is None, row["id"]))
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "summary": row["summary"],
            "source": f"{source}#{row['id']}",
        }
        for row in matching
    ]
