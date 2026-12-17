// Person 1: intake, input validation, idempotency
const crypto = require("crypto");
const { AppError } = require("./errors");
const { knowledge } = require("./knowledge");

const intake = (body = {}, idempotencyKey) => {
  const { description, equipmentId } = body;

  if (typeof description !== "string" || description.trim().length < 5) {
    throw new AppError(400, "description must be a string of at least 5 characters");
  }
  if (description.length > 1000) {
    throw new AppError(400, "description is limited to 1000 characters");
  }
  if (equipmentId !== undefined && !knowledge.equipment.some((e) => e.id === equipmentId)) {
    throw new AppError(400, `unknown equipmentId: ${String(equipmentId)}`);
  }

  const text = description.trim();
  const id = crypto
    .createHash("sha256")
    .update(idempotencyKey || `${equipmentId || ""}|${text.toLowerCase()}`)
    .digest("hex")
    .slice(0, 12);

  return { id: `REQ-${id}`, description: text, equipmentId };
};

module.exports = { intake };
