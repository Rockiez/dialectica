# Project: Dialectica (Option A — Dual-Platform Non-Premodern Dialectical Agent Skill & Interactive Lens Demo)

## Architecture

Dialectica is architected as two cleanly decoupled layers packaged under the **Agent Skills open standard** for dual compatibility with **Google Antigravity** (App / CLI / IDE) and **OpenAI Codex** (CLI / Desktop / SDK):

1. **Core Kernel Layer (Stable, Structured, Strictly Non-Premodern)**:
   - `dialectica/SKILL.md` (`< 150` lines total, dual-validator safe YAML frontmatter): encodes the **6 Anti-Premodern Red Lines**, the **5-Stage Dialectical Skeleton + Instrument 6**, **Caddie Invisible Routing (`球童隐形路由`)** across 7 conversational states, and **1-hop relative progressive-disclosure links** to all 9 bundled resources.
   - `dialectica/agents/openai.yaml`: Codex UI & invocation sidecar metadata (with keyword-dense `short_description` to protect Codex `DiscoveryV2` trigger recall, `allow_implicit_invocation: true`, `$dialectica` default prompt, and 7-char hex `brand_color`).
   - `dialectica/references/instruments/01..06-*.md`: 6 on-demand dialectical instrument cards sharing a uniform 8-section anatomy, including Instrument 6 (**Dual Electric Monks**) with 3-phase hermetically isolated parallel subagent collision and 3-tier graceful degradation (native subagents → CLI subprocess → Single-Context Blind-Protocol Fallback).

2. **Open Intellectual Resource, Persistent Wiki & Visual顕影 Layer (Unbounded, Dynamic, Zero-CDN)**:
   - `dialectica/references/sourcing-protocol.md`: unbounded cross-disciplinary resource compass governed by **3 binary Admission Gates** (Non-Premodern, Structural Leverage, Assimilation-First & Empirical Fidelity), a **4-tier live academic retrieval ladder** (SEP, IEP, CrossRef, OpenAlex, arXiv ≤1 req/3s, PhilPapers/PhilArchive with preprint & HTTP-403 caveats), **4-tier epistemic attribution tags**, and offline/sandbox degradation.
   - `dialectica/references/wiki-schema.md` + `dialectica/demo/sample-dialectica.canvas`: **Karpathy LLM Wiki** 3-layer (`raw/` immutable, `wiki/` LLM-owned, schema) / 2-nav (`index.md`, grepable `log.md`) / 3-operation (Ingest, Query+file-back, Lint) architecture adapted for non-premodern dialectics (`wiki/aporias/`, non-verdict epistemic statuses, zero scorecards, anti-premodern lint checks, Obsidian Markdown hygiene), plus **Obsidian JSON Canvas Spec 1.0** emission rules and no-Obsidian Mermaid/HTML fallback.
   - `dialectica/templates/dialectical-lens.html` + `dialectica/demo/dialectical-lens-demo.html`: 100% self-contained **zero-CDN inline HTML/CSS/JS** interactive Dialectical Lens studio (Antigravity Artifact CSP-proof & offline `file://`-proof) sharing one versioned `dialectica-lens/v1` JSON schema, multi-lens overlapping XSS-safe span highlighting, interactive inline SVG Tension & Mediation map, Dual Electric Monks collision view, validating Custom Text/JSON Studio, 1-click Karpathy Wiki `.md` + JSON Canvas 1.0 `.canvas` exporters with sandboxed-iframe Preview Modal fallback, and Atelier Light/Dark theme sync.

3. **Dual-Platform Physical Discovery & Verification Architecture**:
   - Canonical portable deliverable lives at `/home/antigravity/dialectica/`.
   - Live auto-discovery physical mirror (NOT a symlink, avoiding the Antigravity 2.0 `.agents/skills/` directory-symlink bug) lives at `/home/antigravity/.agents/skills/dialectica/`, synced byte-identically to `/home/antigravity/dialectica/` in M5 and validated by parity tests.
   - All automated tests live cleanly outside `dialectica/` under `/home/antigravity/tests/` (`unit/` for per-milestone checks; `e2e/` for the requirement-driven opaque-box Tiers 1–4 suite + Tier 5 adversarial hardening).

---

## Feature Inventory

Every feature discovered during Step 0 Survey (`explorer_survey_1`, `spec_miner_survey_2`, `spec_miner_survey_3`) is assigned to a specific Milestone (0 unassigned):

| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| F01 | `<150`-Line Progressive `SKILL.md` & Safe Frontmatter | Exact uppercase `SKILL.md`, `< 150` lines total (`<= 149`), byte-0 `---` (no BOM), dual-validator safe YAML keys (`name`, `description` <= 1024 no `<`/`>`, optional `license`/`metadata` block-only; NO `compatibility`/`allowed-tools`, NO flow YAML, NO `[TODO:]`) | M1 | survey (O1, O2, O3, O5, O6) |
| F02 | Six Anti-Premodern Red Lines (RL-1..RL-6) | Operational enforcement rejecting (1) essentialism/teleology, (2) dogmatic refereeing/scoring/winner-loser verdicts, (3) transparent language, (4) linear moral attribution, (5) scholastic authority bullying, (6) vulgar compromise — with pre-output self-check & recovery | M1 | survey (O1, S3) |
| F03 | Caddie Invisible Routing (`球童隐形路由`) | 7-state conversational detector (`S1` Opening, `S2` Provocation, `S3` Stuck/Dogmatic Loop, `S4` Conceptual Collapse, `S5` Reflection, `S6` Deliberate Practice, `S7` Cross-Session), silently loading 1–2 instruments per turn in assimilation-first prose without mechanical stage-dumping | M1 | survey (O1, S3) |
| F04 | Non-Scoreboard Coaching Continuity | Preserves Dialectica's opening, sparring, reflection, micro-drill, and cross-session coaching vitality via structural diagnostics and blind-spot traces with explicit refusal of numeric grading / win-loss verdicts | M1 | survey (O1, S3) |
| F05 | 1-Hop Relative Progressive Links & Main-Agent Invariant | Direct 1-hop relative links from `SKILL.md` to all 9 bundled files (`references/instruments/01..06-*.md`, `references/sourcing-protocol.md`, `references/wiki-schema.md`, `templates/dialectical-lens.html`) with conditional triggers + Codex main-agent-reads-skill invariant | M1 | survey (O2, O5, S2) |
| F06 | Codex Sidecar Metadata (`agents/openai.yaml`) & Platform README | Valid `agents/openai.yaml` (`display_name`, keyword-dense `short_description`, `#RRGGBB` `brand_color`, `$dialectica` `default_prompt`, `allow_implicit_invocation: true`) + concise `dialectica/README.md` covering Antigravity & Codex installation, invocation, preview, and degradation | M1 | survey (O5, O6, S1, S2) |
| F07 | Instrument 1: Semiotic, Pragmatic & Performative Dissection | `references/instruments/01-semiotic-unpack.md` (uniform 8-section anatomy): signifier slippage, floating/empty signifiers, naturalized myth, speech-act force/felicity, presuppositions, supplements, Lens 1 mapping | M2 | survey (O1, S3) |
| F08 | Instrument 2: Conditioning & Mediation Tracing | `references/instruments/02-mediation-trace.md` (uniform 8-section anatomy): conditions of possibility, Foucault *dispositif*, technical milieus/tertiary retention (Simondon/Stiegler/Hui), Latour mediators, counterfactual perturbation, Lens 2 mapping | M2 | survey (O1, S3) |
| F09 | Instrument 3: Immanent Critique, Binary Dissolution & Systemic Feedback | `references/instruments/03-immanent-break.md` (uniform 8-section anatomy): Hegel/Adorno/Jaeggi determinate negation, binary reversal+displacement, cybernetic feedback loops/double bind/requisite variety (Bateson/Ashby/Meadows/Luhmann), Lens 3 mapping | M2 | survey (O1, S3) |
| F10 | Instrument 4: Second-Order Observation, Enunciation & Marginal Symptom | `references/instruments/04-second-order.md` (uniform 8-section anatomy): Luhmann/Spencer-Brown/von Foerster distinction & blind spot, Benveniste *énonciation* split, Lacan Four Discourses, Mannoni disavowal, Haraway/Fricker marginal symptom & epistemic exclusion, anti-*ad hominem* guardrail, Lens 4 mapping | M2 | survey (O1, S3) |
| F11 | Instrument 5: Problematization & Conceptual Engineering | `references/instruments/05-reframe-engine.md` (uniform 8-section anatomy): Foucault/Dewey problematization, Deleuze & Guattari concept creation, Haslanger/Cappelen/Carnap ameliorative conceptual engineering, scale shift, reflexive blind-spot check, Lens 5 mapping | M2 | survey (O1, S3) |
| F12 | Instrument 6: Dual Electric Monks Isolated Collision Protocol | `references/instruments/06-electric-monks.md` (uniform 8-section anatomy): 3-phase protocol (Asymmetric Paradigm Splitting → Hermetically Isolated Parallel Execution with anti-hedging seal & accepted costs → Non-Compromise Collision extracting Irreducible Axes & Shared Hidden Premises), Antigravity & Codex subagent templates (respecting Codex main-agent-reads-first rule), 3-tier degradation incl. Single-Context Blind-Protocol Fallback | M2 | survey (O1, O5, O7, S2, S3) |
| F13 | Open Resource Universe & 3 Admission Gates | `references/sourcing-protocol.md`: unbounded non-exhaustive cross-disciplinary compass + binary pass/fail Gate 1 (Non-Premodern), Gate 2 (Structural Leverage + Deletion Test), Gate 3 (Assimilation-First & Empirical Fidelity) with worked PASS and FAIL examples for every gate | M3 | survey (O1, S3) |
| F14 | Live Academic Retrieval, 4-Tier Citation Hygiene & Offline Degradation | `references/sourcing-protocol.md`: 4-tier retrieval ladder (SEP, IEP, CrossRef, OpenAlex, arXiv ≤1 req/3s, PhilPapers HTTP-403/Cloudflare & PhilArchive unrefereed-preprint caveats, primary archives), 4 epistemic attribution tags (`VERIFIED-QUOTE`, `VERIFIED-PARAPHRASE`, `MEMORY-CONCEPTUAL`, `WORKING-ANALOGY`), Antigravity/Codex/Offline sandbox degradation | M3 | survey (O1, S1, S2, S3) |
| F15 | Karpathy LLM Wiki Schema (Non-Premodern Adaptation) | `references/wiki-schema.md`: 3 layers (`raw/` immutable, `wiki/` LLM-owned across `sources/`, `concepts/`, `mediations/`, `aporias/`, `reframings/`, schema), 2 nav files (`index.md`, grepable `log.md` `## [YYYY-MM-DD] <op> \| <Title>`), 3 ops (Ingest fan-out, Query + file-back, Lint + anti-premodern checks), unified non-verdict YAML frontmatter, Obsidian Markdown escaping (`[[Page\|Alias]]` in tables, filename-based wikilinks, non-numeric `#tags`) | M3 | survey (O1, O9, O11, S2) |
| F16 | Obsidian JSON Canvas 1.0 Spec, Exemplar & No-Obsidian Fallback | `references/wiki-schema.md` + `dialectica/demo/sample-dialectica.canvas`: strict JSON Canvas 1.0 schema (groups-first ascending z-index, integer coords/dims, unique 16-char lowercase hex IDs, string `"1"`–`"6"` preset mapping + hex, `subpath` starting with `#`, 1.5× CJK widths, real `\n`, zero dangling edges) + Mermaid/Markdown & Dialectical Lens HTML fallback when Obsidian is absent | M3 | survey (O1, O10, O11, S1, S2) |
| F17 | Reusable Zero-CDN Dialectical Lens HTML Template | `dialectica/templates/dialectical-lens.html`: 100% self-contained single-file HTML5 + inline CSS + inline JS (zero external CDN/fonts; Antigravity CSP-proof & offline `file://`-proof), versioned `dialectica-lens/v1` schema (`window.DIALECTICA_DATA` → `<script type="application/json" id="dialectica-data">` → graceful empty state) | M4 | survey (O1, O7, S1, S2, S3) |
| F18 | Previewable Live Demo with 3 Philosophical Presets | `dialectica/demo/dialectical-lens-demo.html`: identical engine as template, pre-populated with 3 rich switchable presets (AI Alignment & Governance, Meritocracy & Fairness, Attention Economy & Free Choice) — each with all 5 lenses (>=2 annotations/lens, >=10/case, >=2 overlapping multi-lens spans), >=7-node >=8-edge Tension Map, complete Electric Monks collision, >=3 reframes, verified tagged citations, zero scores/verdicts | M4 | survey (O1, S3) |
| F19 | Multi-Lens Overlapping Span Highlighting & Inspector Panel | Deterministic boundary-splitting highlighter supporting single & overlapping multi-lens spans (`data-lenses="1,3"`), mineral pigment + distinct underline styles + indicator dots, XSS-safe DOM text rendering, unmatched quote fallback tray, lens filter toggles (`aria-pressed`), stacked Inspector panel with Prev/Next stepping & keyboard activation | M4 | survey (S3) |
| F20 | Interactive Inline SVG Tension & Mediation Map | Responsive inline `<svg>` (`data-testid="tension-map-svg"`) with typed nodes, curved Bézier directional polarity edges, `>=12px` labels with halo, zoom/reset controls, lens-filter dimming, clickable/focusable nodes syncing Node Detail Card | M4 | survey (O7, S3) |
| F21 | Dual Electric Monks Collision Panel | Dedicated interactive panel (`data-testid="electric-monks-panel"`) showing sealed seed question, isolation badge, side-by-side Monk A / Monk B steelman cards (paradigm, thesis, steelman moves, accepted costs, stress boundary), Phase 3 Collision Synthesis blocks (irreducible axes, shared hidden premises, immanent fractures, reframes), zero scoreboard | M4 | survey (S3) |
| F22 | Live Custom Text & JSON Studio / Importer | Interactive workbench (`data-testid="studio-panel"`) for creating custom passages + multi-lens annotations in-browser, importing/pasting/uploading `dialectica-lens/v1` JSON with strict validation & visible inline errors (`data-testid="studio-error"`) preserving existing valid state, XSS protection, and 1-click Copy Current Case JSON | M4 | survey (S3) |
| F23 | 1-Click Karpathy Wiki `.md` & JSON Canvas 1.0 `.canvas` Export Suite | Client-side exporters emitting unified Karpathy Wiki `.md` (exact `wiki-schema.md` frontmatter + `[[wikilinks]]`) and strictly valid JSON Canvas 1.0 `.canvas` (via `JSON.stringify`, groups-first z-index, integer geometry, 16-char hex IDs, 1.5× CJK widths, validated edges) with BOTH Blob download AND sandboxed-iframe Export Preview & Copy Modal (`data-testid="export-modal"`) fallback | M4 | survey (O7, O10, S2, S3) |
| F24 | Atelier Editorial Design System, Theme Sync & Responsive Accessibility | Atelier Paper Light / Midnight Study Dark scoped under `.dl-app[data-theme]` (syncing Antigravity `themechange` & `prefers-color-scheme` without overriding host `:root`), archival serif/humanist sans/mono typography, zero `100vh` traps, zero horizontal overflow across `360px`–`1440px`, WCAG contrast, ARIA landmarks & keyboard navigation | M4 | survey (O7, S1, S2, S3) |
| F25 | Dual-Platform Physical Mirror Sync & Whole-Project E2E + Tier 5 Verification | Physical copy mirror `/home/antigravity/.agents/skills/dialectica/` synced byte-identically to `/home/antigravity/dialectica/` (NO symlinks), passing 100% of E2E Tiers 1–4 tests + Phase 2 Tier 5 white-box adversarial hardening + whole-project Forensic Audit | M5 | survey (O5, O7, O8, S1, S2) |

---

## Milestones

| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Core Kernel, Platform Metadata & Packaging | `SKILL.md` (<150 lines), `agents/openai.yaml`, `README.md`, unit tests (`F01`–`F06`) | none | DONE (R3 5/5 PASS, Auditor CLEAN, 53/53 OK, 122 lines) |
| M2 | Six Dialectical Instrument Cards (`01..06`) | `references/instruments/01..06-*.md`, unit tests (`F07`–`F12`) | none | DONE (R3 5/5 PASS, Auditor CLEAN, 24/24 OK) |
| M3 | Open Sourcing Protocol, LLM Wiki Schema & Canvas Exemplar | `references/sourcing-protocol.md`, `references/wiki-schema.md`, `demo/sample-dialectica.canvas`, unit tests (`F13`–`F16`) | none | DONE (R3 5/5 PASS, Auditor CLEAN, 71/71 OK) |
| M4 | Interactive Dialectical Lens Engine & 3-Preset Live Demo | `templates/dialectical-lens.html`, `demo/dialectical-lens-demo.html`, unit tests (`F17`–`F24`) | none | DONE (R5 5/5 PASS, Auditor CLEAN, 22/22 OK, 1816/1816 WCAG AA) |
| E2E | Parallel E2E Testing Track (Tiers 1–4 Opaque-Box Suite) | `TEST_INFRA.md`, `tests/e2e/**` (Tiers 1–4 covering all 25 features), `TEST_READY.md` | none | DONE (R6 5/5 PASS, Auditor CLEAN, 327 tests: 140/145/28/14, `TEST_READY.md` published) |
| M5 | Final Milestone: Mirror Sync, Phase 1 (E2E Tiers 1–4) & Phase 2 (Tier 5 Adversarial Hardening) | Sync `/home/antigravity/.agents/skills/dialectica/`, pass 100% E2E Tiers 1–4 sequentially, then Tier 5 white-box adversarial hardening + whole-project Forensic Audit (`F25`) | M1, M2, M3, M4, E2E (`TEST_READY.md`) | DONE (Phase 1 T1–T4 327/327 + Phase 2 Tier 5 19/19 + Unit 170/170 = **516/516 PASS**, 36/36 white-box findings closed, Whole-Project Forensic Audit **CLEAN**, Confirmation Challengers **NO_REMAINING_GAPS**) |

---

## Interface Contracts

All milestones MUST conform strictly to these frozen cross-module contracts so parallel modules integrate with zero friction:

### 1. Skill Root & Relative 1-Hop Link Contract (`M1 ↔ M2, M3, M4`)
`dialectica/SKILL.md` MUST directly link (1-hop, relative to skill root, no leading `/`, no `.agents/skills/dialectica/` prefix) to ALL 10 exact paths:
1. `references/instruments/01-semiotic-unpack.md`
2. `references/instruments/02-mediation-trace.md`
3. `references/instruments/03-immanent-break.md`
4. `references/instruments/04-second-order.md`
5. `references/instruments/05-reframe-engine.md`
6. `references/instruments/06-electric-monks.md`
7. `references/sparring-protocol.md`
8. `references/sourcing-protocol.md`
9. `references/wiki-schema.md`
10. `templates/dialectical-lens.html`

### 2. `SKILL.md` Frontmatter & `agents/openai.yaml` Dual-Validator Contract (`M1`)
- `SKILL.md` starts at byte 0 with `---\n` (UTF-8, no BOM).
- Allowed frontmatter keys ONLY: `name`, `description`, `license`, `metadata` (block-style flat `map<string, string>`). **Forbidden**: `compatibility`, `allowed-tools`, YAML flow `{}`/`[]`, unquoted `: `, `<` or `>` inside `description`, non-fenced `[TODO:...]` anywhere in body.
- `name: dialectica` (exact ASCII `^[a-z0-9-]+$` matching folder name `dialectica`).
- `description`: 1–1024 chars (target 240–420 chars), bilingual ZH+EN triggers + explicit anti-scoring boundary.
- Total line count of `dialectica/SKILL.md`: strictly `< 150` lines (`<= 149` lines via `wc -l`).
- `dialectica/agents/openai.yaml`: valid YAML with `interface.display_name` ("Dialectica"), keyword-dense `interface.short_description` (70–180 chars covering ZH+EN triggers so Codex DiscoveryV2 never loses recall), `interface.brand_color: "#B5432A"` (exact 7-char `#RRGGBB`), `interface.default_prompt` explicitly containing `$dialectica`, `policy.allow_implicit_invocation: true`; omit `icon_small`/`icon_large` and `dependencies`.

### 3. Uniform 8-Section Instrument Card Contract (`M2 ↔ M1, M3, M4`)
Every file `dialectica/references/instruments/01..06-*.md` MUST start with a YAML metadata frontmatter or fenced metadata block defining `instrument_id` (`I01`–`I06`), `slug`, `stage_label`, `lens_id` (`1`..`5` or `monks`), `lens_color_hex`, `canvas_color` (`"3"`, `"2"`, `"1"`, `"6"`, `"4"`, `"6"`), `primary_operation`, `load_condition`, followed by these exact 8 `##` headings:
1. `## 1. 触发信号 (Trigger Signals)`
2. `## 2. 核心操作 (Core Operation)`
3. `## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)`
4. `## 4. 分步解剖动作 (Step-by-Step Analytical Moves)`
5. `## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)`
6. `## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)` — MUST include explicit non-exhaustive disclaimer linking `references/sourcing-protocol.md`
7. `## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)` — exact JSON keys matching `dialectica-lens/v1` and `wiki-schema.md`
8. `## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)` — Antigravity, Codex, and minimal/offline behavior (for `06-electric-monks.md`, includes Codex main-agent-reads-first rule + 3-tier subagent/CLI/single-context blind quarantine degradation)

### 4. Unified Karpathy LLM Wiki Frontmatter & File Structure Contract (`M3 ↔ M4`)
Both `references/wiki-schema.md` AND the Markdown Wiki exporter inside `dialectical-lens.html` MUST emit/specify this exact YAML frontmatter schema:
```yaml
---
title: "<Title>"
slug: "<kebab-slug>"
type: reframing                  # enum: source | concept | mediation | aporia | reframing
epistemic_status: provisional    # enum: situated | contested | provisional | reframed (NO scores/verdicts)
domain: "<Domain Tag>"
lenses:
  - L1-semiotic
  - L2-mediation
  - L3-immanent
  - L4-second-order
  - L5-reframe
sources: []
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags:
  - dialectica
---
```
- Karpathy 3 layers: `raw/` (`raw/sources/`, optional `raw/dialogues/`, `raw/assets/` — strictly immutable), `wiki/` (`sources/`, `concepts/`, `mediations/`, `aporias/`, `reframings/`, `canvases/`, `index.md`, `log.md`), and schema (`references/wiki-schema.md`).
- `log.md` entry prefix MUST be unix-grepable: `## [YYYY-MM-DD] <ingest|query|lint> | <Title>`.
- Obsidian Markdown hygiene: `[[filename]]` or `[[filename|Display]]` (never bare alias), `[[filename\|Alias]]` escaped inside tables, valid non-numeric tags (at least 1 non-digit char).

### 5. Unified Obsidian JSON Canvas 1.0 Contract (`M3 ↔ M4`)
Enforced across `references/wiki-schema.md`, `dialectica/demo/sample-dialectica.canvas`, and `dialectical-lens.html`'s `.canvas` exporter:
- UTF-8 JSON serialized strictly via `JSON.stringify` / `json.dumps(..., ensure_ascii=False, indent=2)` with top-level `"nodes": [...]` and `"edges": [...]`.
- Every `id` matches `^[0-9a-f]{16}$` and is globally unique across `nodes ∪ edges`.
- Every node has required `id`, `type` (`"text"|"file"|"link"|"group"`), strict integer `x`, `y`, `width` (`>0`), `height` (`>0`).
- Type-specific required fields: `text` (`text` string using real `\n`, never literal `\\n`), `file` (`file` string; optional `subpath` MUST start with `#`), `link` (`url` string), `group` (optional `label`, `background`, `backgroundStyle` ∈ `{"cover","ratio","repeat"}`).
- **Z-index ordering**: Every `group` node appears at a lower array index in `nodes[]` than every child node spatially enclosed inside it.
- **Zero sibling overlap** (non-group cards have disjoint bounding boxes with `>= 40px` margin); CJK text cards use `>= 420px` width (1.5× CJK rule).
- **Unified Dialectica Color Mapping** (`canvasColor` MUST be string `"1"`–`"6"` or 7-char `"#RRGGBB"`, NEVER integer):
  - `"3"` (yellow): Lens 1 Semiotic (`L1`, `#B5432A`)
  - `"2"` (orange): Lens 2 Mediation (`L2`, `#9A6515`)
  - `"1"` (red): Lens 3 Immanent Critique / Aporia (`L3`, `#256B52`)
  - `"6"` (purple): Lens 4 Second-Order Observation (`L4`, `#2B547E`) & Electric Monks Collision group (`M6`)
  - `"4"` (green): Lens 5 Reframing / Concept Engineering (`L5`, `#7A355B`)
  - `"5"` (cyan): Source Passage / Primary Sources
  - `"#8C4A27"` (Monk A) & `"#2C4D75"` (Monk B): Electric Monk cards inside the M6 group
- Every edge has unique `id`, valid `fromNode` & `toNode` in `nodes[]`, optional `fromSide`/`toSide` ∈ `{"top","right","bottom","left"}`, optional `fromEnd`/`toEnd` ∈ `{"none","arrow"}`, optional `color`, optional `label`. Zero `null`/`undefined`/non-spec keys.

### 6. `dialectica-lens/v1` HTML Data Payload & Test-Hook DOM Contract (`M4 ↔ E2E`)
- Loading precedence: `window.DIALECTICA_DATA` → `<script type="application/json" id="dialectica-data">` → graceful empty state.
- Schema fields: `schemaVersion: "dialectica-lens/v1"`, `locale`, `activeCaseId`, `cases[]` (each with `id`, `title`, `subtitle`, `domainTag`, `createdAt`, `sourcePassage: { contextNote, paragraphs: [{ id, text }] }`, `annotations: [{ id, lens (1..5), paragraphId, quote, startOffset?, endOffset?, title, mechanism, summary, deepCut, promptQuestion, conceptTags[], sources: [{ author, work, year, status, note, url? }] }]`, `tensionMap: { nodes: [{ id, label, category, lens, detail, x, y }], edges: [{ id, from, to, relation, polarity }] }`, `electricMonks: { seedQuestion, isolationMode, isolationNotice, monkA, monkB, collision }`, `reframePrompts: [{ id, oldFrame, newQuestion, conceptualMove }]`, `wikiMeta: { slug, tags[], relatedConcepts[] }`).
- **Required Stable DOM `data-testid` Contract** (for deterministic Playwright E2E testing across Template & Demo):
  - `data-testid="case-selector"` (preset / custom case switcher)
  - `data-testid="tab-lens"`, `data-testid="tab-map"`, `data-testid="tab-monks"`, `data-testid="tab-studio"` (view navigation tabs)
  - `data-testid="lens-toggle-1"` through `data-testid="lens-toggle-5"` (each with `aria-pressed="true"|"false"`), plus `data-testid="lens-toggle-all"` and `data-testid="lens-clear-all"`
  - `data-testid="source-passage"` (annotated reading canvas; spans use `<mark class="dl-span" data-lenses="..." data-ann-ids="..." tabindex="0" role="button">`)
  - `data-testid="inspector-panel"` (annotation details, mechanism tag, Socratic prompt, tagged sources, Prev/Next buttons `data-testid="inspector-prev"` / `data-testid="inspector-next"`)
  - `data-testid="tension-map-svg"` (interactive SVG graph + `data-testid="map-zoom-in"`, `data-testid="map-zoom-out"`, `data-testid="map-zoom-reset"`, `data-testid="map-node-detail"`)
  - `data-testid="electric-monks-panel"` (Monk A, Monk B, Phase 3 Collision blocks)
  - `data-testid="studio-panel"`, `data-testid="studio-json-input"`, `data-testid="studio-import-btn"`, `data-testid="studio-error"`, `data-testid="studio-copy-json-btn"`, plus quick-create text workbench controls (`data-testid="studio-title-input"`, `data-testid="studio-text-input"`, `data-testid="studio-quote-input"`, `data-testid="studio-lens-select"`, `data-testid="studio-summary-input"`, `data-testid="studio-create-btn"`)
  - `data-testid="export-wiki-btn"`, `data-testid="export-canvas-btn"`, `data-testid="export-modal"`, `data-testid="export-textarea"`, `data-testid="export-copy-btn"`, `data-testid="export-download-btn"`, `data-testid="export-close-btn"`
  - `data-testid="theme-toggle"` (toggles `.dl-app[data-theme="light"|"dark"]`)
- **Zero External CDN Invariant**: Zero `<script src=...>`, `<link href=...>`, `@import url(...)`, or remote asset URLs in `templates/dialectical-lens.html` and `demo/dialectical-lens-demo.html`.
- **Engine Parity Invariant**: `dialectica/templates/dialectical-lens.html` and `dialectica/demo/dialectical-lens-demo.html` share the exact same CSS and JavaScript engine (differing only in `<title>` and `<script type="application/json" id="dialectica-data">`).

---

## Code Layout & Exclusive Milestone File Ownership

```text
/home/antigravity/
├── PROJECT.md                                          # Project Orchestrator (shared architecture & contracts)
├── TEST_INFRA.md                                       # E2E Track Orchestrator
├── TEST_READY.md                                       # E2E Track Orchestrator (published upon E2E completion)
├── dialectica/                                         # Canonical Option A Skill Package
│   ├── SKILL.md                                        # [M1] Core entry (<150 lines)
│   ├── README.md                                       # [M1] Dual-platform install & preview guide
│   ├── agents/
│   │   └── openai.yaml                                 # [M1] Codex UI & policy sidecar metadata
│   ├── references/
│   │   ├── instruments/
│   │   │   ├── 01-semiotic-unpack.md                   # [M2]
│   │   │   ├── 02-mediation-trace.md                   # [M2]
│   │   │   ├── 03-immanent-break.md                    # [M2]
│   │   │   ├── 04-second-order.md                      # [M2]
│   │   │   ├── 05-reframe-engine.md                    # [M2]
│   │   │   └── 06-electric-monks.md                    # [M2]
│   │   ├── sparring-protocol.md                        # [M1/Arena] Adversarial Arena, 6-axis controls, direct-blade theory, 6-dim diagnostics & 5-min drills
│   │   ├── sourcing-protocol.md                        # [M3]
│   │   └── wiki-schema.md                              # [M3]
│   ├── templates/
│   │   └── dialectical-lens.html                       # [M4]
│   └── demo/
│       ├── dialectical-lens-demo.html                  # [M4]
│       └── sample-dialectica.canvas                    # [M3]
├── .agents/
│   └── skills/
│       └── dialectica/                                 # [M5] Physical byte-identical mirror of /home/antigravity/dialectica/ (NO symlinks)
└── tests/                                              # Kept cleanly outside dialectica/
    ├── unit/
    │   ├── test_m1_kernel.py                           # [M1]
    │   ├── test_m2_instruments.py                      # [M2]
    │   ├── test_m3_protocols.py                        # [M3]
    │   └── test_m4_lens_ui.py                          # [M4]
    └── e2e/                                            # [E2E] Requirement-driven Tiers 1–4 + [M5] Tier 5 hardening
```

## Verification Toolchain Invariant (Verified in Step 0 Survey)
- **Playwright + `unittest` Python**: `/opt/pyenv/shims/python3` (`3.12.16`, has `playwright 1.65.2` + preinstalled Chromium `159.0` / Firefox `159.0` / WebKit `27.2` under `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`). **Do NOT assume `/opt/pipx/bin/pytest` can import `playwright` or `yaml`** (isolated pipx venv).
- **YAML parsing**: `/usr/bin/python3` (has `PyYAML`) and `/usr/bin/yq` (`3.1.0`, YAML→JSON) — invokable cleanly via subprocess from `/opt/pyenv/shims/python3` tests, or pure-Python strict YAML frontmatter validator mirroring `strictyaml` + Codex `quick_validate.py`.
- **JSON & JS syntax**: `jq 1.7`, `check-jsonschema 0.39.0`, `node v22.23.5` (`node --check` on extracted inline `<script>` JS).
