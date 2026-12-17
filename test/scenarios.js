// Person 5: the 5 scenarios, used by both `npm test` and `npm run asbuilt`
const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { submit } = require("../src/pipeline");
const { decide } = require("../src/approve");
const store = require("../src/store");

// isolated state per scenario, rules instead of the LLM for repeatable results
const reset = () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "mwo-"));
  process.env.STATE_FILE = path.join(dir, "state.json");
  process.env.AUDIT_FILE = path.join(dir, "audit.log");
  delete process.env.GEMINI_API_KEY;
};

const leak = { description: "PUMP-101 has a leak near the shaft" };
const ok = { decision: "approve", approver: "Dana" };

const scenarios = [
  ["Happy path: approval opens a work order and reserves the part", async () => {
    const { request } = await submit(leak);
    assert.equal(request.status, "PENDING_APPROVAL");
    assert.equal(store.load().inventory["SEAL-22"], 3); // nothing changes before approval
    const result = decide(request.id, ok);
    assert.equal(result.workOrder.status, "OPEN");
    assert.ok(result.verification.ok);
    assert.equal(store.load().inventory["SEAL-22"], 2);
  }],
  ["Invalid input is rejected", async () => {
    await assert.rejects(submit({ description: "x" }), { status: 400 });
    await assert.rejects(submit({ ...leak, equipmentId: "NOPE-1" }), { status: 400 });
  }],
  ["Human rejects: no work order, inventory unchanged", async () => {
    const { request } = await submit(leak);
    decide(request.id, { decision: "reject", approver: "Dana" });
    assert.deepEqual(store.load().workOrders, {});
    assert.equal(store.load().inventory["SEAL-22"], 3);
    assert.throws(() => decide(request.id, ok), { status: 409 });
  }],
  ["Idempotency: repeated submit and approve act once", async () => {
    const first = await submit(leak);
    const second = await submit(leak);
    assert.ok(second.duplicate);
    decide(first.request.id, ok);
    assert.ok(decide(first.request.id, ok).duplicate);
    assert.equal(Object.keys(store.load().workOrders).length, 1);
    assert.equal(store.load().inventory["SEAL-22"], 2);
  }],
  ["Missing part: work order waits for parts (Hebrew input)", async () => {
    const { request } = await submit({ description: "CONV-204 הרצועה קרועה" });
    const { workOrder } = decide(request.id, ok);
    assert.equal(workOrder.status, "WAITING_FOR_PARTS");
    assert.equal(store.load().inventory["BELT-A42"], 0);
  }],
];

module.exports = { scenarios, reset };
