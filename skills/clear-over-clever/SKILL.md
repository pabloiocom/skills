---
name: clear-over-clever
description: Strips recognizable AI prose tics, consulting filler, hedging, and fake cleverness from technical writing, READMEs, landing pages, emails, and docs. Enforces direct, concrete, human language using mechanical pattern checks and Orwell's clarity rules. Trigger when drafting or editing user-facing copy, READMEs, landing pages, launch posts, emails, or documentation that sounds overly polished, vague, or AI-generated.
---

# Clear Over Clever

Default LLM prose fails in predictable ways: throat-clearing openings, dramatic contrast formulas, buzzword verbs, and hedges that hide whether the writer knows what they are talking about. Clarity outperforms cleverness in every technical and product context.

## The Ban List (Kill on Sight)

Remove or rewrite every instance of these patterns:

| Pattern | Example to delete | Direct replacement |
|---|---|---|
| **"Not X, it's Y" / "It's not just X"** | *"It's not just a clipboard manager — it's a productivity engine."* | State what it actually is: *"A native AppKit clipboard manager for macOS."* |
| **Em-dash dramatic pivots** | *"Fast, lightweight — and built for power users."* | Use a period, comma, or colon. |
| **Throat-clearing intros** | *"In today's fast-paced world…", "When it comes to…", "At its core…"* | Delete the entire first sentence and start at sentence two. |
| **AI buzzword verbs/adjectives** | *unlock, elevate, empower, leverage, delve, tapestry, seamless, robust, game-changing, supercharge, revolutionize* | Use literal verbs: *reads, blocks, compiles, saves, skips, runs*. |
| **False hedges** | *"It's worth noting that…", "Generally speaking…", "Arguably…"* | State the fact with its exact condition. |
| **Empty superlatives** | *"Blazingly fast", "Effortless", "World-class", "Best-in-class"* | Replace with a real measurement: *"~75 MB RAM, 0% idle CPU, 0.35s test run."* |
| **Filler transitions** | *"Moreover", "Furthermore", "Additionally", "That said", "Ultimately"* | Start the next sentence directly. |

## Five Rewriting Rules

1. **Front-load the concrete fact.** Put the main conclusion, number, or instruction in the first sentence. Explain context second.
2. **One claim per sentence.** Split chained clauses joined by "which", "while", or em-dashes into two short sentences.
3. **Prefer numbers and nouns over adjectives.** Instead of *"lightweight and private"*, write *"zero network calls, skips 6 password-manager pasteboard types, stores plain JSON on disk."*
4. **Name the exact mechanism.** Readers trust specifics (*"polls `NSPasteboard.changeCount` every 300 ms"*) and ignore claims (*"intelligently tracks your workflow"*).
5. **Cut 25% on the final pass.** Read every paragraph and ask what breaks if a sentence is removed. Delete every sentence whose removal loses no information.

## Automated Slop Check

Before shipping a README, landing page, or doc, run `<skill-dir>/scripts/slop-check.sh README.md` (resolving `<skill-dir>` to the directory containing this `SKILL.md`) or run this quick scan on the file:

```bash
grep -inE "(in today'?s|not just |it'?s not |—|unlock|elevate|empower|leverage|delve|seamless|supercharge|game-chang|blazingly|effortless|worth noting|at its core|furthermore|moreover)" README.md
```

Every hit is either a sentence to rewrite or a rare intentional exception (such as a literal em-dash inside a page `<title>`).

## Before / After Examples

**README opening**
- *Before:* "In today's developer ecosystem, managing your clipboard isn't just a convenience — it's essential. ClipTool seamlessly elevates your workflow with blazingly fast search and robust privacy."
- *After:* "Native macOS clipboard manager in pure AppKit. Zero dependencies, zero telemetry, ~75 MB RAM. History scrolls on top (`⇧⌘1–9`); pinned items stay fixed in the bottom third (`⇧⌘letter`)."

**Status update / bug report**
- *Before:* "It's worth noting that we encountered a small snag with the CI pipeline; furthermore, we are exploring potential pathways to resolve the underlying runner allocation issue."
- *After:* "CI failed because GitHub's `macos-15` arm64 runner pool timed out after 15 minutes. Switching to `macos-15-intel` acquired a runner in 3 seconds and passed all 58 tests."

**Landing page CTA**
- *Before:* "Ready to supercharge your daily workflow and unlock effortless productivity?"
- *After:* "Build from source in three commands, or download the signed universal binary."
