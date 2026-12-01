# Dialectica Design System (`DESIGN.md`)

This document locks the visual world, information hierarchy, token system, interaction language, and hard engineering invariants for **Dialectical Lens HTML** (`dialectica/templates/dialectical-lens.html` and `dialectica/demo/dialectical-lens-demo.html`). Any future UI iteration MUST follow these rules so generated artifacts stay cohesive across releases.

---

## 1. Visual World & Product Character

- **Surface Mode:** Linear-caliber **Edge-to-Edge Split Workbench** paired with an optical "developing lens" reading canvas. No boxy card-in-card dashboard chrome.
- **Self-Explanatory UI First:** Every control communicates state and affordance visually (sliding active tab pill, monochrome filter strip with solid vs. hollow-dashed semantic dots, Focus-First passage illumination, hairline progress rail, living connected subgraph flow). Strip explanatory slogans, uppercase bilingual kickers, and instructional text walls.
- **Strict 3-Tier Information Pyramid:** Primary insight MUST visually dominate before supporting elaboration and quiet reference provenance—never flatten focus, detail, and citation metadata to the same visual weight.
- **Anti-Premodern Alignment:** Zero scorecards, zero star/letter ratings, zero numeric polarity meters. Visual energy conveys structural tension and focus, never evaluation or verdicts.

---

## 2. Information Architecture & Visual Priority

### A. Edge-to-Edge Split Workbench (`显影`)
- **Monochrome Filter Strip:** All 5 lens chips (`L1`–`L5`) stay calm neutral chrome; only the 6px semantic dot carries lens color (hollow dashed border when toggled off).
- **Focus-First Highlighting (Reading Column):** Open serene prose canvas (`62ch`, `16.5–17.5px`, `line-height: 2.08`). At rest, annotated spans show only a subtle whisper-quiet underline (`rgba(..., 0.42–0.45)`)—zero rainbow highlighter soup. Only the **active or hovered** span illuminates with a tinted background loupe (`--dl-l*-active`) and full-strength underline. `contextNote` sits demoted as a quiet footnote below the passage; `问题域重构` leads with numbered `01/02/03` reframed questions first (`newQuestion` → `conceptualMove` → muted `oldFrame`).
- **Sticky Anchored Inspector Rail (`3-Tier Pyramid`):** Sits flush against a `1px` vertical hairline on `--dl-rail` with independent internal scroll (`max-height: calc(100dvh - 49px); overflow-y: auto`):
  1. **Tier 1 (Focal Insight):** Compact lens badge + `18px` semibold title + promoted `deepCut` takeaway.
  2. **Tier 2 (Elaboration & Action):** Quiet anchor quote + supporting `summary` prose + elevated `追问` action card accented by the active lens dot.
  3. **Tier 3 (Quiet Reference & Collapsible Provenance):** Subdued `#tags` + 1-line interactive `来源 (N)` collapsible drawer showing surname preview, non-truncated verification status badge (`VERIFIED-PARAPHRASE`, etc.), and expand/collapse toggle (`展开 ▾` / `收起 ▴`) so citations stay accessible without crowding focal reading.

### B. Spatial Tension Map (`图谱`)
- **Above-the-Fold Split:** Clean dotted SVG canvas above a horizontal 2-column Node Detail strip (left: lens badge, node title & structural role; right: clickable `关联链路` peer navigation chips).

### C. Dual Electronic Monks (`双电子僧侣`)
- **Level 0 → Level 1 Cadence:** Open left-ruled Seed Question hero (`互盲隔离 · 零裁决` + protocol tag) sits directly below the case masthead without heavy box framing.
- **3-Tier Monk Cards (Warm Amber vs. Cool Cobalt):**
  1. **Tier 1:** Lead `coreThesis` (`15.5px` crisp ink).
  2. **Tier 2:** Tinted `自承代价` highlight box spotlighting the intellectual cost each paradigm explicitly accepts.
  3. **Tier 3:** Numbered `01 / 02 / 03` `钢化推演` supporting moves + dashed `承压边界` footer.
- **Asymmetric Phase 3 Collision Stage:** Full-width **Irreducible Axes** bipolar fracture tracks (Monk A vs. Monk B with center diamond notch, zero numeric scores) → 2-column diagnostics (`共享隐蔽前提` + `内在裂隙`) → full-width numbered `01 / 02 / 03` `对撞催生的新问题` launchpad.

---

## 3. Color & Surface Tokens

All tokens are scoped strictly under `.dl-app` / `.dl-app[data-theme="dark"]` (never `:root`, to protect host iframe/Artifact themes).

### Neutral Surfaces

| Role | Light (Architectural Porcelain) | Dark (Linear Obsidian) |
|---|---|---|
| Reading Canvas (`--dl-paper`) | `#FFFFFF` | `#08090B` |
| Inspector / Secondary Rail (`--dl-rail`) | `#F8F9FB` | `#0D0E11` |
| Elevated Card (`--dl-surface`) | `#FFFFFF` | `#101216` |
| Recessed Chrome (`--dl-subtle`) | `#F2F4F7` | `#16191F` |
| Hover / Active Surface (`--dl-elevated`) | `#E8ECF2` | `#1E222A` |
| Hairline Border (`--dl-border`) | `rgba(17, 19, 23, 0.085)` | `rgba(255, 255, 255, 0.08)` |
| Strong Hairline (`--dl-border-strong`) | `rgba(17, 19, 23, 0.16)` | `rgba(255, 255, 255, 0.15)` |
| Primary Ink (`--dl-ink`) | `#0F1115` | `#F3F4F6` |
| Secondary Body Ink (`--dl-ink-secondary`) | `#373D49` | `#C5CAD4` |
| Muted Metadata (`--dl-muted`) | `#555C6B` | `#939AA7` |
| Focus / Selection Accent (`--dl-focus`) | `#4E5AC6` | `#6E7BF2` |
| Primary CTA (`.dl-btn-primary`) | `#0F1115` / `#FFFFFF` (≥ 17:1) | `#F3F4F6` / `#08090B` (≥ 17:1) |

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

## 4. Typography, Lighting & Motion Thesis

- **Font Stack (Zero-CDN Native Precision):** `-apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Segoe UI", system-ui, sans-serif` for UI and reading; `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` strictly for JSON, filenames, verification badges, and mechanism IDs.
- **Curve:** Exponential ease-out `cubic-bezier(0.16, 1, 0.3, 1)` everywhere; no bouncy/elastic springs.
- **Chrome Budget:** Single 48px sticky glass topbar (`backdrop-filter: blur(14px)`) combining brand mark, sliding segmented tabs, case selector, and utility controls; 40px monochrome filter strip shown only on `显影` and `图谱`.
- **Optical Lens Aura & Progress:** Top atmospheric horizon radial gradient shifts hue (`--dl-aura-rgb`, `420ms`) to match the active annotation's lens (`L1`–`L5`), paired with a `2px` inspector progress rail and subtle rAF-throttled pointer spotlight sheen across specular glass-rimmed cards.
- **Shared-Element Continuity:** Segmented tab indicator slides via GPU `transform: translateX()` + `width` (`240ms`); inspector switches animate via subtle optical de-blur (`blur(3px) → 0`, `translateY(5px → 0)`, `200ms`).
- **Living Causal Graph (SVG):** Selecting a node illuminates its connected incoming/outgoing Bezier curves with directional flowing dashes (`dl-edge-flow`) and a pulsing concentric halo ring on the selected node while softening unrelated edges (non-dimmed nodes remain `opacity: 1`). Tightly packed coordinates auto-spread around centroid, and edge labels run collision-avoidance placement (`overlaps === 0`).
- **Keyboard Fluency:** `1`–`5` toggles L1–L5 lenses; `[` / `]` steps previous/next annotation; `Esc` closes export modal.
- **Reduced Motion:** `@media (prefers-reduced-motion: reduce)` collapses animation/transition durations, disables pointer spotlight and infinite SVG flow, while preserving immediate state and contrast feedback.

---

## 5. Hard Engineering Invariants & Explicit Bans

1. **100% Zero-CDN & Single-File:** No external `<link>`, `<script src>`, `@import`, or remote CSS `url()`.
2. **Engine Parity:** `dialectica/templates/dialectical-lens.html` and `dialectica/demo/dialectical-lens-demo.html` MUST remain byte-identical outside `<title>` and `<script type="application/json" id="dialectica-data">`.
3. **Contract Safety:** Preserve all 41 unique `data-testid` hooks, no `:root`, no `100vh`, no `innerHTML` / `localStorage` / `fetch`, zero horizontal overflow from `360px` to `1440px`, WCAG AA contrast (`≥ 4.5:1` general, `≥ 10.0:1` primary CTAs) across both themes, default `inspector-panel` innerText visibility of `title`, `promptQuestion`, and `sources[0].status`, and `impeccable detect` clean (`0` findings).
4. **Refused Anti-Patterns:** No rainbow full-bleed highlighting on unselected prose, no candy-colored filter pills, no boxy card-in-card chrome on the primary reading split, no rainbow header stripes, no thick `>1px` colored card slabs, no uppercase bilingual kickers above headings, no serif display chrome, no wavy/double spellcheck underlines on prose.
