"""Map messenger commands onto canonical operations."""

from __future__ import annotations

from workos.capture import CaptureError, resolve_operation

_COMMANDS = {
    "note": "note",
    "idea": "idea",
    "task": "task",
    "prompt": "prompt",
    "done": "done",
    "q": "question",
}


def operation_for_command(command: str) -> str:
    name = command.strip().lstrip("/").split("@", 1)[0].lower()
    if name not in _COMMANDS:
        raise CaptureError(f"unsupported command: {command}")
    resolve_operation(_COMMANDS[name])
    return _COMMANDS[name]


def operation_for_close(argument: str | None) -> str:
    if argument and argument.strip().lower() == "week":
        return "weekly-close"
    return "daily-close"


def event_id_for_delivery(delivery_id: int) -> str:
    if delivery_id < 0:
        raise CaptureError("delivery id must be zero or greater")
    return f"tg-{delivery_id:08d}"
