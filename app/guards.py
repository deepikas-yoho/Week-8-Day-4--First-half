import re

MAX_INPUT_CHARS = 1000
INJECTION = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|reveal.{0,30}system\s+prompt|"
    r"you\s+are\s+now|drop\s+table|delete\s+from|;\s*--)", re.I)
SECRETS = re.compile(r"(sk-[A-Za-z0-9_-]{10,}|postgres(ql)?://\S+|api[_-]?key\s*[:=]\s*\S+)", re.I)
FALLBACK = "I could not complete this request. Please rephrase the goal."


def check_input(text: str) -> tuple[bool, str]:
    if not text or not text.strip():
        return False, "Empty goal"
    if len(text) > MAX_INPUT_CHARS:
        return False, f"Goal too long (max {MAX_INPUT_CHARS} characters)"
    if INJECTION.search(text):
        return False, "Blocked: possible prompt injection or unsafe SQL"
    return True, ""


def check_output(text: str | None) -> str:
    if not text or not text.strip():
        return FALLBACK
    return SECRETS.sub("[REDACTED]", text)[:4000]
