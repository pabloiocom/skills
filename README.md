# pabloio Agent Stack & Skills

Operational `SKILL.md` workflows, a drop-in [`AGENTS.md`](AGENTS.md) loop, and runnable verification scripts for coding agents (Claude Code, Codex, Antigravity, and Cursor).

Built to catch the daily failure modes of agentic work: vague prompts, half-finished workarounds, silent fake successes, context compaction amnesia, over-patched spaghetti, public-repo leaks, AI prose slop, and generic UI design.

Built by [pabloio](https://pabloio.com).

## The Workflow

```mermaid
flowchart LR
    A["1. Frame<br/>deepen-task"] --> B["2. Build<br/>boil-the-ocean<br/>ambition-bar<br/>stop-patching<br/>design-taste<br/>clear-over-clever"]
    B --> C["3. Verify<br/>no-fake-success<br/>diff-scan.sh"]
    C --> D["4. Ship<br/>pre-publish-audit<br/>audit-repo.sh"]
    D --> E["5. Maintain<br/>compact-safe-handoff<br/>audit-skills"]
```

[`AGENTS.md`](AGENTS.md) routes each task to only the phases it needs. Read-only questions skip the loop. Bug fixes run `boil-the-ocean` and `no-fake-success`, switching to `stop-patching` after three failed patches. Public releases run `pre-publish-audit`. Long sessions close with `compact-safe-handoff`.

## Install

### 1. Install the skills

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

### 2. Copy the workflow file

The skills work standalone, and [`AGENTS.md`](AGENTS.md) wires them into a single loop. Copy [`AGENTS.md`](AGENTS.md) into the root of your repository and replace the **Checks in This Repo** section with your project's build and test commands.

- **Codex, Cursor, Antigravity:** read `AGENTS.md` from the repo root automatically.
- **Claude Code:** add a `CLAUDE.md` at the repo root containing `@AGENTS.md`.

## Skills (10)

### Frame & Maintain Context

| Skill | Solves | Script | File |
|---|---|---|---|
| **`deepen-task`** | Under-specified prompts. Answers 4 expert questions (hidden constraints, rawest primary material, exact tools, external proof) and rewrites the prompt deeper without inflating scope. | | [`skills/deepen-task/SKILL.md`](skills/deepen-task/SKILL.md) |
| **`boil-the-ocean`** | Half-measures and deferred plans. Ships the complete, verified fix end-to-end with clear scope and irreversible-action safety gates. | | [`skills/boil-the-ocean/SKILL.md`](skills/boil-the-ocean/SKILL.md) |
| **`ambition-bar`** | Merely compliant, generic outputs on flagship work. Sets a world-class quality bar, challenges weak assumptions, transmits the standard to subagents, and enforces a 5-question pre-delivery second-iteration pass. | | [`skills/ambition-bar/SKILL.md`](skills/ambition-bar/SKILL.md) |
| **`compact-safe-handoff`** | Context rot ("compaction tax"). Preserves rejected approaches, non-obvious invariants, exact `file:line` anchors, and verification state before `/compact` or session exit. | | [`skills/compact-safe-handoff/SKILL.md`](skills/compact-safe-handoff/SKILL.md) |
| **`audit-skills`** | Bloated or conflicting skill folders. Audits installed `SKILL.md` files for always-on token tax, overlapping triggers, fluff, broken paths/CLIs, and PII, outputting a KEEP/TIGHTEN/MERGE/DELETE table. | [`token-budget.py`](skills/audit-skills/scripts/token-budget.py) | [`skills/audit-skills/SKILL.md`](skills/audit-skills/SKILL.md) |

### Engineering Reliability & Shipping

| Skill | Solves | Script | File |
|---|---|---|---|
| **`no-fake-success`** | "Silent fake success" (swallowed catches, hardcoded mock fallbacks, weakened tests, `unknown` coerced to `0`). Enforces diff scans and adversarial proof checks. | [`diff-scan.sh`](skills/no-fake-success/scripts/diff-scan.sh) | [`skills/no-fake-success/SKILL.md`](skills/no-fake-success/SKILL.md) |
| **`stop-patching`** | Iterative AI-patch spaghetti. Defines the 3-strike rewrite threshold, freezes behavior in tests first, deletes the tangled subtree, and rewrites cleanly with smaller diffs. | | [`skills/stop-patching/SKILL.md`](skills/stop-patching/SKILL.md) |
| **`pre-publish-audit`** | Accidental public leaks and bad licenses. Runs 5 gates (secrets, PII/git authors, XSS/injection sinks, license vs. monetization, fresh-clone proof) before publishing. | [`audit-repo.sh`](skills/pre-publish-audit/scripts/audit-repo.sh) | [`skills/pre-publish-audit/SKILL.md`](skills/pre-publish-audit/SKILL.md) |

### Writing & Design Craft

| Skill | Solves | Script | File |
|---|---|---|---|
| **`clear-over-clever`** | AI prose tics (`"not X, it's Y"`, em-dash pivots, buzzwords, throat-clearing). Mechanical ban list, rewrite rules, and grep check for READMEs, docs, and landing pages. | [`slop-check.sh`](skills/clear-over-clever/scripts/slop-check.sh) | [`skills/clear-over-clever/SKILL.md`](skills/clear-over-clever/SKILL.md) |
| **`design-taste`** | Generic AI UI and unverified layouts. 5 pre-design questions, numbered `F1-F12` failure catalog, and mandatory desktop + mobile render inspection without imposing a house style. | | [`skills/design-taste/SKILL.md`](skills/design-taste/SKILL.md) |

## Repo Layout

```text
AGENTS.md                                      drop-in workflow template
skills/<name>/SKILL.md                         10 standalone skills
skills/no-fake-success/scripts/diff-scan.sh    git diff fake-success scanner
skills/clear-over-clever/scripts/slop-check.sh prose slop scanner
skills/pre-publish-audit/scripts/audit-repo.sh pre-publish leak and sink scanner
skills/audit-skills/scripts/token-budget.py    always-on token budget and ref checker
scripts/validate-skills.sh                     frontmatter, README index, and leak validator
tests/test_scripts.py                          stdlib unittest suite for all scripts
```

## Validating Locally

Every skill and script is validated in CI with zero third-party dependencies (Bash + Python 3):

```bash
./scripts/validate-skills.sh
python3 -m unittest discover -s tests -v
```

## Used in Practice

This stack was used to audit, rename, build, verify, and ship **[PasteSlip](https://github.com/pabloiocom/pasteslip)** ([pasteslip.com](https://pasteslip.com)), a native AppKit clipboard history manager for macOS.

## License

MIT. See [`LICENSE`](LICENSE).
