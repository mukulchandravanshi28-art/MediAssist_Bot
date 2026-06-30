"""Qdrant hybrid search with dense vectors + BM25 sparse vectors in one query.

This satisfies the assignment requirement that dense and sparse vectors are stored
at index time and queried together at retrieval time, with Qdrant metadata filters
applied at the vector database layer.
"""

from __future__ import annotations

from typing import List
from uuid import uuid4

from fastembed import SparseTextEmbedding, TextEmbedding
from qdrant_client import QdrantClient, models

from app.config import DENSE_MODEL,  QDRANT_COLLECTION, SPARSE_MODEL,QDRANT_LOCAL_PATH
from app.ingestion import Chunk
from app.rbac import rbac_filter

_dense_model: TextEmbedding | None = None
_sparse_model: SparseTextEmbedding | None = None


def get_dense_model() -> TextEmbedding:
    global _dense_model
    if _dense_model is None:
        _dense_model = TextEmbedding(model_name=DENSE_MODEL)
    return _dense_model


def get_sparse_model() -> SparseTextEmbedding:
    global _sparse_model
    if _sparse_model is None:
        _sparse_model = SparseTextEmbedding(model_name=SPARSE_MODEL)
    return _sparse_model


def get_qdrant_client() -> QdrantClient:
    """
    Creates a local embedded Qdrant client.

    This stores Qdrant data on disk and does not require Docker,
    Qdrant Cloud, URL, or API key.
    """
    return QdrantClient(path=QDRANT_LOCAL_PATH)


def dense_vector(text: str) -> list[float]:
    return list(next(get_dense_model().embed([text])))


def sparse_vector(text: str) -> models.SparseVector:
    sparse = next(get_sparse_model().embed([text]))
    return models.SparseVector(indices=sparse.indices.tolist(), values=sparse.values.tolist())


def recreate_collection(client: QdrantClient, dense_size: int) -> None:
    client.recreate_collection(
        collection_name=QDRANT_COLLECTION,
        vectors_config={
            "dense": models.VectorParams(size=dense_size, distance=models.Distance.COSINE)
        },
        sparse_vectors_config={
            "sparse": models.SparseVectorParams(index=models.SparseIndexParams(on_disk=False))
        },
    )
    client.create_payload_index(QDRANT_COLLECTION, "access_roles", models.PayloadSchemaType.KEYWORD)
    client.create_payload_index(QDRANT_COLLECTION, "collection", models.PayloadSchemaType.KEYWORD)


def index_chunks(chunks: List[Chunk], batch_size: int = 64) -> None:
    if not chunks:
        raise ValueError("No chunks found to index")

    client = get_qdrant_client()
    sample_dense = dense_vector(chunks[0].text)
    recreate_collection(client, len(sample_dense))

    points: list[models.PointStruct] = []
    for chunk in chunks:
        payload = {**chunk.metadata, "text": chunk.text}
        points.append(
            models.PointStruct(
                id=str(uuid4()),
                vector={"dense": dense_vector(chunk.text), "sparse": sparse_vector(chunk.text)},
                payload=payload,
            )
        )
        if len(points) >= batch_size:
            client.upsert(collection_name=QDRANT_COLLECTION, points=points)
            points.clear()
    if points:
        client.upsert(collection_name=QDRANT_COLLECTION, points=points)


def hybrid_search(question: str, role: str, top_k: int = 10) -> list[dict]:
    """Run Qdrant hybrid retrieval with RBAC filter inside Qdrant.

    Qdrant receives one query_points request with dense and sparse prefetches plus
    Reciprocal Rank Fusion. This avoids application-side merging.
    """
    client = get_qdrant_client()
    response = client.query_points(
        collection_name=QDRANT_COLLECTION,
        prefetch=[
            models.Prefetch(
                query=dense_vector(question),
                using="dense",
                limit=top_k,
                filter=rbac_filter(role),
            ),
            models.Prefetch(
                query=sparse_vector(question),
                using="sparse",
                limit=top_k,
                filter=rbac_filter(role),
            ),
        ],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=top_k,
        with_payload=True,
    )

    results = []
    for point in response.points:
        payload = point.payload or {}
        results.append(
            {
                "id": point.id,
                "score": point.score,
                "text": payload.get("text", ""),
                "metadata": {
                    "source_document": payload.get("source_document", ""),
                    "collection": payload.get("collection", ""),
                    "access_roles": payload.get("access_roles", []),
                    "section_title": payload.get("section_title", ""),
                    "chunk_type": payload.get("chunk_type", "text"),
                },
            }
        )
    return results
