# Contributing

This candidate is a single-user framework. Changes should stay smaller than the integration they serve.

## Tests

```bash
PYTHONPATH=src:adapters/telegram/src python3 -m unittest discover -s tests -v
python3 scripts/scan_secrets.py
PYTHONPATH=src python3 -m workos validate --vault examples/demo-vault
```

CI runs the same checks. It does not call a model and it does not need a bot token.

## Workflow edits

Change the procedure in `workflows/`. Keep `CLAUDE.md`, `AGENTS.md`, and `.cursor/skills/` as pointers. A test fails if those pointers drop the daily or weekly contract, and if a workflow or core module names a messenger or an agent product.

## Vault data

Do not add real client names, tokens, or private infrastructure. The demo is synthetic. Rebuild it with `python3 scripts/build_demo_vault.py` rather than editing one-off notes that the script will replace.

## Secrets

Do not commit `.env` files. The Telegram example file has empty values. The secret scan fails the build when it finds credential-shaped text.
