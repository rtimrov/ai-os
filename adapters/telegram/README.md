# Telegram adapter

Reference messenger for the capture contract. The knowledge core does not import this package.

Plain text is stored as `capture_note`. Commands:

| Command | Operation |
| --- | --- |
| `/note` | note |
| `/idea` | idea |
| `/task` | task |
| `/prompt` | prompt |
| `/done` | done |
| `/q` | question |
| `/close day` | daily-close request |
| `/close week` | weekly-close request |

`/close` writes the request and, only when `WORKOS_TRIGGER_WEBHOOK_URL` is set, posts `{"workflow_id":"daily-close"}` or `weekly-review`. The URL is yours. This adapter does not embed a particular agent.

## Run

```bash
python3 -m venv .venv
.venv/bin/pip install -r adapters/telegram/requirements.txt
set -a && source adapters/telegram/.env && set +a
PYTHONPATH=src:adapters/telegram/src .venv/bin/python -m workos_telegram
```

Copy `.env.example` to `.env` first. Leave `WORK_OS_GIT_SYNC` unset until the vault is a git repository you mean to commit.

One process may poll a given bot token.

## Notify

`POST /notify` with `Authorization: Bearer <token>` and `{"text":"..."}`. `GET /health` is open. `POST /notify/<token>` is not a supported authentication method.

## Container

From the repository root:

```bash
docker build -f adapters/telegram/Dockerfile -t workos-telegram .
```

The image clones `GITHUB_REPO` only when `GITHUB_TOKEN` is set and the vault has no `.git` directory. The token is passed through Git askpass and is not written into `origin`.

## Tests

Provider polling is not required. Mapping, authorization, idempotency, and the notify server are covered from `tests/test_adapter.py`.
