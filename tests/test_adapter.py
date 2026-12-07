from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "adapters" / "telegram" / "src"))

from workos_telegram.auth import is_allowed
from workos_telegram.config import load_settings, validate_repo_name
from workos_telegram.mapping import (
    event_id_for_delivery,
    operation_for_close,
    operation_for_command,
)
from workos_telegram.notify_server import make_notify_server
from workos_telegram.service import commit_message, handle_capture

from workos.capture import CaptureError
from workos.git_sync import commit_paths


class MappingTests(unittest.TestCase):
    def test_commands_share_the_core_operations(self) -> None:
        self.assertEqual(operation_for_command("/note@WorkBot"), "note")
        self.assertEqual(operation_for_command("done"), "done")
        self.assertEqual(operation_for_close("week"), "weekly-close")
        self.assertEqual(operation_for_close(None), "daily-close")
        self.assertEqual(event_id_for_delivery(42), "tg-00000042")
        with self.assertRaises(CaptureError):
            operation_for_command("/admin")

    def test_empty_allowlist_rejects_every_user(self) -> None:
        self.assertFalse(is_allowed(1, frozenset()))
        self.assertFalse(is_allowed(None, frozenset({1})))
        self.assertTrue(is_allowed(1, frozenset({1})))

    def test_repo_name_has_no_default_and_rejects_surprises(self) -> None:
        self.assertEqual(validate_repo_name("acme/work-os"), "acme/work-os")
        with self.assertRaises(CaptureError):
            validate_repo_name("https://example.com/acme/work-os")
        with self.assertRaises(CaptureError):
            load_settings({})
        settings = load_settings({"TELEGRAM_BOT_TOKEN": "token", "WORK_OS_VAULT": "/tmp/vault"})
        self.assertIsNone(settings.github_repo)


class ServiceTests(unittest.TestCase):
    def test_same_delivery_is_one_inbox_line_and_commit_omits_the_body(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            vault = Path(raw)
            subprocess.run(
                ["git", "init", "-b", "main"],
                cwd=vault,
                check=True,
                capture_output=True,
            )
            body = "synthetic body that must stay out of the commit subject"
            first = handle_capture(
                vault,
                user_id=7,
                allowed_user_ids=frozenset({7}),
                operation="note",
                text=body,
                delivery_id=9,
                received_at="2026-04-02T12:00:00Z",
            )
            second = handle_capture(
                vault,
                user_id=7,
                allowed_user_ids=frozenset({7}),
                operation="note",
                text=body,
                delivery_id=9,
                received_at="2026-04-02T12:00:00Z",
                git_sync=True,
            )
            denied = handle_capture(
                vault,
                user_id=8,
                allowed_user_ids=frozenset({7}),
                operation="note",
                text="nope",
                delivery_id=10,
            )
            self.assertEqual(first.status, "created")
            self.assertEqual(second.status, "duplicate")
            self.assertEqual(denied.status, "unauthorized")
            text = (vault / first.path).read_text(encoding="utf-8")
            self.assertEqual(text.count("id:tg-00000009"), 1)
            self.assertIn("channel:telegram", text)
            self.assertNotIn("telegram", first.path)
            committed = commit_paths(
                vault,
                [first.path],
                commit_message("capture_note", first.event_id),
                author_name="Work OS Test",
                author_email="test@example.com",
            )
            self.assertEqual(committed.status, "committed")
            subject = subprocess.run(
                ["git", "log", "-1", "--format=%s"],
                cwd=vault,
                text=True,
                capture_output=True,
                check=True,
            ).stdout
            self.assertNotIn(body, subject)
            self.assertIn("tg-00000009", subject)


class NotifyTests(unittest.TestCase):
    def test_bearer_only_and_path_token_is_not_accepted(self) -> None:
        seen: list[str] = []
        server = make_notify_server("correct-token", seen.append)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            base = f"http://127.0.0.1:{port}"
            self.assertEqual(self._status(base + "/notify/correct-token", "correct-token"), 404)
            self.assertEqual(self._status(base + "/notify", None), 401)
            self.assertEqual(self._status(base + "/notify", "correct-token"), 200)
            self.assertEqual(seen, ["hello"])
        finally:
            server.shutdown()
            server.server_close()

    def _status(self, url: str, token: str | None) -> int:
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(
            url,
            data=json.dumps({"text": "hello"}).encode(),
            headers=headers,
            method="POST",
        )
        try:
            with urlopen(request) as response:
                return response.status
        except Exception as exc:
            close = getattr(exc, "close", None)
            if close is not None:
                close()
            return int(getattr(exc, "code", 0))


class SettingsEnvTests(unittest.TestCase):
    def test_sync_is_off_unless_requested(self) -> None:
        settings = load_settings(
            {
                "TELEGRAM_BOT_TOKEN": "token",
                "WORK_OS_VAULT": "/tmp/vault",
                "TELEGRAM_ALLOWED_USER_IDS": "7",
                "GITHUB_REPO": "acme/work-os",
            }
        )
        self.assertFalse(settings.git_sync)
        self.assertEqual(settings.allowed_user_ids, frozenset({7}))
