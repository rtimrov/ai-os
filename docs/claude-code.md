# Claude Code

1. Open a vault created with `workos init`, or open this repository.
2. Start Claude Code in that directory so it loads `CLAUDE.md`.
3. Ask for a daily close. The instruction file tells the session to follow `workflows/daily-close.md`.

Interactive use is the supported mode. This repository does not ship a scheduler for Claude Code.

Permissions stay with the product's own permission mode. The vault allowlist in `workos sync` is the repository-side check. A prompt is not a security boundary.

On 2026-12-05 the CLI was 2.1.110. A read-only `claude -p` prompt in a temporary copy of the workflows stopped with `Not logged in · Please run /login`. No workflow was executed. See the capability matrix.
