// Person 3: the plan is built only from retrieved records, so no invented parts
const { knowledge } = require("./knowledge");
const { checkInventory } = require("./tools");
const { assertPlan } = require("./schema");

const buildPlan = (equipmentId, { records, sources }) => {
  const record = records[0];
  return assertPlan({
    equipmentId,
    cause: record.cause,
    priority: knowledge.equipment.find((e) => e.id === equipmentId).criticality,
    steps: record.steps,
    parts: record.parts.map((p) => ({ ...p, available: checkInventory(p.partId) })),
    sources,
  });
};

module.exports = { buildPlan };
