"""Run once before demo: parse documents and index dense + BM25 sparse vectors in Qdrant."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from app.config import DATA_DIR, QDRANT_COLLECTION
from app.ingestion import load_document_chunks
from app.vector_store import index_chunks

if __name__ == "__main__":
    chunks = load_document_chunks(DATA_DIR)
    print(f"Loaded {len(chunks)} chunks from {DATA_DIR}")
    index_chunks(chunks)
    print(f"Indexed chunks into Qdrant collection: {QDRANT_COLLECTION}")
