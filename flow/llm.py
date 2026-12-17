"""LLM call that returns schema-validated JSON, or None so the caller uses rules."""
import logging
import os

from pydantic import BaseModel


def ask_json(prompt: str, text: str, schema: type[BaseModel]) -> BaseModel | None:
    if not os.getenv("GEMINI_API_KEY"):
        return None
    for _ in range(2):  # limited retry
        try:
            from gemini_service import generate_chat_reply

            reply = generate_chat_reply(text, [], prompt)
            return schema.model_validate_json(reply.strip().removeprefix("```json").removesuffix("```").strip())
        except Exception:
            logging.exception("LLM call failed")
    return None
