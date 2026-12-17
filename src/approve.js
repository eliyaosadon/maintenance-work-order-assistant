// Person 4: human approval gate, execution and post-action verification
const store = require("./store");
const audit = require("./audit");
const { createWorkOrder } = require("./tools");
const { AppError } = require("./errors");

const verify = (workOrder, inventoryBefore) => {
  const state = store.load(); // re-read what was actually persisted
  const saved = state.workOrders[workOrder.id];
  const reserved = workOrder.status === "OPEN";
  const checks = {
    workOrderSaved: Boolean(saved),
    requestLinked: state.requests[workOrder.requestId]?.workOrderId === workOrder.id,
    inventoryCorrect: workOrder.parts.every(
      (p) => state.inventory[p.partId] === inventoryBefore[p.partId] - (reserved ? p.qty : 0),
    ),
  };
  return { ok: Object.values(checks).every(Boolean), checks };
};

const decide = (requestId, { decision, approver } = {}) => {
  if (!["approve", "reject"].includes(decision)) {
    throw new AppError(400, "decision must be 'approve' or 'reject'");
  }
  if (typeof approver !== "string" || !approver.trim()) {
    throw new AppError(400, "approver is required");
  }

  const state = store.load();
  const request = state.requests[requestId];
  if (!request) throw new AppError(404, "request not found");

  // idempotent: approving twice returns the same work order
  if (request.status === "EXECUTED" && decision === "approve") {
    return { request, workOrder: state.workOrders[request.workOrderId], duplicate: true };
  }
  if (request.status !== "PENDING_APPROVAL") {
    throw new AppError(409, `request is ${request.status}`);
  }

  audit.log(requestId, "approve", { decision, approver });

  if (decision === "reject") {
    return { request: store.saveRequest({ ...request, status: "REJECTED" }) };
  }

  const inventoryBefore = { ...state.inventory };
  const workOrder = createWorkOrder(requestId, approver.trim());
  audit.log(requestId, "execute", { workOrderId: workOrder.id, status: workOrder.status });

  const verification = verify(workOrder, inventoryBefore);
  audit.log(requestId, "verify", verification);
  if (!verification.ok) throw new AppError(500, "post-action verification failed");

  return { request: store.load().requests[requestId], workOrder, verification };
};

module.exports = { decide };
