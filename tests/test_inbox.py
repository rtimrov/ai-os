from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from workos.capture import CaptureError, make_event
from workos.inbox import append_event


class InboxTests(unittest.TestCase):
    def test_append_is_channel_neutral_and_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            vault = Path(raw)
            event = make_event(
                "idea",
                "Keep the billing export deterministic.",
                event_id="idea-0001",
                channel="cli",
                received_at="2026-12-05T12:00:00Z",
            )
            created = append_event(vault, event)
            duplicate = append_event(vault, event)
            other = append_event(
                vault,
                make_event(
                    "task",
                    "Confirm the export column list.",
                    event_id="task-0001",
                    received_at="2026-12-05T12:05:00Z",
                ),
            )

            self.assertEqual(created.status, "created")
            self.assertEqual(duplicate.status, "duplicate")
            self.assertEqual(created.relative_path, "00_Inbox/inbox-2026-12-05.md")
            self.assertNotIn("cli", created.relative_path)
            path = vault / created.relative_path
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count("id:idea-0001"), 1)
            self.assertIn("id:task-0001", text)
            self.assertEqual(text.count("# Inbox — 2026-12-05"), 1)
            self.assertIn("channel:cli", text)
            self.assertEqual(other.status, "created")
            self.assertNotIn("source:", text.split("---", 2)[1])

    def test_missing_vault_is_rejected(self) -> None:
        missing = Path(tempfile.gettempdir()) / "workos-missing-vault"
        event = make_event("note", "hello", event_id="note-0001")
        with self.assertRaises(CaptureError):
            append_event(missing, event)
