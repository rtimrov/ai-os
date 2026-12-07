"""Mask credential-shaped text before it is printed or returned."""

from __future__ import annotations

import re

_GHP = "gh" + "p_"
_PAT = "github_" + "pat_"
_ACCESS = "x-access-" + "token:"
_PATTERNS = (
    re.compile(re.escape(_GHP) + r"[A-Za-z0-9]+"),
    re.compile(re.escape(_PAT) + r"[A-Za-z0-9_]+"),
    re.compile(re.escape(_ACCESS) + r"\S+"),
    re.compile(r"://[^/\s:]+:[^@\s]+@"),
    re.compile(r"Bearer\s+\S+", re.IGNORECASE),
    re.compile(r"\b\d{6,}:[A-Za-z0-9_-]{20,}\b"),
)


def mask_secrets(text: str) -> str:
    masked = text
    for pattern in _PATTERNS:
        masked = pattern.sub("[redacted]", masked)
    return masked
