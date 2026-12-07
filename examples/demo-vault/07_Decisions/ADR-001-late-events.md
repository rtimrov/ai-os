---
type: decision
status: accepted
client: Northwind Media
project: Advertising Analytics Platform
domain: Event Processing
date: 2026-04-02
updated: 2026-04-02
tags: [decision, synthetic]
---

# ADR-001: Keep late events in a quarantine lane

## Context

Northwind closes each hour and publishes the count. Events can arrive after that close. Folding them into the closed hour changes a number finance has already used.

## Decision

Late events go to a quarantine lane. They do not change a closed hour. A later, explicit replay can promote them into an open hour.

## Alternatives considered

- Update the closed hour in place. Rejected because the published count would move.
- Drop late events. Rejected because the placement still happened.

## Consequences

The daily picture has two numbers: the closed hour, and the quarantine depth. Product and finance read both. See [[Advertising Analytics Platform - Context]].

## Risks

Quarantine can grow if nobody replays it. The open follow-up is a retention rule.

## Follow-up actions

- Write the retention rule. Owner: the platform note [[Advertising Analytics Platform - Context]].
