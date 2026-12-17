// Person 3: the three tools. Only createWorkOrder changes state.
const { knowledge } = require("./knowledge");
const store = require("./store");
const { AppError } = require("./errors");

const searchHistory = (equipmentId) =>
  knowledge.history.filter((h) => h.equipmentId === equipmentId);

const checkInventory = (partId) => store.load().inventory[partId] ?? 0;

// Creates the work order, reserves parts and updates the request in ONE write.
const createWorkOrder = (requestId, approver) => {
  const state = store.load();
  const request = state.requests[requestId];
  if (request?.status !== "PENDING_APPROVAL") {
    throw new AppError(409, "work order can only be created for a pending request");
  }

  const { plan } = request;
  const inStock = plan.parts.every((p) => (state.inventory[p.partId] ?? 0) >= p.qty);
  if (inStock) plan.parts.forEach((p) => (state.inventory[p.partId] -= p.qty));

  const workOrder = {
    id: `WO-${requestId.slice(4)}`,
    requestId,
    equipmentId: plan.equipmentId,
    priority: plan.priority,
    steps: plan.steps,
    parts: plan.parts.map(({ partId, qty }) => ({ partId, qty })),
    status: inStock ? "OPEN" : "WAITING_FOR_PARTS",
    approvedBy: approver,
    createdAt: new Date().toISOString(),
  };

  state.workOrders[workOrder.id] = workOrder;
  Object.assign(request, { status: "EXECUTED", workOrderId: workOrder.id });
  store.save(state);
  return workOrder;
};

module.exports = { searchHistory, checkInventory, createWorkOrder };
