from .base import Tool, WRITE

CRM = {"C001": {"name": "Acme Corp", "status": "lead", "notes": ""},
       "C002": {"name": "Globex", "status": "customer", "notes": ""}}
ALLOWED_STATUS = ["lead", "prospect", "customer", "churned"]


def update_crm(customer_id: str, status: str | None = None, notes: str | None = None) -> dict:
    if customer_id not in CRM:
        raise ValueError(f"Unknown customer_id '{customer_id}'. Known: {sorted(CRM)}")
    if status is None and notes is None:
        raise ValueError("Provide status and/or notes")
    if status is not None and status not in ALLOWED_STATUS:
        raise ValueError(f"status must be one of {ALLOWED_STATUS}")
    if status is not None:
        CRM[customer_id]["status"] = status
    if notes is not None:
        CRM[customer_id]["notes"] = notes
    return {"updated": customer_id, "record": dict(CRM[customer_id]), "mock": True}


TOOL = Tool(
    name="update_crm",
    description="Update a customer's status or notes in the CRM (mock). Needs a customer_id like C001.",
    parameters={"type": "object",
                "properties": {"customer_id": {"type": "string", "pattern": "^C\\d{3}$"},
                               "status": {"type": "string", "enum": ALLOWED_STATUS},
                               "notes": {"type": "string", "maxLength": 500}},
                "required": ["customer_id"], "additionalProperties": False},
    risk=WRITE, func=update_crm)
