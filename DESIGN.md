# Dialectica Design System (`DESIGN.md`)

This document locks the visual world, token system, interaction language, and hard engineering invariants for **Dialectical Lens HTML** (`dialectica/templates/dialectical-lens.html` and `dialectica/demo/dialectical-lens-demo.html`). Any future UI iteration MUST follow these rules so generated artifacts stay cohesive across releases.

---

## 1. Visual World & Product Character

- **Surface Mode:** Operate + Read precision instrument (Linear-inspired restraint paired with optical "developing lens" depth).
- **Self-Explanatory UI First:** Every control communicates its state and affordance visually (sliding active tab pill, solid vs. hollow-dashed filter dot, specular card rim, hairline progress bar, connected subgraph flow). Strip explanatory slogans, bilingual shouted kickers (`INSTRUMENT 5 · …`, `CORE THESIS`), and instructional walls of text.
- **Anti-Premodern Alignment:** Zero scorecards, zero star/letter ratings, zero numeric polarity meters. Visual energy conveys structural tension and focus, never evaluation or verdicts.

---

## 2. Color & Surface Tokens

All tokens are scoped strictly under `.dl-app` / `.dl-app[data-theme="dark"]` (never `:root`, to protect host iframe/Artifact themes).

### Neutral Surfaces

| Role | Light (Architectural Porcelain) | Dark (Linear Obsidian) |
|---|---|---|
| Canvas (`--dl-paper`) | `#FAFAFB` | `#07080A` |
| Primary Pane (`--dl-surface`) | `#FFFFFF` | `#0E1013` |
| Recessed Chrome (`--dl-subtle`) | `#F3F4F6` | `#15181D` |
| Hover / Elevated (`--dl-elevated`) | `#EAECEF` | `#1D2128` |
| Hairline Border (`--dl-border`) | `rgba(17, 19, 23, 0.085)` | `rgba(255, 255, 255, 0.085)` |
| Strong Hairline (`--dl-border-strong`) | `rgba(17, 19, 23, 0.155)` | `rgba(255, 255, 255, 0.155)` |
| Primary Ink (`--dl-ink`) | `#111317` (18.6:1) | `#F2F3F5` (17.2:1) |
| Muted Ink (`--dl-muted`) | `#525866` (≥ 6.4:1) | `#989EA8` (≥ 6.5:1) |
| Focus / Selection Accent (`--dl-focus`) | `#4E5AC6` | `#6E7BF2` |
| Primary CTA (`.dl-btn-primary`) | `#111317` on `#FFFFFF` (18.6:1) | `#F2F3F5` on `#0E1013` (17.2:1) |

### Five Semantic Lenses & Dual Electronic Monks (WCAG AA ≥ 4.5:1)

| Channel | Light Accent / Ink | Dark Accent / Ink |
|---|---|---|
| `L1` Semiotic Unpack | `#C9372C` / `#A12017` | `#F87171` / `#FCA5A5` |
| `L2` Mediation Trace | `#B45309` / `#873B04` | `#F59E0B` / `#FCD34D` |
| `L3` Immanent Break | `#0D7A5F` / `#095E48` | `#34D399` / `#6EE7B7` |
| `L4` Second-Order | `#3B5BDB` / `#2941AD` | `#818CF8` / `#B4BCFD` |
| `L5` Reframe Engine | `#7C3AED` / `#5D21C7` | `#C084FC` / `#DFB8FE` |
| Monk A (Warm Polarity) | `#C2410C` / `#9A3412` | `#FB923C` / `#FDBA74` |
| Monk B (Cool Polarity) | `#1D4ED8` / `#1D4ED8` | `#60A5FA` / `#93C5FD` |

---

## 3. Typography & Layout Rhythm

- **Font Stack (Zero-CDN Native Precision):** `-apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Segoe UI", system-ui, sans-serif` for UI and reading; `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` strictly for JSON, filenames, and mechanism identifiers.
- **Scale & Numerals:** Tight heading tracking (`-0.025em`), comfortable prose measure (`68ch`, `15.5–16px`, `line-height: 1.98`), `font-variant-numeric: tabular-nums` on all counters, dates, and zoom readouts.
- **Chrome Budget:** Single 52px sticky glass topbar (`backdrop-filter: blur(14px)`) combining brand mark, sliding segmented tabs, case selector, and utility controls; 38px filter strip shown only on `显影` and `图谱`.
- **Flat Layered Panes:** Never nest cards inside cards. Separate internal sections with `1px solid var(--dl-border)` hairlines and generous vertical rhythm.

---

## 4. Lighting, Micro-Interactions & Motion Thesis

- **Curve:** Exponential ease-out `cubic-bezier(0.16, 1, 0.3, 1)` everywhere; no bouncy/elastic springs.
- **Focal Moment — Optical Lens Aura:** Top atmospheric horizon radial gradient shifts hue (`--dl-aura-rgb`, `420ms`) to reflect the active annotation's lens (`L1`–`L5`), paired with a `1.5px` inspector progress rail and subtle rAF-throttled pointer spotlight sheen across specular glass-rimmed cards.
- **Shared-Element Continuity:** Segmented tab indicator slides via GPU `transform: translateX()` + `width` (`240ms`); inspector annotation changes animate via crisp optical de-blur (`blur(4px) → 0`, `translateY(6px → 0)`, `220ms`).
- **Living Causal Graph (SVG):** Selecting a node illuminates its connected incoming/outgoing Bezier curves with directional flowing dashes (`dl-edge-flow`) and a pulsing concentric halo ring on the selected node while softening unrelated edges (non-dimmed nodes remain `opacity: 1`). Tightly packed coordinates auto-spread around centroid, and edge labels run collision-avoidance placement (`overlaps === 0`).
- **Dual Electronic Monks Polarity Field:** Subtle opposing warm-amber vs. cool-cobalt top edge light washes Monk A and Monk B; Irreducible Axes feature a pure geometric bipolar fracture track (zero numeric indicators).
- **Keyboard Fluency:** `1`–`5` toggles L1–L5 lenses; `[` / `]` steps previous/next annotation; `Esc` closes export modal.
- **Reduced Motion:** `@media (prefers-reduced-motion: reduce)` collapses animation/transition durations, disables pointer spotlight and infinite SVG flow, while preserving immediate state and contrast feedback.

---

## 5. Hard Engineering Invariants & Explicit Bans

1. **100% Zero-CDN & Single-File:** No external `<link>`, `<script src>`, `@import`, or remote CSS `url()`.
2. **Engine Parity:** `dialectica/templates/dialectical-lens.html` and `dialectica/demo/dialectical-lens-demo.html` MUST remain byte-identical outside `<title>` and `<script type="application/json" id="dialectica-data">`.
3. **Contract Safety:** Preserve all 41 unique `data-testid` hooks, no `:root`, no `100vh`, no `innerHTML` / `localStorage` / `fetch`, zero horizontal overflow from `360px` to `1440px`, WCAG AA contrast (`≥ 4.5:1` general, `≥ 10.0:1` primary CTAs) across both themes, and `impeccable detect` clean (`0` findings).
4. **Refused Anti-Patterns:** No rainbow header stripes, no thick `>1px` colored `border-left` / `border-top` slabs on cards, no uppercase bilingual kickers above headings, no serif display chrome, no wavy/double spellcheck underlines on prose.
