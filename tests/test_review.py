import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from workos.capture import make_event
from workos.git_sync import (
    GitSyncError,
    changed_paths,
    commit_paths,
    parse_status_z,
    push_with_retry,
)
from workos.inbox import append_event
from workos.vault import init_vault, validate_vault

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    cwd.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        ["git", *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "Review",
            "GIT_AUTHOR_EMAIL": "review@example.com",
            "GIT_COMMITTER_NAME": "Review",
            "GIT_COMMITTER_EMAIL": "review@example.com",
        },
    )
    if check and completed.returncode != 0:
        raise AssertionError(completed.stderr or completed.stdout)
    return completed


class ReviewRegressionTest(unittest.TestCase):
    def test_status_parser_keeps_spaces_and_rename_endpoints(self) -> None:
        raw = (
            " M шлях з пробілом.md".encode()
            + b"\0"
            + "R  01_Daily/New.md".encode()
            + b"\0"
            + "old name.md".encode()
            + b"\0"
        )
        self.assertEqual(
            parse_status_z(raw),
            ["шлях з пробілом.md", "01_Daily/New.md", "old name.md"],
        )

    def test_paths_with_spaces_renames_and_staged_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-b", "main")
            git(repo, "commit", "--allow-empty", "-m", "empty")
            inbox = repo / "00_Inbox"
            inbox.mkdir()
            original = inbox / "Нотатка з пробілом.md"
            original.write_text("before\n", encoding="utf-8")
            git(repo, "add", "--", "00_Inbox/Нотатка з пробілом.md")
            git(repo, "commit", "-m", "add")
            git(repo, "mv", "--", "00_Inbox/Нотатка з пробілом.md", "00_Inbox/Нова нотатка.md")
            spaced = repo / "01_Daily"
            spaced.mkdir()
            (spaced / "day note.md").write_text("day\n", encoding="utf-8")
            outside = repo / "README.md"
            outside.write_text("outside\n", encoding="utf-8")
            paths = changed_paths(repo)
            self.assertIn("00_Inbox/Нова нотатка.md", paths)
            self.assertIn("00_Inbox/Нотатка з пробілом.md", paths)
            self.assertIn("01_Daily/day note.md", paths)
            self.assertIn("README.md", paths)
            with self.assertRaises(GitSyncError):
                commit_paths(
                    repo,
                    paths,
                    "too wide",
                    author_name="Review",
                    author_email="review@example.com",
                )
            self.assertTrue(outside.exists())
            selected = commit_paths(
                repo,
                ["00_Inbox/Нова нотатка.md", "00_Inbox/Нотатка з пробілом.md"],
                "rename only",
                author_name="Review",
                author_email="review@example.com",
            )
            self.assertEqual(selected.status, "committed")
            remaining = set(changed_paths(repo))
            self.assertIn("01_Daily/day note.md", remaining)
            self.assertIn("README.md", remaining)

    def test_worktree_rename_without_git_mv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-b", "main")
            inbox = repo / "00_Inbox"
            inbox.mkdir()
            source = inbox / "стара назва.md"
            source.write_text("text\n", encoding="utf-8")
            git(repo, "add", "--", "00_Inbox/стара назва.md")
            git(repo, "commit", "-m", "add")
            source.rename(inbox / "нова назва.md")
            result = commit_paths(
                repo,
                ["00_Inbox/нова назва.md", "00_Inbox/стара назва.md"],
                "rename",
                author_name="Review",
                author_email="review@example.com",
            )
            self.assertEqual(result.status, "committed")
            names = git(repo, "ls-tree", "-r", "-z", "--name-only", "HEAD").stdout
            self.assertIn("00_Inbox/нова назва.md", names)
            self.assertNotIn("стара назва.md", names)

    def test_unrelated_index_survives_success_and_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-b", "main")
            inbox = repo / "00_Inbox"
            inbox.mkdir()
            (inbox / "inbox.md").write_text("captured\n", encoding="utf-8")
            (repo / "secret.txt").write_text("keep staged\n", encoding="utf-8")
            git(repo, "add", "--", "secret.txt")
            commit_paths(
                repo,
                ["00_Inbox/inbox.md"],
                "capture only",
                author_name="Review",
                author_email="review@example.com",
            )
            staged = git(repo, "diff", "--cached", "--name-only", "-z").stdout
            self.assertIn("secret.txt", staged)
            names = git(repo, "ls-tree", "-r", "--name-only", "HEAD").stdout.splitlines()
            self.assertEqual(names, ["00_Inbox/inbox.md"])
            (inbox / "again.md").write_text("again\n", encoding="utf-8")
            with self.assertRaises(GitSyncError):
                commit_paths(
                    repo,
                    ["00_Inbox/again.md", "secret.txt"],
                    "should fail",
                    author_name="Review",
                    author_email="review@example.com",
                )
            staged_after = git(repo, "diff", "--cached", "--name-only", "-z").stdout
            self.assertIn("secret.txt", staged_after)
            self.assertNotIn("again.md", staged_after)

    def test_failed_push_is_retried_from_a_clean_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare = root / "origin.git"
            git(bare, "init", "--bare", "-b", "main")
            repo = root / "vault"
            git(repo, "init", "-b", "main")
            git(repo, "remote", "add", "origin", str(bare))
            inbox = repo / "00_Inbox"
            inbox.mkdir()
            (inbox / "inbox.md").write_text("one\n", encoding="utf-8")
            commit_paths(
                repo,
                ["00_Inbox/inbox.md"],
                "local only",
                author_name="Review",
                author_email="review@example.com",
            )
            missing = root / "missing.git"
            git(repo, "remote", "set-url", "origin", str(missing))
            failed = push_with_retry(repo, retries=0)
            self.assertEqual(failed.status, "rejected")
            git(repo, "remote", "set-url", "origin", str(bare))
            self.assertEqual(changed_paths(repo), [])
            pushed = push_with_retry(repo, retries=1)
            self.assertEqual(pushed.status, "pushed")
            clone = root / "clone"
            git(clone, "clone", str(bare), str(clone))
            self.assertTrue((clone / "00_Inbox" / "inbox.md").is_file())

    def test_event_id_scope_ignores_body_and_survives_a_new_utc_day(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            init_vault(vault, today="2026-04-02")
            first = make_event(
                "task",
                "id:demo-body-01 appears only in the body",
                event_id="demo-task-01",
                channel="cli",
                received_at="2026-04-02T23:59:00Z",
            )
            self.assertEqual(append_event(vault, first).status, "created")
            other = make_event(
                "note",
                "a different event",
                event_id="demo-body-01",
                channel="cli",
                received_at="2026-04-03T00:01:00Z",
            )
            self.assertEqual(append_event(vault, other).status, "created")
            repeated = make_event(
                "task",
                "retry after midnight",
                event_id="demo-task-01",
                channel="cli",
                received_at="2026-04-03T00:02:00Z",
            )
            self.assertEqual(append_event(vault, repeated).status, "duplicate")
            later = (vault / "00_Inbox" / "inbox-2026-04-03.md").read_text(encoding="utf-8")
            self.assertNotIn("demo-task-01", later)

    def test_existing_inbox_line_still_deduplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            init_vault(vault, today="2026-04-02")
            path = vault / "00_Inbox" / "inbox-2026-04-02.md"
            path.write_text(
                "---\ntype: inbox\nstatus: active\ndate: 2026-04-02\ntags: [inbox]\n---\n\n"
                "# Inbox 2026-04-02\n\n"
                "- **2026-04-02T12:00:00Z** `capture_note` "
                "id:legacy-0001 channel:cli existing line\n",
                encoding="utf-8",
            )
            event = make_event(
                "note",
                "same delivery",
                event_id="legacy-0001",
                channel="cli",
                received_at="2026-04-02T12:05:00Z",
            )
            self.assertEqual(append_event(vault, event).status, "duplicate")

    def test_processed_task_must_appear_in_one_follow_up_section(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            init_vault(vault, today="2026-04-02")
            inbox = vault / "00_Inbox" / "inbox-2026-04-02.md"
            inbox.write_text(
                "---\ntype: inbox\nstatus: active\ndate: 2026-04-02\ntags: [inbox]\n---\n\n"
                "# Inbox\n\n"
                "- **2026-04-02T12:00:00Z** `capture_task` "
                "id:task-1001 channel:cli Name the manuals. [processed]\n",
                encoding="utf-8",
            )
            missing = validate_vault(vault)
            self.assertTrue(any("task-1001" in item and "0 follow-up" in item for item in missing))
            daily = vault / "01_Daily" / "2026-04-02.md"
            daily.write_text(
                "---\ntype: daily\nstatus: active\nclient:\nproject:\ndomain:\n"
                "date: 2026-04-02\nupdated: 2026-04-02\ntags: [daily]\n---\n\n"
                "# 2026-04-02\n\n## Follow-ups\n\n- id:task-1001 Name the manuals.\n",
                encoding="utf-8",
            )
            self.assertEqual(validate_vault(vault), [])

    def test_validate_accepts_and_rejects_workflow_results(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            init_vault(vault, today="2026-04-02")
            self.assertEqual(validate_vault(vault), [])
            broken = vault / "01_Daily" / "2026-04-02.md"
            broken.write_text(
                "---\ntype: daily\nstatus: active\ndate: April 2\ntags: inbox\n---\n\n# Bad\n",
                encoding="utf-8",
            )
            problems = validate_vault(vault)
            self.assertTrue(any("date must be YYYY-MM-DD" in item for item in problems))
            self.assertTrue(any("tags must be a bracket list" in item for item in problems))

    def test_packaged_templates_init_outside_the_source_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "vault"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "workos",
                    "init",
                    "--vault",
                    str(vault),
                    "--date",
                    "2026-04-02",
                ],
                cwd=tmp,
                text=True,
                capture_output=True,
                check=False,
                env={**os.environ, "PYTHONPATH": str(SRC)},
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertTrue((vault / "06_Templates" / "Template - Daily Note.md").is_file())
            checked = subprocess.run(
                [sys.executable, "-m", "workos", "validate", "--vault", str(vault)],
                cwd=tmp,
                text=True,
                capture_output=True,
                check=False,
                env={**os.environ, "PYTHONPATH": str(SRC)},
            )
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)

    def test_documented_quickstart_commits_templates_and_retries_push(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = root / "vault"
            bare = root / "origin.git"
            env = {**os.environ, "PYTHONPATH": str(SRC)}

            def workos(*args: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    [sys.executable, "-m", "workos", *args],
                    cwd=root,
                    text=True,
                    capture_output=True,
                    check=False,
                    env=env,
                )

            init = workos("init", "--vault", str(vault), "--date", "2026-04-02")
            self.assertEqual(init.returncode, 0, init.stderr)
            captured = workos(
                "capture",
                "--vault",
                str(vault),
                "--operation",
                "task",
                "--text",
                "Name the first ten manuals.",
                "--event-id",
                "task-1001",
                "--channel",
                "cli",
            )
            self.assertEqual(captured.returncode, 0, captured.stderr)
            checked = workos("validate", "--vault", str(vault))
            self.assertEqual(checked.returncode, 0, checked.stderr)
            git(vault, "init", "-b", "main")
            git(bare, "init", "--bare", "-b", "main")
            git(vault, "remote", "add", "origin", str(root / "missing.git"))
            failed = workos(
                "sync",
                "--vault",
                str(vault),
                "--message",
                "initial vault",
                "--initial",
                "--push",
            )
            self.assertNotEqual(failed.returncode, 0, failed.stdout)
            self.assertEqual(git(vault, "rev-list", "--count", "HEAD").stdout.strip(), "1")
            local_tree = git(vault, "ls-tree", "-r", "--name-only", "HEAD").stdout
            self.assertIn("06_Templates/Template - Daily Note.md", local_tree)
            self.assertIn("01_Daily/.gitkeep", local_tree)
            self.assertIn("00_Inbox/inbox-", local_tree)
            local_head = git(vault, "rev-parse", "HEAD").stdout.strip()
            git(vault, "remote", "set-url", "origin", str(bare))
            retried = workos(
                "sync",
                "--vault",
                str(vault),
                "--message",
                "initial vault",
                "--initial",
                "--push",
            )
            self.assertEqual(retried.returncode, 0, retried.stderr + retried.stdout)
            self.assertEqual(git(bare, "rev-list", "--count", "main").stdout.strip(), "1")
            self.assertEqual(git(bare, "rev-parse", "main").stdout.strip(), local_head)
            template = vault / "06_Templates" / "Template - Daily Note.md"
            original = template.read_text(encoding="utf-8")
            template.write_text(original + "\nchanged\n", encoding="utf-8")
            refused = workos(
                "sync",
                "--vault",
                str(vault),
                "--message",
                "initial vault",
                "--initial",
                "--push",
            )
            self.assertEqual(refused.returncode, 2, refused.stdout)
            self.assertIn("06_Templates", refused.stderr)
            self.assertEqual(git(bare, "rev-list", "--count", "main").stdout.strip(), "1")
            git(vault, "checkout", "--", "06_Templates/Template - Daily Note.md")
            clone = root / "clone"
            git(clone, "clone", str(bare), str(clone))
            checked_clone = workos("validate", "--vault", str(clone))
            self.assertEqual(checked_clone.returncode, 0, checked_clone.stderr)
            captured_clone = workos(
                "capture",
                "--vault",
                str(clone),
                "--operation",
                "note",
                "--text",
                "A capture on the fresh clone.",
                "--event-id",
                "note-2002",
                "--channel",
                "cli",
            )
            self.assertEqual(captured_clone.returncode, 0, captured_clone.stderr)
            rechecked = workos("validate", "--vault", str(clone))
            self.assertEqual(rechecked.returncode, 0, rechecked.stderr)
            source = (SRC / "workos" / "git_sync.py").read_text(encoding="utf-8")
            self.assertNotIn("--force", source)

    def test_literal_path_does_not_take_a_staged_lookalike(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-b", "main")
            inbox = repo / "00_Inbox"
            inbox.mkdir()
            lookalike = "00_Inbox/Sprint 1.md"
            selected = "00_Inbox/Sprint [1].md"
            (inbox / "Sprint 1.md").write_text("base\n", encoding="utf-8")
            removed = inbox / "прибрати файл.md"
            removed.write_text("gone\n", encoding="utf-8")
            git(repo, "add", "--", lookalike, "00_Inbox/прибрати файл.md")
            git(repo, "commit", "-m", "seed")
            (inbox / "Sprint 1.md").write_text("staged change\n", encoding="utf-8")
            git(repo, "add", "--", lookalike)
            (inbox / "Sprint [1].md").write_text("selected\n", encoding="utf-8")
            removed.unlink()
            result = commit_paths(
                repo,
                [selected, "00_Inbox/прибрати файл.md"],
                "literal paths",
                author_name="Review",
                author_email="review@example.com",
            )
            self.assertEqual(result.status, "committed")
            tree = git(repo, "ls-tree", "-r", "-z", "--name-only", "HEAD").stdout.split("\0")
            self.assertIn(selected, tree)
            self.assertNotIn("00_Inbox/прибрати файл.md", tree)
            self.assertEqual(git(repo, "show", f"HEAD:{selected}").stdout, "selected\n")
            self.assertEqual(git(repo, "show", f"HEAD:{lookalike}").stdout, "base\n")
            staged = git(repo, "diff", "--cached", "--name-only", "-z").stdout
            self.assertIn(lookalike, staged)
            hook = repo / ".git" / "hooks" / "pre-commit"
            hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            hook.chmod(0o755)
            (inbox / "again.md").write_text("again\n", encoding="utf-8")
            with self.assertRaises(GitSyncError):
                commit_paths(
                    repo,
                    ["00_Inbox/again.md"],
                    "real failure",
                    author_name="Review",
                    author_email="review@example.com",
                )
            staged_after = git(repo, "diff", "--cached", "--name-only", "-z").stdout
            self.assertIn(lookalike, staged_after)
            self.assertNotIn("again.md", staged_after)
            head = git(repo, "ls-tree", "-r", "-z", "--name-only", "HEAD").stdout
            self.assertNotIn("again.md", head)

    def test_rebase_conflict_aborts_in_a_linked_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare = root / "origin.git"
            origin = root / "origin"
            other = root / "other"
            linked = root / "linked"
            git(bare, "init", "--bare", "-b", "main")
            git(origin, "init", "-b", "main")
            git(origin, "remote", "add", "origin", str(bare))
            shared = origin / "00_Inbox" / "shared.md"
            shared.parent.mkdir()
            shared.write_text("base\n", encoding="utf-8")
            commit_paths(
                origin,
                ["00_Inbox/shared.md"],
                "base",
                author_name="Review",
                author_email="review@example.com",
            )
            self.assertEqual(push_with_retry(origin).status, "pushed")
            git(root, "clone", str(bare), str(other))
            (other / "00_Inbox" / "shared.md").write_text("remote\n", encoding="utf-8")
            commit_paths(
                other,
                ["00_Inbox/shared.md"],
                "remote",
                author_name="Review",
                author_email="review@example.com",
            )
            self.assertEqual(push_with_retry(other).status, "pushed")
            git(origin, "worktree", "add", "--detach", str(linked), "HEAD")
            self.assertTrue((linked / ".git").is_file())
            (linked / "00_Inbox" / "shared.md").write_text("linked\n", encoding="utf-8")
            commit_paths(
                linked,
                ["00_Inbox/shared.md"],
                "linked",
                author_name="Review",
                author_email="review@example.com",
            )
            remote_before = git(bare, "rev-parse", "main").stdout.strip()
            local_before = git(linked, "rev-parse", "HEAD").stdout.strip()
            conflict = push_with_retry(linked, retries=1)
            self.assertEqual(conflict.status, "conflict")
            self.assertEqual(git(bare, "rev-parse", "main").stdout.strip(), remote_before)
            self.assertEqual(git(linked, "rev-parse", "HEAD").stdout.strip(), local_before)
            rebase_state = git(linked, "rev-parse", "--git-path", "rebase-merge").stdout.strip()
            rebase_path = Path(rebase_state)
            if not rebase_path.is_absolute():
                rebase_path = linked / rebase_path
            self.assertFalse(rebase_path.exists())
            status = git(linked, "status").stdout.lower()
            self.assertNotIn("rebase in progress", status)
            source = (SRC / "workos" / "git_sync.py").read_text(encoding="utf-8")
            self.assertNotIn("--force", source)

    def test_capture_text_does_not_decide_processed_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            init_vault(vault, today="2026-04-02")
            created = append_event(
                vault,
                make_event(
                    "task",
                    "Remember to write [processed] in the daily note",
                    event_id="task-open-01",
                    channel="cli",
                    received_at="2026-04-02T12:00:00Z",
                ),
            )
            self.assertEqual(created.status, "created")
            text = (vault / created.relative_path).read_text(encoding="utf-8")
            self.assertIn("state:open", text)
            problems = validate_vault(vault)
            self.assertFalse(any("task-open-01" in item for item in problems))

    def test_duplicate_event_id_is_reported_inside_and_across_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            init_vault(vault, today="2026-04-02")
            first = vault / "00_Inbox" / "inbox-2026-04-02.md"
            first.write_text(
                "---\ntype: inbox\nstatus: active\ndate: 2026-04-02\ntags: [inbox]\n---\n\n"
                "- **2026-04-02T12:00:00Z** `capture_note` id:dup-000001 channel:cli one\n"
                "- **2026-04-02T12:01:00Z** `capture_note` id:dup-000001 channel:cli two\n",
                encoding="utf-8",
            )
            inside = validate_vault(vault)
            self.assertTrue(any("duplicate event id dup-000001" in item for item in inside))
            first.write_text(
                "---\ntype: inbox\nstatus: active\ndate: 2026-04-02\ntags: [inbox]\n---\n\n"
                "- **2026-04-02T12:00:00Z** `capture_note` id:dup-000001 channel:cli one\n",
                encoding="utf-8",
            )
            second = vault / "00_Inbox" / "inbox-2026-04-03.md"
            second.write_text(
                "---\ntype: inbox\nstatus: active\ndate: 2026-04-03\ntags: [inbox]\n---\n\n"
                "- **2026-04-03T00:01:00Z** `capture_note` id:dup-000001 channel:cli later\n",
                encoding="utf-8",
            )
            across = validate_vault(vault)
            self.assertTrue(any("duplicate event id dup-000001" in item for item in across))

    def test_invalid_tag_list_fails_and_demo_stays_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            init_vault(vault, today="2026-04-02")
            self.assertEqual(validate_vault(vault), [])
            broken = vault / "10_Dashboards" / "Work Dashboard.md"
            broken.write_text(
                "---\ntype: dashboard\nstatus: active\nclient:\nproject:\ndomain:\n"
                "date: 2026-04-02\nupdated: 2026-04-02\ntags: [dashboard,,]\n---\n\n"
                "# Work Dashboard\n\n## Open follow-ups\n\n- [[Missing Note]]\n",
                encoding="utf-8",
            )
            problems = validate_vault(vault)
            self.assertTrue(any("non-empty tokens" in item for item in problems))
            self.assertTrue(any("unresolved link [[Missing Note]]" in item for item in problems))
        demo = ROOT / "examples" / "demo-vault"
        self.assertEqual(validate_vault(demo), [])


if __name__ == "__main__":
    unittest.main()
