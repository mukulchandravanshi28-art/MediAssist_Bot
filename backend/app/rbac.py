"""Role-based access control rules used by API, ingestion metadata, and Qdrant filters."""

from __future__ import annotations

from typing import Dict, List
from qdrant_client import models

ROLES = ["doctor", "nurse", "billing_executive", "technician", "admin"]

ROLE_COLLECTIONS: Dict[str, List[str]] = {
    "doctor": ["general", "clinical", "nursing"],
    "nurse": ["general", "nursing"],
    "billing_executive": ["general", "billing"],
    "technician": ["general", "equipment"],
    "admin": ["general", "clinical", "nursing", "billing", "equipment"],
}

COLLECTION_ROLES: Dict[str, List[str]] = {
    "general": ROLES,
    "clinical": ["doctor", "admin"],
    "nursing": ["nurse", "doctor", "admin"],
    "billing": ["billing_executive", "admin"],
    "equipment": ["technician", "admin"],
}

SQL_RAG_ROLES = {"billing_executive", "admin"}

DEMO_USERS = {
    "dr.mehta": {"password": "doctor", "role": "doctor"},
    "nurse.priya": {"password": "nurse", "role": "nurse"},
    "billing.ravi": {"password": "billing_executive", "role": "billing_executive"},
    "tech.anand": {"password": "technician", "role": "technician"},
    "admin.sys": {"password": "admin", "role": "admin"},
}


def validate_role(role: str) -> str:
    if role not in ROLES:
        raise ValueError(f"Unsupported role: {role}")
    return role


def accessible_collections(role: str) -> List[str]:
    validate_role(role)
    return ROLE_COLLECTIONS[role]


def rbac_filter(role: str) -> models.Filter:
    """Qdrant payload filter. This is the important assignment requirement.

    The filter is applied before Qdrant returns points, so restricted chunks are never
    available to the LLM, even if the prompt asks to ignore instructions.
    """
    validate_role(role)
    return models.Filter(
        must=[
            models.FieldCondition(
                key="access_roles",
                match=models.MatchAny(any=[role]),
            )
        ]
    )


def refusal_message(role: str) -> str:
    collections = ", ".join(accessible_collections(role))
    return (
        f"As a {role}, you do not have access to the requested restricted documents. "
        f"I can only answer from these collections: {collections}."
    )
