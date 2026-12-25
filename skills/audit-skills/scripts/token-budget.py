#!/usr/bin/env python3
"""Measure always-on frontmatter and body token budgets for SKILL.md files.

Features:
- Deduplicates symlinked skill directories via os.path.realpath()
- Groups machine-wide audits per agent runtime (Claude Code, Codex, Antigravity, Cursor)
  instead of pooling separate applications into one fake context budget
- Honors Codex `agents/openai.yaml` `allow_implicit_invocation: false` (0 always-on tokens)
- Verifies local `scripts/...` references inside each SKILL.md

Usage:
  token-budget.py [--strict] [--json] [path ...]
"""

import argparse
import glob
import json
import os
import re
import sys

FM_LIMIT = 120
BODY_LIMIT = 1500


def parse_frontmatter(text: str):
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.S)
    if not match:
        return "", text
    return match.group(1), match.group(2)


def is_codex_explicit_only(skill_path: str) -> bool:
    yaml_path = os.path.join(os.path.dirname(skill_path), "agents", "openai.yaml")
    if not os.path.isfile(yaml_path):
        return False
    try:
        content = open(yaml_path, "r", encoding="utf-8", errors="ignore").read()
    except OSError:
        return False
    return bool(re.search(r"^\s*allow_implicit_invocation:\s*false\s*$", content, re.M))


def discover_explicit_paths(paths):
    found = []
    seen_real = set()
    for raw in paths:
        p = os.path.expanduser(raw)
        candidates = []
        if os.path.isfile(p) and os.path.basename(p) == "SKILL.md":
            candidates.append(p)
        elif os.path.isdir(p):
            for root, _, files in os.walk(p):
                if "SKILL.md" in files:
                    candidates.append(os.path.join(root, "SKILL.md"))
        else:
            print(f"ERROR: Path not found: {raw}", file=sys.stderr)
            sys.exit(2)
        for c in sorted(candidates):
            real = os.path.realpath(c)
            if real not in seen_real:
                seen_real.add(real)
                found.append(c)
    return found


def discover_by_runtime():
    home = os.path.expanduser("~")
    runtime_globs = {
        "claude-code": [
            ".claude/skills/*/SKILL.md",
            ".agents/skills/*/SKILL.md",
            os.path.join(home, ".claude/skills/*/SKILL.md"),
            os.path.join(home, ".claude/skills/synced/*/SKILL.md"),
            os.path.join(home, ".agents/skills/*/SKILL.md"),
            os.path.join(home, ".claude/plugins/store/**/skills/*/SKILL.md"),
            os.path.join(home, ".claude/plugins/synced/**/skills/*/SKILL.md"),
        ],
        "codex": [
            ".codex/skills/*/SKILL.md",
            ".agents/skills/*/SKILL.md",
            os.path.join(home, ".codex/skills/*/SKILL.md"),
            os.path.join(home, ".agents/skills/*/SKILL.md"),
        ],
        "antigravity": [
            ".agents/skills/*/SKILL.md",
            "_agents/skills/*/SKILL.md",
            os.path.join(home, ".gemini/config/skills/*/SKILL.md"),
            os.path.join(home, ".gemini/config/plugins/*/skills/*/SKILL.md"),
        ],
        "cursor": [
            ".cursor/skills/*/SKILL.md",
            ".agents/skills/*/SKILL.md",
            os.path.join(home, ".cursor/skills/*/SKILL.md"),
            os.path.join(home, ".agents/skills/*/SKILL.md"),
        ],
    }
    by_runtime = {}
    for runtime, patterns in runtime_globs.items():
        seen_real = set()
        items = []
        for pat in patterns:
            for hit in sorted(glob.glob(pat, recursive=True)):
                if not os.path.isfile(hit):
                    continue
                real = os.path.realpath(hit)
                if real not in seen_real:
                    seen_real.add(real)
                    items.append(hit)
        if items:
            by_runtime[runtime] = items
    return by_runtime


def check_script_refs(skill_path: str, body: str):
    skill_dir = os.path.dirname(skill_path)
    missing = []
    # Match `scripts/foo.sh` or `<skill-dir>/scripts/foo.sh` while ignoring other prefixes like `repo/scripts/foo.sh`
    pattern = r"(?:<skill-dir>/|(?<![A-Za-z0-9_./-]))(scripts/[A-Za-z0-9._/-]+)"
    for ref in sorted(set(re.findall(pattern, body))):
        ref_clean = ref.rstrip(".,;:)`'\"")
        # Skip template placeholders like `scripts/<tool>`
        if "<" in ref_clean or ">" in ref_clean:
            continue
        candidate = os.path.join(skill_dir, ref_clean)
        if not os.path.exists(candidate):
            missing.append(ref_clean)
    return missing


def inspect_skill(path: str, runtime: str = "generic"):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    fm, body = parse_frontmatter(text)
    raw_fm_tok = max(1, len(fm) // 4)
    body_tok = max(1, len(body) // 4)
    explicit_only = is_codex_explicit_only(path) if runtime == "codex" else False
    always_on_tok = 0 if explicit_only else raw_fm_tok

    flags = []
    if raw_fm_tok > FM_LIMIT:
        flags.append("FM_OVER")
    if body_tok > BODY_LIMIT:
        flags.append("BODY_OVER")
    missing_refs = check_script_refs(path, body)
    if missing_refs:
        flags.append("MISSING_REF")

    status = ",".join(flags) if flags else ("EXPLICIT_ONLY" if explicit_only else "OK")
    return {
        "name": os.path.basename(os.path.dirname(path)),
        "path": path,
        "realpath": os.path.realpath(path),
        "fm_tokens": raw_fm_tok,
        "always_on_tokens": always_on_tok,
        "body_tokens": body_tok,
        "explicit_only": explicit_only,
        "flags": flags,
        "status": status,
        "missing_refs": missing_refs,
    }


def print_table(records, label=None):
    if label:
        print(f"\n=== Runtime: {label} ({len(records)} unique skills) ===")
    print(f"{'SKILL':28s} | {'FM_TOK':>6s} | {'BODY_TOK':>8s} | {'STATUS':18s} | PATH")
    print("-" * 100)
    always_on_sum = 0
    flagged = 0
    for r in records:
        always_on_sum += r["always_on_tokens"]
        if r["flags"]:
            flagged += 1
        print(
            f"{r['name']:28s} | {r['always_on_tokens']:6d} | {r['body_tokens']:8d} | "
            f"{r['status']:18s} | {r['path']}"
        )
        for m in r["missing_refs"]:
            print(f"  -> missing local reference: {m}")
    print("-" * 100)
    print(f"Estimated always-on frontmatter overhead: ~{always_on_sum} tokens across {len(records)} unique skills")
    return always_on_sum, flagged


def main():
    parser = argparse.ArgumentParser(description="Audit SKILL.md token budgets and local script references.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any skill exceeds token limits or has missing script refs.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON summary.")
    parser.add_argument("paths", nargs="*", help="Skill files or directories to scan (omit for per-runtime machine audit).")
    args = parser.parse_args()

    if args.paths:
        paths = discover_explicit_paths(args.paths)
        if not paths:
            if args.json:
                print(json.dumps({"skills": [], "always_on_tokens": 0, "flagged": 0}))
            else:
                print("No SKILL.md files found.")
            return 0
        records = [inspect_skill(p, runtime="generic") for p in paths]
        if args.json:
            flagged = sum(1 for r in records if r["flags"])
            print(json.dumps({
                "skills": records,
                "always_on_tokens": sum(r["always_on_tokens"] for r in records),
                "flagged": flagged,
            }, indent=2))
        else:
            _, flagged = print_table(records)
        if args.strict and flagged > 0:
            print(f"FAIL: {flagged} skill(s) flagged.", file=sys.stderr)
            return 1
        return 0

    by_runtime = discover_by_runtime()
    if not by_runtime:
        if args.json:
            print(json.dumps({"runtimes": {}, "flagged_unique": 0}))
        else:
            print("No SKILL.md files found across standard agent directories.")
        return 0

    runtime_reports = {}
    flagged_realpaths = set()
    for runtime, paths in by_runtime.items():
        records = [inspect_skill(p, runtime=runtime) for p in paths]
        for r in records:
            if r["flags"]:
                flagged_realpaths.add(r["realpath"])
        runtime_reports[runtime] = records
        if not args.json:
            print_table(records, label=runtime)

    if args.json:
        print(json.dumps({
            "runtimes": {
                rt: {
                    "always_on_tokens": sum(r["always_on_tokens"] for r in recs),
                    "skill_count": len(recs),
                    "skills": recs,
                }
                for rt, recs in runtime_reports.items()
            },
            "flagged_unique": len(flagged_realpaths),
        }, indent=2))

    if args.strict and flagged_realpaths:
        print(f"FAIL: {len(flagged_realpaths)} unique skill(s) flagged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
