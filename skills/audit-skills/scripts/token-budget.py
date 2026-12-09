#!/usr/bin/env python3
"""Measure always-on frontmatter and body token budgets for SKILL.md files.

Usage:
  token-budget.py [--strict] [path ...]
"""

import argparse
import glob
import os
import re
import sys

FM_LIMIT = 120
BODY_LIMIT = 1500


def discover_skills(paths):
    found = []
    if not paths:
        candidates = (
            glob.glob("skills/*/SKILL.md")
            + glob.glob(".claude/skills/*/SKILL.md")
            + glob.glob(os.path.expanduser("~/.claude/skills/*/SKILL.md"))
            + glob.glob(os.path.expanduser("~/.codex/skills/*/SKILL.md"))
            + glob.glob(os.path.expanduser("~/.gemini/config/skills/*/SKILL.md"))
        )
        found.extend(candidates)
    else:
        for raw in paths:
            p = os.path.expanduser(raw)
            if os.path.isfile(p) and os.path.basename(p) == "SKILL.md":
                found.append(p)
            elif os.path.isdir(p):
                for root, _, files in os.walk(p):
                    if "SKILL.md" in files:
                        found.append(os.path.join(root, "SKILL.md"))
            else:
                print(f"ERROR: Path not found: {raw}", file=sys.stderr)
                sys.exit(2)
    return sorted(set(found))


def check_script_refs(skill_path, body):
    skill_dir = os.path.dirname(skill_path)
    missing = []
    for ref in sorted(set(re.findall(r"(?<![A-Za-z0-9_/-])scripts/[A-Za-z0-9._/-]+", body))):
        ref_clean = ref.rstrip(".,;:)`'\"")
        candidate = os.path.join(skill_dir, ref_clean)
        if not os.path.exists(candidate):
            missing.append(ref_clean)
    return missing


def main():
    parser = argparse.ArgumentParser(description="Audit SKILL.md token budgets and local script references.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any skill exceeds token limits or has missing script refs.")
    parser.add_argument("paths", nargs="*", help="Skill files or directories to scan.")
    args = parser.parse_args()

    skill_paths = discover_skills(args.paths)
    if not skill_paths:
        print("No SKILL.md files found.")
        return 0

    total_fm_chars = 0
    flagged = 0

    print(f"{'SKILL':26s} | {'FM_TOK':>6s} | {'BODY_TOK':>8s} | {'STATUS':18s} | PATH")
    print("-" * 96)
    for path in skill_paths:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        match = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
        fm, body = (match.group(1), match.group(2)) if match else ("", text)
        fm_tok = max(1, len(fm) // 4)
        body_tok = max(1, len(body) // 4)
        total_fm_chars += len(fm)

        flags = []
        if fm_tok > FM_LIMIT:
            flags.append("FM_OVER")
        if body_tok > BODY_LIMIT:
            flags.append("BODY_OVER")
        missing_refs = check_script_refs(path, body)
        if missing_refs:
            flags.append("MISSING_REF")

        status = ",".join(flags) if flags else "OK"
        if flags:
            flagged += 1

        name = os.path.basename(os.path.dirname(path))
        print(f"{name:26s} | {fm_tok:6d} | {body_tok:8d} | {status:18s} | {path}")
        for m in missing_refs:
            print(f"  -> missing local reference: {m}")

    print("-" * 96)
    print(f"Estimated always-on frontmatter overhead: ~{total_fm_chars // 4} tokens across {len(skill_paths)} skills")

    if args.strict and flagged > 0:
        print(f"FAIL: {flagged} skill(s) flagged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
