# Test Infrastructure — Dialectica E2E Suite

> **Status**: **VERIFIED & READY** (Iteration 6 Unanimous 5/5 Gate PASS — Forensic Auditor `CLEAN`, Reviewer 1 `APPROVE`, Reviewer 2 `APPROVE`, Challenger 1 `0` open bugs, Challenger 2 `0` open bugs; `/home/antigravity/TEST_READY.md` published.)

## Test Philosophy

Dialectica's E2E test suite is **requirement-driven and opaque-box**: every assertion is derived exclusively from the original user request (`/home/antigravity/.agents/teamwork/ORIGINAL_REQUEST.md`), the frozen public interface contracts (`/home/antigravity/PROJECT.md`), and external platform specifications (Agent Skills open standard, `agentskills/skills-ref` `strictyaml`, OpenAI Codex `quick_validate.py` + `DiscoveryV2`, Google Antigravity progressive disclosure & Artifact CSP/`themechange` semantics, Karpathy LLM Wiki conventions, Obsidian Markdown hygiene, and Obsidian JSON Canvas Spec 1.0).

Tests NEVER depend on private helper names, internal JS symbols, or implementation shortcuts inside `/home/antigravity/dialectica/`. Every deliverable is verified strictly through its real external surface:
- Filesystem layout, UTF-8/no-BOM encoding, line budgets, pure-Python strict YAML validation + batched `/usr/bin/python3` PyYAML cross-check, Markdown link/table/tag hygiene, and strict JSON Canvas 1.0 geometry/schema/z-index validation.
- Real headless browser execution via **Playwright** (`/opt/pyenv/shims/python3` `3.12.16` + `playwright 1.65.2` + preinstalled Chromium `159.0` & Firefox `159.0` under `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`) against standalone HTML documents loaded via `file://` and `<iframe sandbox="allow-scripts" srcdoc="...">`, interacting strictly through the 41 frozen `data-testid` hooks, semantic DOM/ARIA attributes, keyboard events, WCAG contrast sampling, and exported `.md`/`.canvas`/`.json` artifacts.
- **Hard Anti-Fallback Firewall & `DIALECTICA_TARGET_ROOT`**: All E2E tests resolve deliverables via `DIALECTICA_TARGET_ROOT` (defaulting to `/home/antigravity`). There is **zero** silent fallback to synthetic fixtures and **zero** silent skips (`unittest.SkipTest`) — pointing the suite at a missing or incomplete target root fails loudly. The explicit self-verification harness (`verify_suite_mutations.py`, the ONLY file importing `helpers/synthetic_fixture.py`) validates the suite in isolated `chmod 700` temporary directories against a compliant synthetic positive fixture, an empty-directory control (`M00`), and 29 surgical single-defect negative mutants (`M01`–`M29`).

---

## Feature Inventory (`F01`–`F25`) & Verified Tier Allocation

| # | Feature | Milestone | Tier 1 Count | Tier 2 Count | Tier 3 Coverage |
|---|---|---|---:|---:|---|
| F01 | `<150`-Line Progressive `SKILL.md` & Safe Frontmatter | M1 | 6 | 9 | `SKILL.md` ↔ Instruments / `openai.yaml` / Mirror |
| F02 | Six Anti-Premodern Red Lines (`RL-1`..`RL-6`) | M1 | 6 | 5 | Zero-scorecard across Kernel, Cards, Wiki, Canvas & Demo |
| F03 | Caddie Invisible Routing (`球童隐形路由`) | M1 | 5 | 5 | Caddie routing ↔ Instrument `load_condition` & Section 1 |
| F04 | Non-Scoreboard Coaching Continuity | M1 | 5 | 5 | Coaching ↔ Wiki/Demo/Monks/Exports zero-verdict invariant |
| F05 | 1-Hop Relative Progressive Links & Main-Agent Invariant | M1 | 5 | 5 | 9 1-hop links ↔ files on disk; `SKILL.md` ↔ `I06` main-agent rule |
| F06 | Codex Sidecar Metadata (`agents/openai.yaml`) & Platform `README.md` | M1 | 6 | 6 | `openai.yaml` ↔ `SKILL.md` / `I01`; `README.md` ↔ canonical & mirror paths |
| F07 | Instrument 1: Semiotic, Pragmatic & Performative Dissection | M2 | 5 | 5 | `I01` `lens_id`/`lens_color_hex`/`canvas_color` ↔ Wiki/Canvas/HTML |
| F08 | Instrument 2: Conditioning & Mediation Tracing | M2 | 5 | 5 | `I02` `lens_id`/`lens_color_hex`/`canvas_color` ↔ Wiki/Canvas/HTML |
| F09 | Instrument 3: Immanent Critique, Binary Dissolution & Systemic Feedback | M2 | 5 | 5 | `I03` `lens_id`/`lens_color_hex`/`canvas_color` ↔ Wiki/Canvas/HTML |
| F10 | Instrument 4: Second-Order Observation, Enunciation & Marginal Symptom | M2 | 5 | 5 | `I04` `lens_id`/`lens_color_hex`/`canvas_color` ↔ Wiki/Canvas/HTML |
| F11 | Instrument 5: Problematization & Conceptual Engineering | M2 | 5 | 5 | `I05` `lens_id`/`lens_color_hex`/`canvas_color` ↔ Wiki/Canvas/HTML |
| F12 | Instrument 6: Dual Electric Monks Isolated Collision Protocol | M2 | 6 | 6 | `I06` main-agent rule, degradation & M6 colors ↔ HTML Monks + Canvas |
| F13 | Open Resource Universe & 3 Admission Gates | M3 | 5 | 5 | Sourcing gates & disclaimers ↔ all 6 Instrument Section 6 hooks |
| F14 | Live Academic Retrieval, 4-Tier Citation Hygiene & Offline Degradation | M3 | 6 | 5 | 4 epistemic tags ↔ Demo JSON & live Inspector display |
| F15 | Karpathy LLM Wiki Schema (Non-Premodern Adaptation) | M3 | 6 | 6 | `wiki-schema.md` frontmatter & hygiene ↔ HTML Wiki `.md` exporter |
| F16 | Obsidian JSON Canvas 1.0 Spec, Exemplar & No-Obsidian Fallback | M3 | 6 | 9 | Shared `validate_json_canvas_1_0` ↔ `sample-dialectica.canvas` & HTML exporter |
| F17 | Reusable Zero-CDN Dialectical Lens HTML Template | M4 | 6 | 6 | Template ↔ Demo byte-identical CSS/JS engine parity + `window.DIALECTICA_DATA` export |
| F18 | Previewable Live Demo with 3 Philosophical Presets | M4 | 6 | 6 | Demo presets ↔ Lens/Map/Monks/Wiki/Canvas pipelines + mirror parity |
| F19 | Multi-Lens Overlapping Span Highlighting & Inspector Panel | M4 | 6 | 6 | Preset + Lens filter + Overlapping Span + Inspector + Theme WCAG contrast |
| F20 | Interactive Inline SVG Tension & Mediation Map | M4 | 6 | 6 | Lens dimming + Zoom/Node detail + `themechange` + Mobile `360px` |
| F21 | Dual Electric Monks Collision Panel | M4 | 6 | 6 | Preset switch + Monks panel ↔ exported `.canvas` M6 group & Monk hexes |
| F22 | Live Custom Text & JSON Studio / Importer | M4 | 6 | 7 | Studio custom JSON/quick-create → Cross-tab sync & Wiki/Canvas exports |
| F23 | 1-Click Karpathy Wiki `.md` & JSON Canvas 1.0 `.canvas` Export Suite | M4 | 6 | 6 | Exported `.md`/`.canvas` ↔ shared Wiki/Canvas validators + sandbox fallback |
| F24 | Atelier Editorial Design System, Theme Sync & Responsive Accessibility | M4 | 6 | 6 | Theme toggle + `themechange` + Mobile `360px` + WCAG AA contrast + Keyboard nav |
| F25 | Dual-Platform Physical Mirror Sync & Whole-Project Readiness | M5 | 5 | 5 | `.agents/skills/dialectica/` ↔ `dialectica/` non-symlink SHA-256 parity across M1–M4 |
| **Total** | **25 Features (`F01`–`F25`)** | **M1–M5** | **140** | **145** | **28 Tier 3 Pairwise Tests** |

---

## Test Architecture

- **Primary Runtime**: `/opt/pyenv/shims/python3` (`3.12.16`, stdlib `unittest`, `playwright 1.65.2`, `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`). Do NOT use `/opt/pipx/bin/pytest`.
- **Supporting Validators**: Pure-Python strict YAML parser (`strictyaml` + Codex `quick_validate.py` rules) with batched `/usr/bin/python3` (`PyYAML 6.0.1`) cross-check, and `node --check` over stdin (`v22.23.5`) for inline `<script>` syntax validation.
- **Runner CLI**:
  ```bash
  /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py [--tier 1|2|3|4|all] [-v] [--failfast] [-k PATTERN] [--target-root PATH] [--json-report PATH]
  ```
  - Default `--tier all`, default target root `DIALECTICA_TARGET_ROOT` (`/home/antigravity`).
  - Exit code `0` iff `total_ran > 0` AND `fail == 0` AND `err == 0` AND `skip == 0` AND `unexpected_success == 0`.
- **Self-Verification Mutant Harness CLI** (isolated temp dirs, never touches `/home/antigravity/dialectica/`):
  ```bash
  /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/verify_suite_mutations.py
  ```
- **Performance Architecture**: Process-wide lazy `BrowserPool` (1 Chromium + 1 Firefox instance reused across modules, explicitly closed in `finally:` + `atexit`), zero `time.sleep()`/`wait_for_timeout()`, executing all **327 tests** in `< 60s`.

### Module Layout (30 Python Files under `/home/antigravity/tests/e2e/`)

```text
/home/antigravity/tests/e2e/
├── __init__.py
├── run_e2e.py                                  # Main 4-tier E2E runner CLI
├── verify_suite_mutations.py                   # Explicit 31-run Positive + M00 Empty + M01–M29 Mutant Harness
├── helpers/
│   ├── __init__.py
│   ├── paths.py                                # DIALECTICA_TARGET_ROOT resolver & physical mirror validator
│   ├── yaml_validator.py                       # Strict YAML (strictyaml + quick_validate.py + openai.yaml + Wiki) + batched PyYAML
│   ├── markdown_validator.py                   # 1-hop links, Obsidian table/tag hygiene, log.md, RL-1..RL-6, Caddie, Sourcing
│   ├── canvas_validator.py                     # Shared strict Obsidian JSON Canvas 1.0 validator
│   ├── html_static.py                          # HTMLParser extractor, Zero-CDN scan, node --check stdin, Template↔Demo parity
│   ├── browser_harness.py                      # Shared Chromium/Firefox BrowserPool, ErrorTrap, WCAG contrast, srcdoc sandbox + CSP
│   └── synthetic_fixture.py                    # Explicit-only synthetic positive builder & 29 negative mutators
├── tier1_features/                             # 140 tests (>= 125; >= 5/feature across F01–F25)
│   ├── __init__.py
│   ├── test_t1_kernel.py                       # F01–F06 (33 tests)
│   ├── test_t1_instruments.py                  # F07–F12 (31 tests)
│   ├── test_t1_protocols.py                    # F13–F16 (23 tests)
│   ├── test_t1_lens_ui.py                      # F17–F24 (48 tests)
│   └── test_t1_mirror.py                       # F25     (5 tests)
├── tier2_boundaries/                           # 145 tests (>= 125; >= 5/feature; Dual-Verification Pattern)
│   ├── __init__.py
│   ├── test_t2_kernel.py                       # F01–F06 (35 tests)
│   ├── test_t2_instruments.py                  # F07–F12 (31 tests)
│   ├── test_t2_protocols.py                    # F13–F16 (25 tests)
│   ├── test_t2_lens_ui.py                      # F17–F24 (49 tests)
│   └── test_t2_mirror.py                       # F25     (5 tests)
├── tier3_pairwise/                             # 28 tests (>= 25)
│   ├── __init__.py
│   ├── test_t3_skill_contracts.py              # 14 M1↔M2↔M3↔M4↔M5 skill/protocol seam tests
│   └── test_t3_html_parity.py                  # 14 HTML parity, exporter, UI coupling & mirror tests
└── tier4_scenarios/                            # 14 scenarios (>= 13)
    ├── __init__.py
    ├── test_t4_platforms.py                    # S01 Antigravity, S02 Codex, S14 Cross-Platform Batched Audit
    ├── test_t4_chromium.py                     # S03–S10 Chromium Desktop 1440×900 & Mobile 360×640 journeys
    └── test_t4_firefox_sandbox.py              # S11 Firefox Desktop, S12 Firefox Mobile Template, S13 Sandboxed srcdoc + CSP (Chromium & Firefox)
```

---

## Tier 4 Real-World Application Scenarios (`14` Scenarios)

1. **`S01` Antigravity Cold-Start Discovery & 4-Turn Progressive Workflow**: Physical non-symlink `.agents/skills/dialectica/` discovery → byte-0 `SKILL.md` frontmatter → `<150`-line kernel → progressive 1-hop loading of `I01`, `I06`, `sourcing-protocol.md`, `wiki-schema.md`, `sample-dialectica.canvas`, and zero-CDN `templates/dialectical-lens.html` → mirror SHA-256 parity.
2. **`S02` Codex Full Validation, `DiscoveryV2` & Main-Agent-Reads-I6 Simulation**: Codex `host_roots`/`loader` scan → `quick_validate.py` + `strictyaml` + PyYAML cross-check → `agents/openai.yaml` `DiscoveryV2` bilingual recall budget → 1-hop links & main-agent-reads-I6 invariant → standalone JS `node --check` & offline degradation.
3. **`S03` Chromium Desktop (`1440×900`) 3-Preset Lens & Overlapping Span Journey**: All 3 presets, overlapping multi-lens spans, stacked Inspector, Prev/Next stepping, keyboard `Enter`/`Space`, individual/clear-all/toggle-all lens controls.
4. **`S04` Chromium Desktop (`1440×900`) Interactive SVG Tension Map & Dual Electric Monks**: Inline SVG Bézier edges, `>=12px` labels, zoom in/out/reset, mouse & keyboard node detail sync, lens dimming, Monk A/B slots + Phase 3 Collision + zero scorecards across presets.
5. **`S05` Chromium Desktop (`1440×900`) Custom Text Workbench → Copy JSON → Re-Import Round-Trip**: Authoring custom passage/quote/annotation, live highlighting, clipboard `dialectica-lens/v1` JSON verification, modified re-import round-trip.
6. **`S06` Chromium Desktop (`1440×900`) Adversarial Studio Import, Malformed Rejection & XSS Neutralization**: Malformed/wrong-version/empty JSON rejection preserving prior valid state + multi-case import with 3-way overlaps, unmatched quote fallback tray, dangling map edge resilience, and XSS payload neutralization.
7. **`S07` Chromium Desktop (`1440×900`) 1-Click Karpathy Wiki `.md` Export Suite**: All 3 presets exported & validated against unified `wiki-schema.md` YAML frontmatter, Obsidian escaping/tag hygiene, clipboard copy parity, and modal dismissal.
8. **`S08` Chromium Desktop (`1440×900`) 1-Click Obsidian JSON Canvas 1.0 `.canvas` Export Suite**: All 3 presets exported & validated through the shared strict JSON Canvas 1.0 validator (16-char hex IDs, integer geometry, groups-first z-index, `>=420px` CJK width, `>=40px` margin zero overlap, string colors, zero dangling edges).
9. **`S09` Chromium Desktop (`1440×900`) Atelier Light/Dark Theme, Antigravity `themechange` & `:root` Isolation**: Host `:root` non-clobbering check, manual toggle, `prefers-color-scheme` dark bootstrap, synthetic Antigravity `themechange` live sync preserving navigation state, WCAG AA contrast `>= 4.5` in both themes.
10. **`S10` Chromium Mobile (`360×640`) Full Responsive Journey**: Zero horizontal overflow across all 4 tabs & open Export modals, preset switch, span inspection, SVG map legibility `>= 12px`, stacked Monk cards.
11. **`S11` Firefox Desktop (`1440×900`) Cross-Browser Full Demo Journey**: All 3 presets, overlapping spans, SVG map zoom/click, Monks, Wiki & Canvas exports passing strict validators, theme toggle, zero console/page/network errors.
12. **`S12` Firefox Mobile (`360×640`) Cross-Browser Template Bootstrap & Override Journey**: Embedded starter / empty-state recovery, `window.DIALECTICA_DATA` override precedence, Studio quick-create, Export modal validity, zero horizontal overflow.
13. **`S13` Sandboxed `srcdoc` (`sandbox="allow-scripts"`) + Strict CSP Fallback in BOTH Chromium & Firefox**: Opaque-origin `localStorage` immunity, zero downloads (`downloads == []`), working Export Preview & Copy Modal fallback on BOTH Template & Demo, zero external requests, zero console/page/unhandled-rejection errors.
14. **`S14` Cross-Platform Batched PyYAML, `node --check`, JSON Canvas 1.0 & Physical Mirror Audit**: Single batched `/usr/bin/python3` PyYAML cross-check across all YAML deliverables, `node --check` on both HTML engines, strict Canvas 1.0 validation, and full canonical↔mirror SHA-256 verification.

---

## Coverage Thresholds

| Metric | Required Minimum | Delivered & Self-Verified | Status |
|---|---:|---:|---|
| Tier 1 — Feature Coverage (`>= 5`/feature × 25) | `>= 125` | **140** (`5–6`/feature) | MET |
| Tier 2 — Boundary & Corner Cases (`>= 5`/feature × 25) | `>= 125` | **145** (`5–9`/feature) | MET |
| Tier 3 — Cross-Feature Pairwise Combinations | `>= 25` | **28** | MET |
| Tier 4 — Real-World Application Scenarios | `>= 13` | **14** | MET |
| **Total Suite Size** | **`>= 288`** | **327** | **MET** |
| Positive Fixture Execution Time | `< 60s` target | **`49.86s`–`52.64s`** unloaded (independently verified by Reviewer 1 r6; `51.97s` alt10 HTML by Challenger 2 r6) | **MET (VERIFIED)** |
| Anti-Vacuity Mutant Detection (`M00` + `M01`–`M29`) | `100%` | **`30/30`** (`0/327` empty-dir piped-`stderr` `0` `BlockingIOError` + `29/29` mutants caught; verified by Auditor r6 & Reviewer 1 r6) | **MET (VERIFIED)** |
| Real Completed M1–M4 Read-Only Mirror-Synced Sweep | `327/327` (`0` FP) | **`327/327 PASS`** (`0` fail, `0` err, `0` skip, exit `0`; independently verified by Reviewer 2 r6) | **MET (VERIFIED)** |
