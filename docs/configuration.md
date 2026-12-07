# Configuration

The capture core reads arguments, not a hidden project file. The Telegram process reads environment variables.

## Local command

| Argument | Required | Meaning |
| --- | --- | --- |
| `--vault` | yes | Vault root. Never implied from the working directory. |
| `--operation` | yes, for capture | Canonical operation or its short name. |
| `--text` | for content operations | Stored after whitespace is collapsed. Maximum 16384 characters. |
| `--event-id` | no | 8–80 letters, digits, `_`, or `-`. Generated when omitted. |
| `--channel` | no | Short lowercase token stored on the line. |
| `--received-at` | no | ISO-8601 timestamp with a timezone. |
| `--push` | no, for sync | Push after a commit. Off unless set. |

## Telegram process

Copy `adapters/telegram/.env.example`.

| Variable | Required | Meaning |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | yes | Provider token. Do not log the request URL. |
| `TELEGRAM_ALLOWED_USER_IDS` | yes, to capture | Comma-separated user ids. An empty list rejects every capture. |
| `WORK_OS_VAULT` | yes | Vault root inside the process. |
| `WORK_OS_GIT_SYNC` | no | `1` commits the inbox file after a new capture. Default is off. |
| `GITHUB_REPO` | no | `owner/name` when the process must clone. No default. |
| `GITHUB_TOKEN` | no | Used by Git askpass. It is not written into the remote URL. |
| `GIT_USER_NAME` / `GIT_USER_EMAIL` | no | Commit identity. Defaults to `work-os` / `work-os@example.com`. |
| `NOTIFY_WEBHOOK_TOKEN` | no | Bearer token for `POST /notify`. Path tokens are rejected. |
| `PORT` | no | Notify port. Default `8080`. |
| `WORKOS_TRIGGER_WEBHOOK_URL` | no | Called after a new daily or weekly close request. |
| `WORKOS_TRIGGER_WEBHOOK_TOKEN` | no | Sent as a Bearer token to that URL. |

`/start` tells the sender their user id so the allowlist can be filled. Capture stays closed until the id is listed.

## Trigger payload

```json
{"workflow_id": "daily-close"}
```

The URL is an executor you choose. The core does not embed an agent product in that call.
