# Business Operations AI Agent (Week 8 Day 4 - Part 1)

Branch: `feature/ops-agent` | Folders: `app/`, `tools/`, `tests/`, `ui/`

## Tools
| Name | Description | Risk |
|---|---|---|
| query_sales_db | Read-only sales analytics via predefined SQL templates (no raw SQL) | READ |
| search_knowledge_base | RAG search over internal policy documents | READ |
| fetch_live_data | Live FX rate from a public API (frankfurter.dev) | READ |
| generate_report | Formats gathered findings into a numbered report | READ |
| draft_email | Drafts an email (mock send) | WRITE |
| update_crm | Updates customer status/notes (mock) | WRITE |

## Setup
```
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # fill OPENAI_API_KEY, DATABASE_URL
psql -f schema.sql          # table + sample data
pytest -v                   # 25 tests, no API key or DB needed
python -m app.run_goals     # 5 goals -> run_results.json
```
Set `RAG_MODULE` / `RAG_FUNCTION` in `.env` to point at your Week 7 pipeline.

## Safety
- LLM never sends SQL: it picks a template name; params are validated and bound (`%(name)s`).
- DB connection is `readonly=True`; use the `ops_readonly` role.
- Input guard (length, injection) and output guard (secret redaction), iteration limit 8, token budget 20k.
- Two failure fixes: tool errors return readable hints so the model self-corrects; duplicate calls are blocked.
- Bonus: independent tool calls in one turn run in parallel (ThreadPoolExecutor).
