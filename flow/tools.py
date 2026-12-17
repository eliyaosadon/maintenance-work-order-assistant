"""Tools. search_history and check_inventory only read. create_work_order changes state."""
import os
from datetime import datetime, timezone

from . import audit, state
from .schemas import InventoryInput, InventoryOutput, Part

MAX_ATTEMPTS = 3


class ToolError(Exception):
    pass


class NotApproved(Exception):
    pass


def _maybe_fail(name: str) -> None:
    if os.getenv("SIMULATE_TOOL_FAILURE") == name:
        raise ConnectionError(f"simulated failure of {name}")


def run(request_id: str, name: str, fn, *args):
    """Every tool call: limited retry, audited, safe stop with ToolError."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            _maybe_fail(name)
            result = fn(*args)
            audit.log(request_id, "tool_call", tool=name, attempt=attempt, result=result)
            return result
        except NotApproved:
            raise
        except Exception as error:
            audit.log(request_id, "tool_error", tool=name, attempt=attempt, error=str(error))
    raise ToolError(f"{name} failed after {MAX_ATTEMPTS} attempts")


def search_history(fault_code: str) -> list[dict]:
    return [h for h in state.load()["history"] if h["fault_code"] == fault_code]


def check_inventory(sku: str) -> dict:
    sku = InventoryInput(sku=sku).sku
    out = InventoryOutput(sku=sku, available=state.load()["inventory"][sku])
    return out.model_dump()


def create_work_order(request_id: str) -> dict:
    """Refuses to run without a recorded manager approval. Safe to repeat."""
    with state.LOCK:
        data = state.load()
        request = data["requests"].get(request_id)
        order_id = f"WO-{request_id[4:]}"
        if order_id in data["work_orders"]:
            return data["work_orders"][order_id]
        approval = (request or {}).get("approval") or {}
        if approval.get("decision") != "approve" or data["employees"].get(approval.get("approver")) != "manager":
            raise NotApproved("work order requires a manager approval")

        # uniqueness is enforced at write time, not only at intake
        for order in data["work_orders"].values():
            if (order["machine_id"], order["fault_code"]) == (request["machine_id"], request["fault_code"]):
                audit.log(request_id, "blocked", reason="active work order exists", work_order_id=order["work_order_id"])
                raise NotApproved(f"active work order {order['work_order_id']} already exists")

        parts = [Part(**p).model_dump() for p in request["plan"]["parts"]]
        in_stock = all(data["inventory"].get(p["sku"], 0) >= p["qty"] for p in parts)
        if in_stock:
            for p in parts:
                data["inventory"][p["sku"]] -= p["qty"]
        order = {
            "id": order_id,
            "work_order_id": order_id,
            "machine_id": request["machine_id"],
            "fault_code": request["fault_code"],
            "request_id": request_id,
            "steps": request["plan"]["steps"],
            "parts": parts,
            "status": "OPEN" if in_stock else "ON_HOLD",
            "approved_by": approval["approver"],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        data["work_orders"][order_id] = order
        state.save(data)
        return order
