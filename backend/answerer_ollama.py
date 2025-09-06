# backend/answerer_ollama.py
import os, requests
from typing import List, Dict, Any, Optional

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
MODEL = os.getenv("OLLAMA_MODEL", "gemma:2b")
MAX_TOKENS = int(os.getenv("OLLAMA_MAX_TOKENS", "700"))

SYSTEM_PROMPT = """You are MCA Agent, answering strictly from the provided context (MCA Annual Reports).
Rules:
- ONLY use provided context.
- Cite sections like [YEAR §SECTION].
- If context is insufficient, say so.
"""

def _build_context(hits: List[Dict[str, Any]]) -> str:
    lines = []
    for i, h in enumerate(hits, 1):
        m = h["metadata"]
        cite = f"[{m.get('year')} §{m.get('section')}]"
        txt = " ".join(h["text"].split())
        if len(txt) > 1200:
            txt = txt[:1180].rsplit(" ", 1)[0] + "…"
        lines.append(f"{i}. {cite} {txt}")
    return "\n".join(lines) if lines else "(no context)"

def _summarizer_fallback(question: str, hits: List[Dict[str, Any]]) -> str:
    if not hits:
        return "I couldn’t retrieve relevant sections for that. Try specifying a year or chapter."
    out = ["Here are the most relevant passages I found (with citations):"]
    seen = set()
    for h in hits:
        key = (h["metadata"].get("year"), h["metadata"].get("section"))
        if key in seen: 
            continue
        seen.add(key)
        snippet = " ".join(h["text"].split())
        if len(snippet) > 480:
            snippet = snippet[:460].rsplit(" ", 1)[0] + "…"
        out.append(f"- {snippet} [{h['metadata'].get('year')} §{h['metadata'].get('section')}]")
        if len(out) >= 5:
            break
    return "\n".join(out)

def answer_with_citations(question: str, hits: List[Dict[str, Any]], model_override: Optional[str] = None) -> str:
    context = _build_context(hits)
    payload = {
        "model": model_override or MODEL,
        "options": {"temperature": 0.2, "num_ctx": 4096},
        "messages": [
            {"role":"system","content":SYSTEM_PROMPT},
            {"role":"user","content":f"Question: {question}\n\nContext (numbered excerpts with citations):\n{context}\n\nAnswer using ONLY the context. Attach [YEAR §SECTION] after each claim."},
        ],
        "stream": False
    }
    try:
        r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=120)
        r.raise_for_status()
        resp = (r.json().get("message") or {}).get("content", "").strip()
        # Guardrail: if the model ignored citations, fall back to extractive
        if not resp or "§" not in resp:
            return _summarizer_fallback(question, hits)
        return resp
    except Exception:
        return _summarizer_fallback(question, hits)
