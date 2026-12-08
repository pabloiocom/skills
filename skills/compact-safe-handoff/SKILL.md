---
name: compact-safe-handoff
description: Eliminates context rot ("compaction tax") across long coding-agent sessions by producing a structured, high-signal handoff preserving rejected approaches, non-obvious invariants, exact file-and-line anchors, and live verification commands. Trigger before running /compact, before ending a multi-hour session, when handing off work to a new agent or subagent, or when an agent starts re-introducing patterns you already rejected.
---

# Compact-Safe Handoff

Long agent sessions degrade after context compaction because summaries preserve *what files changed* while discarding *why alternatives were rejected*. The next turn or session then "cleans up" working code by re-introducing the exact bug you spent an hour avoiding.

## What Always Gets Lost (and Must Be Saved)

Standard summaries capture recent edits. They drop four load-bearing facts:

1. **Rejected approaches and dead ends:** What you tried or evaluated and *why* it failed (so the next session never repeats it).
2. **Non-obvious invariants:** Fragile ordering rules, OS/API quirks, concurrency assumptions, or intentional omissions that look like bugs if you do not know the reason.
3. **Exact verification state:** Which commands actually ran and passed *after the last edit*, and which checks have not run yet.
4. **Explicit open decisions:** Anything blocked on user approval, credentials, or external state.

## Handoff Template

Before `/compact`, session exit, or subagent delegation, produce this exact block (keep it under 40 lines; link paths and line numbers instead of pasting file contents):

```markdown
## Session Handoff — <task / branch>

### Goal & Current State
- Goal: <one sentence>
- Done: <verified items with exact file paths>
- Remaining: <ordered next steps, starting with the immediate next action>

### Non-Obvious Invariants (DO NOT BREAK)
- `<path>:<line>` — <why this code must stay this way>

### Rejected Approaches (DO NOT RETRY)
- `<approach>` — failed because `<concrete error, constraint, or measurement>`

### Verification Status
- Verified after last edit: `<exact command>` → `<exact result>`
- Not yet verified: `<what still needs to run and why>`

### Open Gates / External State
- <user decisions pending, background jobs, uncommitted files, branch/remote state>
```

## Making Invariants Permanent

If an invariant would still surprise an engineer six months from now, do not leave it only in chat history:

1. **Put a 2-line "why" comment directly on the code.** Example: explain *why* `NSTableView.Style.inset` needs 20pt padding or *why* a query avoids a join. Never describe *what* the code does; record *what breaks if you remove or simplify it*.
2. **Lock the invariant with a regression test.** A failing test beats any prompt instruction after compaction.
3. **Record repository-level constraints in `AGENTS.md` / `CLAUDE.md`** only when they apply across multiple tasks, never as a dumping ground for one-off session notes.

## Anti-Patterns

- **Vague status prose:** Writing "almost done, just polish left" instead of naming the exact failing test or unbuilt file.
- **Pasting full file contents or logs:** Bloats the compacted context and pushes out real decisions. Cite `file:line` and 1-line error messages.
- **Omitting environment state:** Failing to mention running local servers, active git branch, uncommitted edits, or which CLI account is currently logged in.
