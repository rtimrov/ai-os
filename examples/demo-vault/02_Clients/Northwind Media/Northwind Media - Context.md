---
type: client
status: active
client: Northwind Media
project: Advertising Analytics Platform
domain: Event Processing
date: 2026-04-02
updated: 2026-04-02
tags: [client, synthetic]
---

# Northwind Media

## One-line summary

A fictional publisher that sells sponsored placements and needs a trustworthy daily picture of which placements were seen.

## Business context

Northwind sells campaigns to advertisers. Finance closes the month from the same event stream the product team uses.

## Technical context

Impression and click events arrive through a public HTTP intake. Late events are quarantined instead of being folded into a closed hour.

## Current engagement

The Advertising Analytics Platform is the only active project. See [[Advertising Analytics Platform - Context]].

## Key people

- Avery Quinn, product partner. Fictional.
- Mina Patel, finance partner. Fictional.

## Open questions

- How long should a quarantined event stay replayable?

## Risks

A late event that lands inside a closed hour would change a number finance has already published.

## Decisions

- [[ADR-001-late-events]]

## Related notes

- [[Late event windows]]
- [[2026-04-02]]
