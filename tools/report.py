from datetime import date

from .base import Tool, READ


def generate_report(title: str, findings: list[str]) -> dict:
    if not findings:
        raise ValueError("findings must contain at least one item")
    lines = [f"# {title}", f"_Generated {date.today()}_", ""]
    lines += [f"{i}. {f}" for i, f in enumerate(findings, 1)]
    return {"report": "\n".join(lines), "items": len(findings)}


TOOL = Tool(
    name="generate_report",
    description=("Format gathered results into a short numbered summary report. Pass the actual "
                 "findings (with numbers) collected from other tools. It does not fetch data itself."),
    parameters={"type": "object",
                "properties": {"title": {"type": "string"},
                               "findings": {"type": "array", "items": {"type": "string"},
                                            "minItems": 1, "maxItems": 15}},
                "required": ["title", "findings"], "additionalProperties": False},
    risk=READ, func=generate_report)
