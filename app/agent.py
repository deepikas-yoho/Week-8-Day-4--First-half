import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv

from tools import execute_tool, tool_specs
from .guards import check_input, check_output

load_dotenv()

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
MAX_ITERATIONS = 8
TOKEN_BUDGET = 20_000
MAX_TOOL_CHARS = 4000  # keep huge tool outputs from blowing the token budget

SYSTEM_PROMPT = """You are a Business Operations assistant.
- Use tools for facts. Never invent numbers.
- Sales numbers: query_sales_db. Policies: search_knowledge_base. Currency rates: fetch_live_data.
- Call independent tools together in the same turn.
- Never repeat a tool call you already made; reuse its result.
- If a tool returns an error, read it, fix the arguments once, and retry.
- Dates: use 'last_month' or 'YYYY-MM' for months.
- When done, give a short final answer that includes the key numbers."""


def get_client():
    from openai import OpenAI  # lazy so imports/tests work without an API key
    return OpenAI()


def _is_error(out: str) -> bool:
    try:
        data = json.loads(out)
        return isinstance(data, dict) and "error" in data
    except ValueError:
        return False


def run_agent(goal: str, parallel: bool = True, client=None, model: str = MODEL) -> dict:
    t0 = time.time()
    state = {"goal": goal, "steps": 0, "tokens": 0, "tool_calls": [],
             "duplicates": 0, "status": "running", "answer": None}

    ok, reason = check_input(goal)
    if not ok:
        state.update(status="blocked", answer=reason, seconds=0.0)
        return state

    client = client or get_client()
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": goal}]
    seen: set[str] = set()

    for _ in range(MAX_ITERATIONS):
        if state["tokens"] >= TOKEN_BUDGET:
            state["status"] = "token_budget_exceeded"
            break

        resp = client.chat.completions.create(
            model=model, messages=messages, tools=tool_specs(), temperature=0)
        state["steps"] += 1
        state["tokens"] += resp.usage.total_tokens
        msg = resp.choices[0].message

        if not msg.tool_calls:  # model is done
            state.update(status="success", answer=check_output(msg.content))
            break

        messages.append({
            "role": "assistant", "content": msg.content,
            "tool_calls": [{"id": tc.id, "type": "function",
                            "function": {"name": tc.function.name,
                                         "arguments": tc.function.arguments or "{}"}}
                           for tc in msg.tool_calls]})

        results: dict[str, str] = {}
        jobs: list[tuple[str, str, dict]] = []
        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
                if not isinstance(args, dict):
                    raise ValueError("arguments must be a JSON object")
            except ValueError as e:
                results[tc.id] = json.dumps({"error": f"Arguments were not valid JSON: {e}"})
                continue
            key = tc.function.name + json.dumps(args, sort_keys=True)
            if key in seen:  # failure fix: repeated identical calls
                state["duplicates"] += 1
                results[tc.id] = json.dumps({"error": "Duplicate call. Use the earlier result."})
            else:
                seen.add(key)
                jobs.append((tc.id, tc.function.name, args))

        if parallel and len(jobs) > 1:  # bonus: independent calls run concurrently
            with ThreadPoolExecutor(max_workers=min(len(jobs), 6)) as pool:
                outs = list(pool.map(lambda j: execute_tool(j[1], j[2]), jobs))
        else:
            outs = [execute_tool(j[1], j[2]) for j in jobs]

        for (tid, name, args), out in zip(jobs, outs):
            results[tid] = out
            state["tool_calls"].append({"tool": name, "args": args, "error": _is_error(out)})

        for tc in msg.tool_calls:
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": results[tc.id][:MAX_TOOL_CHARS]})
    else:
        state["status"] = "iteration_limit"

    if state["answer"] is None:
        state["answer"] = check_output(None)
    state["seconds"] = round(time.time() - t0, 1)
    return state
