"""Fail when a candidate file contains a credential-shaped string."""

from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP = {".git", "__pycache__", ".venv", "venv", ".pytest_cache"}
PATTERNS = (
    re.compile("gh" + "p_" + r"[A-Za-z0-9]{20,}"),
    re.compile("github_" + "pat_" + r"[A-Za-z0-9_]{20,}"),
    re.compile("x-access-" + "token:" + r"\S+"),
    re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{30,}\b"),
    re.compile(r"/notify/[A-Za-z0-9_-]{24,}"),
    re.compile("rtimrov" + "/work-os"),
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"),
)


def scan(root: Path) -> list[str]:
    findings: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern in PATTERNS:
            if pattern.search(text):
                findings.append(f"{path.relative_to(root)}: {pattern.pattern}")
                break
    return findings


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[1] if argv and len(argv) > 1 else Path(__file__).resolve().parents[1])
    findings = scan(root)
    if findings:
        for finding in findings:
            print(f"error: {finding}", file=sys.stderr)
        return 1
    print(f"status: ok\nroot: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
