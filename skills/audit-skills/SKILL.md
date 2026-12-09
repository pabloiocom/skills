---
name: audit-skills
description: Audits Agent Skills (SKILL.md) across workspace and global directories for always-on context bloat, overlapping or conflicting triggers, generic fluff, broken file or CLI references, and PII/secret leaks. Outputs a KEEP, TIGHTEN, MERGE, or DELETE report with token savings before touching any file. Trigger when asked to audit or clean up skills.
---

# Audit Skills

Installed skills silently degrade agent performance over time. Bloated frontmatter descriptions burn context tokens on every turn, overlapping triggers fight each other, stale skills reference deleted scripts, and generic prompt advice pads the prompt without changing model behavior.

This skill runs a disciplined, read-only audit across any skills directory structure and outputs an evidence-backed **KEEP / TIGHTEN / MERGE / DELETE** report.

## 1. Discover All Skill Roots

Scan the requested folder (or standard agent skill locations when doing a full machine/workspace audit):

```bash
# Find every SKILL.md across workspace and common global skill directories
find . ~/.claude/skills ~/.codex/skills ~/.gemini/config/skills ~/.cursor/skills \
  -maxdepth 4 -name "SKILL.md" 2>/dev/null | sort -u
```

Also inspect root instruction files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`) so you catch skills that duplicate rules already loaded on every turn.

## 2. Measure the Always-On Context Tax

Every installed skill's YAML frontmatter (`name` + `description`) is injected into the agent's prompt on **every turn**, even when unused. Run the bundled scanner (`python3 scripts/token-budget.py --strict <skills-dir>`) or measure both always-on frontmatter cost and on-demand body cost directly:

```bash
python3 - <<'PY'
import glob, os, re

paths = sorted(set(
    glob.glob("skills/*/SKILL.md")
    + glob.glob(".claude/skills/*/SKILL.md")
    + glob.glob(os.path.expanduser("~/.claude/skills/*/SKILL.md"))
    + glob.glob(os.path.expanduser("~/.codex/skills/*/SKILL.md"))
    + glob.glob(os.path.expanduser("~/.gemini/config/skills/*/SKILL.md"))
))

total_fm_chars = 0
print(f"{'SKILL':28s} | {'FM_TOK':>6s} | {'BODY_TOK':>8s} | PATH")
print("-" * 80)
for p in paths:
    text = open(p, "r", errors="ignore").read()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    fm, body = (m.group(1), m.group(2)) if m else ("", text)
    fm_tok = max(1, len(fm) // 4)
    body_tok = max(1, len(body) // 4)
    total_fm_chars += len(fm)
    name = os.path.basename(os.path.dirname(p))
    print(f"{name:28s} | {fm_tok:6d} | {body_tok:8d} | {p}")
print("-" * 80)
print(f"Estimated always-on frontmatter overhead: ~{total_fm_chars // 4} tokens across {len(paths)} skills")
PY
```

Flag any skill whose:
- Frontmatter description exceeds **~120 tokens** (bloats every turn).
- Full body exceeds **~1,500 tokens** without modular reference files (burns context when loaded).

## 3. Run Five Diagnostic Checks Per Skill

Read each `SKILL.md` and evaluate it against five concrete tests:

### A. Does It Earn Its Tokens? (Non-Obviousness Test)
- **Pass:** Contains unguessable domain procedures, concrete commands, exact schemas, failure catalogs, or counter-default rules that noticeably change what a frontier model does.
- **Fail:** Generic platitudes the model already follows by default (*"write clean, maintainable code"*, *"add helpful comments"*, *"think step by step"*).

### B. Trigger Overlap & Instruction Contradictions
- Compare frontmatter descriptions pairwise: would two skills fire on the same user request?
- Compare rules against `AGENTS.md` / `CLAUDE.md` and sibling skills: look for direct clashes (for example, one skill telling the agent to *"proceed immediately without asking"* while another requires confirmation, or two formatting skills enforcing conflicting conventions).

### C. Dead References & Broken Commands
- Verify every local script, template, or relative file path mentioned in `SKILL.md` actually exists on disk.
- Check whether CLI tools required by the skill are installed (`command -v <tool>`). Flag stale references to deleted files, deprecated flags, or moved directories.

### D. Safety, Privacy, & Provenance Hygiene
- Flag hardcoded local user paths, personal emails, internal IPs, or secret patterns.
- Flag destructive commands (`rm -rf`, `DROP TABLE`, `git push --force`, publishing commands) that lack an explicit confirmation gate.
- Distinguish original skills from synced vendor skills or adapted third-party skills so the user never accidentally republishes someone else's work.

### E. Duplication With Root Rules
- If a skill merely restates instructions already in `AGENTS.md` or `CLAUDE.md`, flag it as redundant. Keep durable global policies in one place, and make skills either standalone procedures or thin pointers.

## 4. Deliver the Audit Report

Present one compact decision table before making any changes:

| Skill | Location | Always-On / Body Tokens | Verdict | Specific Reason & Action |
|---|---|---|---|---|
| `<name>` | `<path>` | `~45 / ~420` | **KEEP** | Non-obvious procedure, verified commands, zero overlap |
| `<name>` | `<path>` | `~190 / ~2,100` | **TIGHTEN** | Frontmatter burns 190 tokens/turn; trim description to 2 sentences |
| `<name>` | `<path>` | `~60 / ~300` | **MERGE** | Overlaps with `<other-skill>` on trigger `<X>`; combine |
| `<name>` | `<path>` | `~80 / ~500` | **DELETE** | Generic advice already default in frontier models; references missing script `<Y>` |

Include at the bottom:
- **Total always-on token budget:** current vs. projected after cleanup.
- **Top 3 highest-impact fixes** (contradictions, broken paths, or biggest context hogs).

## Safety Gate

**Audit first, modify second.** Never delete, move, or overwrite any skill file until the user explicitly approves the verdict list.
