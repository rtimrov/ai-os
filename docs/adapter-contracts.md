# Adapter contracts

## Communication

An adapter:

1. Authenticates the source.
2. Resolves an authorized actor. An empty allowlist authorizes nobody.
3. Maps a provider command onto one canonical operation.
4. Calls `make_event` and `append_event`.
5. Returns created, duplicate, invalid, or unauthorized.
6. Sends notifications and reports health only when that adapter has those channels.

Provider fields stay in the adapter. The inbox filename does not contain the provider name. Commit subjects contain the operation and the event id, not the captured sentence.

The local command and the Telegram service both call `make_event`. Tests cover that a repeated delivery id is one line.

## Workflow

A workflow file is the business procedure. An agent adapter may add only:

- where the file lives
- how to invoke the local command
- which execution modes that product actually has
- a pointer back to the workflow

If a step exists only in an agent file, it is a bug.

## Agent

| File | Product |
| --- | --- |
| `CLAUDE.md` | Claude Code |
| `.cursor/rules/`, `.cursor/skills/` | Cursor |
| `AGENTS.md` | Codex |

All three name the same workflow paths.

## Persistence

Callers that commit use `commit_paths` with the paths they intend to record. The Telegram capture commits the inbox file for that delivery and leaves every other staged path in the index, including when the commit fails. Templates stay outside the default allowlist. The first vault commit is the `sync --initial` exception, and only before HEAD exists.

Push goes through `push_with_retry`. A later call still pushes when the worktree is clean and a local commit was not published. Callers do not pass history-rewrite flags because the function does not accept them.

Event ids are unique inside one vault's `00_Inbox/` tree. The adapter reads an id from the structured prefix of a line. A copy of that id in the note body belongs to the body.

## Trigger

`post_workflow_trigger` accepts an `http` or `https` URL and a workflow id. It does not choose the agent that receives the call.
