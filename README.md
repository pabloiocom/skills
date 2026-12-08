# pabloio Agent Skills

Operational `SKILL.md` workflows for coding and AI agents (Claude Code, Codex, Antigravity, and Cursor).

Built to eliminate the daily failure modes of agentic work: vague prompts, half-finished workarounds, silent fake successes, context compaction amnesia, over-patched spaghetti, public-repo leaks, AI prose slop, and generic UI design.

Built by [pabloio](https://pabloio.com).

## Install

Using the [skills](https://skills.sh) CLI:

```bash
npx skills add pabloiocom/skills
```

Or install a single skill:

```bash
npx skills add pabloiocom/skills --skill deepen-task
```

Or copy any `skills/<name>/` folder directly into your agent's skills directory:

- **Claude Code:** `.claude/skills/<skill-name>/SKILL.md` (or `~/.claude/skills/`)
- **Codex:** `.codex/skills/<skill-name>/SKILL.md`
- **Antigravity:** `~/.gemini/antigravity/skills/<skill-name>/SKILL.md`
- **Cursor:** `.cursor/skills/<skill-name>/SKILL.md`

## Skills (9)

### Planning & Execution

| Skill | Solves | File |
|---|---|---|
| **`deepen-task`** | Under-specified prompts. Answers 4 expert questions (what a pro checks, rawest source material, exact tools, external proof) and rewrites the prompt deeper without inflating scope. | [`skills/deepen-task/SKILL.md`](skills/deepen-task/SKILL.md) |
| **`boil-the-ocean`** | Half-measures and deferred plans. Ships the complete, verified fix end-to-end with clear scope and irreversible-action safety gates. | [`skills/boil-the-ocean/SKILL.md`](skills/boil-the-ocean/SKILL.md) |
| **`compact-safe-handoff`** | Context rot ("compaction tax"). Preserves rejected approaches, non-obvious invariants, exact `file:line` anchors, and verification state before `/compact` or session exit. | [`skills/compact-safe-handoff/SKILL.md`](skills/compact-safe-handoff/SKILL.md) |

### Engineering Reliability & Shipping

| Skill | Solves | File |
|---|---|---|
| **`no-fake-success`** | "Silent fake success" (swallowed catches, hardcoded mock fallbacks, weakened tests, `unknown` coerced to `0`). Includes automated diff-scan commands and adversarial proof checks. | [`skills/no-fake-success/SKILL.md`](skills/no-fake-success/SKILL.md) |
| **`stop-patching`** | Iterative AI-patch spaghetti. Defines the 3-strike rewrite threshold, freezes behavior in tests first, deletes the tangled subtree, and rewrites cleanly with smaller diffs. | [`skills/stop-patching/SKILL.md`](skills/stop-patching/SKILL.md) |
| **`pre-publish-audit`** | Accidental public leaks and bad licenses. Runs 5 executable gates (secrets, PII/git authors, XSS/injection sinks, license vs. monetization, fresh-clone proof) before publishing. | [`skills/pre-publish-audit/SKILL.md`](skills/pre-publish-audit/SKILL.md) |
| **`audit-skills`** | Bloated or conflicting skill folders. Audits installed `SKILL.md` files for always-on token tax, overlapping triggers, fluff, broken paths/CLIs, and PII, outputting a KEEP/TIGHTEN/MERGE/DELETE table. | [`skills/audit-skills/SKILL.md`](skills/audit-skills/SKILL.md) |

### Writing & Design Craft

| Skill | Solves | File |
|---|---|---|
| **`clear-over-clever`** | AI prose tics (`"not X, it's Y"`, em-dash pivots, buzzwords, throat-clearing). Mechanical ban list, rewrite rules, and grep check for READMEs, docs, and landing pages. | [`skills/clear-over-clever/SKILL.md`](skills/clear-over-clever/SKILL.md) |
| **`design-taste`** | Generic AI UI and unverified layouts. 5 pre-design questions, numbered `F1–F12` failure catalog, and mandatory desktop + mobile render inspection without imposing a house style. | [`skills/design-taste/SKILL.md`](skills/design-taste/SKILL.md) |

## Validating Locally

Every skill is validated in CI for frontmatter structure, README indexing, and zero personal/secret leaks:

```bash
./scripts/validate-skills.sh
```

## Used in Practice

These skills were used to audit, rename, build, verify, and ship **[PasteSlip](https://github.com/pabloiocom/pasteslip)** ([pasteslip.com](https://pasteslip.com)), a native AppKit clipboard history manager for macOS.

## License

MIT. See [`LICENSE`](LICENSE).
