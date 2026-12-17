"""One command demo: no approval -> happy path -> tool failure. Uses a temporary state."""
import json
import os
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
tmp = Path(tempfile.mkdtemp())
os.environ.setdefault("STATE_FILE", str(tmp / "state.json"))
os.environ.setdefault("AUDIT_FILE", str(tmp / "audit.jsonl"))
sys.stdout.reconfigure(encoding="utf-8")

from flow import audit, state, tools  # noqa: E402
from flow.approve import decide  # noqa: E402
from flow.pipeline import submit  # noqa: E402

samples = json.loads((state.DATA / "sample_requests.json").read_text(encoding="utf-8"))
ok = {"decision": "approve", "approver": "DEMO-003"}

print("1) Execute without approval")
pending = submit(samples["happy_path"])
print("   status:", pending["status"], "| sources:", pending["plan"]["sources"])
try:
    tools.create_work_order(pending["request_id"])
except tools.NotApproved as error:
    print("   BLOCKED:", error)

print("2) Happy path")
done = decide(pending["request_id"], ok)
print("   status:", done["status"], "| work order:", done["work_order"]["id"], "| verification:", done["verification"])

print("3) Tool failure")
waiting = submit(samples["waiting_for_parts"])
os.environ["SIMULATE_TOOL_FAILURE"] = "create_work_order"
failed = decide(waiting["request_id"], ok)
print("   status:", failed["status"], "|", failed["error"], "| work orders:", len(state.load()["work_orders"]))

print("\nAudit of the happy path:")
for line in audit.read(pending["request_id"]):
    print("  ", line["stage"], line.get("tool", ""), line.get("status", ""))
