from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = ("telegram", "cursor", "claude", "codex", "railway", "slack", "discord")
HEADINGS = (
    "## Purpose",
    "## Trigger",
    "## Required input",
    "## Required context",
    "## Allowed read paths",
    "## Allowed write paths",
    "## Expected output",
    "## Validation rules",
    "## Approval policy",
    "## Idempotency",
    "## Failure behavior",
)


class WorkflowContractTests(unittest.TestCase):
    def test_core_and_workflows_do_not_name_a_product(self) -> None:
        files = list((ROOT / "src" / "workos").glob("*.py"))
        files.extend((ROOT / "workflows").glob("*.md"))
        self.assertGreaterEqual(len(files), 8)
        for path in files:
            text = path.read_text(encoding="utf-8").lower()
            for word in FORBIDDEN:
                self.assertNotIn(word, text, f"{path.name} contains {word}")

    def test_every_workflow_declares_the_same_boundary_headings(self) -> None:
        workflows = list((ROOT / "workflows").glob("*.md"))
        self.assertGreaterEqual(len(workflows), 5)
        for path in workflows:
            text = path.read_text(encoding="utf-8")
            for heading in HEADINGS:
                self.assertIn(heading, text, f"{path.name} missing {heading}")
            self.assertIn("untrusted", text.lower())

    def test_agents_point_at_the_canonical_workflows(self) -> None:
        pointers = [
            ROOT / "AGENTS.md",
            ROOT / "CLAUDE.md",
            ROOT / ".cursor" / "skills" / "work-os-daily-close" / "SKILL.md",
            ROOT / ".cursor" / "skills" / "work-os-weekly-review" / "SKILL.md",
        ]
        for path in pointers:
            text = path.read_text(encoding="utf-8")
            self.assertIn("workflows/daily-close.md", text)
            self.assertIn("workflows/weekly-review.md", text)
            self.assertNotIn("rtimrov" + "/work-os", text)
