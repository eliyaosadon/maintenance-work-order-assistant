"""Input/output schemas. Unknown fields are rejected."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TicketInput(Strict):
    employee_number: str = Field(min_length=1, max_length=20)
    description: str = Field(min_length=5, max_length=1000)
    location: str = Field(default="", max_length=120)
    title: str = Field(default="", max_length=120)
    category: str = Field(default="", max_length=30)
    priority: Literal["low", "medium", "high", "urgent"] = "medium"


class Understanding(Strict):
    intent: Literal["report_fault", "request_equipment", "other"]
    kb_id: str | None = None
    fault: str = Field(default="", max_length=300)
    requirements: str = Field(default="", max_length=300)


class PlanChoice(Strict):
    """What the LLM may decide. Creating a work order is not a selectable tool."""
    summary: str = Field(max_length=500)
    tools: list[Literal["search_history", "check_inventory"]]


class Part(Strict):
    sku: str
    qty: int = Field(ge=1, le=20)


class InventoryInput(Strict):
    sku: str = Field(pattern=r"^[A-Z0-9-]{2,20}$")


class InventoryOutput(Strict):
    sku: str
    available: int = Field(ge=0)


class Decision(Strict):
    decision: Literal["approve", "reject"]
    approver: str = Field(min_length=1, max_length=20)
