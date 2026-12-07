---
type: project
status: active
client: Helios Industrial
project: Enterprise AI Assistant
domain: Knowledge Workflows
date: 2026-04-02
updated: 2026-04-02
tags: [project, synthetic]
---

# Enterprise AI Assistant

## Goal

Answer technician questions with a citation back to the Helios maintenance manual that supports the answer.

## Current state

The first citation set is not chosen yet. The vault for this demo records the constraint, not a model evaluation.

## Scope

- Read manuals from the document library.
- Return an answer only when a citation is attached.
- Keep decisions in notes, not in the assistant transcript.

## Non-goals

- Replacing the manual library.
- Hidden memory that the technician cannot open.
- Writing procedures back into the manuals.

## Architecture notes

The assistant is a reader. [[Helios Industrial - Context]] stays the client record. This note stays the project record.

## Open questions

- Which manuals are in the first citation set?

## Risks

An uncited answer would be followed as if it were a manual.

## Next actions

- Name the first ten manuals. The action is open in [[2026-W14 Week Close]].

## Related clients

- [[Helios Industrial - Context]]

## Related decisions
