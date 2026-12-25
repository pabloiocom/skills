# Security Policy

## Supported Versions

Security fixes apply to the latest commit on `main`.

## Scope

This repository ships markdown Agent Skills (`SKILL.md`), plugin and lifecycle hook configurations (`plugin.json`, `.claude-plugin/plugin.json`, `hooks.json`), and local verification scripts (`Bash` and stdlib `Python 3`). None of the scripts make network calls or transmit repository data externally.

Report vulnerabilities in any bundled script or hook handler, including:

- Command or argument injection when scanning untrusted filenames, diffs, or git history
- Bypass of secret, PII, or vulnerability-sink detection in `audit-repo.sh` or `diff-scan.sh`
- Unsafe hook decision output in `hooks/`

## Reporting a Vulnerability

Email **pablo@pabloio.com** with reproduction steps and the affected file and line number. Do not open a public GitHub issue for undisclosed security flaws. You will receive an initial response within 72 hours.
