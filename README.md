# pabloio Agent Stack & Skills

Operational `SKILL.md` workflows, a drop-in [`AGENTS.md`](AGENTS.md) router, deterministic `Stop` and `PreToolUse` lifecycle hooks, one blind read-only `verifier` subagent, and runnable verification scripts for coding agents (Claude Code, Codex, Antigravity, and Cursor).

Built to catch the daily failure modes of agentic work: vague prompts, half-finished workarounds, silent fake successes, self-grading confirmation bias, context compaction amnesia, over-patched spaghetti, public-repo history leaks, AI prose slop, and unverified UI layouts.

Built by [pabloio](https://pabloio.com).

## Architecture: Four Primitives, Zero Roleplay Bloat

Prompts alone cannot enforce adversarial gates when an agent is tired or near context limits, and persona subagents (`planner`, `writer`, `coder`) fragment context without improving accuracy. This repository separates enforcement across four layers:

1. **On-Demand Skills (`skills/*/SKILL.md`):** Portable `agentskills.io` workflows (`~94-118` always-on frontmatter tokens each, paired with Codex `agents/openai.yaml` UI metadata and strict trigger/skip boundaries).
2. **Deterministic Scanners (`scripts/`):** Zero-dependency `Bash` + stdlib `Python 3` tools (`diff-scan.sh`, `audit-repo.sh`, `slop-check.sh`, `token-budget.py`) turning prose rules into exit codes.
3. **Lifecycle Hooks (`hooks.json`, `hooks/hooks.json`):** Automatic `Stop` gate running `diff-scan.sh` once when a turn ends with dirty git edits, and `PreToolUse` gate blocking `gh repo create --public` / `gh repo edit --visibility public` if `audit-repo.sh` fails.
4. **One Blind Read-Only Subagent (`agents/verifier.md`):** Inspects `git diff`, real test execution, and `1280x800` / `390x844` renders in an isolated context window with zero exposure to builder rationalizations.

```mermaid
flowchart LR
    A["1. Frame<br/>deepen-task"] --> B["2. Build<br/>boil-the-ocean<br/>ambition-bar<br/>stop-patching<br/>design-taste<br/>clear-over-clever"]
    B --> C["3. Verify<br/>no-fake-success<br/>Stop hook: diff-scan.sh<br/>Blind verifier agent"]
    C --> D["4. Ship<br/>pre-publish-audit<br/>PreToolUse hook: audit-repo.sh"]
    D --> E["5. Maintain<br/>compact-safe-handoff<br/>audit-skills"]
```

## Install

### Option A: Install portable skills (`npx skills` or direct copy)

Using the [skills](https://skills.sh) CLI:

```bash
npx skills add pabloiocom/skills
```

Or install a single skill:

```bash
npx skills add pabloiocom/skills --skill deepen-task
```

Or copy any `skills/<name>/` folder directly into your agent's discovery root:

- **Antigravity:** `.agents/skills/<skill-name>/SKILL.md` (workspace) or `~/.gemini/config/skills/<skill-name>/SKILL.md` (global)
- **Codex:** `.agents/skills/<skill-name>/SKILL.md` (workspace) or `~/.codex/skills/<skill-name>/SKILL.md` (global; includes `agents/openai.yaml` UI metadata)
- **Claude Code:** `.claude/skills/<skill-name>/SKILL.md` (workspace) or `~/.claude/skills/<skill-name>/SKILL.md` (global)
- **Cursor:** `.cursor/skills/<skill-name>/SKILL.md` (workspace) or `~/.cursor/skills/<skill-name>/SKILL.md` (global)

### Option B: Install as a full plugin (Skills + Hooks + Blind `verifier` Agent)

- **Antigravity:** clone or copy this repo into `~/.gemini/config/plugins/pabloio-skills/` (reads [`plugin.json`](plugin.json), [`hooks.json`](hooks.json), [`agents/verifier.md`](agents/verifier.md), and `skills/`).
- **Claude Code:** load locally with `claude --plugin-dir /path/to/skills` or install via [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) (loads `skills/`, [`.claude-plugin/agents/verifier.md`](.claude-plugin/agents/verifier.md), and [`hooks/hooks.json`](hooks/hooks.json)).

### Option C: Drop-in `AGENTS.md` router

Copy [`AGENTS.md`](AGENTS.md) into your repository root and replace **Checks in This Repo** with your build and test commands. Add a `CLAUDE.md` containing `@AGENTS.md` for Claude Code.

## Skills (10)

### Frame & Maintain Context

| Skill | Solves | Script | File |
|---|---|---|---|
| **`deepen-task`** | Under-specified prompts. Answers 4 expert questions from primary sources and rewrites the brief deeper without inflating scope. | | [`skills/deepen-task/SKILL.md`](skills/deepen-task/SKILL.md) |
| **`boil-the-ocean`** | Half-measures and deferred plans. Ships the complete, verified fix end-to-end with clear boundaries against `deepen-task` and `ambition-bar`. | | [`skills/boil-the-ocean/SKILL.md`](skills/boil-the-ocean/SKILL.md) |
| **`ambition-bar`** | Merely compliant output on flagship work. Sets a top-practitioner bar, transmits standards to subagents, and enforces a 5-question second-iteration pass. | | [`skills/ambition-bar/SKILL.md`](skills/ambition-bar/SKILL.md) |
| **`compact-safe-handoff`** | Context rot ("compaction tax"). Preserves rejected approaches, `file:line` invariants, and exact verification state before `/compact`. | | [`skills/compact-safe-handoff/SKILL.md`](skills/compact-safe-handoff/SKILL.md) |
| **`audit-skills`** | Bloated or conflicting skill folders. Audits per-runtime token tax (deduplicating symlinks and scanning plugins), trigger collisions, and dead paths. | [`token-budget.py`](skills/audit-skills/scripts/token-budget.py) | [`skills/audit-skills/SKILL.md`](skills/audit-skills/SKILL.md) |

### Engineering Reliability & Shipping

| Skill | Solves | Script | File |
|---|---|---|---|
| **`no-fake-success`** | Silent fake success (`S1-S6`: swallowed catches, mock fallbacks, weakened tests, `unknown` coerced to `0`). Pairs `diff-scan.sh` with cold `verifier` review. | [`diff-scan.sh`](skills/no-fake-success/scripts/diff-scan.sh) | [`skills/no-fake-success/SKILL.md`](skills/no-fake-success/SKILL.md) |
| **`stop-patching`** | Iterative patch spaghetti. Defines the 3-strike rewrite trigger, freezes behavior in tests first, deletes the tangled subtree, and rewrites cleanly. | | [`skills/stop-patching/SKILL.md`](skills/stop-patching/SKILL.md) |
| **`pre-publish-audit`** | Public leaks and bad licenses. Scans `HEAD` and binary/text git history blobs across 5 gates (secrets, PII/authors, XSS/injection sinks, license + `SECURITY.md`, fresh clone). | [`audit-repo.sh`](skills/pre-publish-audit/scripts/audit-repo.sh) | [`skills/pre-publish-audit/SKILL.md`](skills/pre-publish-audit/SKILL.md) |

### Writing & Design Craft

| Skill | Solves | Script | File |
|---|---|---|---|
| **`clear-over-clever`** | AI prose tics (`"not X, it's Y"`, em-dash pivots, buzzwords, throat-clearing). Mechanical ban table, rewrite rules, and grep scanner. | [`slop-check.sh`](skills/clear-over-clever/scripts/slop-check.sh) | [`skills/clear-over-clever/SKILL.md`](skills/clear-over-clever/SKILL.md) |
| **`design-taste`** | Generic AI UI and unverified layouts. 5 pre-design questions, numbered `F1-F12` failure catalog, and mandatory `1280x800` + `390x844` render inspection. | | [`skills/design-taste/SKILL.md`](skills/design-taste/SKILL.md) |

## Repo Layout

```text
AGENTS.md                                      drop-in workflow router
SECURITY.md                                    vulnerability reporting policy
plugin.json                                    Antigravity plugin manifest
.claude-plugin/plugin.json                     Claude Code plugin manifest
agents/verifier.md                             blind read-only verifier subagent (Antigravity)
.claude-plugin/agents/verifier.md              blind read-only verifier subagent (Claude Code)
hooks.json + hooks/                            Stop (diff-scan) and PreToolUse (pre-publish) hooks
skills/<name>/SKILL.md                         10 portable skills (+ agents/openai.yaml)
skills/no-fake-success/scripts/diff-scan.sh    staged + working git diff fake-success scanner
skills/clear-over-clever/scripts/slop-check.sh prose slop scanner
skills/pre-publish-audit/scripts/audit-repo.sh working-tree + binary git-history leak/sink scanner
skills/audit-skills/scripts/token-budget.py    per-runtime, symlink-aware token & ref auditor
scripts/validate-skills.sh                     schema, manifest, prose, and self-audit validator
tests/test_scripts.py                          stdlib unittest suite for scripts and hooks
evals/                                         trigger-collision matrix and seeded trap fixtures
```

## Validating & Running Evals Locally

Every skill, manifest, hook, and eval runs with zero third-party dependencies (`Bash` + stdlib `Python 3`):

```bash
./scripts/validate-skills.sh
python3 -m unittest discover -s tests -v
python3 evals/run_evals.py
```

## Used in Practice

This stack was used to audit, rename, build, verify, and ship **[PasteSlip](https://github.com/pabloiocom/pasteslip)** ([pasteslip.com](https://pasteslip.com)), a native AppKit clipboard history manager for macOS.

## License

MIT. See [`LICENSE`](LICENSE) and [`SECURITY.md`](SECURITY.md).
