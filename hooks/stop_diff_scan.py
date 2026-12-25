#!/usr/bin/env python3
"""Deterministic Stop hook that runs diff-scan.sh once when a turn ends with uncommitted git changes.

Supports both Antigravity (`hooks.json` camelCase protojson) and Claude Code (`hooks/hooks.json` snake_case).
Checks `continuationActive` / `stop_hook_active` so it never loops more than once per user turn.
"""

import json
import os
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIFF_SCAN = os.path.join(REPO_ROOT, "skills", "no-fake-success", "scripts", "diff-scan.sh")


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        print("{}")
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print("{}")
        return 0

    is_claude = "hook_event_name" in payload or "stop_hook_active" in payload
    if is_claude:
        if payload.get("stop_hook_active"):
            print("{}")
            return 0
    else:
        if payload.get("continuationActive"):
            print("{}")
            return 0
        reason = payload.get("terminationReason", "NO_TOOL_CALL")
        if reason and reason != "NO_TOOL_CALL":
            print("{}")
            return 0

    cwd = payload.get("cwd") or "."
    if not os.path.isdir(cwd):
        print("{}")
        return 0

    inside = subprocess.run(
        ["git", "-C", cwd, "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
    )
    if inside.returncode != 0:
        print("{}")
        return 0

    # Check if working tree or index has changes
    dirty_wt = subprocess.run(["git", "-C", cwd, "diff", "--quiet"]).returncode != 0
    dirty_idx = subprocess.run(["git", "-C", cwd, "diff", "--cached", "--quiet"]).returncode != 0
    if not dirty_wt and not dirty_idx:
        print("{}")
        return 0

    res = subprocess.run([DIFF_SCAN, "--repo", cwd], capture_output=True, text=True)
    if res.returncode == 0:
        print("{}")
        return 0

    report = (res.stdout + "\n" + res.stderr).strip()[-1200:]
    msg = (
        "no-fake-success Stop gate flagged suspicious patterns in your current git diff:\n"
        f"{report}\n"
        "Fix the swallowed error, mock fallback, or weakened test, or annotate a genuine exception "
        "inline with 'diff-scan: ok (<reason>)' before finishing."
    )
    if is_claude:
        print(json.dumps({"decision": "block", "reason": msg}))
    else:
        print(json.dumps({"decision": "continue", "reason": msg}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
