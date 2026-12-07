# Limitations

- This candidate is published from the commit the owner approved for https://github.com/rtimrov/ai-os. A GitHub Release and a public tag are separate decisions.
- No model is bundled. Classification quality depends on the person or the agent that follows the workflow.
- Claude Code, Cursor, and Codex have instruction paths. On 2026-12-05 none of them completed a live workflow: Claude Code stopped at login, Cursor agent stopped at authentication, and the Codex CLI was absent. Unattended parity is not claimed.
- Telegram polling is not part of CI. CI does not have a bot token. Mapping, authorization, idempotency, and the notify server are tested without the provider. This re-check found no test credential in the shell and did not use the private deployment.
- Git tests use local repositories. A clone through GitHub is not part of CI.
- `workos sync` retries once and can rebase a non-conflicting local commit. It is not a multi-writer database. Two writers that edit the same line still conflict, on purpose.
- The vault validator checks directories, supported frontmatter values, wikilink targets, duplicate event ids, and whether each processed task id appears in exactly one follow-up section. It does not judge whether a classification was correct.
- `00_Inbox/.capture.lock` is a local lock. `init` writes a `.gitignore` for it. The first commit records that file only with `--initial`.
- Note bodies are expected to be English. The tools do not translate.
- One Telegram process may poll a given bot token. A second process will conflict at the provider.
- WorkForge is not required and is not imported.
