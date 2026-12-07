# Changelog

## 0.1.0-rc — prepared, not pushed

Release candidate prepared for https://github.com/rtimrov/ai-os. Not pushed.

- Channel-neutral capture contract and local command.
- Vault init, templates, and a frontmatter and link validator.
- Workflow contracts for inbox classification, daily close, weekly review, architecture decisions, and context refresh.
- Telegram reference adapter with allowlist authorization, delivery idempotency, Bearer notifications, and an optional generic workflow trigger.
- Instruction paths for Claude Code, Cursor, and Codex that cite the same workflows.
- Git sync with an allowlist, one retry, and no history rewrite.
- Synthetic demo vault.
- CI for tests, secret scan, init, and demo validation.

Known limits are listed in `docs/limitations.md`. The verdict is in `docs/release-readiness.md`.
