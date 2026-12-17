const { GoogleGenAI } = require("@google/genai");

const gemini = new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY });

const generateChatReply = async (message, history, systemPrompt) => {
  const contents = [];

  // Add conversation history
  for (const msg of history) {
    contents.push({
      role: msg.role === "assistant" ? "model" : "user",
      parts: [{ text: msg.content }],
    });
  }

  // Add new user message
  contents.push({
    role: "user",
    parts: [{ text: message }],
  });

  const response = await gemini.models.generateContent({
    model: "gemini-2.5-flash",
    config: {
      systemInstruction: systemPrompt,
    },
    contents,
  });

  return response.text || response.candidates?.[0]?.content?.parts?.[0]?.text;
};

module.exports = { generateChatReply };
