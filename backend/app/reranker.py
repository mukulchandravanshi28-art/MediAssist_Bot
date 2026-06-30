"""Cross-encoder reranking for retrieved Qdrant candidates."""

from __future__ import annotations

from sentence_transformers import CrossEncoder
from app.config import RERANKER_MODEL

_model: CrossEncoder | None = None


def get_reranker() -> CrossEncoder:
    global _model
    if _model is None:
        _model = CrossEncoder(RERANKER_MODEL)
    return _model


def rerank(question: str, candidates: list[dict], top_k: int = 3) -> list[dict]:
    if not candidates:
        return []
    pairs = [(question, item["text"]) for item in candidates]
    scores = get_reranker().predict(pairs)
    for item, score in zip(candidates, scores):
        item["rerank_score"] = float(score)
    return sorted(candidates, key=lambda x: x["rerank_score"], reverse=True)[:top_k]
