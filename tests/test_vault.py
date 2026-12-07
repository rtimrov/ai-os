from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from workos.vault import VaultError, init_vault, validate_vault


class VaultTests(unittest.TestCase):
    def test_init_is_empty_and_valid(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            vault = Path(raw) / "vault"
            init_vault(vault, today="2026-04-02")
            self.assertEqual(validate_vault(vault), [])
            self.assertTrue((vault / "06_Templates" / "Template - Daily Note.md").is_file())
            self.assertTrue((vault / "06_Templates" / "Template - Week Close.md").is_file())
            with self.assertRaises(VaultError):
                init_vault(vault, today="2026-04-02")

    def test_broken_link_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            vault = Path(raw) / "vault"
            init_vault(vault, today="2026-04-02")
            note = vault / "01_Daily" / "2026-04-02.md"
            note.write_text(
                "---\n"
                "type: daily\n"
                "status: active\n"
                "date: 2026-04-02\n"
                "tags: [daily]\n"
                "---\n\n"
                "See [[Missing Note]]\n",
                encoding="utf-8",
            )
            problems = validate_vault(vault)
            self.assertTrue(any("Missing Note" in problem for problem in problems))
