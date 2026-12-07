# Release readiness

Verdict: **READY WITH DOCUMENTED LIMITATIONS**.

Re-checked on 2026-12-07 in this candidate tree. The review findings from that pass are fixed and covered by regression tests. The owner confirmed MIT for the packaged templates and approved publishing this commit to https://github.com/rtimrov/ai-os.

## Checks run

| Check | Result |
| --- | --- |
| `ruff check` on `src`, `adapters/telegram/src`, `tests`, `scripts` | Passed |
| `python3 -m compileall` on those trees | Passed |
| `PYTHONPATH=src:adapters/telegram/src python3 -m unittest discover -s tests` | 43 tests, OK |
| `python3 scripts/scan_secrets.py` | Passed |
| `python3 -m pip_audit -r adapters/telegram/requirements.txt` | No known vulnerabilities found |
| `sh scripts/smoke_quickstart.sh` | Passed. A clean venv installed this tree. `init`, `capture`, `validate`, a failed first `sync --initial --push`, a retry that published that same commit, a rejected template edit, `validate` on the clone, and a new capture on the clone all behaved as documented |
| Wheel install | The smoke above is the install-and-run check outside the source tree |
| Demo vault | `workos validate --vault examples/demo-vault` passed |
| Private vault | Not modified. Its index, history, and remotes were left as they were |

## Still not a finished public release

- A GitHub Release and a public tag were not requested.
- Claude Code 2.1.110 is installed. This check did not complete a workflow: no login session was available (`Not logged in` on the previous live attempt; this shell had no new credential).
- The Codex CLI is not on `PATH`. `AGENTS.md` was checked statically by the contract tests.
- `cursor` and `cursor-agent` 2026.01.23-916f423 are installed. This shell had no `CURSOR_API_KEY`. The rules and skills were not executed.
- This shell had no Telegram, GitHub, or Railway credential variables. The adapter tests ran without the provider. No live poll was started, and no production deployment was used.
- `LICENSE` covers this tree, including the packaged templates. See [licenses.md](licenses.md).

Do not tighten this verdict to READY while those runtime rows stay unexecuted. Ship [limitations.md](limitations.md) with the candidate.
