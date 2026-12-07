# Work OS

A messenger-agnostic and agent-agnostic context operating system for AI-assisted engineering.

Work OS keeps engineering context in Markdown and Git. A messenger can capture a note. A coding agent can classify it later. The vault remains readable, and useful, with neither connected.

This checkout is the **v0.1.0 release candidate** for [github.com/rtimrov/ai-os](https://github.com/rtimrov/ai-os). The name of the project is Work OS. See [docs/release-readiness.md](docs/release-readiness.md) before treating a checkout as a published release.

## The problem

Engineering context splits across projects, chat threads, and AI sessions. Decisions get restated. Daily notes go stale. A proprietary chat memory is not a record you can diff.

## What you get

- A vault layout, templates, and frontmatter conventions.
- One capture contract shared by a local command and the Telegram reference adapter.
- Workflow contracts for inbox classification, daily close, weekly review, architecture decisions, context refresh, and context consistency.
- Instruction adapters for Claude Code, Cursor, and Codex that point at those contracts.
- Git sync that retries a fast-forward or a single rebase and does not rewrite history.
- A synthetic demo vault. No live client material.

## Architecture

```text
Communication adapter          Agent adapter
(local command, Telegram)      (Claude Code, Cursor, Codex)
        |                              |
        v                              v
  Capture operation            Workflow contract
        |                              |
        +-----------> Knowledge vault (Markdown + Git)
```

Channel names stay on the inbox line. Workflow files do not name a messenger or an agent product. Execution time is a separate trigger: a person, or an HTTP endpoint you configure. The same vault can be captured from the local command and continued in any of the three agents.

Details: [docs/architecture.md](docs/architecture.md).

## Quickstart

Requires Python 3.11 or newer. The core has no third-party packages.

```bash
python3 -m pip install .
workos init --vault ~/work-os-vault
workos capture \
  --vault ~/work-os-vault \
  --operation note \
  --text "The hourly close must not change after finance publishes it." \
  --channel cli \
  --event-id demo-note-01
workos validate --vault ~/work-os-vault
```

`--vault` is required, so the command never guesses a directory. Repeating `--event-id` prints `status: duplicate` and does not add a second line. The first git commit, including templates and a push, is in [docs/quickstart.md](docs/quickstart.md). Run that sequence with the installed `workos` command after you enter the vault.

Open the vault in Obsidian or any editor. Template folder: `06_Templates`. Daily notes belong in `01_Daily/YYYY/MM`.

Then ask an agent to follow `workflows/daily-close.md`. The capture command does not classify notes.

## Integrations

| Integration | Role in this candidate | Start here |
| --- | --- | --- |
| Local command | Reference capture beside Telegram | [docs/quickstart.md](docs/quickstart.md) |
| Telegram | Reference messenger adapter | [adapters/telegram/README.md](adapters/telegram/README.md) |
| Claude Code | Interactive instructions | [CLAUDE.md](CLAUDE.md) |
| Cursor | Rules and skills that cite the workflows | [.cursor/skills/work-os-daily-close/SKILL.md](.cursor/skills/work-os-daily-close/SKILL.md) |
| Codex | Repository instructions | [AGENTS.md](AGENTS.md) |

The capability matrix, including what was not executed, is [docs/agent-capability-matrix.md](docs/agent-capability-matrix.md).

## Check

```bash
PYTHONPATH=src:adapters/telegram/src python3 -m unittest discover -s tests -v
python3 scripts/scan_secrets.py
PYTHONPATH=src python3 -m workos validate --vault examples/demo-vault
```

## Synthetic demo

[examples/demo-vault](examples/demo-vault) is a fictional pair of engagements: an advertising analytics platform for Northwind Media, and an enterprise assistant for Helios Industrial. Rebuild it with `python3 scripts/build_demo_vault.py`.

## Limits

Classification is a workflow for a person or an agent. This repository does not bundle a model. Unattended scheduling is an external trigger, not a built-in cron for every agent. Read [docs/limitations.md](docs/limitations.md) before relying on a feature.

## License

MIT. Copyright 2026 rtimrov. Third-party licenses and the publication decisions that are still open are in [docs/licenses.md](docs/licenses.md).
