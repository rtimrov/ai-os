from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from workos.git_sync import GitSyncError, commit_paths, push_with_retry
from workos.secrets import mask_secrets

AUTHOR = {"author_name": "Work OS Test", "author_email": "test@example.com"}


def git(repo: Path, *args: str) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        {
            "GIT_AUTHOR_NAME": AUTHOR["author_name"],
            "GIT_AUTHOR_EMAIL": AUTHOR["author_email"],
            "GIT_COMMITTER_NAME": AUTHOR["author_name"],
            "GIT_COMMITTER_EMAIL": AUTHOR["author_email"],
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    completed = subprocess.run(
        ["git", "-c", "commit.gpgsign=false", *args],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(completed.stderr or completed.stdout)
    return completed.stdout


def write(repo: Path, relative: str, text: str) -> None:
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class GitSyncTests(unittest.TestCase):
    def test_rejects_paths_outside_the_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = Path(raw)
            git(repo, "init", "-b", "main")
            write(repo, "06_Templates/Template - Daily Note.md", "template\n")
            with self.assertRaises(GitSyncError):
                commit_paths(repo, ["06_Templates/Template - Daily Note.md"], "no", **AUTHOR)
            self.assertFalse((repo / ".git" / "refs" / "heads" / "main").exists())

    def test_commit_is_noop_when_clean_and_masks_secrets(self) -> None:
        token = "gh" + "p_" + ("a" * 24)
        self.assertNotIn(token, mask_secrets(f"fatal: {token}"))
        leaked = "https://user:" + token + "@github.com/acme/demo.git"
        self.assertIn("[redacted]", mask_secrets(leaked))
        with tempfile.TemporaryDirectory() as raw:
            repo = Path(raw)
            git(repo, "init", "-b", "main")
            write(repo, "00_Inbox/inbox-2026-04-02.md", "one\n")
            first = commit_paths(repo, ["00_Inbox/inbox-2026-04-02.md"], "capture note", **AUTHOR)
            second = commit_paths(repo, ["00_Inbox/inbox-2026-04-02.md"], "capture note", **AUTHOR)
            self.assertEqual(first.status, "committed")
            self.assertEqual(second.status, "noop")

    def test_push_replays_a_non_overlapping_commit_and_stops_on_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            bare = root / "remote.git"
            origin = root / "origin"
            other = root / "other"
            git(bare, "init", "--bare", "-b", "main")
            git(origin, "init", "-b", "main")
            git(origin, "remote", "add", "origin", str(bare))
            write(origin, "00_Inbox/shared.md", "base\n")
            commit_paths(origin, ["00_Inbox/shared.md"], "base", **AUTHOR)
            pushed = push_with_retry(origin)
            self.assertEqual(pushed.status, "pushed")

            git(root, "clone", str(bare), str(other))
            write(other, "00_Inbox/remote.md", "remote\n")
            commit_paths(other, ["00_Inbox/remote.md"], "remote", **AUTHOR)
            self.assertEqual(push_with_retry(other).status, "pushed")

            write(origin, "00_Inbox/local.md", "local\n")
            commit_paths(origin, ["00_Inbox/local.md"], "local", **AUTHOR)
            replayed = push_with_retry(origin)
            self.assertEqual(replayed.status, "pushed")
            self.assertGreaterEqual(replayed.attempts, 2)
            self.assertIn("local", git(bare, "show", "main:00_Inbox/local.md"))

            write(origin, "00_Inbox/shared.md", "origin-edit\n")
            commit_paths(origin, ["00_Inbox/shared.md"], "origin edit", **AUTHOR)
            write(other, "00_Inbox/shared.md", "other-edit\n")
            commit_paths(other, ["00_Inbox/shared.md"], "other edit", **AUTHOR)
            self.assertEqual(push_with_retry(other).status, "pushed")
            remote_before = git(bare, "rev-parse", "main").strip()
            local_before = git(origin, "rev-parse", "HEAD").strip()
            conflict = push_with_retry(origin, retries=1)
            self.assertEqual(conflict.status, "conflict")
            self.assertEqual(git(bare, "rev-parse", "main").strip(), remote_before)
            self.assertEqual(git(origin, "rev-parse", "HEAD").strip(), local_before)
            source = Path(__file__).resolve().parents[1] / "src/workos/git_sync.py"
            self.assertNotIn("--force", source.read_text(encoding="utf-8"))
