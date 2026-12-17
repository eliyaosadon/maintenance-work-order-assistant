// Person 5: runs the scenarios and writes docs/as-built.html
const fs = require("fs");
const path = require("path");
const { scenarios, reset } = require("../test/scenarios");
const audit = require("../src/audit");

const esc = (v) => String(v).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const table = (head, rows) =>
  `<table><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr>${rows
    .map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</table>`;

(async () => {
  const results = [];
  let sample = [];
  for (const [name, run] of scenarios) {
    reset();
    try {
      await run();
      results.push([name, "PASS"]);
    } catch (error) {
      results.push([name, `FAIL: ${error.message}`]);
    }
    if (!sample.length) sample = audit.read();
  }

  const html = `<!doctype html><meta charset="utf-8"><title>As-Built: Maintenance Work Order Assistant</title>
<style>body{font-family:system-ui;max-width:900px;margin:24px auto;padding:0 16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:6px;text-align:left;vertical-align:top;word-break:break-word}</style>
<h1>As-Built: Maintenance Work Order Assistant</h1>
<p>Generated ${new Date().toISOString()}</p>
<h2>Flow</h2>
${table(["Stage", "File", "What it does"], [
    ["Intake", "src/intake.js, src/store.js", "Validation, idempotency, state"],
    ["Understand", "src/understand.js", "Gemini extraction, rule fallback"],
    ["Retrieve", "src/retrieve.js", "History records with source ids"],
    ["Plan", "src/plan.js, src/tools.js, src/schema.js", "Plan from records, schema check"],
    ["Approve", "src/approve.js", "Stops until a human decides"],
    ["Execute + Verify", "src/tools.js, src/approve.js", "Creates work order, reserves parts, re-reads state"],
    ["Audit", "src/audit.js", "One line per stage"],
  ])}
<h2>Tools</h2>
${table(["Tool", "Changes state"], [["searchHistory", "no"], ["checkInventory", "no"], ["createWorkOrder", "yes, only after approval"]])}
<h2>Test results (rule-based mode, no LLM)</h2>
${table(["Scenario", "Result"], results)}
<h2>Sample audit trail (scenario 1)</h2>
${table(["Time", "Stage", "Details"], sample.map((e) => [e.at, e.stage, JSON.stringify(e.details)]))}
<h2>Known limitations</h2>
<ul><li>No authentication: the approver name is typed in, so the server listens on localhost only.</li>
<li>State is a single JSON file, suitable for one server process.</li></ul>`;

  fs.writeFileSync(path.join(__dirname, "../docs/as-built.html"), html);
  console.log(results.map((r) => r.join(" -> ")).join("\n"));
  if (results.some((r) => r[1] !== "PASS")) process.exitCode = 1;
})();
