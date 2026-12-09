#!/usr/bin/env bash
# Automated Gates 1-4 check before publishing a git repository.
#
# Usage:
#   audit-repo.sh [--repo <path>]
set -euo pipefail

repo_dir="."

while [[ $# -gt 0 ]]; do
    case "$1" in
        --repo)
            repo_dir="${2:-}"
            if [[ -z "$repo_dir" ]]; then
                echo "ERROR: --repo requires a path" >&2
                exit 2
            fi
            shift 2
            ;;
        -h|--help)
            sed -n '2,6p' "$0"
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            exit 2
            ;;
    esac
done

if ! git -C "$repo_dir" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "ERROR: Not a git repository: $repo_dir" >&2
    exit 2
fi

findings=0

# Patterns use character classes so this scanner script never triggers secret scanners on itself.
secret_re='(gh[po]_|github_pat_|sk_liv[e]_|sk_tes[t]_|AIz[a][0-9A-Za-z_-]{35}|AKI[A][0-9A-Z]{16}|xox[baprs]-|BEGIN (RSA |EC |OPENSSH )?PRIVATE[[:space:]]KEY)'
pii_re='(/User[s]/[^/]+|/hom[e]/[^/]+|C:\\User[s]\\|@gmai[l]\.com|@iclou[d]\.com|192\.168\.|10\.[0-9]+\.[0-9]+\.)'
xss_re='(innerHTML|outerHTML|document\.write|insertAdjacentHTML|dangerouslySetInnerHTML|(^|[^A-Za-z0-9_])eval\(|new Function\(|unsafe-inline|unsafe-eval)'
inj_re='(shell[[:space:]]*=[[:space:]]*True|child_process\.exec\(|os\.system\()'

echo "[Gate 1a] Scanning tracked files for secret patterns..."
hit="$(git -C "$repo_dir" grep -nE "$secret_re" || true)"
if [[ -n "$hit" ]]; then
    echo "$hit"
    findings=$((findings + 1))
else
    echo "OK: no secret patterns"
fi

echo "[Gate 1b] Checking tracked sensitive filenames..."
hit="$(git -C "$repo_dir" ls-files | grep -iE '(^\.env|/\.env|\.env\.|\.pem$|\.p12$|\.key$|\.jks$|id_rsa|id_ed25519|credentials\.json)' || true)"
if [[ -n "$hit" ]]; then
    echo "$hit"
    findings=$((findings + 1))
else
    echo "OK: no tracked secret files"
fi

echo "[Gate 2a] Scanning for local paths, private emails, and private IPs..."
hit="$(git -C "$repo_dir" grep -nE "$pii_re" || true)"
if [[ -n "$hit" ]]; then
    echo "$hit"
    findings=$((findings + 1))
else
    echo "OK: no local paths or private addresses"
fi

echo "[Gate 2b] Commit authors (verify public identity manually):"
git -C "$repo_dir" log --all --format="  %an <%ae>" 2>/dev/null | sort -u || echo "  (no commits yet)"

echo "[Gate 3a] Scanning for web XSS / dynamic execution sinks..."
hit="$(git -C "$repo_dir" grep -nE "$xss_re" || true)"
if [[ -n "$hit" ]]; then
    echo "$hit"
    findings=$((findings + 1))
else
    echo "OK: no unsafe web sinks"
fi

echo "[Gate 3b] Scanning for backend command injection sinks..."
hit="$(git -C "$repo_dir" grep -nE "$inj_re" || true)"
if [[ -n "$hit" ]]; then
    echo "$hit"
    findings=$((findings + 1))
else
    echo "OK: no obvious injection sinks"
fi

echo "[Gate 4] Checking for root LICENSE file..."
if [[ ! -f "${repo_dir}/LICENSE" && ! -f "${repo_dir}/LICENSE.md" ]]; then
    echo "FAIL: Missing LICENSE file at repo root"
    findings=$((findings + 1))
else
    echo "OK: LICENSE file present"
fi

if [[ "$findings" -gt 0 ]]; then
    echo "FAIL: Pre-publish audit flagged $findings gate(s)." >&2
    exit 1
fi

echo "PASS: Automated pre-publish gates clean (still verify commit authors and fresh-clone build)."
