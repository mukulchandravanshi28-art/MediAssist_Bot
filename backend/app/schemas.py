"""Pydantic request and response models for the FastAPI backend."""

from __future__ import annotations
from typing import List, Literal
from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    role: str
    username: str
    accessible_collections: List[str]


class ChatRequest(BaseModel):
    question: str


class Source(BaseModel):
    source_document: str
    section_title: str
    collection: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[Source]
    retrieval_type: Literal["hybrid_rag", "sql_rag"]
    role: str


class CollectionsResponse(BaseModel):
    role: str
    collections: List[str]
