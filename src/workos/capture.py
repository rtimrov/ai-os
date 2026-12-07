"""Channel-neutral capture operations.

Messenger adapters map their commands onto these operations. Workflow text
does not import this module's callers, and this module does not know which
process will later classify the inbox.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

MAX_CONTENT_LENGTH = 16_384
_EVENT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{7,79}$")
_CHANNEL_RE = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")


class CaptureError(ValueError):
    """The capture could not be normalized. Callers should not write it."""


class Operation(str, Enum):
    CAPTURE_NOTE = "capture_note"
    CAPTURE_IDEA = "capture_idea"
    CAPTURE_TASK = "capture_task"
    CAPTURE_PROMPT = "capture_prompt"
    CAPTURE_QUESTION = "capture_question"
    REPORT_COMPLETED = "report_completed"
    REQUEST_DAILY_CLOSE = "request_daily_close"
    REQUEST_WEEKLY_CLOSE = "request_weekly_close"


_CONTENT_REQUIRED = {
    Operation.CAPTURE_NOTE,
    Operation.CAPTURE_IDEA,
    Operation.CAPTURE_TASK,
    Operation.CAPTURE_PROMPT,
    Operation.CAPTURE_QUESTION,
    Operation.REPORT_COMPLETED,
}

_ALIASES = {
    "note": Operation.CAPTURE_NOTE,
    "idea": Operation.CAPTURE_IDEA,
    "task": Operation.CAPTURE_TASK,
    "prompt": Operation.CAPTURE_PROMPT,
    "question": Operation.CAPTURE_QUESTION,
    "q": Operation.CAPTURE_QUESTION,
    "done": Operation.REPORT_COMPLETED,
    "completed": Operation.REPORT_COMPLETED,
    "daily-close": Operation.REQUEST_DAILY_CLOSE,
    "weekly-close": Operation.REQUEST_WEEKLY_CLOSE,
}


@dataclass(frozen=True)
class CaptureEvent:
    event_id: str
    operation: Operation
    content: str
    received_at: datetime
    channel: str | None = None


def resolve_operation(name: str) -> Operation:
    raw = name.strip().lower()
    if not raw:
        raise CaptureError("operation is empty")
    alias = _ALIASES.get(raw.replace("_", "-"))
    if alias is not None:
        return alias
    try:
        return Operation(raw.replace("-", "_"))
    except ValueError:
        raise CaptureError(f"unknown operation: {name}") from None


def normalize_event_id(value: str | None) -> str:
    if value is None or not value.strip():
        return uuid.uuid4().hex
    event_id = value.strip()
    if _EVENT_ID_RE.fullmatch(event_id) is None:
        raise CaptureError(
            "event_id must be 8-80 characters of letters, digits, underscore, or hyphen"
        )
    return event_id


def normalize_channel(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    channel = value.strip().lower()
    if _CHANNEL_RE.fullmatch(channel) is None:
        raise CaptureError("channel must be a short lowercase token")
    return channel


def parse_received_at(value: str | None) -> datetime:
    if value is None or not value.strip():
        return datetime.now(timezone.utc)
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise CaptureError("received_at must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise CaptureError("received_at must include a timezone")
    return parsed.astimezone(timezone.utc)


def normalize_content(operation: Operation, text: str) -> str:
    collapsed = " ".join(text.split())
    if operation in _CONTENT_REQUIRED and not collapsed:
        raise CaptureError("content is empty")
    if len(collapsed) > MAX_CONTENT_LENGTH:
        raise CaptureError(f"content exceeds {MAX_CONTENT_LENGTH} characters")
    return collapsed


def make_event(
    operation: str,
    content: str,
    *,
    event_id: str | None = None,
    channel: str | None = None,
    received_at: str | None = None,
) -> CaptureEvent:
    resolved = resolve_operation(operation)
    return CaptureEvent(
        event_id=normalize_event_id(event_id),
        operation=resolved,
        content=normalize_content(resolved, content),
        received_at=parse_received_at(received_at),
        channel=normalize_channel(channel),
    )
