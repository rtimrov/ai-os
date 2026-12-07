"""Write the synthetic demonstration vault. Safe to run again."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "demo-vault"
TEMPLATES = ROOT / "src" / "workos" / "templates"

NOTES: dict[str, str] = {
    "02_Clients/Northwind Media/Northwind Media - Context.md": """---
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
""",
    "02_Clients/Helios Industrial/Helios Industrial - Context.md": """---
type: client
status: active
client: Helios Industrial
project: Enterprise AI Assistant
domain: Knowledge Workflows
date: 2026-04-02
updated: 2026-04-02
tags: [client, synthetic]
---

# Helios Industrial

## One-line summary

A fictional manufacturer that wants an assistant over its own maintenance manuals, with the manuals remaining the source of truth.

## Business context

Technicians ask the same questions of a document set that changes every quarter. The assistant must cite the manual it used.

## Technical context

Manuals stay in a document library. The assistant reads them. It does not become the place where decisions are stored.

## Current engagement

See [[Enterprise AI Assistant - Context]].

## Key people

- Jordan Hale, operations partner. Fictional.

## Open questions

- Which manuals are in the first citation set?

## Risks

An answer without a citation would be treated as a procedure. That is out of scope.

## Decisions

## Related notes

- [[Work Dashboard]]
""",
    "03_Projects/Advertising Analytics Platform/Advertising Analytics Platform - Context.md": """---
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
""",
    "03_Projects/Enterprise AI Assistant/Enterprise AI Assistant - Context.md": """---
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
""",
    "07_Decisions/ADR-001-late-events.md": """---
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
""",
    "04_Domains/Event Processing.md": """---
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
""",
    "08_Research/Late event windows.md": """---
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
""",
    "01_Daily/2026/04/2026-04-02.md": """---
type: daily
status: active
client:
project:
domain:
date: 2026-04-02
updated: 2026-04-02
tags: [daily, synthetic]
---

# 2026-04-02

## Focus

Make the Advertising Analytics Platform safe for a number that finance has already published.

## Meetings / Calls

None recorded in this synthetic day.

## Notes

A capture said that events older than 30 minutes were being dropped. The decision is to keep them instead. See [[ADR-001-late-events]] and [[Northwind Media - Context]].

Helios still needs the first citation set named. See [[Enterprise AI Assistant - Context]].

## Decisions

- [[ADR-001-late-events]]

## Follow-ups

- Write the quarantine retention rule.
- id:demo-task-01 Name the first ten Helios manuals.

## Links created today

- [[Advertising Analytics Platform - Context]]
- [[Late event windows]]
- [[2026-W14 Week Close]]
""",
    "01_Daily/2026/04/2026-W14 Week Close.md": """---
type: weekly
status: active
client:
project:
domain:
date: 2026-04-02
updated: 2026-04-02
tags: [weekly, synthetic]
---

# 2026-W14 Week Close

## Wins

The late-event decision is recorded in [[ADR-001-late-events]]. The daily note [[2026-04-02]] is the activity record for that decision.

## Client and project movement

- [[Northwind Media - Context]]: the platform now has an explicit quarantine lane.
- [[Helios Industrial - Context]]: the assistant is constrained to cited answers. No citation set is chosen yet.

## Open follow-ups

- Write the quarantine retention rule on [[Advertising Analytics Platform - Context]].
- Name the first ten manuals on [[Enterprise AI Assistant - Context]].

## Carried to next week

Both follow-ups. Neither is implied to be done.

## Notes

This week close was produced from the synthetic inbox and the daily note. It does not claim a live agent ran it.
""",
    "00_Inbox/inbox-2026-04-02.md": """---
type: inbox
date: 2026-04-02
status: active
tags: [inbox, synthetic]
---

# Inbox — 2026-04-02

- **2026-04-02T15:04:00Z** `capture_note` id:demo-note-01 channel:cli Northwind Media: events older than 30 minutes disappear from the Advertising Analytics Platform. [processed]
- **2026-04-02T15:11:00Z** `capture_task` id:demo-task-01 channel:cli Helios Industrial: name the first ten manuals for the Enterprise AI Assistant. [processed]
- **2026-04-02T16:00:00Z** `request_daily_close` id:demo-close-01 channel:cli [processed]
""",
    "10_Dashboards/Work Dashboard.md": """---
type: dashboard
status: active
client:
project:
domain:
date: 2026-04-02
updated: 2026-04-02
tags: [dashboard, synthetic]
---

# Work Dashboard

## Active projects

- [[Advertising Analytics Platform - Context]] for [[Northwind Media - Context]]
- [[Enterprise AI Assistant - Context]] for [[Helios Industrial - Context]]

## Open follow-ups

- Quarantine retention. See [[2026-W14 Week Close]].
- Helios citation set. See [[Enterprise AI Assistant - Context]].

## Recent decisions

- [[ADR-001-late-events]]

## Domain

- [[Event Processing]]
- [[Late event windows]]
""",
    "05_Prompts/Review an architecture note.md": """---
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
""",
}


def build(target: Path = DEMO) -> None:
    if target.exists():
        shutil.rmtree(target)
    for relative in (
        "00_Inbox",
        "01_Daily/2026/04",
        "02_Clients/Northwind Media",
        "02_Clients/Helios Industrial",
        "03_Projects/Advertising Analytics Platform",
        "03_Projects/Enterprise AI Assistant",
        "04_Domains",
        "05_Prompts",
        "06_Templates",
        "07_Decisions",
        "08_Research",
        "09_Assets",
        "10_Dashboards",
        "99_Archive",
    ):
        (target / relative).mkdir(parents=True, exist_ok=True)
    for template in sorted(TEMPLATES.glob("*.md")):
        shutil.copyfile(template, target / "06_Templates" / template.name)
    for relative, body in NOTES.items():
        path = target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    (target / "09_Assets" / ".gitkeep").write_text("", encoding="utf-8")
    (target / "99_Archive" / ".gitkeep").write_text("", encoding="utf-8")


def main() -> int:
    build()
    print(f"status: built\nvault: {DEMO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
