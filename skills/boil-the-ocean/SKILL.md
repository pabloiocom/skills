---
name: boil-the-ocean
description: "Execution discipline for shipping complete, tested, end-to-end fixes, features, and optimizations instead of partial patches, workarounds, or deferred plans. Trigger on multi-step bug fixes, feature builds, and optimizations requiring verified completion; skip for typos and read-only questions. Use deepen-task for vague briefs, stop-patching after 2-3 failed patches, and ambition-bar for flagship craft."
---

# Boil the Ocean

The marginal cost of completeness is near zero with AI. Think hard first, then act and ship the complete, verified solution.

## Operating Standard

- **Do the whole thing.** Complete the requested work end-to-end with tests, cleanup, and verification.
- **No workarounds when the real fix is within reach.** Never leave a dangling thread when tying it off takes five more minutes. Never offer to "table this for later" when the permanent solve can be completed now.
- **Ship the finished artifact, not a plan to build it.** When the user asks for something to be built or fixed, deliver the working, tested result rather than an outline of next steps.
- **Search before building. Test before shipping.** Inspect existing code, primary docs, and live state before writing new code. Verify the actual output (build, test suite, live render, or CLI check) before reporting done.
- **Standard of quality:** Aim for work that genuinely holds up under inspection, not the minimum required to close the ticket.

## Scope and Safety Boundaries

Completeness applies to depth on the requested task, not unasked scope expansion:

- **Stay inside the requested scope.** Do not invent unrelated features, refactor untouched modules, or generate standalone report files nobody asked for. Use `deepen-task` first if the prompt is ambiguous, or `ambition-bar` when the user opts into open-ended flagship work beyond the literal brief.
- **Ask before irreversible external actions.** Always get explicit user confirmation before spending money, publishing publicly, changing DNS/domains, modifying auth/access rules, or deleting production data.
- **Act on two-way doors.** For local edits, builds, tests, refactors, and reversible verification steps, execute directly without asking permission at every step.
