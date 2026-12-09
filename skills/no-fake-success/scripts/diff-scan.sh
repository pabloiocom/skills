#!/usr/bin/env bash
# Scan a git diff for silent fake-success patterns:
#   1. Empty or swallowed catch/except blocks and `|| true`
#   2. Hardcoded mock/fallback/placeholder values in non-test code
#   3. Skipped tests or deleted assertions in test files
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
            sed -n '2,8p' "$0"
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
        working) git -C "$repo_dir" diff --unified=0 "$@" ;;
        staged)  git -C "$repo_dir" diff --cached --unified=0 "$@" ;;
        base)    git -C "$repo_dir" diff --unified=0 "${base_ref}...HEAD" "$@" ;;
    esac
}

findings=0

echo "[1/3] Checking for swallowed errors or empty catches..."
swallowed="$(run_diff | grep -E '^\+.*(catch[[:space:]]*\([^)]*\)[[:space:]]*\{[[:space:]]*\}|catch[[:space:]]*\{[[:space:]]*\}|except.*:[[:space:]]*pass|\|\|[[:space:]]*true|try\?)' || true)"
if [[ -n "$swallowed" ]]; then
    echo "$swallowed"
    findings=$((findings + 1))
else
    echo "OK: none found"
fi

echo "[2/3] Checking for mock/fallback/placeholder values in production code..."
mocks="$(run_diff -- ':!*test*' ':!*spec*' ':!*mock*' | grep -iE '^\+.*(mock|dummy|placeholder|fallback|hardcoded|fake_)' || true)"
if [[ -n "$mocks" ]]; then
    echo "$mocks"
    findings=$((findings + 1))
else
    echo "OK: none found"
fi

echo "[3/3] Checking for skipped tests or deleted assertions..."
tests_hit="$(run_diff -- '*test*' '*spec*' | grep -E '(^\+.*(\.skip\(|xit\(|xdescribe\(|@pytest\.mark\.skip|t\.Skip\())|(^-.*(expect\(|assert|XCTAssert))' || true)"
if [[ -n "$tests_hit" ]]; then
    echo "$tests_hit"
    findings=$((findings + 1))
else
    echo "OK: none found"
fi

if [[ "$findings" -gt 0 ]]; then
    echo "FAIL: Found fake-success signals in $findings category(ies). Inspect every hit above." >&2
    exit 1
fi

echo "PASS: Diff scan clean."
