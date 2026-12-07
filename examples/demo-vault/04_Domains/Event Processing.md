---
type: domain
status: active
client:
project:
domain: Event Processing
date: 2026-04-02
updated: 2026-04-02
tags: [domain, synthetic]
---

# Event Processing

## Question

How should a daily business number treat an event that arrives after the hour it belongs to?

## Position

Close the hour. Keep the late event. Do not rewrite the close. The worked example is [[ADR-001-late-events]] for [[Northwind Media - Context]].
