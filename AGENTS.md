# AGENTS.md: Solo Builder Agent Workflow

Drop-in operational workflow for coding agents (Claude Code, Codex, Antigravity, Cursor). Copy this file to your repository root and replace the **Checks in this repo** section with your project's build and test commands. For Claude Code, add a `CLAUDE.md` containing `@AGENTS.md`.

Install the matching skills once:

```bash
npx skills add pabloiocom/skills
```

## Task Routing

Pick only the phases that fit the request. Skip heavy steps on trivial edits.

| Task type | Skills to run |
|---|---|
| Read-only question or investigation | None |
| Ambiguous or high-stakes request | `deepen-task` first, then pause for confirmation |
| Bug fix or feature | `boil-the-ocean` -> `no-fake-success` (switch to `stop-patching` after 3 failed patches) |
| Flagship, creative, or high-ambition build | `ambition-bar` -> `no-fake-success` |
| UI, landing page, or visual component | `design-taste` -> `no-fake-success` |
| README, docs, or user-facing copy | `clear-over-clever` |
| Making a repo public or shipping commit #1 | `pre-publish-audit` |
| Before `/compact`, session exit, or handoff | `compact-safe-handoff` |
| Periodic skill cleanup | `audit-skills` |

## The Loop

1. **Frame (`deepen-task`).** When a prompt is under-specified, answer the four expert questions from primary sources and rewrite the brief deeper without expanding scope. Pause for approval before executing.
2. **Build (`boil-the-ocean`, `ambition-bar`, `stop-patching`, `design-taste`, `clear-over-clever`).**
   - Search existing code and docs before writing new code. Ship the complete, tested fix rather than a partial patch or deferred plan.
   - On opt-in flagship work, run `ambition-bar` to benchmark against top craft, challenge weak assumptions, transmit the bar to subagents, and execute a pre-delivery refinement pass.
   - If two or more patch-decay signals appear (3 failed attempts, multiplying state flags, fixing A breaks B), stop patching, lock behavior in tests, delete the tangled subtree, and rewrite cleanly.
   - For UI work, answer the five pre-design questions first and inspect the live render at desktop (`1280x800`) and mobile (`390x844`) viewports before reporting done.
   - Run `clear-over-clever` on any prose a human will read (READMEs, docs, PR bodies, release notes).
3. **Verify (`no-fake-success`).**
   - Run the repo's build and test commands *after the final edit*.
   - Run `skills/no-fake-success/scripts/diff-scan.sh` (or the equivalent grep checks) on the diff to catch swallowed errors, silent mock fallbacks, and weakened test assertions.
   - Never weaken a test to make broken code pass. Never coerce `unknown` or failed lookups to `0`.
   - Report raw command output and exit status instead of summarizing as "looks good."
4. **Ship (`pre-publish-audit`).** Before making a repository public, pushing commit #1, or deploying a public site, run all five gates (secrets, PII/git authors, vulnerability sinks, license vs. monetization, fresh-clone build).
5. **Maintain (`compact-safe-handoff`, `audit-skills`).**
   - Before `/compact`, ending a long session, or handing off to another agent, emit the structured handoff preserving rejected approaches, non-obvious invariants (`file:line`), and exact verification state.
   - Periodically run `audit-skills` to keep always-on frontmatter token overhead low and remove conflicting or stale skills.

## Safety and Scope Gates

- **Two-way doors: act.** Local edits, builds, tests, refactors, and reversible checks do not need permission at every step.
- **Irreversible external actions: ask first.** Always confirm with the user before spending money, publishing publicly, pushing to a public remote, changing DNS/domains, modifying auth/access rules, or deleting production data.
- **Stay in scope.** Do not invent unrequested features, refactor untouched modules, or write standalone report `.md` files nobody asked for.

## Checks in This Repo

Replace these commands with your project's own checks after copying `AGENTS.md`:

```bash
./scripts/validate-skills.sh
python3 -m unittest discover -s tests -v
```
