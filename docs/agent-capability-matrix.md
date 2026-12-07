# Agent capability matrix

Values are what this candidate contains and what was executed during the 2026-12-07 re-check. "Static" means the file was reviewed and covered by a contract test. "Not executed" means no live session completed a workflow against the demo vault.

| Capability | Claude Code | Cursor | Codex |
| --- | --- | --- | --- |
| Context consumption | Static. `CLAUDE.md` points at `workflows/`, including `workflows/context-consistency.md` | Static. Rules and skills point at `workflows/`, including `workflows/context-consistency.md` | Static. `AGENTS.md` points at `workflows/`, including `workflows/context-consistency.md` |
| Interactive workflow execution | Not executed. CLI 2.1.110 is installed. This shell had no Claude login, so no workflow was run | Not executed. `cursor-agent` 2026.01.23-916f423 is installed. `CURSOR_API_KEY` was unset, so the rules and skills were not executed | Not executed. `codex` is not on `PATH` |
| Repository guidance | `CLAUDE.md` | `.cursor/rules/vault-conventions.mdc` | `AGENTS.md` |
| Reusable workflow entry | The same Markdown contracts | Skills that cite the contracts and do not copy them | The same Markdown contracts |
| Scheduled execution | Not provided here | Not provided here. An external automation can call the generic trigger URL | Not provided here |
| Webhook execution | Not provided here | Not provided here. Documented only as a possible target of `WORKOS_TRIGGER_WEBHOOK_URL` | Not provided here |
| Approval enforcement | Workflow text plus the sync allowlist. Product permission modes are not configured in this repo | Same | Same |

Do not read this table as feature parity. The shared part is the vault and the workflow files. Unattended execution is out of scope for v0.1.0.

A missing login is not a passing runtime test. Those three gaps do not block the documented instruction adapters. They block any claim that an agent completed a workflow. Telegram was not polled: this shell had no bot credential, and no production deployment was used. Adapter behavior is covered by unit tests that do not contact the provider. Unattended parity stays out of scope for v0.1.0.
