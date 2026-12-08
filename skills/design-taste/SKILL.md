---
name: design-taste
description: House-style-free design discipline for UI, landing pages, dashboards, and visual artifacts. Enforces five pre-design questions before writing code, a numbered failure catalog (F1-F12) for objective critique, and a mandatory render-and-inspect verification loop at real desktop and mobile viewports. Trigger before designing or critiquing a website, app UI, dashboard, slide deck, or visual component.
---

# Design Taste

**Design is decision.** Every visible element must name the decision it implements. Point at any element and ask what breaks if it is removed. If nothing breaks, it is decoration. Remove it.

Taste is not a house style. The same discipline should produce an austere developer CLI docs site, a tactile macOS utility page, and a dense financial ops dashboard that look nothing alike, because each obeys the physics of its own medium and audience.

## 1. Answer Five Questions Before Writing Code

Do not open a stylesheet or component until these five are written down:

1. **What is the medium, exactly?** Landing page, ops dashboard, macOS menu dropdown, mobile checkout, or thumbnail? Medium determines viewing distance, scroll physics, and density.
2. **What is the moment of consumption?** Where is the viewer, on what device, for how many seconds, and what were they doing five seconds earlier? Two seconds buys one idea; thirty seconds buys three.
3. **What is the one thing?** If the viewer remembers one sentence (no conjunctions), what is it? Everything else supports that sentence or competes with it.
4. **What is the reference class?** Name the three best shipped examples in *this exact category*. Borrow structural conventions that work (information order, density, affordances); never copy another company's visual skin.
5. **What real content exists?** Use real headlines, real specs, real screenshots, and longest-string edge cases from the start. Empty states, error states, and mobile breakpoints are part of the first draft, not cleanup.

## 2. Working Principles

- **Assign hierarchy explicitly:** Rank elements as primary, secondary, tertiary, and ambient, then separate them with scale, weight, contrast, and spacing. If squinting turns the page into uniform grey cards, hierarchy failed.
- **Use contrast before effects:** Doubling type scale or increasing value contrast outperforms glows, drop-shadow soup, and decorative gradients.
- **Systematize, then obey:** Pick one tight spacing scale (4–5 values), one type scale, one border radius scale, and one neutral ramp. Never scatter off-scale one-off pixel values.
- **Match density to information density:** Sparse layouts for sparse ideas; tight tables and grids for dense data. Whitespace is where you tell the eye to stop, not a default quality badge.
- **Keep conventions boring where users should not think:** Navigation, buttons, form inputs, keycaps, and pricing tables must require zero decoding. Spend distinctiveness on the signature product artifact.
- **Honesty is structural:** Never invent testimonials, fake customer logos, stock avatars, or made-up metrics. If a product is one builder's v1, design cleanly for that truth.
- **Motion is a verb:** Animate only to explain state change, and always honor `prefers-reduced-motion`.

## 3. The Failure Catalog (`F1–F12`)

Use these exact IDs when reviewing a rendered screenshot or UI:

| ID | Failure | The Tell |
|---|---|---|
| **F1** | **Decoration** | Glows, orbs, gradient meshes, or icon-per-bullet that change nothing if removed |
| **F2** | **Flat hierarchy** | Uniform type sizes, every block wrapped in an identical card, equal columns for unequal ideas |
| **F3** | **Medium blindness** | Poster spacing on a dashboard, or unreadable 10px text on a mobile screen |
| **F4** | **Placeholder thinking** | Layout breaks on real strings, long URLs/commands, or zero-data states |
| **F5** | **Trend tax** | Defaulting to dark-mode purple gradients, glassmorphism, or 3D blobs without a reason |
| **F6** | **Borrowed identity** | Page looks like a generic Stripe/Linear clone with the logo swapped |
| **F7** | **Unverified render** | Shipped without viewing; overlaps, horizontal overflow on 390px mobile, clipped text |
| **F8** | **System drift** | 13px next to 15px next to 16px; four unrelated border radii; five slightly different grays |
| **F9** | **Dishonesty** | Fake social proof, invented metrics, or non-functional waitlist/checkout UI |
| **F10** | **House-style capture** | Every unrelated project inherits the same palette and layout template |
| **F11** | **Novelty misspend** | Clever navigation or custom controls that break standard keyboard/mouse expectations |
| **F12** | **Ornamental motion** | Entrance animations on every scroll section or parallax that ignores reduced motion |

## 4. Mandatory Render-and-Inspect Loop

Specification is not verification. Never call a visual task done from code alone:

1. **Render the live artifact** in a real browser (bound to `127.0.0.1`, never `0.0.0.0`).
2. **Inspect at both desktop (`1280×800`) and mobile (`390×844`)** viewports.
3. **Verify zero horizontal overflow:** check `document.documentElement.scrollWidth <= window.innerWidth` on mobile. Watch for CSS Grid `1fr` columns (use `minmax(0, 1fr)` + `min-width: 0` on code blocks and cards).
4. **Check every interactive state:** hover, focus, empty search, long strings, and button overlays on code blocks.
5. **Squint test & contrast check:** verify hierarchy survives a blur and every small label passes WCAG AA contrast.
6. **Subtract:** identify the three most decorative elements left and remove any that do not carry meaning.

Permitted fixes during critique are **remove, resize, re-rank, re-space, re-align, replace, or fix**. Never add new sections to solve a layout problem.
