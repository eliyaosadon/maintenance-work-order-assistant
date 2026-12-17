// Flow: intake -> understand -> retrieve -> plan -> (stop for approval)
const { intake } = require("./intake");
const { understand } = require("./understand");
const { retrieve } = require("./retrieve");
const { buildPlan } = require("./plan");
const store = require("./store");
const audit = require("./audit");

const submit = async (body, idempotencyKey) => {
  const input = intake(body, idempotencyKey);
  const existing = store.load().requests[input.id];
  if (existing) return { request: existing, duplicate: true };

  audit.log(input.id, "intake", input);
  const understanding = await understand(input);
  audit.log(input.id, "understand", understanding);

  const found = retrieve(understanding);
  audit.log(input.id, "retrieve", { sources: found.sources });

  // a parallel identical submit may have finished while we waited for the LLM
  const raced = store.load().requests[input.id];
  if (raced) return { request: raced, duplicate: true };

  if (!found.records.length) {
    const request = store.saveRequest({ ...input, understanding, status: "NEEDS_INFO" });
    audit.log(input.id, "plan", { skipped: "no matching history record" });
    return { request };
  }

  const plan = buildPlan(understanding.equipmentId, found);
  audit.log(input.id, "plan", plan);
  return { request: store.saveRequest({ ...input, understanding, plan, status: "PENDING_APPROVAL" }) };
};

module.exports = { submit };
