"""Apply an authorized Telegram delivery to the shared inbox."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from workos.capture import CaptureError, make_event
from workos.git_sync import GitSyncError, commit_paths
from workos.inbox import append_event
from workos.trigger import TriggerError, post_workflow_trigger
from workos_telegram.auth import is_allowed
from workos_telegram.mapping import event_id_for_delivery


@dataclass(frozen=True)
class HandleResult:
    status: str
    reply: str
    event_id: str = ""
    path: str = ""


def commit_message(operation: str, event_id: str) -> str:
    return f"capture {operation} {event_id}"


def handle_capture(
    vault: Path,
    *,
    user_id: int | None,
    allowed_user_ids: frozenset[int],
    operation: str,
    text: str,
    delivery_id: int,
    received_at: str | None = None,
    git_sync: bool = False,
    author_name: str = "work-os",
    author_email: str = "work-os@example.com",
    trigger_url: str | None = None,
    trigger_token: str | None = None,
) -> HandleResult:
    if not is_allowed(user_id, allowed_user_ids):
        return HandleResult("unauthorized", "Unauthorized.")

    event_id = event_id_for_delivery(delivery_id)
    try:
        event = make_event(
            operation,
            text,
            event_id=event_id,
            channel="telegram",
            received_at=received_at,
        )
        appended = append_event(vault, event)
    except CaptureError as exc:
        return HandleResult("invalid", str(exc), event_id)

    sync_note = ""
    if git_sync and appended.status == "created":
        try:
            commit_paths(
                vault,
                [appended.relative_path],
                commit_message(event.operation.value, event.event_id),
                author_name=author_name,
                author_email=author_email,
            )
            sync_note = " Git commit prepared."
        except GitSyncError as exc:
            sync_note = f" Git sync failed: {exc}"

    trigger_note = ""
    close_request = operation in {"daily-close", "weekly-close"}
    if trigger_url and close_request and appended.status == "created":
        workflow_id = "weekly-review" if operation == "weekly-close" else "daily-close"
        try:
            post_workflow_trigger(trigger_url, workflow_id, trigger_token)
            trigger_note = " Workflow trigger accepted."
        except TriggerError as exc:
            trigger_note = f" Workflow trigger failed: {exc}"

    return HandleResult(
        appended.status,
        f"Captured {event.operation.value} ({appended.status}).{sync_note}{trigger_note}",
        event.event_id,
        appended.relative_path,
    )
