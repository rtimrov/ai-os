"""Environment for the reference adapter. Repository identity has no default."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from workos.capture import CaptureError


def validate_repo_name(value: str) -> str:
    if value.count("/") != 1:
        raise CaptureError("GITHUB_REPO must be owner/name")
    owner, name = value.split("/", 1)
    if not owner or not name or owner in {".", ".."} or name in {".", ".."}:
        raise CaptureError("GITHUB_REPO must be owner/name")
    if any(char in value for char in " @:?#"):
        raise CaptureError("GITHUB_REPO contains an unsupported character")
    return value


def _user_ids(raw: str) -> frozenset[int]:
    ids: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if part:
            ids.add(int(part))
    return frozenset(ids)


@dataclass(frozen=True)
class AdapterSettings:
    bot_token: str
    allowed_user_ids: frozenset[int]
    vault: Path
    git_sync: bool
    github_repo: str | None
    git_user_name: str
    git_user_email: str
    notify_token: str | None
    notify_port: int
    trigger_url: str | None
    trigger_token: str | None


def load_settings(env: dict[str, str] | None = None) -> AdapterSettings:
    source = os.environ if env is None else env
    token = source.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise CaptureError("TELEGRAM_BOT_TOKEN is required")
    vault_raw = source.get("WORK_OS_VAULT", source.get("WORK_OS_ROOT", "")).strip()
    if not vault_raw:
        raise CaptureError("WORK_OS_VAULT is required")
    repo_raw = source.get("GITHUB_REPO", "").strip()
    repo = validate_repo_name(repo_raw) if repo_raw else None
    port_raw = source.get("PORT", source.get("NOTIFY_PORT", "8080")).strip()
    port = int(port_raw) if port_raw.isdigit() else 8080
    trigger_token = source.get("WORKOS_TRIGGER_WEBHOOK_TOKEN", "").strip() or None
    if trigger_token and trigger_token.lower().startswith("bearer "):
        trigger_token = trigger_token[7:].strip()
    return AdapterSettings(
        bot_token=token,
        allowed_user_ids=_user_ids(source.get("TELEGRAM_ALLOWED_USER_IDS", "")),
        vault=Path(vault_raw),
        git_sync=source.get("WORK_OS_GIT_SYNC", "").strip() == "1",
        github_repo=repo,
        git_user_name=source.get("GIT_USER_NAME", "work-os").strip(),
        git_user_email=source.get("GIT_USER_EMAIL", "work-os@example.com").strip(),
        notify_token=source.get("NOTIFY_WEBHOOK_TOKEN", "").strip() or None,
        notify_port=port,
        trigger_url=source.get("WORKOS_TRIGGER_WEBHOOK_URL", "").strip() or None,
        trigger_token=trigger_token,
    )
