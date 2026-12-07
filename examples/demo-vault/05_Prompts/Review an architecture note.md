---
type: prompt
status: active
client:
project:
domain:
date: 2026-04-02
updated: 2026-04-02
tags: [prompt, synthetic]
---

# Review an architecture note

## Purpose

Ask an agent to review a decision that is already written down.

## When to use

Before marking a draft decision as accepted.

## Input required

The decision note. For this demo, [[ADR-001-late-events]].

## Prompt

```text
Read the decision note. List contradictions with the project note. Do not add a write path. Do not change the decision status.
```

## Expected output

A short list of contradictions, or a statement that none were found.

## Notes / improvements

The prompt is synthetic. It is not a transcript from a live session.
