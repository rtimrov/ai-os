# ADR-001: Markdown and Git are the record

## Status

Accepted for the v0.1.0 candidate.

## Decision

Notes, decisions, and inbox lines are Markdown files. Git is the history. The core does not add a database.

## Consequences

The vault opens in an editor with no adapter installed. Search and sync are the tools the operator already has. Concurrent writers must tolerate a rebase or a conflict.
