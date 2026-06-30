"""Groq LLM wrapper used for every language generation step."""

from __future__ import annotations

from groq import Groq
from app.config import GROQ_API_KEY, GROQ_MODEL


def groq_chat(system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to backend/.env")

    client = Groq(api_key=GROQ_API_KEY)
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=900,
    )
    return completion.choices[0].message.content.strip()
