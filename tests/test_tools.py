import json
import sys
import types
from datetime import date

import pytest

from tools import TOOLS, execute_tool
from tools import crm, email_tool, live_data, report, sales_db


def run(name, args):
    return json.loads(execute_tool(name, args))


def test_six_tools_have_description_schema_risk():
    assert set(TOOLS) == {"query_sales_db", "search_knowledge_base", "draft_email",
                          "update_crm", "generate_report", "fetch_live_data"}
    for t in TOOLS.values():
        assert t.description and t.parameters["type"] == "object"
        assert t.risk in {"READ", "WRITE", "SEND_DELETE"}


def test_no_tool_accepts_raw_sql():
    for t in TOOLS.values():
        assert not set(t.parameters["properties"]) & {"sql", "query", "statement"}, t.name
        assert t.parameters["additionalProperties"] is False


def test_sales_rejects_sql_as_template():
    assert "error" in run("query_sales_db", {"template": "SELECT * FROM sales; DROP TABLE sales"})


def test_sales_rejects_extra_sql_argument():
    assert "error" in run("query_sales_db", {"template": "monthly_total", "sql": "DROP TABLE sales"})


def test_sales_rejects_sql_in_month():
    assert "error" in run("query_sales_db", {"template": "monthly_total", "month": "2026-11'; DROP TABLE sales;--"})


def test_all_templates_are_select_only_and_parameterised():
    for name, sql in sales_db.TEMPLATES.items():
        s = sql.strip().upper()
        assert s.startswith("SELECT"), name
        assert "%(start)s" in sql and "%(end)s" in sql
        for bad in ("INSERT", "UPDATE", "DELETE", "DROP", "ALTER"):
            assert bad not in s.split(), name


def test_month_range():
    assert sales_db.month_range("last_month", date(2026, 1, 15)) == (date(2025, 12, 1), date(2026, 1, 1))
    assert sales_db.month_range("last_month", date(2026, 12, 17)) == (date(2026, 11, 1), date(2026, 12, 1))
    assert sales_db.month_range("2026-12") == (date(2026, 12, 1), date(2027, 1, 1))
    for bad in ("November", "2026-13", ""):
        with pytest.raises(ValueError):
            sales_db.month_range(bad)


def test_sales_query_uses_bound_params_and_closes(monkeypatch):
    captured = {}

    class Cur:
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def execute(s, sql, params): captured.update(sql=sql, params=params)
        def fetchall(s):
            from decimal import Decimal
            return [{"region": "South", "total_sales": Decimal("100.50"), "orders": 2}]

    class Conn:
        closed = False
        def cursor(s, **kw): return Cur()
        def close(s): Conn.closed = True

    monkeypatch.setattr(sales_db, "_connect", lambda: Conn())
    out = sales_db.query_sales_db("sales_by_region", "2026-11")
    assert out["rows"] == [{"region": "South", "total_sales": 100.5, "orders": 2}]
    assert captured["params"]["start"] == date(2026, 11, 1)
    assert Conn.closed


def test_draft_email():
    d = email_tool.draft_email("a@b.com", "Hi", "Body")
    assert "mock" in d["status"]
    with pytest.raises(ValueError):
        email_tool.draft_email("not-an-email", "Hi", "Body")


def test_update_crm():
    out = crm.update_crm("C001", status="prospect", notes="demo booked")
    assert out["record"]["status"] == "prospect"
    with pytest.raises(ValueError):
        crm.update_crm("C999", status="lead")
    with pytest.raises(ValueError):
        crm.update_crm("C001")
    assert "error" in run("update_crm", {"customer_id": "C001", "status": "bogus"})


def test_generate_report():
    out = report.generate_report("Sales", ["South: 100", "North: 80"])
    assert "1. South: 100" in out["report"] and out["items"] == 2
    with pytest.raises(ValueError):
        report.generate_report("Empty", [])


def test_fetch_live_data(monkeypatch):
    class R:
        def raise_for_status(self): pass
        def json(self): return {"base": "USD", "date": "2026-12-17", "rates": {"INR": 90.1}}

    monkeypatch.setattr(live_data.requests, "get", lambda *a, **k: R())
    assert live_data.fetch_live_data("usd", "inr")["rates"]["INR"] == 90.1
    assert "error" in run("fetch_live_data", {"base": "US", "target": "INR"})


def test_search_knowledge_base(monkeypatch):
    fake = types.ModuleType("rag.pipeline")
    fake.answer = lambda q, k=4: {"answer": "12 days leave", "sources": ["hr.pdf"]}
    monkeypatch.setitem(sys.modules, "rag", types.ModuleType("rag"))
    monkeypatch.setitem(sys.modules, "rag.pipeline", fake)
    assert run("search_knowledge_base", {"question": "leave policy"})["answer"] == "12 days leave"


def test_search_knowledge_base_missing_pipeline_returns_error(monkeypatch):
    monkeypatch.setattr("tools.knowledge_base.RAG_MODULE", "nonexistent_module_xyz")
    assert "error" in run("search_knowledge_base", {"question": "leave policy"})


def test_unknown_tool():
    assert "error" in run("delete_everything", {})
