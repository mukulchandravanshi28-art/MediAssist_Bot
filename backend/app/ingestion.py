"""Document parsing and hierarchical chunking.

The assignment asks for Docling + HybridChunker. This module uses Docling as the
primary path. A small PDF fallback is included only to keep local demos robust if
Docling model downloads fail on a first run.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

from bs4 import BeautifulSoup
from markdown import markdown
from pypdf import PdfReader

from app.rbac import COLLECTION_ROLES

try:
    from docling.document_converter import DocumentConverter
    from docling.chunking import HybridChunker
except Exception:  # pragma: no cover - fallback for environments without docling models
    DocumentConverter = None
    HybridChunker = None


@dataclass
class Chunk:
    text: str
    metadata: dict


def infer_chunk_type(text: str) -> str:
    stripped = text.strip()
    if "|" in stripped and "---" in stripped:
        return "table"
    if stripped.startswith("#") or len(stripped.split()) <= 8:
        return "heading"
    if "```" in stripped:
        return "code"
    return "text"


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def section_from_text(text: str, fallback: str) -> str:
    for line in text.splitlines():
        value = line.strip("# -*\t")
        if 5 <= len(value) <= 120:
            return value
    return fallback


def parse_with_docling(file_path: Path) -> List[tuple[str, str]]:
    """Return list of (text, section_title) using Docling structural conversion."""
    if DocumentConverter is None or HybridChunker is None:
        raise RuntimeError("Docling is not available")

    converter = DocumentConverter()
    result = converter.convert(str(file_path))
    doc = result.document
    chunker = HybridChunker()
    chunks = list(chunker.chunk(doc))

    parsed: List[tuple[str, str]] = []
    for ch in chunks:
        text = getattr(ch, "text", None) or str(ch)
        section = "General"
        meta = getattr(ch, "meta", None)
        headings = getattr(meta, "headings", None) if meta else None
        if headings:
            section = " > ".join([str(h) for h in headings])
        else:
            section = section_from_text(text, file_path.stem)
        text = clean_text(f"Section: {section}\n{text}")
        if text:
            parsed.append((text, section))
    return parsed


def parse_markdown(file_path: Path) -> List[tuple[str, str]]:
    raw = file_path.read_text(encoding="utf-8", errors="ignore")
    html = markdown(raw, extensions=["tables", "fenced_code"])
    soup = BeautifulSoup(html, "html.parser")
    blocks: List[tuple[str, str]] = []
    current_heading = file_path.stem

    for node in soup.find_all(["h1", "h2", "h3", "h4", "p", "table", "pre", "li"]):
        if node.name in {"h1", "h2", "h3", "h4"}:
            current_heading = clean_text(node.get_text(" "))
            blocks.append((f"Section: {current_heading}\n{current_heading}", current_heading))
        else:
            text = clean_text(node.get_text(" "))
            if text:
                blocks.append((f"Section: {current_heading}\n{text}", current_heading))
    return blocks


def parse_pdf_fallback(file_path: Path) -> List[tuple[str, str]]:
    reader = PdfReader(str(file_path))
    blocks: List[tuple[str, str]] = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        section = section_from_text(text, f"{file_path.stem} page {page_num}")
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        for para in paragraphs:
            blocks.append((clean_text(f"Section: {section}\n{para}"), section))
    return blocks


def split_long_text(text: str, max_words: int = 280, overlap: int = 40) -> Iterable[str]:
    """Second pass token-aware-ish split after structural chunks."""
    words = text.split()
    if len(words) <= max_words:
        yield text
        return
    start = 0
    while start < len(words):
        end = min(start + max_words, len(words))
        yield " ".join(words[start:end])
        if end == len(words):
            break
        start = max(0, end - overlap)


def load_document_chunks(data_dir: Path) -> List[Chunk]:
    all_chunks: List[Chunk] = []
    for file_path in data_dir.rglob("*"):
        if file_path.suffix.lower() not in {".pdf", ".md"}:
            continue
        collection = file_path.parent.name
        if collection not in COLLECTION_ROLES:
            continue

        if file_path.suffix.lower() == ".md":
            parsed = parse_markdown(file_path)
        else:
            try:
                parsed = parse_with_docling(file_path)
            except Exception:
                parsed = parse_pdf_fallback(file_path)

        for text, section in parsed:
            for part in split_long_text(text):
                all_chunks.append(
                    Chunk(
                        text=part,
                        metadata={
                            "source_document": file_path.name,
                            "collection": collection,
                            "access_roles": COLLECTION_ROLES[collection],
                            "section_title": section,
                            "chunk_type": infer_chunk_type(part),
                        },
                    )
                )
    return all_chunks
