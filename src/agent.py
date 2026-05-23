"""LLM call: load a versioned prompt, send user text, return the command."""

from __future__ import annotations

import os
import time
from pathlib import Path

from openai import OpenAI

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

PROMPT_FILES = {
    "v1": "v1_initial.md",
    "v2": "v2_refined.md",
    "v3": "v3_final.md",
}


def load_prompt(version: str) -> str:
    filename = PROMPT_FILES[version]
    return (PROMPTS_DIR / filename).read_text(encoding="utf-8")


def run(user_text: str, prompt_version: str = "v1") -> dict:
    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ.get("OPENAI_BASE_URL") or None,
    )
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    system_prompt = load_prompt(prompt_version)

    started = time.perf_counter()
    response = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
    )
    latency_ms = int((time.perf_counter() - started) * 1000)

    raw = response.choices[0].message.content or ""
    return {
        "command": raw.strip().strip("`"),
        "raw_response": raw,
        "prompt_version": prompt_version,
        "model": model,
        "latency_ms": latency_ms,
    }
