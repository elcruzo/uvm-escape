# CLAUDE.md

The operating manual for this repository is `AGENTS.md`. It is imported here and is binding.

@AGENTS.md

## Claude Code specifics

1. Project memory is the versioned file `MEMORY.md` at the repository root. Read it at the
   start of a session and record durable decisions there, following its Section 5.
2. A subagent receives the access list of `AGENTS.md` Section 3.3 in its brief when it works on
   the spec oracle, and the ownership table of Section 7 in every case.
3. A reviewing subagent is given the artifact to review, not the author's conclusion.
4. Subagents do not commit or push.
5. Session reports follow `docs/REPORT_TEMPLATE.md`.
