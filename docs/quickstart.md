# Quickstart

Install the package, then use the `workos` command. That command does not depend on the current directory, including after you enter the vault.

```bash
python3 -m pip install /path/to/ai-os
workos init --vault ~/work-os-vault
workos capture \
  --vault ~/work-os-vault \
  --operation task \
  --text "Name the first ten manuals." \
  --event-id task-1001 \
  --channel cli
workos validate --vault ~/work-os-vault
cd ~/work-os-vault
git init -b main
git remote add origin <url-or-local-path>
workos sync --vault . --message "initial vault" --initial --push
```

From a source checkout, `python3 -m pip install .` is the same first step. `PYTHONPATH=src python3 -m workos` works only while the current directory is irrelevant to finding `src`. After `cd` into the vault, use the installed `workos` command.

`init` creates the numbered directories, a `.gitkeep` in each so a later clone still has them, copies the packaged templates into `06_Templates/`, and writes an empty work dashboard. The directory must be empty.

The first `sync --initial --push` records `06_Templates/` and those `.gitkeep` files. If that push fails, run the same command again after the remote is reachable. The retry publishes the commit already created and does not add a second one. It still refuses changes under `06_Templates/`.

A later `workos sync` also refuses `06_Templates/`. If `sync --push` creates a commit and the push fails, run the same command again. A clean worktree still pushes that commit. The extra attempt is bounded. A conflict stops the run. The command does not force-push.

After the push, `git clone` the remote. `workos validate` on the clone passes, and `workos capture` appends a new inbox line there.

Operations: `note`, `idea`, `task`, `prompt`, `question`, `done`, `daily-close`, `weekly-close`.

`daily-close` records a request. It does not run the workflow.

Set the editor template folder to `06_Templates` and daily notes to `01_Daily/YYYY/MM/YYYY-MM-DD.md`.

## Demo

```bash
python3 scripts/build_demo_vault.py
workos validate --vault examples/demo-vault
```

## Next

Follow `workflows/daily-close.md` in the agent you already use. `workflows/context-consistency.md` is the check those workflows are measured against. Adapter-specific pages:

- [Telegram](../adapters/telegram/README.md)
- [Claude Code](claude-code.md)
- [Cursor](cursor.md)
- [Codex](codex.md)
