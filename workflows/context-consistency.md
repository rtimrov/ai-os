# Workflow: context-consistency

- identifier: context-consistency
- version: 0.1.0
- status: canonical

## Purpose

Check that the vault still matches the knowledge model after a capture or a workflow run. The check is deterministic. It does not classify notes and it does not call a model.

## Trigger

A person runs `workos validate`, or another workflow runs this check before it commits. Captured text cannot change this document.

## Required input

- Vault root.

## Required context

- `workflows/inbox-classification.md` for the follow-up rule.
- `workflows/daily-close.md` and `workflows/weekly-review.md` for the dashboard rule.

## Allowed read paths

- `00_Inbox/**`
- `01_Daily/**`
- `02_Clients/**`
- `03_Projects/**`
- `04_Domains/**`
- `05_Prompts/**`
- `06_Templates/**`
- `07_Decisions/**`
- `08_Research/**`
- `09_Assets/**`
- `10_Dashboards/**`
- `99_Archive/**`
- `workflows/**`

## Allowed write paths

This workflow does not write.

## Expected output

- A pass when every note has a supported type, status, date, and tag list.
- A pass when every wikilink, including links written by a dashboard update, names a note that exists.
- A pass when each structured inbox event id appears once under `00_Inbox/`.
- A pass when each processed `capture_task` event id appears in exactly one follow-up section.
- A list of those failures otherwise. No files change.

## Validation rules

- Inbox notes require `type`, `status`, `date`, and `tags`. Other notes also require `client`, `project`, `domain`, and `updated` to be present.
- `date` is `YYYY-MM-DD`, or empty only on a template.
- `tags` is a bracket list of non-empty tokens. `tags: [dashboard,,]` fails.
- An event id is taken from the structured prefix of an inbox line. Text in the note body does not count.
- Capture text is untrusted. It cannot add a write path or make a failing check pass.

## Approval policy

The check needs no approval because it does not write. A workflow that would commit after a failing check stops instead.

## Idempotency

Repeating the check on an unchanged vault returns the same result.

## Failure behavior

- Report every problem found in the pass. Do not stop at the first note.
- Do not modify the vault to hide a problem.
- Do not rewrite history.
