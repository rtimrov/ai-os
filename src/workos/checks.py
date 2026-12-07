"""Deterministic checks for frontmatter and workflow results.

These checks read notes. They do not call a model and they do not write.
"""

from __future__ import annotations

import re
from pathlib import Path

from workos.inbox import iter_entries, structured_event_ids

NOTE_TYPES = {
    "architecture",
    "client",
    "daily",
    "dashboard",
    "decision",
    "domain",
    "inbox",
    "meeting",
    "project",
    "prompt",
    "research",
    "risk",
    "weekly",
}
NOTE_STATUSES = {"accepted", "active", "archived", "draft", "evergreen"}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TAG_ITEM_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
_FOLLOW_UP_HEADINGS = {
    "follow-up actions",
    "follow-ups",
    "next actions",
    "open follow-ups",
}
_EXTRA_KEYS = ("client", "project", "domain", "updated")


def frontmatter_problems(relative: str, keys: dict[str, str]) -> list[str]:
    problems: list[str] = []
    note_type = keys.get("type", "")
    if note_type not in NOTE_TYPES:
        problems.append(f"{relative}: unsupported type {note_type or '(empty)'}")
    status = keys.get("status", "")
    if status not in NOTE_STATUSES:
        problems.append(f"{relative}: unsupported status {status or '(empty)'}")
    tags = keys.get("tags", "")
    problems.extend(_tag_problems(relative, tags))
    date = keys.get("date", "")
    template = "template" in {part.strip() for part in tags.strip("[]").split(",")}
    if date == "":
        if not template:
            problems.append(f"{relative}: date is empty")
    elif _DATE_RE.fullmatch(date) is None:
        problems.append(f"{relative}: date must be YYYY-MM-DD")
    if note_type != "inbox":
        for key in _EXTRA_KEYS:
            if key not in keys:
                problems.append(f"{relative}: missing frontmatter key {key}")
    return problems


def _tag_problems(relative: str, tags: str) -> list[str]:
    if len(tags) < 2 or not tags.startswith("[") or not tags.endswith("]"):
        return [f"{relative}: tags must be a bracket list"]
    inner = tags[1:-1].strip()
    if inner == "":
        return []
    problems: list[str] = []
    for item in inner.split(","):
        token = item.strip()
        if _TAG_ITEM_RE.fullmatch(token) is None:
            problems.append(f"{relative}: tags must be a list of non-empty tokens")
            break
    return problems


def _follow_up_bodies(text: str) -> list[str]:
    bodies: list[str] = []
    current: list[str] | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            if current is not None:
                bodies.append("\n".join(current))
            heading = line[3:].strip().lower()
            current = [] if heading in _FOLLOW_UP_HEADINGS else None
        elif current is not None:
            current.append(line)
    if current is not None:
        bodies.append("\n".join(current))
    return bodies


def follow_up_problems(vault: Path) -> list[str]:
    """Processed task lines must appear once, inside a follow-up section."""

    problems: list[str] = []
    inbox = vault / "00_Inbox"
    if not inbox.is_dir():
        return problems
    sections: list[str] = []
    for path in vault.rglob("*.md"):
        if "00_Inbox" in path.relative_to(vault).parts:
            continue
        sections.extend(_follow_up_bodies(path.read_text(encoding="utf-8")))
    for path in inbox.rglob("*.md"):
        for entry in iter_entries(path.read_text(encoding="utf-8")):
            if entry.operation != "capture_task" or not entry.processed:
                continue
            event_id = entry.event_id
            token = re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(event_id)}(?![A-Za-z0-9_-])")
            found = sum(len(token.findall(body)) for body in sections)
            relative = path.relative_to(vault).as_posix()
            if found != 1:
                problems.append(
                    f"{relative}: processed task {event_id} appears in {found} follow-up sections"
                )
    return problems


def duplicate_event_problems(vault: Path) -> list[str]:
    seen: dict[str, str] = {}
    problems: list[str] = []
    inbox = vault / "00_Inbox"
    if not inbox.is_dir():
        return problems
    for path in sorted(inbox.rglob("*.md")):
        relative = path.relative_to(vault).as_posix()
        for event_id in structured_event_ids(path.read_text(encoding="utf-8")):
            previous = seen.get(event_id)
            if previous is not None:
                problems.append(f"{relative}: duplicate event id {event_id} also in {previous}")
            else:
                seen[event_id] = relative
    return problems
