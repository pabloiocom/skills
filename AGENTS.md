# AGENTS.md: Solo Builder Agent Workflow

Drop-in operational workflow for coding agents (Claude Code, Codex, Antigravity, Cursor). Copy this file to your repository root and replace **Checks in This Repo** with your project's build and test commands. For Claude Code, add a `CLAUDE.md` containing `@AGENTS.md`.

Install the matching skills (or load this repo as a plugin for the blind `verifier` subagent and deterministic `Stop` / `PreToolUse` hooks):

```bash
npx skills add pabloiocom/skills
```

## Task Routing

Load only the skills that fit the task. Skip heavy phases on trivial or read-only requests.

| Task type | Skills to run |
|---|---|
| Read-only question or investigation | None |
| Ambiguous or high-stakes request | `deepen-task` first, then pause for confirmation |
| Bug fix or feature | `boil-the-ocean` -> `no-fake-success` (switch to `stop-patching` after 2-3 failed patches) |
| Flagship, creative, or high-ambition build | `ambition-bar` -> `no-fake-success` |
| UI, landing page, or visual component | `design-taste` -> `no-fake-success` |
| README, docs, or user-facing copy | `clear-over-clever` |
| Making a repo public or shipping commit #1 | `pre-publish-audit` |
| Before `/compact`, session exit, or handoff | `compact-safe-handoff` |
| Periodic skill cleanup | `audit-skills` |

## Operating Loop

1. **Frame (`deepen-task`).** On under-specified prompts, answer the four expert questions from primary sources and rewrite the brief deeper without expanding scope. Pause for approval before executing.
2. **Build (`boil-the-ocean`, `ambition-bar`, `stop-patching`, `design-taste`, `clear-over-clever`).**
   - Search existing code and primary specs before writing code.
   - If two or more patch-decay signals appear, stop patching and run `stop-patching`.
   - For visual interfaces, answer the five pre-design questions and inspect live renders at `1280x800` and `390x844`.
   - Run `clear-over-clever` (`slop-check.sh`) on human-facing prose.
3. **Verify (`no-fake-success` + blind `verifier`).**
   - Run the project's build and test commands *after the final edit* and report raw exit codes and output.
   - Run `<no-fake-success-dir>/scripts/diff-scan.sh` against your diff (resolving `<no-fake-success-dir>` from the installed skill path, such as `.agents/skills/no-fake-success`).
   - Never weaken a test to make broken code pass. Never coerce `unknown` or failed lookups to `0`.
   - On multi-turn or high-risk diffs, delegate a cold read-only review to the `verifier` subagent passing only the user goal, `git diff HEAD`, and test commands.
4. **Ship (`pre-publish-audit`).** Before making any repository public or deploying a public site, run `<pre-publish-audit-dir>/scripts/audit-repo.sh --strict` across working tree and full git history, and verify a clean-clone build.
5. **Maintain (`compact-safe-handoff`, `audit-skills`).** Emit a `<40`-line handoff preserving rejected approaches and `file:line` invariants before `/compact`, and audit installed skills per runtime when prompts grow heavy.

## Safety and Scope Gates

- **Two-way doors: act.** Execute local edits, builds, tests, refactors, and reversible checks directly.
- **Irreversible external actions: ask first.** Confirm with the user before spending money, publishing publicly, pushing to a public remote, changing DNS/domains, modifying auth/access rules, or deleting production data.
- **Stay in scope.** Do not invent unrequested features, refactor untouched modules, or write standalone report `.md` files nobody asked for.

## Checks in This Repo

Replace these commands with your project's own checks after copying `AGENTS.md`:

```bash
./scripts/validate-skills.sh
python3 -m unittest discover -s tests -v
python3 evals/run_evals.py
```
