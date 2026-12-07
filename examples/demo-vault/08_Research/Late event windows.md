---
type: research
status: active
client: Northwind Media
project: Advertising Analytics Platform
domain: Event Processing
date: 2026-04-02
updated: 2026-04-02
tags: [research, synthetic]
---

# Late event windows

## Question

How long can a quarantined event stay useful?

## Initial hypothesis

A window of seven days covers the late publishers Northwind described. A longer window adds cost without a decision attached.

## Findings

The platform note [[Advertising Analytics Platform - Context]] already refuses to edit a closed hour. The window is a retention choice, not a reason to reopen the hour.

## Counterarguments

A campaign that reports a week late would fall outside a seven-day window.

## Risks / unknowns

The fictional contract in this demo does not specify a late-publisher allowance.

## Practical implications

Pick the window in the project note. Do not encode it in the intake service first.

## Sources

- [[ADR-001-late-events]]

## Next steps

- Confirm the window with Avery Quinn. Fictional.
