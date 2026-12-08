---
name: stop-patching
description: Recognizes when iterative AI bug-fixing has crossed into overfitted spaghetti and runs a disciplined delete-and-rewrite workflow: capture the behavior contract in tests first, strip out the tangled subtree, re-implement cleanly from scratch, and prove parity with fewer lines. Trigger when a bug takes more than 2-3 patch attempts, when a file accumulates boolean escape hatches and duplicate helpers, or when the user asks to throw away a messy attempt and rewrite cleanly.
---

# Stop Patching

Iterative AI debugging follows a predictable decay curve: attempt 1 misses an edge case, attempt 2 adds a boolean flag, attempt 3 adds a guard around the flag, and attempt 4 adds a fallback helper that contradicts attempt 1. At that point, patching is slower and riskier than deleting the subtree and writing it cleanly with full knowledge of the constraints.

## The 3-Strike Trigger

Stop patching and switch to a clean rewrite when **two or more** of these signals are true:

1. **Three failed patches on the same root cause** without shrinking the problem.
2. **State flags multiplying:** New booleans like `isRetry`, `skipNextEvent`, `wasManuallySet`, or `forceRefresh` added only to prevent earlier patches from colliding.
3. **Duplicated logic:** Two functions or branches doing nearly the same work with slightly different edge-case fixes.
4. **Rising complexity for a simple spec:** The implementation is 2x+ longer than the problem justifies, and you cannot explain its control flow in three sentences.
5. **Fixing case A breaks case B** on alternating runs.

## Clean-Slate Rewrite Procedure

Execute these five steps in order. Never delete working code before locking down its contract.

### 1. Freeze the Behavior Contract First
Write down (in 5–10 bullet points) every input, output, edge case, and failure mode the component must satisfy, including the exact bugs that broke attempts 1–3.

### 2. Lock the Contract in Tests
Before deleting implementation code, write or verify automated tests covering:
- Every core happy path.
- Every edge case discovered during the failed patch attempts.
- At least one regression test that reproduces the current bug.

Confirm the tests run and fail only on the broken behavior (or pass on existing behavior you must preserve).

### 3. Inspect Only the Boundary
Read the callers and types at the interface boundary so your rewrite drops in cleanly without cascading edits across unrelated modules.

### 4. Delete the Tangled Subtree and Rewrite From Scratch
Remove the over-patched function, class, or module completely (do not comment it out or keep `_legacy` copies) and write the cleanest direct implementation against the contract from Step 1:
- Prefer one clear data flow or state machine over scattered boolean guards.
- Remove every dead helper, unused flag, and defensive workaround left behind by earlier patches.
- Keep the diff strictly scoped to the tangled subtree.

### 5. Prove Parity and Shrinkage
Run the full test suite and check the diff:

```bash
git diff --stat
```

Verify three objective outcomes:
1. All tests (including the new regression tests) pass with zero skipped or weakened assertions.
2. Net line count and cyclomatic branching are lower or clearer than before.
3. Zero orphaned flags, dead branches, or leftover debug logs remain.

## When NOT to Rewrite

Do not invoke a rewrite when:
- You have not yet identified the root cause (rewriting blind reproduces the same bug).
- The module has undocumented production behavior with no tests and no way to observe callers (write characterization tests first).
- The bug is a genuine 1-line mistake in otherwise clean code.
