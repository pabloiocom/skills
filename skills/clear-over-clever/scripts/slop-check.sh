#!/usr/bin/env bash
# Scan markdown or text files for banned AI prose tics and filler.
#
# Usage:
#   slop-check.sh [file ...]   (defaults to README.md)
set -euo pipefail

if [[ $# -eq 0 ]]; then
    set -- "README.md"
fi

for f in "$@"; do
    if [[ ! -f "$f" ]]; then
        echo "ERROR: File not found: $f" >&2
        exit 2
    fi
done

pattern="(in today'?s|not just |it'?s not |—|unlock|elevate|empower|leverage|delve|tapestry|seamless|supercharge|game-chang|blazingly|effortless|worth noting|at its core|furthermore|moreover)"

hits="$(grep -inE "$pattern" "$@" || true)"

if [[ -n "$hits" ]]; then
    echo "FAIL: Prose slop patterns found:" >&2
    echo "$hits" >&2
    exit 1
fi

echo "PASS: No prose slop patterns found in: $*"
