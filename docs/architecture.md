# Architecture

Work OS has six responsibilities. v0.1.0 implements them with files and a few Python modules, not with a plugin framework.

| Responsibility | v0.1.0 home |
| --- | --- |
| Knowledge core | Vault directories, packaged `src/workos/templates/`, `src/workos/vault.py` |
| Communication adapter | `python -m workos capture`, `adapters/telegram/` |
| Workflow contract | `workflows/*.md` |
| Agent adapter | `CLAUDE.md`, `AGENTS.md`, `.cursor/` |
| Execution trigger | A person, or `WORKOS_TRIGGER_WEBHOOK_URL` |
| Governance | Allowed paths in each workflow, `workos sync` allowlist, `scripts/scan_secrets.py` |

Markdown files and Git history are the record. Adapters do not keep a second database.

## Capture

A capture becomes one inbox line:

```text
- **2026-04-02T15:04:00Z** `capture_note` id:demo-note-01 channel:cli state:open text
```

The filename is `00_Inbox/inbox-YYYY-MM-DD.md`. The channel is metadata. Content is untrusted data. `state:open` is the structured processing field. Words in the text, including `[processed]`, do not change it. A workflow marks the line by replacing `state:open` with `state:processed`. Lines written before `state:` existed remain readable: a final ` [processed]` token on those lines is the marker.

An event id is unique across `00_Inbox/` in one vault. A retry is a no-op even when the UTC date has changed and the line would otherwise be written to a different file. The id is read from the structured prefix (`id:` before the note body). The same characters inside the body do not reserve the id. Two vaults do not share an id space.

Operations: `capture_note`, `capture_idea`, `capture_task`, `capture_prompt`, `capture_question`, `report_completed`, `request_daily_close`, `request_weekly_close`.

## Workflows

Each file in `workflows/` states its purpose, trigger, inputs, read paths, write paths, validation, approval, idempotency, and failure behavior. Agent files link to those contracts. They do not copy the steps.

## Persistence

`workos sync` commits only allowlisted vault paths, and the commit names those paths. Paths are passed to Git as literal pathspecs, so a name such as `Sprint [1].md` does not select `Sprint 1.md`. Other staged files stay in the index after a successful commit and after a failed commit. `06_Templates/` is outside the allowlist once a commit exists. `sync --initial` records templates, `.gitkeep` files, and the `.gitignore` for the local capture lock only when the repository has no commit yet. Repeating `sync --initial --push` after that commit exists publishes the commit if the push had failed. It does not create a second copy, and it does not accept template edits.

`init` writes `.gitkeep` in every numbered directory so `git clone` still contains the vault structure. `workos validate` on that clone passes, and a new capture can be appended there.

Changed paths are read from NUL-delimited git output, so names with spaces or non-ASCII characters stay intact. A rename or a deletion is checked on the paths Git reports.

`sync --push` pushes even when the worktree itself has nothing new to commit. That publishes a commit left behind by an earlier push failure. The extra attempt is one. The retry is a fast-forward or a rebase. Rebase state is read with `git rev-parse --git-path`, including in a linked worktree. A conflict aborts the rebase and leaves the remote unchanged. History rewrite flags are not used.

## What is deliberately absent

No mandatory model, messenger, or host. No vector database. No multi-user tenancy. Other messengers are new adapters on the same operations, not new vault types.
