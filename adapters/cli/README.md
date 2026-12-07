# Local command

The local command is the second capture implementation. It lives in `src/workos/cli.py` so the core tests can run it without a messenger library.

```bash
PYTHONPATH=src python3 -m workos capture --vault /path/to/vault --operation note --text "..."
```

It writes the same inbox line as the Telegram service. It does not classify, and it does not call a workflow trigger.
