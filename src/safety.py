"""Two-tier safety classifier applied AFTER the LLM responds.

Defense-in-depth: even if the prompt instructs the model to refuse destructive
commands, never trust that. Re-check here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

BLOCKED = "BLOCKED"
REQUIRES_CONFIRMATION = "REQUIRES_CONFIRMATION"
SAFE = "SAFE"

BLOCKED_PATTERNS = [
    r"\bdel\b\s+(/[a-z]\s+)*[^\s]",
    r"\berase\b\s+[^\s]",
    r"\brmdir\b\s+/s",
    r"\brd\b\s+/s",
    r"\brm\s+-rf\b",
    r"\bformat\b\s+[a-z]:",
    r"\bshutdown\b",
    r"\bdiskpart\b",
    r"\breg\s+delete\b",
    r"\bcipher\s+/w",
    r":\(\)\{\s*:\|:&\s*\};:",
]

CONFIRM_PATTERNS = [
    r"\bmove\b\s+[^\s]",
    r"\bren(ame)?\b\s+[^\s]",
    r"\btaskkill\b\s+/f",
    r"\bnet\s+user\b",
    r"\bnetsh\b",
    r"\bicacls\b",
    r"\battrib\b\s+[-+]",
    r"\bsc\s+(stop|delete|config)\b",
    r"\bschtasks\b",
    r"\|\s*(cmd|powershell|pwsh)\b",
    r"\bcurl\b.*\|\s*(sh|bash|iex)",
    r"\binvoke-expression\b",
    r"\biex\b",
]


@dataclass
class SafetyResult:
    level: str
    matched_pattern: str | None
    message: str

    @property
    def emoji(self) -> str:
        return {"SAFE": "🟢", "REQUIRES_CONFIRMATION": "🟡", "BLOCKED": "🔴"}[self.level]


def classify_command(command: str) -> SafetyResult:
    if not command or not command.strip():
        return SafetyResult(SAFE, None, "Empty command")

    lowered = command.lower()

    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, lowered, re.IGNORECASE):
            return SafetyResult(
                BLOCKED,
                pattern,
                "פקודה הרסנית — חסומה. לא תופעל.",
            )

    for pattern in CONFIRM_PATTERNS:
        if re.search(pattern, lowered, re.IGNORECASE):
            return SafetyResult(
                REQUIRES_CONFIRMATION,
                pattern,
                "פקודה בסיכון בינוני — דורשת אישור משתמש לפני הרצה.",
            )

    return SafetyResult(SAFE, None, "פקודה בטוחה.")
