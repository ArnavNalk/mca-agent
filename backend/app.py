from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

from backend.retriever import HybridRetriever
from backend.answerer_ollama import answer_with_citations

# ---------- config ----------
SCORE_CLARIFY = 0.50
MIN_RESULTS   = 3
TOP_K_DEFAULT = 8

SUGGESTED_PROMPTS = [
    "What Acts does MCA administer? Cite sections.",
    "Explain the renaming of the Ministry in 2007 with section numbers.",
    "List companies investigated by SFIO in 2008 with citations.",
    "Budget allocation trends for MCA (2010–2015): table + citations.",
    "ROC reforms summary (2012): bullet points + references.",
    "Year-over-year change in company registrations (2019→2020).",
]

# ---------- app ----------
app = FastAPI(title="MCA Agent Backend (MVP)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

retriever = HybridRetriever(alpha=0.5)

# ---------- IO models ----------
class QueryIn(BaseModel):
    q: str
    top_k: int = TOP_K_DEFAULT
    years: Optional[List[int]] = None
    model: Optional[str] = None
    mode: Optional[str] = None  # "fast" | "smart"

class QueryOut(BaseModel):
    answer: str
    hits: List[Dict[str, Any]]
    needs_clarification: bool = False
    follow_ups: Optional[List[str]] = None

# ---------- helpers ----------
def format_citation(meta: Dict[str, Any]) -> str:
    return f"{meta.get('year')} §{meta.get('section')} ({meta.get('doc_id')})"

def need_clarifier(hits: List[Dict[str, Any]]) -> bool:
    if not hits or len(hits) < MIN_RESULTS:
        return True
    return hits[0]["score"] < SCORE_CLARIFY

def followup_suggestions(q: str, hits: List[Dict[str, Any]]) -> List[str]:
    return [
        "Which year do you care about (e.g., 2007, 2012, 2020)?",
        "Do you want a summary or exact sections?",
        "Should I limit to a specific chapter (e.g., Chapter I or V)?",
    ]

def map_hits(hits: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    mapped = []
    for h in hits:
        mapped.append({
            "score": h["score"],
            "citation": format_citation(h["metadata"]),
            "metadata": h["metadata"],
            "preview": " ".join(h["text"].split())[:300] + ("…" if len(h["text"]) > 300 else "")
        })
    return mapped

def pick_model(inp: QueryIn) -> str | None:
    if inp.model:
        return inp.model
    if inp.mode == "smart":
        return "qwen2.5:7b-instruct"
    if inp.mode == "fast":
        return "gemma:2b"
    if len(inp.q) > 220 or any(w in inp.q.lower() for w in ["trend","compare","year-over-year","table","budget"]):
        return "qwen2.5:7b-instruct"
    return None

# ---------- routes ----------
@app.get("/health")
def health():
    return {"ok": True, "chunks_indexed": len(retriever.ids)}

@app.get("/suggestions")
def suggestions():
    return {"prompts": SUGGESTED_PROMPTS}

@app.post("/query", response_model=QueryOut)
def query(inp: QueryIn):
    hits = retriever.search(inp.q, top_k=inp.top_k, year_filter=inp.years)
    if need_clarifier(hits):
        return {
            "answer": "Your question might be ambiguous. Please refine one of the follow-ups.",
            "hits": map_hits(hits),
            "needs_clarification": True,
            "follow_ups": followup_suggestions(inp.q, hits),
        }
    model_choice = pick_model(inp)
    ans = answer_with_citations(inp.q, hits, model_override=model_choice)
    return {
        "answer": ans,
        "hits": map_hits(hits),
        "needs_clarification": False,
        "follow_ups": None
    }
