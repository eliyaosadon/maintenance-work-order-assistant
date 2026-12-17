"""Read-only data for the assistant. Uses the secret key, server side only."""
import logging
import os

import httpx


def _select(table: str, columns: str) -> list[dict]:
    key = os.environ["SUPABASE_SECRET_KEY"]
    response = httpx.get(
        f"{os.environ['SUPABASE_URL']}/rest/v1/{table}",
        params={"select": columns, "is_active": "eq.true"},
        headers={"apikey": key},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def get_assistant_context() -> dict | None:
    """Fault domains and stock only. Employee details are never sent to the LLM."""
    if not (os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SECRET_KEY")):
        return None
    try:
        return {
            "fault_categories": _select("fault_categories", "id,name_he,default_priority,sla_hours"),
            "inventory": _select("inventory_items", "sku,name_he,category_id,item_type,quantity,location"),
        }
    except (httpx.HTTPError, ValueError):
        logging.exception("supabase read failed")
        return None
