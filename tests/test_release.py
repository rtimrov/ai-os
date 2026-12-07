from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _scanner():
    location = ROOT / "scripts" / "scan_secrets.py"
    spec = importlib.util.spec_from_file_location("scan_secrets", location)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class ReleaseTests(unittest.TestCase):
    def test_secret_scan_accepts_the_candidate_and_flags_a_planted_token(self) -> None:
        scanner = _scanner()
        self.assertEqual(scanner.scan(ROOT), [])
        with tempfile.TemporaryDirectory() as raw:
            planted = Path(raw) / "leak.txt"
            planted.write_text("gh" + "p_" + ("b" * 24), encoding="utf-8")
            self.assertTrue(scanner.scan(Path(raw)))

    def test_demo_vault_validates(self) -> None:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        demo = ROOT / "examples" / "demo-vault"
        completed = subprocess.run(
            [sys.executable, "-m", "workos", "validate", "--vault", str(demo)],
            cwd=ROOT,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("status: ok", completed.stdout)
