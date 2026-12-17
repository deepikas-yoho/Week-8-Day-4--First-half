import os
from contextlib import closing
from datetime import date

import psycopg2
import psycopg2.extras

from .base import Tool, READ

# The LLM only picks a template NAME plus simple typed params. It never sends SQL.
TEMPLATES = {
    "sales_by_region": """
        SELECT region, SUM(amount) AS total_sales, COUNT(*) AS orders
        FROM sales WHERE sale_date >= %(start)s AND sale_date < %(end)s
        GROUP BY region ORDER BY total_sales DESC""",
    "top_products": """
        SELECT product, SUM(amount) AS total_sales
        FROM sales WHERE sale_date >= %(start)s AND sale_date < %(end)s
        GROUP BY product ORDER BY total_sales DESC LIMIT %(limit)s""",
    "sales_by_rep": """
        SELECT sales_rep, SUM(amount) AS total_sales
        FROM sales WHERE sale_date >= %(start)s AND sale_date < %(end)s
        GROUP BY sales_rep ORDER BY total_sales DESC""",
    "monthly_total": """
        SELECT SUM(amount) AS total_sales, COUNT(*) AS orders
        FROM sales WHERE sale_date >= %(start)s AND sale_date < %(end)s""",
}


def month_range(month: str, today: date | None = None) -> tuple[date, date]:
    """Return [start, end) for 'last_month' or 'YYYY-MM'."""
    if month == "last_month":
        today = today or date.today()
        y, m = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
    else:
        try:
            y_s, m_s = month.split("-")
            y, m = int(y_s), int(m_s)
            date(y, m, 1)
        except Exception:
            raise ValueError("month must be 'last_month' or 'YYYY-MM' (e.g. '2026-11')")
    start = date(y, m, 1)
    end = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
    return start, end


def _connect():
    conn = psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=10)
    conn.set_session(readonly=True, autocommit=True)  # read-only at connection level
    return conn


def _plain(v):
    return float(v) if hasattr(v, "quantize") else v  # Decimal -> float


def query_sales_db(template: str, month: str = "last_month", limit: int = 5) -> dict:
    if template not in TEMPLATES:
        raise ValueError(f"Unknown template '{template}'. Allowed: {sorted(TEMPLATES)}")
    limit = int(limit)
    if not 1 <= limit <= 20:
        raise ValueError("limit must be between 1 and 20")
    start, end = month_range(month)
    params = {"start": start, "end": end, "limit": limit}
    with closing(_connect()) as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(TEMPLATES[template], params)  # parameterised, never string-formatted
        rows = [{k: _plain(v) for k, v in r.items()} for r in cur.fetchall()]
    return {"template": template, "period": f"{start} to {end} (end exclusive)", "rows": rows}


TOOL = Tool(
    name="query_sales_db",
    description=("Read-only sales analytics from the company database. Choose ONE predefined "
                 "template: sales_by_region, top_products, sales_by_rep, monthly_total. "
                 "Use for any question about sales numbers. Does not accept SQL."),
    parameters={
        "type": "object",
        "properties": {
            "template": {"type": "string", "enum": list(TEMPLATES)},
            "month": {"type": "string", "description": "'last_month' or 'YYYY-MM'", "default": "last_month"},
            "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
        },
        "required": ["template"], "additionalProperties": False},
    risk=READ, func=query_sales_db)
