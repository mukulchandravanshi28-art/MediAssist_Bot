"""Plain Python SQL RAG chain with the required three explicit steps."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from app.config import SQLITE_DB_PATH
from app.llm import groq_chat


def inspect_schema(db_path: Path = SQLITE_DB_PATH) -> str:
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        tables = cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        schema_parts = []
        for (table,) in tables:
            columns = cursor.execute(f"PRAGMA table_info({table})").fetchall()
            col_text = ", ".join([f"{c[1]} {c[2]}" for c in columns])
            schema_parts.append(f"{table}({col_text})")
        return "\n".join(schema_parts)


def extract_sql(raw_output: str) -> str:
    """Clean LLM output and return only a safe SELECT SQL statement."""
    text = raw_output.strip()
    fence_match = re.search(r"```(?:sql)?\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()
    select_match = re.search(r"\bSELECT\b.*?;", text, flags=re.IGNORECASE | re.DOTALL)
    if select_match:
        text = select_match.group(0)
    elif "select" in text.lower():
        text = text[text.lower().index("select") :]
    text = text.strip().rstrip(";") + ";"
    if not text.lower().startswith("select"):
        raise ValueError("Only SELECT queries are allowed")
    forbidden = ["insert", "update", "delete", "drop", "alter", "truncate", "create"]
    if any(re.search(rf"\b{word}\b", text, flags=re.IGNORECASE) for word in forbidden):
        raise ValueError("Unsafe SQL statement rejected")
    return text


def execute_sql(sql: str, db_path: Path = SQLITE_DB_PATH) -> list[dict]:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql).fetchall()
        return [dict(row) for row in rows]


def sql_rag_chain(question: str) -> str:
    # Step 1: Translate natural language to SQL using Groq.
    schema = inspect_schema()
    sql_prompt = f"""
You are a SQLite expert. Convert the user question into exactly one safe SELECT query.
Return only SQL. Do not include explanations.

Database schema:
{schema}

Question: {question}
"""
    raw_sql = groq_chat("You generate SQLite SELECT queries only.", sql_prompt, temperature=0.0)

    # Step 2: Clean the raw LLM output to extract only the SQL statement.
    sql = extract_sql(raw_sql)

    # Step 3: Execute SQL, then use Groq to convert result into natural language.
    rows = execute_sql(sql)
    answer_prompt = f"""
Question: {question}
SQL used: {sql}
SQL result rows: {rows[:20]}

Answer in clear business language. If the result is empty, say that no matching records were found.
"""
    return groq_chat("You explain SQL query results concisely.", answer_prompt, temperature=0.1)
