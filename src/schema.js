// Person 3: schema validation
const Ajv = require("ajv");
const { AppError } = require("./errors");

const ajv = new Ajv();

const validatePlan = ajv.compile({
  type: "object",
  additionalProperties: false,
  required: ["equipmentId", "cause", "priority", "steps", "parts", "sources"],
  properties: {
    equipmentId: { type: "string" },
    cause: { type: "string", minLength: 1 },
    priority: { enum: ["low", "medium", "high"] },
    steps: { type: "array", minItems: 1, items: { type: "string" } },
    sources: { type: "array", minItems: 1, items: { type: "string" } },
    parts: {
      type: "array",
      items: {
        type: "object",
        additionalProperties: false,
        required: ["partId", "qty", "available"],
        properties: {
          partId: { type: "string" },
          qty: { type: "integer", minimum: 1 },
          available: { type: "integer", minimum: 0 },
        },
      },
    },
  },
});

const assertPlan = (plan) => {
  if (!validatePlan(plan)) {
    throw new AppError(500, `invalid plan: ${ajv.errorsText(validatePlan.errors)}`);
  }
  return plan;
};

module.exports = { assertPlan };
