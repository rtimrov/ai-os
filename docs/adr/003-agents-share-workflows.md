# ADR-003: Agents share workflow files

## Status

Accepted for the v0.1.0 candidate.

## Decision

`workflows/*.md` is the procedure. Claude Code, Cursor, and Codex get instruction files that point at those procedures. Execution schedule is not part of the workflow file.

## Consequences

The three instruction paths can drift only by pointing at the wrong file. A test checks that they still name the daily and weekly contracts. Unattended behavior is configured per product and is not promised to match.
