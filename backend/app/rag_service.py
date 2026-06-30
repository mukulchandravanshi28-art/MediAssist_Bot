"""Routing, Hybrid RAG, RBAC refusal messaging, and source formatting."""

from __future__ import annotations

import re
from typing import Tuple

from app.config import INITIAL_TOP_K, RERANK_TOP_K
from app.llm import groq_chat
from app.rbac import SQL_RAG_ROLES, accessible_collections, refusal_message
from app.reranker import rerank
from app.sql_rag import sql_rag_chain
from app.vector_store import hybrid_search

ANALYTICAL_PATTERNS = [
    r"\bhow many\b",
    r"\bcount\b",
    r"\btotal\b",
    r"\bsum\b",
    r"\baverage\b",
    r"\bstatus\b",
    r"\bescalated\b",
    r"\bclaims?\b",
    r"\bmaintenance tickets?\b",
    r"\blast month\b",
]

RESTRICTED_HINTS = {
    "billing": ["billing", "claim", "insurance", "icd", "cpt", "reimbursement"],
    "equipment": ["equipment", "calibration", "maintenance", "ventilator", "manual"],
    "clinical": ["drug", "formulary", "dosage", "diagnostic", "treatment protocol"],
    "nursing": ["nursing", "icu", "infection control", "cannula", "patient care"],
}


def is_analytical_question(question: str) -> bool:
    q = question.lower()
    return any(re.search(pattern, q) for pattern in ANALYTICAL_PATTERNS)


def mentions_restricted_collection(question: str, role: str) -> str | None:
    q = question.lower()
    allowed = set(accessible_collections(role))
    for collection, keywords in RESTRICTED_HINTS.items():
        if collection not in allowed and any(keyword in q for keyword in keywords):
            return collection
    return None


def format_sources(chunks: list[dict]) -> list[dict]:
    seen = set()
    sources = []
    for item in chunks:
        meta = item["metadata"]
        key = (meta["source_document"], meta["section_title"], meta["collection"])
        if key in seen:
            continue
        seen.add(key)
        sources.append(
            {
                "source_document": meta["source_document"],
                "section_title": meta["section_title"],
                "collection": meta["collection"],
            }
        )
    return sources


def answer_with_hybrid_rag(question: str, role: str) -> Tuple[str, list[dict]]:
    restricted_collection = mentions_restricted_collection(question, role)
    if restricted_collection:
        return refusal_message(role), []

    candidates = hybrid_search(question=question, role=role, top_k=INITIAL_TOP_K)
    top_chunks = rerank(question, candidates, top_k=RERANK_TOP_K)

    if not top_chunks:
        return refusal_message(role), []

    context_blocks = []
    for i, item in enumerate(top_chunks, start=1):
        meta = item["metadata"]
        context_blocks.append(
            f"[Source {i}: {meta['source_document']} | {meta['section_title']} | {meta['collection']}]\n{item['text']}"
        )
    context = "\n\n".join(context_blocks)

    system = (
        "You are MediBot, an internal healthcare assistant. Answer only from the provided context. "
        "Do not reveal restricted information. Include brief source references in the answer using the given source numbers. "
        "If the context does not contain the answer, say you do not have enough accessible information."
    )
    prompt = f"Role: {role}\nQuestion: {question}\n\nAccessible context:\n{context}"
    answer = groq_chat(system, prompt, temperature=0.1)
    return answer, format_sources(top_chunks)


def route_question(question: str, role: str) -> dict:
    if is_analytical_question(question):
        if role not in SQL_RAG_ROLES:
            return {
                "answer": f"SQL analytics is available only to billing_executive and admin roles. {refusal_message(role)}",
                "sources": [],
                "retrieval_type": "sql_rag",
                "role": role,
            }
        return {"answer": sql_rag_chain(question), "sources": [], "retrieval_type": "sql_rag", "role": role}

    answer, sources = answer_with_hybrid_rag(question, role)
    return {"answer": answer, "sources": sources, "retrieval_type": "hybrid_rag", "role": role}
