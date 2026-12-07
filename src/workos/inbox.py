"""Append-only inbox log.

The filename is channel-neutral. A messenger name may appear only as the
optional ``channel`` token on a line.

An event id is unique across ``00_Inbox/`` in one vault. A later delivery of
the same id is a duplicate even when the UTC date, and therefore the inbox
filename, is different. The id is read only from the structured prefix of an
inbox line. The same characters inside the note body do not count. Two vaults
do not share an id space.

Whether a line is processed is also a structured field, ``state:open`` or
``state:processed``, placed before the body. Capture text is never that field.
A new line is always ``state:open``. Lines written before this field existed
stay readable: a final `` [processed]`` token on those lines is the marker,
and the same token inside the body is not.
"""

from __future__ import annotations

import fcntl
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from workos.capture import CaptureError, CaptureEvent

INBOX_DIR = "00_Inbox"


@dataclass(frozen=True)
class AppendResult:
    status: str
    relative_path: str
    event_id: str
    operation: str


@dataclass(frozen=True)
class InboxEntry:
    event_id: str
    operation: str
    body: str
    processed: bool
    channel: str | None = None


def inbox_filename(moment: datetime) -> str:
    day = moment.astimezone(timezone.utc)
    return f"inbox-{day.strftime('%Y-%m-%d')}.md"


def _header(moment: datetime) -> str:
    day = moment.astimezone(timezone.utc).strftime("%Y-%m-%d")
    return (
        "---\n"
        "type: inbox\n"
        f"date: {day}\n"
        "status: active\n"
        "tags: [inbox]\n"
        "---\n\n"
        f"# Inbox — {day}\n\n"
    )


_ENTRY_RE = re.compile(
    r"^- \*\*(?P<stamp>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\*\* "
    r"`(?P<operation>[a-z0-9_]+)` "
    r"id:(?P<event_id>[A-Za-z0-9][A-Za-z0-9_-]{7,79})"
    r"(?: channel:(?P<channel>[a-z][a-z0-9_-]{0,31}))?"
    r"(?: state:(?P<state>open|processed))?"
    r"(?: (?P<body>.*))?$"
)
_LEGACY_PROCESSED = " [processed]"
LOCK_NAME = ".capture.lock"


def format_entry(event: CaptureEvent) -> str:
    stamp = event.received_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    parts = [f"- **{stamp}** `{event.operation.value}` id:{event.event_id}"]
    if event.channel:
        parts.append(f"channel:{event.channel}")
    parts.append("state:open")
    if event.content:
        parts.append(event.content)
    return " ".join(parts) + "\n"


def parse_entry(line: str) -> InboxEntry | None:
    """Read one inbox line. The body cannot change ``processed``."""

    match = _ENTRY_RE.match(line)
    if match is None:
        return None
    body = match.group("body") or ""
    state = match.group("state")
    if state == "processed":
        processed = True
    elif state == "open":
        processed = False
    else:
        processed = body == "[processed]" or body.endswith(_LEGACY_PROCESSED)
        if body == "[processed]":
            body = ""
        elif processed:
            body = body[: -len(_LEGACY_PROCESSED)]
    return InboxEntry(
        event_id=match.group("event_id"),
        operation=match.group("operation"),
        body=body,
        processed=processed,
        channel=match.group("channel"),
    )


def iter_entries(text: str) -> list[InboxEntry]:
    entries: list[InboxEntry] = []
    for line in text.splitlines():
        entry = parse_entry(line)
        if entry is not None:
            entries.append(entry)
    return entries


def structured_event_ids(text: str) -> list[str]:
    """Event ids in file order, including repeats inside one file."""

    return [entry.event_id for entry in iter_entries(text)]


def _event_id_present(vault: Path, event_id: str) -> bool:
    inbox = vault / INBOX_DIR
    if not inbox.is_dir():
        return False
    for path in inbox.rglob("*.md"):
        if event_id in structured_event_ids(path.read_text(encoding="utf-8")):
            return True
    return False


def _inside_vault(vault: Path, path: Path) -> None:
    resolved_vault = vault.resolve()
    resolved_path = path.resolve()
    if resolved_path != resolved_vault and resolved_vault not in resolved_path.parents:
        raise CaptureError("inbox path escapes the vault")


def append_event(vault_root: Path, event: CaptureEvent) -> AppendResult:
    vault = Path(vault_root)
    if not vault.is_dir():
        raise CaptureError(f"vault is not a directory: {vault}")

    relative = Path(INBOX_DIR) / inbox_filename(event.received_at)
    target = vault / relative
    _inside_vault(vault, target)
    target.parent.mkdir(parents=True, exist_ok=True)

    entry = format_entry(event)
    lock_path = vault / INBOX_DIR / LOCK_NAME
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        status = "duplicate" if _event_id_present(vault, event.event_id) else "created"
        if status == "created":
            with target.open("a+", encoding="utf-8") as handle:
                handle.seek(0)
                existing = handle.read()
                if existing == "":
                    handle.write(_header(event.received_at))
                elif not existing.endswith("\n"):
                    handle.write("\n")
                handle.write(entry)
                handle.flush()

    return AppendResult(
        status=status,
        relative_path=relative.as_posix(),
        event_id=event.event_id,
        operation=event.operation.value,
    )
