import requests

from .base import Tool, READ

API_URL = "https://api.frankfurter.dev/v1/latest"


def fetch_live_data(base: str, target: str) -> dict:
    r = requests.get(API_URL, params={"base": base.upper(), "symbols": target.upper()}, timeout=10)
    r.raise_for_status()
    data = r.json()
    if target.upper() not in data.get("rates", {}):
        raise ValueError(f"No rate returned for {base.upper()}->{target.upper()}")
    return {"base": data["base"], "date": data["date"], "rates": data["rates"], "source": "frankfurter.dev"}


TOOL = Tool(
    name="fetch_live_data",
    description=("Get today's foreign-exchange rate from a public API (e.g. USD to INR). "
                 "Use for any current currency conversion question."),
    parameters={"type": "object",
                "properties": {"base": {"type": "string", "pattern": "^[A-Za-z]{3}$", "description": "e.g. USD"},
                               "target": {"type": "string", "pattern": "^[A-Za-z]{3}$", "description": "e.g. INR"}},
                "required": ["base", "target"], "additionalProperties": False},
    risk=READ, func=fetch_live_data)
