// Person 5: append-only audit log
const fs = require("fs");
const path = require("path");

const auditFile = () =>
  process.env.AUDIT_FILE || path.join(__dirname, "../data/audit.log");

const log = (requestId, stage, details) =>
  fs.appendFileSync(
    auditFile(),
    JSON.stringify({ at: new Date().toISOString(), requestId, stage, details }) + "\n",
  );

const read = (requestId) =>
  fs.existsSync(auditFile())
    ? fs.readFileSync(auditFile(), "utf8").split("\n").filter(Boolean).map(JSON.parse)
        .filter((e) => !requestId || e.requestId === requestId)
    : [];

module.exports = { log, read };
