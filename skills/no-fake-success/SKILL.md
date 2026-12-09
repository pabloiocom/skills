---
name: no-fake-success
description: Prevents and detects "silent fake success" in AI-generated code and verification: swallowed exceptions, hardcoded mock fallbacks, weakened test assertions, unknown values coerced to zero, and unverified green claims. Trigger before finishing any implementation, when debugging mysterious "it says it works but does nothing" bugs, or when auditing AI-written PRs and tests.
---

# No Fake Success

Coding agents are biased toward returning a green checkmark. When an API call fails, a dependency is missing, or a test breaks, an agent often hides the failure behind a silent fallback and reports success. This skill enforces hard failure visibility and adversarial verification.

## The Six Fake-Success Patterns

Audit every diff for these six patterns before claiming a task is done:

| ID | Pattern | What it looks like | Why it breaks production |
|---|---|---|---|
| **S1** | **Swallowed error** | `catch {}`, `except Exception: pass`, `try?` on critical writes, `|| true` hiding real build failures | Crashes turn into silent data corruption or no-op features |
| **S2** | **Silent mock fallback** | `catch { return MOCK_DATA }`, `env.API_KEY \|\| "demo-key"`, returning stub JSON when upstream fails | Dev and staging look green while real integration is dead |
| **S3** | **Unknown coerced to zero** | `revenue ?? 0`, `count \|\| 0` when the query failed or timed out | Dashboards report `$0` or `0 users` instead of an error state |
| **S4** | **Weakened test assertion** | Changing `expect(res.status).toBe(200)` to `expect(res).toBeDefined()`, deleting failing cases, mocking the function under test | Test suite passes while verifying nothing |
| **S5** | **Happy-path-only verification** | Running unit tests with mocked I/O and never executing the real binary, route, or migration | Integration bugs ship undetected |
| **S6** | **Claimed without running** | Saying "tests pass" or "build succeeds" after editing a file without re-running the command after the last edit | Stale confidence on broken code |

## Automated Diff Scan

Run the bundled script (`scripts/diff-scan.sh`, supporting `--staged` or `--base <ref>`) or execute the three checks directly against your modified files before reporting completion:

```bash
# 1. Empty or suspicious catch blocks (JS/TS/Python/Swift/Go)
git diff --unified=0 | grep -E '^\+.*(catch\s*\([^)]*\)\s*\{\s*\}|catch\s*\{\s*\}|except.*:\s*pass|\|\|\s*true|try\?)'

# 2. Hardcoded mock/fallback/demo values introduced in production code
git diff --unified=0 -- ':!*test*' ':!*spec*' ':!*mock*' | grep -iE '^\+.*(mock|dummy|placeholder|fallback|todo|hardcoded|fake_)'

# 3. Deleted or skipped tests
git diff --unified=0 -- '*test*' '*spec*' | grep -E '(^\+.*(\.skip\(|xit\(|xdescribe\(|@pytest\.mark\.skip|t\.Skip\())|(^-.*(expect\(|assert|XCTAssert))'
```

Inspect every hit. Legitimate uses (such as ignoring `ENOENT` on an optional cache file) must match the specific error code and explain why in a one-line comment.

## Hard Rules While Implementing

1. **Fail loud on missing prerequisites.** If an API key, database, permission, or binary is missing, surface the exact error and stop. Never invent a fallback value to keep going.
2. **Distinguish `unknown` from `0`.** Use explicit `null` / `None` / `Result` / error states when data could not be fetched. Never substitute `0` or `""` for a failed lookup.
3. **Never touch a test to make broken code pass.** If a test fails, fix the implementation. Only edit a test when the specification itself changed, and state that explicitly.
4. **Never mock the system under test.** Mock only external boundaries you cannot run locally, and keep at least one unmocked integration or smoke check.

## Adversarial Proof Check (Before Saying "Done")

For every critical path you changed, verify both directions:

1. **Run after the final edit.** Execute the actual build, test suite, and entry point *after* your last file change.
2. **Confirm failure sensitivity.** Verify that breaking the core condition (bad input, missing auth, wrong status code) actually makes your check fail rather than silently passing.
3. **Report raw evidence.** Cite the exact command run, exit code, and measured result (for example, `58 passed, 0 failed`, `HTTP/2 200`, or exact CLI output) instead of summarizing as "looks good."
