"""FastAPI backend for MediBot."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.auth import authenticate_user, create_access_token, get_current_user
from app.rbac import accessible_collections
from app.rag_service import route_question
from app.schemas import ChatRequest, ChatResponse, CollectionsResponse, LoginRequest, LoginResponse
from fastapi import Depends

app = FastAPI(title="MediBot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "MediBot API"}


@app.post("/login", response_model=LoginResponse)
def login(request: LoginRequest) -> LoginResponse:
    user = authenticate_user(request.username, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token(user["username"], user["role"])
    return LoginResponse(
        token=token,
        role=user["role"],
        username=user["username"],
        accessible_collections=accessible_collections(user["role"]),
    )


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, user: dict = Depends(get_current_user)) -> ChatResponse:
    result = route_question(request.question, user["role"])
    return ChatResponse(**result)


@app.get("/collections/{role}", response_model=CollectionsResponse)
def collections(role: str) -> CollectionsResponse:
    try:
        return CollectionsResponse(role=role, collections=accessible_collections(role))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
