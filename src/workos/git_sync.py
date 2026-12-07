"""Commit and push vault changes with a bounded, non-destructive retry.

History rewrite flags are not used. A rejected push or a rebase conflict stops
the run and leaves the remote as it was. A commit names its paths explicitly,
so other staged changes stay in the index.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from workos.secrets import mask_secrets

DEFAULT_WRITE_PREFIXES = (
    "00_Inbox/",
    "01_Daily/",
    "02_Clients/",
    "03_Projects/",
    "04_Domains/",
    "05_Prompts/",
    "07_Decisions/",
    "08_Research/",
    "09_Assets/",
    "10_Dashboards/",
    "99_Archive/",
)
INITIAL_WRITE_PREFIXES = DEFAULT_WRITE_PREFIXES + ("06_Templates/",)
INITIAL_EXACT_PATHS = (".gitignore",)
IGNORED_PATHS = {"00_Inbox/.capture.lock"}


class GitSyncError(RuntimeError):
    """A git operation failed or a path is outside the write allowlist."""


@dataclass(frozen=True)
class CommitResult:
    status: str
    committed: tuple[str, ...] = ()


@dataclass(frozen=True)
class PushResult:
    status: str
    attempts: int
    detail: str = ""


def run_git(
    repo: Path,
    args: list[str],
    *,
    extra_env: dict[str, str] | None = None,
    check: bool = True,
    literal_paths: bool = False,
) -> str:
    completed = _run(repo, args, extra_env=extra_env, literal_paths=literal_paths)
    if check and completed.returncode != 0:
        detail = mask_secrets(completed.stdout.decode("utf-8", "replace"))
        errors = mask_secrets(completed.stderr.decode("utf-8", "replace"))
        message = f"git {' '.join(args)} failed ({completed.returncode}): {detail}\n{errors}"
        raise GitSyncError(message.strip())
    return completed.stdout.decode("utf-8", "replace")


def _run(
    repo: Path,
    args: list[str],
    *,
    extra_env: dict[str, str] | None = None,
    literal_paths: bool = False,
) -> subprocess.CompletedProcess[bytes]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    if literal_paths:
        env["GIT_LITERAL_PATHSPECS"] = "1"
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [
            "git",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "user.name=work-os",
            "-c",
            "user.email=work-os@example.com",
            *args,
        ],
        cwd=repo,
        env=env,
        capture_output=True,
        check=False,
    )


def _ensure_repo(repo: Path) -> None:
    if not (repo / ".git").exists():
        raise GitSyncError(f"not a git repository: {repo}")


def has_commits(repo: Path) -> bool:
    _ensure_repo(repo)
    completed = _run(repo, ["rev-parse", "--verify", "HEAD"])
    return completed.returncode == 0


def path_allowed(
    relative: str,
    prefixes: tuple[str, ...],
    *,
    exact: tuple[str, ...] = (),
) -> bool:
    pure = Path(relative)
    if pure.is_absolute() or ".." in pure.parts:
        return False
    normalized = pure.as_posix()
    if normalized in IGNORED_PATHS:
        return False
    if normalized in exact:
        return True
    return any(
        normalized == prefix.rstrip("/")
        or (prefix.endswith("/") and normalized.startswith(prefix))
        for prefix in prefixes
    )


def _inside_repo(repo: Path, relative: str) -> None:
    root = repo.resolve()
    target = (repo / relative).resolve()
    if target != root and root not in target.parents:
        raise GitSyncError("path escapes repository")


def _split_z(data: bytes) -> list[bytes]:
    parts = data.split(b"\0")
    if parts and parts[-1] == b"":
        parts.pop()
    return parts


def parse_status_z(data: bytes) -> list[str]:
    """Return every path from ``git status --porcelain=v1 -z``.

    A rename contributes the current path and the previous path, in that order.
    """

    paths: list[str] = []
    index = 0
    parts = _split_z(data)
    while index < len(parts):
        entry = parts[index].decode("utf-8")
        if len(entry) < 4:
            index += 1
            continue
        status = entry[:2]
        paths.append(entry[3:])
        index += 1
        if "R" in status or "C" in status:
            if index >= len(parts):
                raise GitSyncError("git status rename record is truncated")
            paths.append(parts[index].decode("utf-8"))
            index += 1
    return paths


def changed_paths(repo: Path) -> list[str]:
    _ensure_repo(repo)
    completed = _run(repo, ["status", "--porcelain=v1", "-z", "-uall"])
    if completed.returncode != 0:
        detail = mask_secrets(completed.stderr.decode("utf-8", "replace"))
        raise GitSyncError(f"git status failed: {detail}")
    return [path for path in parse_status_z(completed.stdout) if path not in IGNORED_PATHS]


def _index_path(repo: Path) -> Path:
    raw = run_git(repo, ["rev-parse", "--git-path", "index"]).strip()
    path = Path(raw)
    if not path.is_absolute():
        path = repo / path
    return path


def _restore_index(index: Path, backup: bytes | None) -> None:
    if backup is None:
        index.unlink(missing_ok=True)
        return
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_bytes(backup)


def _cached_status_paths(repo: Path) -> set[str]:
    completed = _run(repo, ["diff", "--cached", "--name-status", "-z"])
    if completed.returncode != 0:
        detail = mask_secrets(completed.stderr.decode("utf-8", "replace"))
        raise GitSyncError(f"git diff failed: {detail}")
    parts = _split_z(completed.stdout)
    found: set[str] = set()
    index = 0
    while index < len(parts):
        status = parts[index].decode("utf-8")
        index += 1
        if status[:1] in {"R", "C"}:
            if index + 1 >= len(parts):
                raise GitSyncError("git diff rename record is truncated")
            found.add(parts[index].decode("utf-8"))
            found.add(parts[index + 1].decode("utf-8"))
            index += 2
        else:
            if index >= len(parts):
                raise GitSyncError("git diff status record is truncated")
            found.add(parts[index].decode("utf-8"))
            index += 1
    return found


def _cached_names(repo: Path, paths: list[str]) -> list[str]:
    completed = _run(
        repo,
        ["diff", "--cached", "--name-only", "-z", "--", *paths],
        literal_paths=True,
    )
    if completed.returncode != 0:
        detail = mask_secrets(completed.stderr.decode("utf-8", "replace"))
        raise GitSyncError(f"git diff failed: {detail}")
    return [part.decode("utf-8") for part in _split_z(completed.stdout)]


def commit_paths(
    repo: Path,
    paths: list[str],
    message: str,
    *,
    author_name: str,
    author_email: str,
    allowed_prefixes: tuple[str, ...] = DEFAULT_WRITE_PREFIXES,
    exact_paths: tuple[str, ...] = (),
) -> CommitResult:
    _ensure_repo(repo)
    if not message.strip():
        raise GitSyncError("commit message is empty")
    selected: list[str] = []
    for relative in paths:
        if relative in IGNORED_PATHS:
            continue
        if not path_allowed(relative, allowed_prefixes, exact=exact_paths):
            raise GitSyncError(f"path is not writable by sync: {relative}")
        _inside_repo(repo, relative)
        selected.append(Path(relative).as_posix())
    if not selected:
        return CommitResult("noop")

    index = _index_path(repo)
    backup = index.read_bytes() if index.exists() else None
    author = {
        "GIT_AUTHOR_NAME": author_name,
        "GIT_AUTHOR_EMAIL": author_email,
        "GIT_COMMITTER_NAME": author_name,
        "GIT_COMMITTER_EMAIL": author_email,
    }
    try:
        present = [relative for relative in selected if (repo / relative).exists()]
        absent = [relative for relative in selected if not (repo / relative).exists()]
        if present:
            run_git(repo, ["add", "-A", "--", *present], literal_paths=True)
        if absent:
            already = _cached_status_paths(repo)
            pending = [relative for relative in absent if relative not in already]
            if pending:
                run_git(repo, ["add", "-u", "--", *pending], literal_paths=True)
        cached = _cached_names(repo, selected)
        if not cached:
            _restore_index(index, backup)
            return CommitResult("noop")
        for relative in cached:
            if not path_allowed(relative, allowed_prefixes, exact=exact_paths):
                raise GitSyncError(f"staged path is not writable by sync: {relative}")
        run_git(
            repo,
            ["commit", "-m", message.strip(), "--only", "--", *selected],
            extra_env=author,
            literal_paths=True,
        )
    except GitSyncError:
        _restore_index(index, backup)
        raise
    return CommitResult("committed", tuple(cached))


def _git_path(repo: Path, name: str) -> Path:
    raw = run_git(repo, ["rev-parse", "--git-path", name]).strip()
    path = Path(raw)
    if not path.is_absolute():
        path = repo / path
    return path


def _rebase_state_paths(repo: Path) -> tuple[Path, Path]:
    return (_git_path(repo, "rebase-merge"), _git_path(repo, "rebase-apply"))


def _abort_rebase(repo: Path) -> None:
    """Stop a rebase using the git dir Git reports, including a linked worktree."""

    if not any(path.exists() for path in _rebase_state_paths(repo)):
        return
    completed = _run(repo, ["rebase", "--abort"])
    detail = mask_secrets(completed.stderr.decode("utf-8", "replace")).strip()
    if completed.returncode != 0 or any(path.exists() for path in _rebase_state_paths(repo)):
        message = detail or f"git rebase --abort failed ({completed.returncode})"
        raise GitSyncError(message)


def push_with_retry(
    repo: Path,
    *,
    remote: str = "origin",
    branch: str = "main",
    retries: int = 1,
) -> PushResult:
    """Push HEAD to ``branch``. ``retries`` is the number of extra attempts."""

    _ensure_repo(repo)
    if retries < 0:
        raise GitSyncError("retries must be zero or greater")
    attempts = 0
    detail = ""
    while True:
        attempts += 1
        try:
            run_git(repo, ["push", remote, f"HEAD:{branch}"])
            return PushResult("pushed", attempts)
        except GitSyncError as exc:
            detail = str(exc)
            if attempts > retries:
                return PushResult("rejected", attempts, detail)
        try:
            run_git(repo, ["pull", "--ff-only", remote, branch])
            continue
        except GitSyncError:
            pass
        try:
            run_git(repo, ["pull", "--rebase", remote, branch])
        except GitSyncError as exc:
            if any(path.exists() for path in _rebase_state_paths(repo)):
                try:
                    _abort_rebase(repo)
                except GitSyncError as abort_exc:
                    return PushResult("conflict", attempts, mask_secrets(str(abort_exc)))
                return PushResult("conflict", attempts, mask_secrets(str(exc)))
            return PushResult("rejected", attempts, mask_secrets(str(exc)))
