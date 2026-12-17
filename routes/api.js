const express = require("express");
const { chat } = require("../controllers/chatController");
const { submit } = require("../src/pipeline");
const { decide } = require("../src/approve");
const store = require("../src/store");
const audit = require("../src/audit");

const router = express.Router();

router.post("/ai/chat", chat);
router.post("/requests", async (req, res) =>
  res.json(await submit(req.body, req.get("Idempotency-Key"))),
);
router.post("/requests/:id/decision", (req, res) => res.json(decide(req.params.id, req.body)));
router.get("/state", (req, res) => res.json(store.load()));
router.get("/audit/:id", (req, res) => res.json(audit.read(req.params.id)));

module.exports = router;
