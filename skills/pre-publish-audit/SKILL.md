---
name: pre-publish-audit
description: "Runs a 5-gate security, privacy, licensing, and clean-clone audit before exposing any repository, package, or site publicly. Catches leaked secrets, personal paths in git history, author leaks, XSS/injection sinks, and irreversible license mistakes. Trigger before making a private repo public, pushing commit #1 to a public repo, or deploying a site publicly for the first time."
---

# Pre-Publish Audit

Once a commit is pushed publicly, scrapers archive it within minutes. Deleting a secret or changing a permissive license in commit #2 does not undo commit #1. Run all five gates before publishing any repository or static site (run Gates 1-4 across both `HEAD` and full binary/text git history with `<skill-dir>/scripts/audit-repo.sh --strict --repo <path>`, resolving `<skill-dir>` to this `SKILL.md`'s folder).

## Gate 1: Secrets & Credentials (Working Tree + Full Git History)

Check both tracked files and git history for tokens, keys, `.env` files, and hardcoded credentials:

```bash
# Scan all tracked files for common secret patterns
git grep -nE '(ghp_|gho_|github_pat_|sk_live_|sk_test_|AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16}|xox[baprs]-|BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY)' || echo "OK: no secret patterns"

# Confirm no .env, key, or credential files are tracked
git ls-files | grep -iE '(^\.env|\.env\.|\.pem$|\.p12$|\.key$|\.jks$|id_rsa|id_ed25519|credentials\.json)' || echo "OK: no tracked secret files"

# Check full git history for previously committed sensitive filenames
git log --all --stat --format="" | grep -iE '(\.env|\.pem|\.key|\.p12|secret|token)' || echo "OK: clean history filenames"
```

If a secret ever touched git history, **rotate the secret immediately** and rewrite history (or create a fresh orphan commit) before publishing.

## Gate 2: PII, Local Paths, & Git Author Hygiene

Verify no personal machine paths, private emails, internal hostnames, or wrong GitHub accounts leak:

```bash
# Check every commit author and committer across all branches
git log --all --format="%h | %an <%ae> | %cn <%ce> | %s"

# Scan for local machine paths, private IPs, and personal emails
git grep -nE '(/Users/[^/]+|/home/[^/]+|C:\\Users\\|@gmail\.com|@icloud\.com|192\.168\.|10\.[0-9]+\.[0-9]+\.)' || echo "OK: no local paths or private addresses"
```

Verify that:
- Git `user.name` and `user.email` match the intended public identity (never a personal or employer email by accident).
- Multi-account git environments pin a repo-local credential helper or dedicated SSH host alias so future pushes cannot cross-push to the wrong GitHub account.

## Gate 3: Code & Web Vulnerability Sinks

Scan for high-risk sinks before exposing source or frontend assets:

```bash
# Web frontend XSS / dynamic execution sinks
git grep -nE '(innerHTML|outerHTML|document\.write|insertAdjacentHTML|dangerouslySetInnerHTML|\beval\(|new Function\(|unsafe-inline|unsafe-eval)' || echo "OK: no unsafe web sinks"

# Backend / CLI command or SQL injection sinks
git grep -nE '(shell\s*=\s*True|child_process\.exec\(|os\.system\(|SELECT .*\+ |INSERT .*\+ |DELETE .*\+ )' || echo "OK: no obvious injection sinks"
```

For public websites, verify security headers exist (for example, in `_headers`, Worker middleware, or server config):
- `Content-Security-Policy` without `unsafe-inline` or `unsafe-eval`
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY` (or `frame-ancestors 'none'`)
- `Referrer-Policy: strict-origin-when-cross-origin`

## Gate 4: License vs. Monetization Check

Before pushing commit #1, answer one adversarial question:

> *"If a stranger clones this repo tonight, compiles it, and sells it under another name tomorrow, is that acceptable?"*

- **Yes (maximizing adoption and stars, such as skills, libraries, CLIs):** `MIT` or `Apache-2.0`.
- **No (free inspectable source + you plan to sell signed binaries, App Store builds, or Pro versions):** `GPL-3.0-only` (copyleft blocks proprietary App Store clones while you retain copyright to dual-license your own builds) or `AGPL-3.0-only` for networked services.
- **No redistribution at all:** Proprietary / source-visible `All Rights Reserved` license.

Verify a verbatim `LICENSE` file and `SECURITY.md` (with a public contact email) exist at the repository root.

## Gate 5: Fresh-Clone Verification

Prove a stranger can build and test the repo without your local caches, global installs, or cloud-synced folders:

1. Clone into a clean temporary directory outside your workspace.
2. Run the exact build and test commands documented in `README.md`.
3. Verify zero broken links, zero missing assets, and green CI on a hosted runner.

## Pass Criteria

Every gate above must return either clean output or an explicitly documented exception (for example, a synthetic fixture path inside a unit test) before the repository is made public.
