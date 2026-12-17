import logging
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

load_dotenv()

from chat_prompt import build_chat_prompt  # noqa: E402
from flow import audit  # noqa: E402
from flow.approve import decide  # noqa: E402
from flow.pipeline import FlowError, submit  # noqa: E402
from gemini_service import generate_chat_reply  # noqa: E402
from supabase_data import get_assistant_context  # noqa: E402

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
        return {"reply": generate_chat_reply(body.message, history, build_chat_prompt(get_assistant_context()))}
    except Exception:
        logging.exception("chat failed")
        raise HTTPException(status_code=500, detail="Failed to generate AI reply")


def _run(fn, *args):
    try:
        return fn(*args)
    except FlowError as error:
        raise HTTPException(status_code=error.status, detail=str(error))


@app.post("/api/requests")
def create_request(body: dict, idempotency_key: str | None = Header(default=None)):
    return _run(submit, body, idempotency_key)


@app.post("/api/requests/{request_id}/decision")
def request_decision(request_id: str, body: dict):
    return _run(decide, request_id, body)


@app.get("/api/audit/{request_id}")
def request_audit(request_id: str):
    return audit.read(request_id)
