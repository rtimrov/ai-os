# Security

Work OS stores notes on disk. Treat the vault as private unless you have decided to publish it.

## Report a problem

Open an issue on the repository you cloned, or write to the maintainer who gave you this checkout. Do not include vault notes, tokens, or webhook URLs in the report.

## What this candidate enforces

- Messenger capture requires an allowlist. An empty allowlist rejects everyone.
- Notification ingress accepts a Bearer token. A token in the URL path is not accepted.
- Sync commits only allowlisted vault paths and does not rewrite history.
- Error text passes through a mask for common token shapes.
- `scripts/scan_secrets.py` is part of CI.

## What you still configure

- The bot token, the GitHub token, and the notify token stay in the environment.
- Run one polling process per bot token.
- Do not point the generic workflow trigger at an endpoint you do not control.
- Review agent permissions in the product you use. Instruction files are not a sandbox.

See [docs/security-model.md](docs/security-model.md).
