from pathlib import Path

from intake_sources import read_json
from machine_a import prepare_request
from understand import understand_demo

DATA = Path(__file__).resolve().parent.parent / "data"
DEMO = DATA / "demo"


def run(name, orders="empty-work-orders.json", understand=understand_demo):
    return prepare_request(read_json(DEMO / name), work_orders_path=DEMO / orders,
                           knowledge_path=DATA / "knowledge.json", understand=understand)


def test_new_request_is_ready_for_plan():
    result = run("new-request.json")
    assert result["ready_for_plan"] and result["context"]["fault_code"] == "VIBRATION"
    assert len(result["context"]["knowledge_matches"]) == 4


def test_missing_description_stops():
    assert run("missing-information.json")["error"]["code"] == "INVALID_INPUT"


def test_existing_work_order_is_returned():
    result = run("duplicate-request.json", "work-orders.json")
    assert result["duplicate"]["work_order"]["work_order_id"] == "WO-2001"


def test_missing_snapshot_fails_safely():
    assert run("new-request.json", "no-such-file.json")["status"] == "FAILED"


def test_symptom_not_in_report_is_rejected():
    def invented(report, catalog):
        return {"intent": "REPORT_FAULT", "fault_code": "VIBRATION", "symptoms": ["invented"]}
    assert run("new-request.json", understand=invented)["error"]["code"] == "LLM_INVALID_OUTPUT"
