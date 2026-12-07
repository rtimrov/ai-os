"""Local commands for a Work OS vault.

``capture`` writes the shared inbox contract. ``init`` and ``validate`` manage
the knowledge vault. ``sync`` prepares a git commit and, only with ``--push``,
publishes it. None of these commands classify notes or call an agent.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from workos.capture import CaptureError, make_event
from workos.git_sync import (
    INITIAL_EXACT_PATHS,
    INITIAL_WRITE_PREFIXES,
    GitSyncError,
    changed_paths,
    commit_paths,
    has_commits,
    push_with_retry,
)
from workos.inbox import append_event
from workos.vault import VaultError, init_vault, validate_vault


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="workos")
    sub = parser.add_subparsers(dest="command", required=True)

    capture = sub.add_parser("capture", help="append one inbox capture")
    capture.add_argument("--vault", required=True)
    capture.add_argument(
        "--operation",
        required=True,
        help="note, idea, task, prompt, question, done, daily-close, or weekly-close",
    )
    capture.add_argument("--text", default="")
    capture.add_argument("--event-id", default=None)
    capture.add_argument("--channel", default=None)
    capture.add_argument("--received-at", default=None)

    init = sub.add_parser("init", help="create an empty vault")
    init.add_argument("--vault", required=True)
    init.add_argument("--date", default=None, help="dashboard date, YYYY-MM-DD")

    validate = sub.add_parser("validate", help="check vault structure, frontmatter, and links")
    validate.add_argument("--vault", required=True)

    sync = sub.add_parser("sync", help="commit allowlisted vault changes")
    sync.add_argument("--vault", required=True)
    sync.add_argument("--message", required=True)
    sync.add_argument("--author-name", default="work-os")
    sync.add_argument("--author-email", default="work-os@example.com")
    sync.add_argument("--push", action="store_true")
    sync.add_argument(
        "--initial",
        action="store_true",
        help="first commit only: also record 06_Templates",
    )
    sync.add_argument("--remote", default="origin")
    sync.add_argument("--branch", default="main")
    return parser


def _capture(args: argparse.Namespace) -> int:
    event = make_event(
        args.operation,
        args.text,
        event_id=args.event_id,
        channel=args.channel,
        received_at=args.received_at,
    )
    result = append_event(Path(args.vault), event)
    print(f"status: {result.status}")
    print(f"event_id: {result.event_id}")
    print(f"operation: {result.operation}")
    print(f"path: {result.relative_path}")
    return 0


def _init(args: argparse.Namespace) -> int:
    today = args.date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", today):
        raise VaultError("date must be YYYY-MM-DD")
    init_vault(Path(args.vault), today=today)
    print("status: initialized")
    print(f"vault: {args.vault}")
    return 0


def _validate(args: argparse.Namespace) -> int:
    problems = validate_vault(Path(args.vault))
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 2
    print("status: ok")
    print(f"vault: {args.vault}")
    return 0


def _sync(args: argparse.Namespace) -> int:
    repo = Path(args.vault)
    widen = args.initial and not has_commits(repo)
    initial = {"allowed_prefixes": INITIAL_WRITE_PREFIXES, "exact_paths": INITIAL_EXACT_PATHS}
    result = commit_paths(
        repo,
        changed_paths(repo),
        args.message,
        author_name=args.author_name,
        author_email=args.author_email,
        **(initial if widen else {}),
    )
    print(f"status: {result.status}")
    for path in result.committed:
        print(f"committed: {path}")
    if not args.push:
        return 0
    pushed = push_with_retry(repo, remote=args.remote, branch=args.branch)
    print(f"push: {pushed.status}")
    if pushed.detail:
        print(pushed.detail, file=sys.stderr)
    return 0 if pushed.status == "pushed" else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "capture":
            return _capture(args)
        if args.command == "init":
            return _init(args)
        if args.command == "validate":
            return _validate(args)
        if args.command == "sync":
            return _sync(args)
    except (CaptureError, VaultError, GitSyncError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
