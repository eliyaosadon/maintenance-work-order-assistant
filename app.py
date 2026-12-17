import logging
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

load_dotenv()

from chat_prompt import CHAT_PROMPT  # noqa: E402
from gemini_service import generate_chat_reply  # noqa: E402

app = FastAPI()


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[Message] = []


@app.get("/")
def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.post("/api/ai/chat")
def chat(body: ChatRequest):
    try:
        history = [m.model_dump() for m in body.history]
        return {"reply": generate_chat_reply(body.message, history, CHAT_PROMPT)}
    except Exception:
        logging.exception("chat failed")
        raise HTTPException(status_code=500, detail="Failed to generate AI reply")
