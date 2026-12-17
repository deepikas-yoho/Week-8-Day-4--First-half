import importlib
import os

from .base import Tool, READ

# Point these at your Week 7 RAG pipeline (module + function returning str or dict).
RAG_MODULE = os.getenv("RAG_MODULE", "rag.pipeline")
RAG_FUNCTION = os.getenv("RAG_FUNCTION", "answer")


def search_knowledge_base(question: str, k: int = 4) -> dict:
    try:
        fn = getattr(importlib.import_module(RAG_MODULE), RAG_FUNCTION)
    except (ImportError, AttributeError) as e:
        raise RuntimeError(f"RAG pipeline not available ({RAG_MODULE}.{RAG_FUNCTION}): {e}")
    result = fn(question, k=k)
    if isinstance(result, str):
        result = {"answer": result, "sources": []}
    return result


TOOL = Tool(
    name="search_knowledge_base",
    description=("Search internal company documents (HR policies, leave policy, procedures) "
                 "and return a cited answer. Use for policy or how-we-do-things questions, "
                 "NOT for sales numbers or live data."),
    parameters={"type": "object",
                "properties": {"question": {"type": "string", "minLength": 3},
                               "k": {"type": "integer", "minimum": 1, "maximum": 8, "default": 4}},
                "required": ["question"], "additionalProperties": False},
    risk=READ, func=search_knowledge_base)
