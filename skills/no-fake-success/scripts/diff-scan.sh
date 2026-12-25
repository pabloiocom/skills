#!/usr/bin/env bash
# Scan a git diff for silent fake-success patterns:
#   1. Empty or swallowed catch/except blocks (single-line and multi-line) and `|| true`
#   2. Hardcoded mock/fallback/placeholder/todo values in non-test code
#   3. Skipped tests or deleted assertions in test files
#
# Legitimate exceptions must carry an explicit inline reason on the same line:
#   diff-scan: ok (<reason>)
#
# Usage:
#   diff-scan.sh [--staged | --base <ref>] [--repo <path>]
set -euo pipefail

mode="working"
base_ref=""
repo_dir="."

while [[ $# -gt 0 ]]; do
    case "$1" in
        --staged)
            mode="staged"
            shift
            ;;
        --base)
            mode="base"
            base_ref="${2:-}"
            if [[ -z "$base_ref" ]]; then
                echo "ERROR: --base requires a git ref" >&2
                exit 2
            fi
            shift 2
            ;;
        --repo)
            repo_dir="${2:-}"
            if [[ -z "$repo_dir" ]]; then
                echo "ERROR: --repo requires a path" >&2
                exit 2
            fi
            shift 2
            ;;
        -h|--help)
            sed -n '2,11p' "$0"
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            exit 2
            ;;
    esac
done

run_diff() {
    case "$mode" in
        working)
            if git -C "$repo_dir" rev-parse --verify HEAD >/dev/null 2>&1; then
                git -C "$repo_dir" diff HEAD --unified=0 "$@"
            else
                git -C "$repo_dir" diff --unified=0 "$@"
            fi
            ;;
        staged)  git -C "$repo_dir" diff --cached --unified=0 "$@" ;;
        base)    git -C "$repo_dir" diff --unified=0 "${base_ref}...HEAD" "$@" ;;
    esac
}

filter_candidates() {
    grep -vE '^(\+\+\+|---) ' | grep -vE 'diff-scan:[[:space:]]*ok[[:space:]]*\([^)]+\)' || true
}

detect_swallowed_errors() {
    python3 -c '
import re, sys

lines = [
    ln for ln in sys.stdin.read().splitlines()
    if not ln.startswith(("+++ ", "--- "))
    and not re.search(r"diff-scan:\s*ok\s*\([^)]+\)", ln)
]

single_re = re.compile(
    r"^\+.*(?:"
    r"catch\s*\([^)]*\)\s*\{\s*\}"
    r"|catch\s*\{\s*\}"
    r"|except\b[^:\n]*:\s*(?:pass|\.\.\.)\b"
    r"|\|\|\s*true\b"
    r"|try\?"
    r")"
)
py_except_hdr = re.compile(r"^\+\s*except\b[^:\n]*:\s*(?:#.*)?$")
py_pass_body = re.compile(r"^\+\s*(?:pass|\.\.\.)\s*(?:#.*)?$")
brace_catch_hdr = re.compile(r"^\+.*\bcatch(?:\s*\([^)]*\))?\s*\{\s*(?://.*)?$")
brace_close_only = re.compile(r"^\+\s*\}\s*(?://.*)?$")

hits = []
i = 0
while i < len(lines):
    ln = lines[i]
    if single_re.search(ln):
        hits.append(ln)
        i += 1
        continue
    if py_except_hdr.match(ln):
        j = i + 1
        while j < len(lines) and re.match(r"^\+\s*(?:#.*)?$", lines[j]):
            j += 1
        if j < len(lines) and py_pass_body.match(lines[j]):
            hits.append(f"{ln}  -->  {lines[j].lstrip("+").strip()}")
            i = j + 1
            continue
    if brace_catch_hdr.match(ln):
        j = i + 1
        while j < len(lines) and re.match(r"^\+\s*(?://.*)?$", lines[j]):
            j += 1
        if j < len(lines) and brace_close_only.match(lines[j]):
            hits.append(f"{ln}  -->  }}")
            i = j + 1
            continue
    i += 1

if hits:
    print("\n".join(hits))
'
}

findings=0

echo "[1/3] Checking for swallowed errors or empty catches..."
swallowed="$(run_diff | detect_swallowed_errors)"
if [[ -n "$swallowed" ]]; then
    echo "$swallowed"
    findings=$((findings + 1))
else
    echo "OK: none found"
fi

echo "[2/3] Checking for mock/fallback/placeholder/todo values in production code..."
# Exclude HTML `placeholder=...` attributes and CSS `::placeholder` pseudo-elements
mocks="$(run_diff -- ':!*test*' ':!*spec*' ':!*mock*' | filter_candidates | grep -vE '(placeholder[[:space:]]*=|::placeholder)' | grep -iE '^\+.*(mock|dummy|placeholder|fallback|todo|hardcoded|fake_)' || true)"
if [[ -n "$mocks" ]]; then
    echo "$mocks"
    findings=$((findings + 1))
else
    echo "OK: none found"
fi

echo "[3/3] Checking for skipped tests or deleted assertions..."
tests_hit="$(run_diff -- '*test*' '*spec*' | filter_candidates | grep -E '(^\+.*(\.skip\(|xit\(|xdescribe\(|@pytest\.mark\.skip|t\.Skip\())|(^-.*(expect\(|assert|XCTAssert))' || true)"
if [[ -n "$tests_hit" ]]; then
    echo "$tests_hit"
    findings=$((findings + 1))
else
    echo "OK: none found"
fi

if [[ "$findings" -gt 0 ]]; then
    echo "FAIL: Found fake-success signals in $findings category(ies). Inspect every hit or document genuine exceptions with 'diff-scan: ok (<reason>)'." >&2
    exit 1
fi

echo "PASS: Diff scan clean."
