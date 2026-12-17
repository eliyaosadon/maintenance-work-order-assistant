"""5 Approve (human) -> 6 Execute -> 7 Verify."""
from pydantic import ValidationError

from . import audit, state, tools
from .pipeline import FlowError, _finish, validation_message
from .schemas import Decision


def verify(order: dict, before: dict) -> dict:
    data = state.load()  # read back what was actually persisted
    reserved = order["status"] == "OPEN"
    return {
        "work_order_saved": data["work_orders"].get(order["id"]) == order,
        "single_order_for_request": sum(
            o["request_id"] == order["request_id"] for o in data["work_orders"].values()) == 1,
        "inventory_correct": all(
            data["inventory"][p["sku"]] == before[p["sku"]] - (p["qty"] if reserved else 0)
            for p in order["parts"]),
    }


def decide(request_id: str, body: dict) -> dict:
    try:
        decision = Decision.model_validate(body)
    except ValidationError as error:
        raise FlowError(400, validation_message(error))

    with state.LOCK:
        data = state.load()
        request = data["requests"].get(request_id)
        if not request:
            raise FlowError(404, "request not found")
        if data["employees"].get(decision.approver) != "manager":
            audit.log(request_id, "blocked", approver=decision.approver, reason="not a manager")
            raise FlowError(403, "only a manager can approve or reject")
        if request["status"] == "COMPLETED" and decision.decision == "approve":
            return {**request, "work_order": data["work_orders"][request["work_order_id"]], "duplicate": True}
        if request["status"] != "PENDING_APPROVAL":
            raise FlowError(409, f"request is {request['status']}")

        audit.log(request_id, "approval", **decision.model_dump())
        request["approval"] = decision.model_dump()
        if decision.decision == "reject":
            return _finish({**request, "status": "REJECTED"})

        state.save_request(request)
        before = data["inventory"]
        try:
            order = tools.run(request_id, "create_work_order", tools.create_work_order, request_id)
        except tools.ToolError as error:
            return _finish({**request, "status": "FAILED", "error": str(error)})
        except tools.NotApproved as error:
            return _finish({**request, "status": "BLOCKED", "error": str(error)})

        checks = verify(order, before)
        audit.log(request_id, "verify", checks=checks)
        status = "COMPLETED" if all(checks.values()) else "FAILED"
        request = _finish({**request, "status": status, "work_order_id": order["id"], "verification": checks})
        return {**request, "work_order": order}
