# ADR-002: Capture is channel-neutral

## Status

Accepted for the v0.1.0 candidate.

## Decision

Inbox files are named `inbox-YYYY-MM-DD.md`. A messenger may store a channel token on the line. Workflows do not branch on that token. The local command and the Telegram adapter both call the same event constructor.

## Consequences

A new messenger implements authentication and command mapping. It does not add a note type. Retries use the event id.
