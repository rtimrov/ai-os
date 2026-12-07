from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_capture(vault: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "workos", "capture", "--vault", str(vault), *args],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_capture_and_retry(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            vault = Path(raw)
            first = run_capture(
                vault,
                "--operation",
                "note",
                "--text",
                "Synthetic capture from the local adapter.",
                "--event-id",
                "cli-note-01",
                "--channel",
                "cli",
                "--received-at",
                "2026-12-05T09:00:00Z",
            )
            second = run_capture(
                vault,
                "--operation",
                "note",
                "--text",
                "Synthetic capture from the local adapter.",
                "--event-id",
                "cli-note-01",
                "--channel",
                "cli",
                "--received-at",
                "2026-12-05T09:00:00Z",
            )

            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertIn("status: created", first.stdout)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertIn("status: duplicate", second.stdout)
            inbox = next((vault / "00_Inbox").glob("inbox-*.md"))
            self.assertEqual(inbox.read_text(encoding="utf-8").count("id:cli-note-01"), 1)

    def test_validation_error_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            vault = Path(raw)
            result = run_capture(vault, "--operation", "note", "--text", " ")
            self.assertEqual(result.returncode, 2)
            self.assertIn("content is empty", result.stderr)
            self.assertFalse((vault / "00_Inbox").exists())
