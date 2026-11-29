# Dialectica

**Non-premodern dialectical thinking coach Agent Skill** for **Google Antigravity** and **OpenAI Codex**, paired with an unbounded scholarly sourcing protocol, Karpathy LLM Wiki + Obsidian JSON Canvas 1.0 schema, zero-CDN interactive Dialectical Lens HTML canvas, and a 516-test verification suite.

## Repository Layout

- [`dialectica/`](dialectica/) — Canonical Agent Skill package (14 deliverables):
  - [`dialectica/SKILL.md`](dialectica/SKILL.md) — Core kernel (`<150` lines), 6 Anti-Premodern Red Lines (`RL-1`–`RL-6`), 5-stage dialectical skeleton + Instrument 6, and 7-state Caddie Invisible Routing.
  - [`dialectica/agents/openai.yaml`](dialectica/agents/openai.yaml) — Codex interface & implicit-invocation metadata.
  - [`dialectica/references/instruments/`](dialectica/references/instruments/) — 6 progressive-disclosure dialectical instrument cards (`01`–`06`, including Dual Electric Monks).
  - [`dialectica/references/sourcing-protocol.md`](dialectica/references/sourcing-protocol.md) — Open scholarly resource protocol (3 Admission Gates, 4-tier live retrieval ladder, 4 epistemic attribution tags).
  - [`dialectica/references/wiki-schema.md`](dialectica/references/wiki-schema.md) — Non-premodern Karpathy LLM Wiki & Obsidian JSON Canvas 1.0 schema.
  - [`dialectica/templates/dialectical-lens.html`](dialectica/templates/dialectical-lens.html) — Zero-CDN standalone interactive Dialectical Lens HTML template.
  - [`dialectica/demo/dialectical-lens-demo.html`](dialectica/demo/dialectical-lens-demo.html) — Previewable 3-preset interactive live demo (open directly in any browser).
  - [`dialectica/demo/sample-dialectica.canvas`](dialectica/demo/sample-dialectica.canvas) — Obsidian JSON Canvas 1.0 exemplar (17 nodes / 15 edges).
- `.agents/skills/dialectica/` — Physical byte-identical mirror (zero symlinks) for automatic workspace discovery in Antigravity and Codex.
- [`tests/`](tests/) — Automated verification suites (`170` unit tests + `346` Tiers 1–5 E2E & adversarial tests + `30`-case anti-vacuity mutation harness).
- [`PROJECT.md`](PROJECT.md), [`TEST_INFRA.md`](TEST_INFRA.md), [`TEST_READY.md`](TEST_READY.md) — Architecture, frozen contracts, and verification documentation.

## Quick Install

### OpenAI Codex (Global)
```bash
mkdir -p ~/.codex/skills
rm -rf ~/.codex/skills/dialectica
cp -R dialectica ~/.codex/skills/dialectica
```

### Google Antigravity / Project-Local Discovery
Opening this repository directly already exposes `.agents/skills/dialectica/`. To copy into another workspace (avoiding symlinks):
```bash
mkdir -p /path/to/your-project/.agents/skills
rm -rf /path/to/your-project/.agents/skills/dialectica
cp -R dialectica /path/to/your-project/.agents/skills/dialectica
```

See [`dialectica/README.md`](dialectica/README.md) for full platform setup, graceful degradation, and usage notes.

## Running Verification Suites

```bash
# Unit suites (170 tests)
DIALECTICA_SKILL_DIR="$(pwd)/dialectica" python3 -m unittest discover -s tests/unit -p 'test_m*.py'

# Full E2E Tiers 1-5 (346 tests; requires Playwright Chromium/Firefox)
DIALECTICA_TARGET_ROOT="$(pwd)" python3 tests/e2e/run_e2e.py --tier 1-5
```
