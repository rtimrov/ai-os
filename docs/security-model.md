# Security model

Work OS is a single-user, self-hosted vault. The threats below are the ones the candidate actually addresses.

| Threat | Control in this candidate |
| --- | --- |
| Private material shipped by mistake | The candidate is a separate tree. The demo is synthetic. `scripts/scan_secrets.py` fails on credential shapes and on one known private repository path. |
| Secret in a git error or a log | `mask_secrets` redacts common token shapes. The clone helper uses Git askpass so the token is not placed in the remote URL. |
| Unwanted messenger capture | Empty allowlist rejects every user. `/help` and capture require a listed id. |
| Unwanted workflow run | A close command writes a request. It starts a network trigger only when `WORKOS_TRIGGER_WEBHOOK_URL` is set. |
| Prompt injection in a capture | Workflow files say captured text is untrusted and cannot add paths. The sync allowlist refuses paths outside the vault areas, including templates. |
| Notification endpoint guessed from a URL | `POST /notify/<token>` returns 404. The token is a Bearer header, compared in constant time. |
| History rewritten after a bad push | `push_with_retry` has no history-rewrite flag. A conflict aborts and leaves the remote in place. |
| Public and private vaults syncing themselves | Nothing in this candidate pulls another vault. Upgrade is a manual copy. |

Agent instructions are not treated as an enforcement boundary. The enforcement that exists is the allowlist, the allowlist of messenger users, and the secret scan.

CI runs `pip-audit` against `adapters/telegram/requirements.txt`. The core package has no runtime dependencies. Out of scope for v0.1.0: multi-user authorization and a signed supply-chain attestation.
