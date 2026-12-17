import json

from jsonschema import ValidationError, validate

from . import crm, email_tool, knowledge_base, live_data, report, sales_db

TOOLS = {t.name: t for t in (sales_db.TOOL, knowledge_base.TOOL, email_tool.TOOL,
                             crm.TOOL, report.TOOL, live_data.TOOL)}


def tool_specs() -> list[dict]:
    return [t.spec() for t in TOOLS.values()]


def execute_tool(name: str, args: dict) -> str:
    """Always returns a JSON string. Errors are returned as {"error": ...} for the LLM to read."""
    tool = TOOLS.get(name)
    if tool is None:
        return json.dumps({"error": f"Unknown tool '{name}'. Available: {sorted(TOOLS)}"})
    try:
        validate(args, tool.parameters)
        return json.dumps(tool.func(**args), default=str)
    except ValidationError as e:
        return json.dumps({"error": f"Invalid arguments: {e.message}"})
    except Exception as e:  # tool failures must never crash the agent loop
        return json.dumps({"error": f"{type(e).__name__}: {e}"})
