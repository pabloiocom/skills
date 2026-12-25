#!/usr/bin/env bash
# Automated Gates 1-4 check before publishing a git repository.
# Scans both HEAD tracked files and all reachable git history blobs (including binaries).
#
# Usage:
#   audit-repo.sh [--repo <path>] [--exclude <path>] [--head-only] [--strict]
set -euo pipefail

repo_dir="."
head_only=0
strict_mode=0
excludes=()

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
        --exclude)
            exc="${2:-}"
            if [[ -z "$exc" ]]; then
                echo "ERROR: --exclude requires a relative path or prefix" >&2
                exit 2
            fi
            excludes+=("$exc")
            shift 2
            ;;
        --head-only)
            head_only=1
            shift
            ;;
        --strict)
            strict_mode=1
            shift
            ;;
        -h|--help)
            sed -n '2,7p' "$0"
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

python3 - "$repo_dir" "$head_only" "$strict_mode" "${excludes[@]+"${excludes[@]}"}" <<'PY'
import os
import re
import subprocess
import sys

repo_dir = sys.argv[1]
head_only = sys.argv[2] == "1"
strict_mode = sys.argv[3] == "1"
excludes = [e.strip("/") for e in sys.argv[4:] if e.strip("/")]

if excludes:
    print(f"Note: explicit path exclusions active: {', '.join(excludes)}")


def is_excluded(rel_path: str) -> bool:
    norm = rel_path.strip("/")
    for exc in excludes:
        if norm == exc or norm.startswith(exc + "/"):
            return True
    return False


def git_bytes(*args: str) -> bytes:
    res = subprocess.run(["git", "-C", repo_dir, *args], capture_output=True)
    if res.returncode != 0:
        return b""
    return res.stdout


# Token-shape regexes constructed so this file never contains literal token prefixes.
SECRET_RE = re.compile(
    rb"(?:"
    rb"gh[po]_[A-Za-z0-9]{20,}"
    rb"|github_pa" + rb"t_[A-Za-z0-9_]{20,}"
    rb"|sk_liv" + rb"e_[A-Za-z0-9]{12,}"
    rb"|sk_tes" + rb"t_[A-Za-z0-9]{12,}"
    rb"|AIz" + rb"a[0-9A-Za-z_-]{35}"
    rb"|AKI" + rb"A[0-9A-Z]{16}"
    rb"|xo" + rb"x[baprs]-[0-9A-Za-z-]{10,}"
    rb"|-----BEGI" + rb"N (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"
    rb")"
)

SENSITIVE_FILE_RE = re.compile(
    r"(?:^|/)(?:\.env(?:\..+)?|.*\.(?:pem|p12|key|jks)|id_rsa|id_ed25519|credentials\.json)$",
    re.IGNORECASE,
)

PII_RE = re.compile(
    rb"(?:"
    rb"/User" + rb"s/[A-Za-z0-9._-]+/"
    rb"|/hom" + rb"e/[A-Za-z0-9._-]+/"
    rb"|C:\\\\User" + rb"s\\\\[A-Za-z0-9._-]+\\\\"
    rb"|[A-Za-z0-9._%+-]+@(?:gmai" + rb"l|iclou" + rb"d)\.com"
    rb"|\b(?:192\.168\.[0-9]{1,3}\.[0-9]{1,3}|10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3})\b"
    rb")"
)

XSS_RE = re.compile(
    rb"(?:"
    rb"innerHTM" + rb"L"
    rb"|outerHTM" + rb"L"
    rb"|document\.writ" + rb"e\("
    rb"|insertAdjacentHTM" + rb"L"
    rb"|dangerouslySetInnerHTM" + rb"L"
    rb"|(?<![A-Za-z0-9_])eva" + rb"l\("
    rb"|new Functio" + rb"n\("
    rb"|unsafe-inlin" + rb"e"
    rb"|unsafe-eva" + rb"l"
    rb")"
)

INJ_RE = re.compile(
    rb"(?:"
    rb"shel" + rb"l\s*=\s*True"
    rb"|child_process\.exe" + rb"c\("
    rb"|os\.syste" + rb"m\("
    rb")"
)

DOC_EXTS = {".md", ".txt", ".rst"}


def format_snippet(data: bytes, start: int, end: int) -> str:
    # Extract printable context around the match, safe for binary blobs (.pyc, etc.)
    left = max(0, start - 24)
    right = min(len(data), end + 36)
    chunk = data[left:right]
    cleaned = "".join(chr(b) if 32 <= b < 127 else " " for b in chunk)
    return " ".join(cleaned.split())


findings = 0

# Collect tracked files in HEAD / index
ls_out = git_bytes("ls-files", "-z")
tracked_files = [p.decode("utf-8", "replace") for p in ls_out.split(b"\x00") if p]

head_secrets = []
head_sensitive_files = []
head_pii = []
head_xss = []
head_inj = []

for rel in tracked_files:
    if is_excluded(rel):
        continue
    if SENSITIVE_FILE_RE.search(rel):
        head_sensitive_files.append(rel)

    full = os.path.join(repo_dir, rel)
    if not os.path.isfile(full):
        continue
    try:
        data = open(full, "rb").read()
    except OSError:
        continue

    for m in SECRET_RE.finditer(data):
        head_secrets.append(f"  HEAD:{rel}: {format_snippet(data, m.start(), m.end())}")
    for m in PII_RE.finditer(data):
        head_pii.append(f"  HEAD:{rel}: {format_snippet(data, m.start(), m.end())}")

    ext = os.path.splitext(rel)[1].lower()
    if ext not in DOC_EXTS:
        for m in XSS_RE.finditer(data):
            head_xss.append(f"  HEAD:{rel}: {format_snippet(data, m.start(), m.end())}")
        for m in INJ_RE.finditer(data):
            head_inj.append(f"  HEAD:{rel}: {format_snippet(data, m.start(), m.end())}")

# Scan full git history objects (catches deleted .env files and binary .pyc path leaks)
hist_secrets = []
hist_sensitive_files = []
hist_pii = []

if not head_only:
    rev_out = git_bytes("rev-list", "--all", "--objects")
    blob_paths = {}
    for line in rev_out.splitlines():
        parts = line.split(b" ", 1)
        if len(parts) == 2 and parts[1]:
            sha = parts[0].decode("ascii", "replace")
            path = parts[1].decode("utf-8", "replace")
            if is_excluded(path):
                continue
            if SENSITIVE_FILE_RE.search(path):
                hist_sensitive_files.append(f"  history:{path} ({sha[:10]})")
            blob_paths.setdefault(sha, path)

    if blob_paths:
        proc = subprocess.Popen(
            ["git", "-C", repo_dir, "cat-file", "--batch"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        assert proc.stdin is not None and proc.stdout is not None
        req = ("\n".join(blob_paths.keys()) + "\n").encode("ascii")
        proc.stdin.write(req)
        proc.stdin.close()

        while True:
            header = proc.stdout.readline()
            if not header:
                break
            h_parts = header.decode("ascii", "replace").strip().split()
            if len(h_parts) < 3 or h_parts[1] == "missing":
                continue
            sha, obj_type, size_s = h_parts[0], h_parts[1], int(h_parts[2])
            body = proc.stdout.read(size_s)
            proc.stdout.read(1)  # trailing LF
            if obj_type != "blob":
                continue
            path = blob_paths.get(sha, "<unknown>")
            for m in SECRET_RE.finditer(body):
                hist_secrets.append(f"  history:{path} ({sha[:10]}): {format_snippet(body, m.start(), m.end())}")
            for m in PII_RE.finditer(body):
                hist_pii.append(f"  history:{path} ({sha[:10]}): {format_snippet(body, m.start(), m.end())}")
        proc.wait()

print("[Gate 1a] Scanning tracked files and git history blobs for secret patterns...")
all_secrets = sorted(set(head_secrets + hist_secrets))
if all_secrets:
    print("\n".join(all_secrets[:25]))
    findings += 1
else:
    print("OK: no secret patterns")

print("[Gate 1b] Checking tracked and historical sensitive filenames...")
all_sens = sorted(set(head_sensitive_files + hist_sensitive_files))
if all_sens:
    print("\n".join(f"  {s}" for s in all_sens[:25]))
    findings += 1
else:
    print("OK: no sensitive filenames")

print("[Gate 2a] Scanning working tree and binary/text git history for local paths, private emails, and private IPs...")
all_pii = sorted(set(head_pii + hist_pii))
if all_pii:
    print("\n".join(all_pii[:25]))
    findings += 1
else:
    print("OK: no local paths or private addresses")

print("[Gate 2b] Commit authors (verify public identity manually):")
authors = git_bytes("log", "--all", "--format=  %an <%ae>").decode("utf-8", "replace").splitlines()
uniq_authors = sorted(set(a for a in authors if a.strip()))
print("\n".join(uniq_authors) if uniq_authors else "  (no commits yet)")

print("[Gate 3a] Scanning code and web assets for XSS / dynamic execution sinks...")
if head_xss:
    print("\n".join(head_xss[:25]))
    findings += 1
else:
    print("OK: no unsafe web sinks")

print("[Gate 3b] Scanning code for backend command injection sinks...")
if head_inj:
    print("\n".join(head_inj[:25]))
    findings += 1
else:
    print("OK: no obvious injection sinks")

print("[Gate 4] Checking root LICENSE and SECURITY.md files...")
has_license = any(
    os.path.isfile(os.path.join(repo_dir, name))
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt")
)
has_security = os.path.isfile(os.path.join(repo_dir, "SECURITY.md"))

if not has_license:
    print("FAIL: Missing LICENSE file at repo root")
    findings += 1
elif not has_security and strict_mode:
    print("FAIL: Missing SECURITY.md file at repo root (--strict)")
    findings += 1
else:
    if not has_security:
        print("OK: LICENSE present (WARN: SECURITY.md missing; required in --strict mode)")
    else:
        print("OK: LICENSE and SECURITY.md present")

if findings > 0:
    print(f"FAIL: Pre-publish audit flagged {findings} gate(s).", file=sys.stderr)
    sys.exit(1)

print("PASS: Automated pre-publish gates clean (still verify commit authors and fresh-clone build).")
PY
