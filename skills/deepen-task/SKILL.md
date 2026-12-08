---
name: deepen-task
description: Deepens an under-specified task or prompt without inflating its scope. Before rewriting the prompt, identifies what a top professional would do that the user is not asking for, names the rawest primary material to start from, lists concrete methods and tools, and defines objective external proof of correctness. Trigger when the user asks to deepen a task, sharpen a prompt, or plan how a top expert would approach a request before executing.
---

# Deepen Task

Turn a rough request into an expert-grade brief without making the scope bigger.

## Core Rule

**Deeper, never bigger.** Keep the user's exact goal and deliverables. Do not pad the prompt with extra features, adjacent projects, or multi-month roadmaps. Upgrade the rigor, raw inputs, tooling, and verification of the exact task requested.

## Procedure

Before rewriting the user's prompt, answer these four questions in order, grounded in the actual workspace, live registries, or primary source material (never generic advice):

1. **What a top professional in this field would do here that the user is not asking for.**
   Name the irreversible mistakes, hidden constraints, and load-bearing steps an expert handles upfront.
2. **The rawest material they would start from instead of what has already been digested.**
   Point to primary source code, raw logs, live APIs/registries, official specs, or direct measurements rather than summaries or assumptions.
3. **The specific methods and tools they would use.**
   Name concrete commands, APIs, checks, and workflows rather than vague adjectives.
4. **What, other than the agent or the user, would show the result is right.**
   Define falsifiable, external verification checks (passing CI on a clean runner, registry collision checks, automated leak scans, Gatekeeper/browser verification, live HTTP headers).

Then **rewrite the user's prompt** to ask for exactly that, structured clearly so the user can approve or adjust it before execution.

## Execution Gate

Pause after delivering the four answers and the rewritten prompt so the user can confirm, edit, or say "go", unless the user explicitly asked you to execute immediately.

## Example

- **Before:** *"Put my macOS clipboard app on GitHub under a new name so I can share and monetize it later."*
- **After `deepen-task`:** Vets candidate names live against Homebrew Casks, the Mac App Store, GitHub, and domain RDAP; locks the license (`GPL-3.0-only` vs. `MIT`) before commit #1 to block third-party App Store clones; audits local signing identities and TCC bundle-ID impact; builds a clean orphan repo outside cloud sync; verifies with universal `arm64` + `x86_64` CI, unit tests, and an automated leak scan.
