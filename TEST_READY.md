# TEST READY — Dialectica Opaque-Box E2E Suite (Tiers 1–4)

> **Status**: **VERIFIED & READY FOR M5 PHASE 1** (Iteration 6 Unanimous 5/5 Verification Gate **PASS** — Forensic Auditor `CLEAN`, Both Reviewers `APPROVE`, Both Challengers `0` Open Bugs / `0` Open Failures)
> **Published**: `2026-11-28T16:43:00Z`
> **Living Test Infrastructure Index**: [`/home/antigravity/TEST_INFRA.md`](file:///home/antigravity/TEST_INFRA.md)
> **Suite Root**: `/home/antigravity/tests/e2e/` (`30` Python files, `327` unique opaque-box tests, `41/41` frozen `data-testid` hooks)

---

## 1. Exact Test Runner Commands (For M5 Phase 1)

### Primary 4-Tier E2E Runner CLI
```bash
/opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py [--tier 1|2|3|4|all] [-v] [--failfast] [-k PATTERN] [--target-root PATH] [--json-report PATH]
```

- **Default invocation (runs all 4 tiers sequentially against `/home/antigravity`)**:
  ```bash
  /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py
  ```
- **Sequential tier-by-tier execution (recommended for M5 Phase 1)**:
  ```bash
  /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py --tier 1
  /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py --tier 2
  /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py --tier 3
  /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py --tier 4
  /opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py --tier all --json-report /tmp/dialectica_m5_e2e_report.json
  ```
- **Runtime & Environment**:
  - **Python**: `/opt/pyenv/shims/python3` (`3.12.16`, stdlib `unittest`, `playwright 1.65.2`, `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright` with preinstalled Chromium `159.0` & Firefox `159.0`). **Do NOT use `/opt/pipx/bin/pytest`.**
  - **Target Root Resolution**: Defaults to `DIALECTICA_TARGET_ROOT` env var, or `/home/antigravity` if unset (`--target-root` overrides the env var). Zero silent fallback to synthetic fixtures and zero silent skips.
  - **Exit Code Contract**: Exits `0` **iff** `total_ran > 0` AND `fail == 0` AND `err == 0` AND `skip == 0` AND `unexpected_success == 0`; exits `1` otherwise. Piped-`stderr` safe (`os.set_blocking(fd, True)` restored after Playwright init; verified with `430 KiB` piped `stderr` bursts and `0` `BlockingIOError`).
  - **Unloaded Full-Suite Wall Time**: **`49.86s`–`52.64s`** (`< 60s` target).

### Self-Verification Mutant Harness CLI (Optional Sanity Re-Check)
```bash
/opt/pyenv/shims/python3 /home/antigravity/tests/e2e/verify_suite_mutations.py
```
Runs 31 isolated executions in `chmod 700` temp dirs (Positive `327/327`, `M00` Empty-Dir Control, `M01`–`M29` single-defect negative mutants) without touching `/home/antigravity/dialectica/`.

---

## 2. Exact Verified Tier 1–4 Counts

| Tier | Package | Required Minimum | Delivered & Verified | Modules |
|---|---|---:|---:|---|
| **Tier 1 — Feature Coverage** | `tests/e2e/tier1_features/` | `>= 125` (`>= 5`/feature) | **140** (`5–6`/feature) | `test_t1_kernel` (`33`), `test_t1_instruments` (`31`), `test_t1_protocols` (`23`), `test_t1_lens_ui` (`48`), `test_t1_mirror` (`5`) |
| **Tier 2 — Boundary & Corner Cases** | `tests/e2e/tier2_boundaries/` | `>= 125` (`>= 5`/feature) | **145** (`5–9`/feature) | `test_t2_kernel` (`35`), `test_t2_instruments` (`31`), `test_t2_protocols` (`25`), `test_t2_lens_ui` (`49`), `test_t2_mirror` (`5`) |
| **Tier 3 — Cross-Feature Pairwise** | `tests/e2e/tier3_pairwise/` | `>= 25` | **28** | `test_t3_skill_contracts` (`14`), `test_t3_html_parity` (`14`) |
| **Tier 4 — Real-World Scenarios** | `tests/e2e/tier4_scenarios/` | `>= 13` | **14** (`S01`–`S14`) | `test_t4_platforms` (`3`), `test_t4_chromium` (`8`), `test_t4_firefox_sandbox` (`3`) |
| **GRAND TOTAL** | `tests/e2e/` (`30` `.py` files) | **`>= 288`** | **327** | **15 test modules + 7 helpers + `run_e2e.py` + `verify_suite_mutations.py` + 6 `__init__.py`** |

---

## 3. Complete Feature Coverage Checklist (`F01`–`F25`)

Every one of the 25 features defined in [`/home/antigravity/PROJECT.md`](file:///home/antigravity/PROJECT.md) is verified across Tiers 1–4 with `>= 5` Tier 1 and `>= 5` Tier 2 tests:

| # | Feature | Milestone | Tier 1 | Tier 2 | Tier 3 Pairwise | Tier 4 Scenarios | Status |
|---|---|---|---:|---:|---|---|---|
| **F01** | `<150`-Line Progressive `SKILL.md` & Safe Frontmatter | M1 | 6 | 9 | `P01`–`P05` (`SKILL.md` ↔ Instruments / `openai.yaml` / Mirror) | `S01`, `S02`, `S14` | COVERED |
| **F02** | Six Anti-Premodern Red Lines (`RL-1`..`RL-6`) | M1 | 6 | 5 | `P07`, `H06` (Zero-scorecard across Kernel, Cards, Wiki, Canvas, Demo, Exports) | `S01`, `S02`, `S04`, `S07` | COVERED |
| **F03** | Caddie Invisible Routing (`球童隐形路由`) | M1 | 5 | 5 | `P02`, `P06` (7-state Caddie ↔ Instrument `load_condition` & Section 1) | `S01`, `S02` | COVERED |
| **F04** | Non-Scoreboard Coaching Continuity | M1 | 5 | 5 | `P07`, `H06` (Coaching ↔ Wiki/Demo/Monks/Exports zero-verdict invariant) | `S01`, `S02`, `S04` | COVERED |
| **F05** | 1-Hop Relative Progressive Links & Main-Agent Invariant | M1 | 5 | 5 | `P01`, `P05` (9 1-hop links ↔ disk; `SKILL.md` ↔ `I06` main-agent rule) | `S01`, `S02` | COVERED |
| **F06** | Codex Sidecar Metadata (`agents/openai.yaml`) & `README.md` | M1 | 6 | 6 | `P03`, `P04`, `P14` (`openai.yaml` ↔ `SKILL.md` / `I01`; `README.md` ↔ mirror) | `S02`, `S14` | COVERED |
| **F07** | Instrument 1: Semiotic, Pragmatic & Performative Dissection | M2 | 5 | 5 | `P01`, `P08`, `P09`, `H04` (`I01` metadata ↔ Wiki/Canvas/HTML Lens 1) | `S01`, `S03`, `S14` | COVERED |
| **F08** | Instrument 2: Conditioning & Mediation Tracing | M2 | 5 | 5 | `P01`, `P08`, `P09`, `H04` (`I02` metadata ↔ Wiki/Canvas/HTML Lens 2) | `S01`, `S03`, `S14` | COVERED |
| **F09** | Instrument 3: Immanent Critique, Binary Dissolution & Systemic Feedback | M2 | 5 | 5 | `P01`, `P08`, `P09`, `H04` (`I03` metadata ↔ Wiki/Canvas/HTML Lens 3) | `S01`, `S03`, `S14` | COVERED |
| **F10** | Instrument 4: Second-Order Observation, Enunciation & Marginal Symptom | M2 | 5 | 5 | `P01`, `P08`, `P09`, `H04` (`I04` metadata ↔ Wiki/Canvas/HTML Lens 4) | `S01`, `S03`, `S14` | COVERED |
| **F11** | Instrument 5: Problematization & Conceptual Engineering | M2 | 5 | 5 | `P01`, `P08`, `P09`, `H04` (`I05` metadata ↔ Wiki/Canvas/HTML Lens 5) | `S01`, `S03`, `S14` | COVERED |
| **F12** | Instrument 6: Dual Electric Monks Isolated Collision Protocol | M2 | 6 | 6 | `P05`, `P09`, `P10`, `H05` (`I06` main-agent rule, 3-tier degradation & M6 colors) | `S01`, `S02`, `S04`, `S14` | COVERED |
| **F13** | Open Resource Universe & 3 Admission Gates | M3 | 5 | 5 | `P08`, `P11` (Sourcing gates & non-exhaustive disclaimers ↔ all 6 Instruments) | `S01`, `S02` | COVERED |
| **F14** | Live Academic Retrieval, 4-Tier Citation Hygiene & Offline Degradation | M3 | 6 | 5 | `P11`, `H07` (4 epistemic attribution tags ↔ Demo JSON & live Inspector) | `S01`, `S02`, `S03` | COVERED |
| **F15** | Karpathy LLM Wiki Schema (Non-Premodern Adaptation) | M3 | 6 | 6 | `P12`, `H03` (`wiki-schema.md` frontmatter & hygiene ↔ HTML Wiki `.md` exporter) | `S01`, `S07`, `S11`, `S14` | COVERED |
| **F16** | Obsidian JSON Canvas 1.0 Spec, Exemplar & No-Obsidian Fallback | M3 | 6 | 9 | `P13`, `H04`, `H05` (Shared `validate_json_canvas_1_0` ↔ exemplar & exporter) | `S01`, `S08`, `S11`, `S14` | COVERED |
| **F17** | Reusable Zero-CDN Dialectical Lens HTML Template | M4 | 6 | 6 | `H01`, `H02`, `H13` (Template ↔ Demo CSS/JS engine parity & `window.DIALECTICA_DATA`) | `S01`, `S02`, `S12`, `S13`, `S14` | COVERED |
| **F18** | Previewable Live Demo with 3 Philosophical Presets | M4 | 6 | 6 | `H01`, `H06`–`H14` (3 presets ↔ Lens/Map/Monks/Wiki/Canvas/Mirror) | `S03`–`S11`, `S13`, `S14` | COVERED |
| **F19** | Multi-Lens Overlapping Span Highlighting & Inspector Panel | M4 | 6 | 6 | `H07`, `H08`, `H11` (Preset + Lens filter + Overlapping Span + Inspector + Contrast) | `S03`, `S05`, `S06`, `S10`, `S11` | COVERED |
| **F20** | Interactive Inline SVG Tension & Mediation Map | M4 | 6 | 6 | `H09`, `H11`, `H12` (Lens dimming + Zoom/Node detail + `themechange` + `360px`) | `S04`, `S09`, `S10`, `S11` | COVERED |
| **F21** | Dual Electric Monks Collision Panel | M4 | 6 | 6 | `H05`, `H06` (Monks panel ↔ exported `.canvas` M6 group & Monk hexes) | `S04`, `S08`, `S10`, `S11` | COVERED |
| **F22** | Live Custom Text & JSON Studio / Importer | M4 | 6 | 7 | `H02`, `H10` (Studio custom JSON/quick-create → Cross-tab sync & exports) | `S05`, `S06`, `S12` | COVERED |
| **F23** | 1-Click Karpathy Wiki `.md` & JSON Canvas 1.0 `.canvas` Export Suite | M4 | 6 | 6 | `H03`, `H04`, `H05`, `H13` (Shared Wiki/Canvas validators + sandbox fallback) | `S07`, `S08`, `S11`, `S12`, `S13` | COVERED |
| **F24** | Atelier Editorial Design System, Theme Sync & Responsive Accessibility | M4 | 6 | 6 | `H11`, `H12` (Theme toggle + `themechange` + `360px` + WCAG AA + Keyboard nav) | `S09`, `S10`, `S11`, `S12` | COVERED |
| **F25** | Dual-Platform Physical Mirror Sync & Whole-Project Readiness | M5 | 5 | 5 | `P14`, `H14` (`.agents/skills/dialectica/` ↔ `dialectica/` non-symlink SHA-256 parity) | `S01`, `S02`, `S14` | COVERED |
| **ALL** | **25 / 25 Features (`F01`–`F25`)** | **M1–M5** | **140** | **145** | **28 Pairwise Tests (`P01`–`P14`, `H01`–`H14`)** | **14 Scenarios (`S01`–`S14`)** | **327 / 327 READY** |

---

## 4. Verification Gate Evidence (Iteration 6 — Unanimous 5/5 PASS)

| Verifier (Iteration 6) | Role | Verdict | Independently Verified Evidence |
|---|---|---|---|
| **Forensic Auditor r6** (`teamwork_preview_auditor_e2e_r6_1`) | Intermediate Track Integrity Forensics (`TEST_INFRA.md` & `tests/e2e/**`) | **`AUDIT VERDICT: CLEAN`** | `30/30` compile, `327` AST tests, `0` vacuous/empty/duplicate/skip/sleep hits, `synthetic_fixture` firewall intact (`verify_suite_mutations.py` only), piped-`stderr` empty-dir `0/327` PASS (`327` loud failures, `430,406` B stderr, `0` `BlockingIOError`), `verify_suite_mutations.py` `327/327` + `M00` + `29/29` mutants caught, `22/22` ad-hoc probes PASS, `41/41` hooks, `0` non-`.md` files in `.agents/teamwork/`. |
| **Reviewer 1 r6** (`teamwork_preview_reviewer_e2e_r6_1`) | Primary Full-Suite Verifier | **`APPROVE`** | `30/30` compile, `24/24` dual-path imports, `verify_suite_mutations.py` `327/327` + `M00` + `29/29` mutants caught, standalone `--tier all` **`49.86s` / `52.64s`** (`< 60s`), piped-`stderr` empty-dir `428,822` B `BlockingIOError=False`, `25/25` `TEST_INFRA.md` parity, `41/41` frozen `data-testid` hooks, `23/23` line-39 regex matrix + `10/10` M1–M3 docs clean. |
| **Reviewer 2 r6** (`teamwork_preview_reviewer_e2e_r6_2`) | Secondary Closure & Real M1–M4 Zero-FP Reviewer | **`APPROVE`** | `R5-BUG-1` closed (`27/27` controls PASS, linear `O(N)` ReDoS, `scan_artifact_scoreboard` untouched), and **`327/327 PASS` (`0` fail, `0` err, `0` skip, exit `0`, `76.75s`)** against a read-only (`chmod -R a-w`) physical mirror-synced copy of `/home/antigravity/dialectica/`. |
| **Challenger 1 r6** (`teamwork_preview_challenger_e2e_r6_1`) | Adversarial Non-HTML Closure Verifier | **`PASS` (`0` Open Bugs)** | `R5-BUG-1` CLOSED (`7/7` + `06-electric-monks.md` Sec3, `NEG=6/6`, `ART=3/3`), `R4-BUG-1` (`6/6`), `R3-BUG-2` (`4/4`), `R4-IO-BUG` PASS, `20/20` valid + `18/18` compound + `6/6` URL/scale traps + linear $O(n)$ ReDoS, **`327/327 PASS`** on enriched `ws_alt_r6`. |
| **Challenger 2 r6** (`teamwork_preview_challenger_e2e_r6_2`) | Adversarial Browser/HTML Zero-Regression Verifier | **`PASS` (`0` Open Bugs)** | `13/13` scanner matrix + `14/14` live CLI artifact negative probes + `3/3` benign controls PASS, `R4-FP-2` / `R4-FP-3` / `T4 S13` / `T3 H01` / `T2 F19` spot-checks `100%` PASS, **`327/327 PASS` (`51.97s`)** on enriched 10-trait alternate-style HTML/UI fixture. |

---

## 5. M5 Handoff Notes
1. **Sync Physical Mirror First (NO Symlinks)**: Copy `/home/antigravity/dialectica/` byte-identically to `/home/antigravity/.agents/skills/dialectica/` as a physical directory (`F25` tests explicitly reject symlinks and any 1-byte SHA-256 drift).
2. **Phase 1 Execution**: Run `/opt/pyenv/shims/python3 /home/antigravity/tests/e2e/run_e2e.py` sequentially (`--tier 1` -> `--tier 2` -> `--tier 3` -> `--tier 4` -> `--tier all`) against `/home/antigravity` and verify `327/327` PASS (`exit 0`, `0` fail, `0` err, `0` skip).
3. **Phase 2 Execution**: After Phase 1 reaches `327/327` GREEN, proceed to M5 Phase 2 Tier 5 white-box adversarial hardening & whole-project Forensic Audit.
