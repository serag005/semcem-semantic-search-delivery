"""Optional: a tiny HTTP endpoint so any backend (Laravel, etc.) can call the search.

Run:   uvicorn api:app --host 127.0.0.1 --port 8000
Call:  GET /search?q=ماركت&limit=20      ->  {"query": "...", "results": [{"product_id": 12, "score": 0.91}, ...]}

Keep it on 127.0.0.1 (internal) and let your backend call it; do not expose it publicly as is.
"""
from fastapi import FastAPI, Query

from semcem_search.search import SemcemSearch

app = FastAPI(title="semcem semantic search")
_search = SemcemSearch("index")


@app.get("/health")
def health():
    return {"status": "ok", "products": _search.info["products"]}


@app.get("/search")
def search(q: str = Query(..., min_length=1, max_length=200),
           limit: int = Query(20, ge=1, le=100),
           department: str | None = None):
    results = _search.search(q, top_k=limit, department=department)
    return {
        "query": q,
        "results": [{"product_id": r["product_id"], "score": r["score"]} for r in results],
    }
