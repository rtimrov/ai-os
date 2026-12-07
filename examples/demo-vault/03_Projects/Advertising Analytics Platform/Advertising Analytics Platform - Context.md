---
type: project
status: active
client: Northwind Media
project: Advertising Analytics Platform
domain: Event Processing
date: 2026-04-02
updated: 2026-04-02
tags: [project, synthetic]
---

# Advertising Analytics Platform

## Goal

Give Northwind one daily picture of sponsored placements that finance and product can both defend.

## Current state

Intake accepts events. Hours close on a schedule. Events that arrive after the close wait in quarantine. See [[ADR-001-late-events]].

## Scope

- HTTP intake for impression and click events.
- An hourly close.
- A quarantine lane for late events.
- A daily note of what changed, linked from [[2026-04-02]].

## Non-goals

- Real-time bidding.
- A warehouse migration.
- Folding late events into an hour that finance has closed.

## Architecture notes

The intake writes an append-only log. The close job reads that log once. Quarantine is a second log, not an update in place.

## Open questions

- What is the replay budget for a quarantined event?

## Risks

Replaying a quarantined event into a closed hour would rewrite a published number.

## Next actions

- Write the quarantine retention rule. Tracked in [[2026-W14 Week Close]].

## Related clients

- [[Northwind Media - Context]]

## Related decisions

- [[ADR-001-late-events]]
