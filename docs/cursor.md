# Cursor

The Cursor adapter is `.cursor/rules/vault-conventions.mdc` and two skills:

- `.cursor/skills/work-os-daily-close/SKILL.md`
- `.cursor/skills/work-os-weekly-review/SKILL.md`

Each skill tells the agent to read the canonical workflow and to stop there. The business steps are not copied into the skill.

## Interactive

Open the vault as the workspace and ask for a daily close or a weekly review.

## Unattended

This candidate does not contain a schedule. If you already run an external automation, point it at `WORKOS_TRIGGER_WEBHOOK_URL` on the Telegram process, or invoke the same workflow files from that automation. The payload is `{"workflow_id": "daily-close"}` or `{"workflow_id": "weekly-review"}`.

That URL is generic. Naming a hosted agent in the workflow file would couple the contract to one product, so the contract does not.

On 2026-12-05 `cursor-agent` 2026.01.23-916f423 was installed. `cursor-agent -p --mode ask` stopped with `Authentication required`. The skills were not executed.
