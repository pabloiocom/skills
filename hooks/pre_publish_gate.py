#!/usr/bin/env python3
"""Deterministic PreToolUse gate blocking public repo creation/exposure if audit-repo.sh fails.

Supports both Antigravity (`hooks.json` camelCase protojson) and Claude Code (`hooks/hooks.json` snake_case) stdin/stdout contracts.
"""

import json
import os
import re
import subprocess
import sys

PUBLIC_PUBLISH_RE = re.compile(
    r"\bgh\s+repo\s+(?:create\b[^\n;|&]*--public\b|edit\b[^\n;|&]*--visibility(?:=|\s+)public\b)"
)

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AUDIT_SCRIPT = os.path.join(REPO_ROOT, "skills", "pre-publish-audit", "scripts", "audit-repo.sh")


def emit_allow(is_claude: bool):
    if is_claude:
        print("{}")
    else:
        print(json.dumps({"decision": "allow"}))


def emit_deny(is_claude: bool, reason: str):
    if is_claude:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }))
    else:
        print(json.dumps({"decision": "deny", "reason": reason}))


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

    is_claude = "hook_event_name" in payload or "tool_input" in payload
    if is_claude:
        cmd = (payload.get("tool_input") or {}).get("command", "") or ""
    else:
        args = ((payload.get("toolCall") or {}).get("args") or {})
        cmd = args.get("CommandLine", "") or ""

    if not PUBLIC_PUBLISH_RE.search(cmd):
        emit_allow(is_claude)
        return 0

    cwd = payload.get("cwd") or "."
    if not os.path.isdir(cwd):
        emit_allow(is_claude)
        return 0

    res = subprocess.run(
        [AUDIT_SCRIPT, "--repo", cwd],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        summary = (res.stdout + "\n" + res.stderr).strip()[-1200:]
        emit_deny(
            is_claude,
            f"Blocked by pre-publish-audit hook before making repository public:\n{summary}",
        )
        return 0

    # Clean audit: still ask human confirmation before irreversible public exposure
    if is_claude:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": "pre-publish-audit passed. Confirm public repository exposure.",
            }
        }))
    else:
        print(json.dumps({
            "decision": "ask",
            "reason": "pre-publish-audit passed. Confirm making repository public.",
        }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
