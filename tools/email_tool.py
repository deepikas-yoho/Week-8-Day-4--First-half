import re
from datetime import datetime

from .base import Tool, WRITE

OUTBOX: list[dict] = []
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def draft_email(to: str, subject: str, body: str) -> dict:
    if not EMAIL_RE.match(to):
        raise ValueError(f"'{to}' is not a valid email address")
    draft = {"to": to, "subject": subject, "body": body,
             "status": "DRAFTED (mock - not actually sent)",
             "created_at": datetime.now().isoformat(timespec="seconds")}
    OUTBOX.append(draft)
    return draft


TOOL = Tool(
    name="draft_email",
    description=("Draft an email (mock send, nothing leaves the system). Use after you already "
                 "have the content to include, such as sales figures or a report."),
    parameters={"type": "object",
                "properties": {"to": {"type": "string"},
                               "subject": {"type": "string", "maxLength": 150},
                               "body": {"type": "string", "maxLength": 3000}},
                "required": ["to", "subject", "body"], "additionalProperties": False},
    risk=WRITE, func=draft_email)
