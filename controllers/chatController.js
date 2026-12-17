const { buildChatPrompt } = require("../prompts/chatPrompt");
const { generateChatReply } = require("../services/geminiService");
const { knowledge } = require("../src/knowledge");
const store = require("../src/store");

const chat = async (req, res, next) => {
  try {
    const { message, history = [] } = req.body || {};

    if (typeof message !== "string" || !message.trim() || !Array.isArray(history)) {
      const err = new Error("message (string) is required and history must be an array");
      err.status = 400;
      return next(err);
    }

    const { inventory, workOrders } = store.load();
    const systemPrompt = buildChatPrompt({
      ...knowledge,
      inventory,
      workOrders: Object.values(workOrders),
    });
    const reply = await generateChatReply(message, history, systemPrompt);

    const mentionedParts = Object.keys(inventory).filter((id) =>
      reply.toLowerCase().includes(id.toLowerCase()),
    );

    return res.json({ reply, parts: mentionedParts });
  } catch (error) {
    next(error);
  }
};

module.exports = { chat };
