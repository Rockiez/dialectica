# Dialectica — 非前现代结构化思辨伙伴与辩论教练 (Non-Premodern Dialectical Skill)

Dialectica is a dual-platform **Agent Skills** package for **Google Antigravity** (`App / CLI / IDE`) and **OpenAI Codex** (`CLI / Desktop / SDK`). It cultivates rigorous structural, semiotic, genealogical, systemic, and second-order dialectical thinking — **never acting as a debate judge, never awarding numeric scores or win/loss verdicts, and never flattening irreducible structural contradictions into vulgar "both sides" compromise**.

## Six Anti-Premodern Red Lines (`RL-1`..`RL-6`)

1. **`RL-1` 拒斥本质主义与目的论 (Reject Essentialism & Teleology):** No ahistorical "true nature" decrees or inevitable *telos*; trace contingent historical, institutional, and technical stabilization.
2. **`RL-2` 拒斥独断裁判与绝对起点 (Reject Dogmatic Refereeing & Absolute Ground):** Zero numeric scores (`8/10`), rubrics, winner/loser verdicts, or unexaminable sovereign axioms.
3. **`RL-3` 拒斥透明语言观 (Reject Transparent Language):** Language performs social acts, smuggles presuppositions, and quilts contested agendas under floating signifiers.
4. **`RL-4` 拒斥线性道德归因 (Reject Linear Moral Attribution):** Trace feedback loops, apparatuses (*dispositifs*), and incentive topologies instead of villain/hero melodrama or willpower sermons.
5. **`RL-5` 拒斥经院式权威压人 (Reject Scholastic Authority-Dropping):** Enforce **Assimilation-First (`化用优先`)**, **Direct-Blade Theory Weaving (`实战直接亮剑`)**, and the Deletion Test — weave named mechanisms and thinkers directly into live arguments so the user learns real tools, while never deploying jargon or names as substitutes for reasoning.
6. **`RL-6` 拒斥庸俗折中 (Reject Vulgar Compromise):** Refuse "both sides have a point / find a balance" smoothing; hold genuine contradictions open until immanent breakthrough or problem-space reframing.

---

## Two-Layer Architecture & Package Layout

Dialectica cleanly decouples a **compact, strictly non-premodern kernel** from an **unbounded intellectual resource, persistent Wiki, and zero-CDN visual lens layer** loaded strictly on demand via 1-hop relative progressive disclosure:

- **Layer 1 — Stable Core Kernel (`内核层`):** `<150`-line `SKILL.md` encoding `RL-1`..`RL-6`, **Caddie Invisible Routing (`球童隐形路由`)** across 7 conversational states (`S1`–`S7`, silently loading 1–2 instruments per turn without mechanical stage-dumping), `agents/openai.yaml` Codex sidecar metadata, 6 uniform instrument cards (`references/instruments/01..06-*.md`, including hermetically isolated **Dual Electric Monks** collision), and the **Adversarial Sparring & Precision Training Engine** (`references/sparring-protocol.md`: 3 sparring modes, 6-axis tunable opponent controls, live commands `/pause` `/hint` `/switch` `/adjust` `/meta` `/monks`, direct-blade theory weaving, non-numeric 6-dim CoT diagnostics, and 5-min targeted micro-drills).
- **Layer 2 — Open Resource, Persistent Wiki & Visual Lens Layer (`外挂层`):** `references/sourcing-protocol.md` (unbounded cross-disciplinary compass, 3 binary Admission Gates, 4-tier live academic retrieval ladder, 4 epistemic attribution tags), `references/wiki-schema.md` (non-premodern **Karpathy LLM Wiki** + **Obsidian JSON Canvas Spec 1.0**), and 100% zero-CDN inline `templates/dialectical-lens.html` + 3-preset `demo/dialectical-lens-demo.html`.

```text
dialectica/
├── SKILL.md                                    # Core kernel (<150 lines): Red Lines + 5-Stage Skeleton + Caddie Routing
├── README.md                                   # Dual-platform installation, preview, and graceful degradation guide
├── agents/
│   └── openai.yaml                             # Codex UI, DiscoveryV2 recall protection & implicit invocation policy
├── references/
│   ├── instruments/
│   │   ├── 01-semiotic-unpack.md               # Instrument 1: Semiotic, Pragmatic & Performative Dissection
│   │   ├── 02-mediation-trace.md               # Instrument 2: Conditioning & Technical/Historical Mediation Tracing
│   │   ├── 03-immanent-break.md                # Instrument 3: Immanent Critique, Binary Dissolution & Systemic Feedback
│   │   ├── 04-second-order.md                  # Instrument 4: Second-Order Observation, Enunciation & Marginal Symptom
│   │   ├── 05-reframe-engine.md                # Instrument 5: Problematization & Conceptual Engineering
│   │   └── 06-electric-monks.md                # Instrument 6: Dual Electric Monks Isolated Subagent Collision
│   ├── sparring-protocol.md                    # Adversarial Arena: 3 modes, 6-axis controls, live commands, 6-dim diagnostics & 5-min drills
│   ├── sourcing-protocol.md                    # Open intellectual resource retrieval & 3 Admission Gates
│   └── wiki-schema.md                          # Karpathy LLM Wiki (non-premodern) + Obsidian JSON Canvas 1.0 spec
├── templates/
│   └── dialectical-lens.html                   # Reusable zero-CDN Dialectical Lens HTML template (dialectica-lens/v1)
└── demo/
    ├── dialectical-lens-demo.html              # Self-contained 3-preset interactive Dialectical Lens live demo
    └── sample-dialectica.canvas                # Spec-1.0 Obsidian JSON Canvas exemplar
```

---

## Installation & Invocation — Google Antigravity (`App / CLI / IDE`)

> **Prerequisite (CWD):** Run the commands below from the **parent directory containing `dialectica/`** (`在包含 dialectica/ 的父目录中执行`). Removing any prior copy before `cp -R` ensures re-installs and upgrades remain idempotent and never nest `dialectica/dialectica/`.

### Workspace / Project Install (Shared Unified Path with Codex)

```bash
mkdir -p <workspace>/.agents/skills
rm -rf <workspace>/.agents/skills/dialectica
cp -R dialectica <workspace>/.agents/skills/dialectica
```

### Global / User Install (App + CLI + IDE)

```bash
mkdir -p ~/.gemini/config/skills
rm -rf ~/.gemini/config/skills/dialectica
cp -R dialectica ~/.gemini/config/skills/dialectica
```

> **Note:** `~/.gemini/skills/` is read by Antigravity CLI only (not Antigravity App). Always use `~/.gemini/config/skills/dialectica/` for universal App + CLI + IDE discovery.

> **WARNING — Do NOT use directory symlinks (`ln -s`) for Antigravity:** Antigravity 2.0 has a known workspace skill-discovery bug where symlinked directories inside `.agents/skills/` are silently ignored (neither shown in `/` autocomplete nor auto-invoked). Always install `dialectica/` via **physical copy (`cp -R`)**.

### Invocation & Standalone HTML Artifact Preview

- **Invoke:** Type `/dialectica` explicitly in chat, or simply present a thesis, quote, or conceptual deadlock for autonomous semantic activation.
- **Interactive HTML Artifact Preview:** When instantiating `templates/dialectical-lens.html` (or previewing `demo/dialectical-lens-demo.html`), write the output as a **standalone side-pane HTML Artifact** via the native file-write tool (`UserFacing: true`, `RequestFeedback: false`). Because every Dialectical Lens file is **100% zero-CDN inline HTML/CSS/JS**, it renders reliably offline inside Antigravity's strict Artifact CSP. **Do NOT wrap it in `<agent-embed>`** (the multi-panel lens, SVG map, and Electric Monks workspace exceeds inline embed height constraints).

---

## Installation & Invocation — OpenAI Codex (`CLI / Desktop / SDK`)

> **Prerequisite (CWD):** Run the commands below from the **parent directory containing `dialectica/`** (`在包含 dialectica/ 的父目录中执行`). Removing any prior copy before `cp -R` guarantees clean idempotent upgrades with zero `dialectica/dialectica/` nesting.

### Workspace / Repository Install (Same Unified Path as Antigravity)

```bash
mkdir -p <repo-root>/.agents/skills
rm -rf <repo-root>/.agents/skills/dialectica
cp -R dialectica <repo-root>/.agents/skills/dialectica
```

*(Codex walks ancestor directories from the current working directory up to the `.git` repository root; `.codex/skills/dialectica/` is also recognized.)*

### Global / User Install (Canonical vs. Legacy Path)

```bash
mkdir -p ~/.agents/skills
rm -rf ~/.agents/skills/dialectica
cp -R dialectica ~/.agents/skills/dialectica
```

> **Canonical vs. Legacy Scope:** `~/.agents/skills/dialectica/` is Codex's **canonical** user-level skills directory. `~/.codex/skills/dialectica/` (`$CODEX_HOME/skills/`) is **legacy/deprecated** and retained only for backward compatibility.

### Invocation, Main-Agent Invariant & Local HTML Preview

- **Invoke:** Type `$dialectica` or select **Dialectica** from `/skills` (styled via `agents/openai.yaml` with Vermilion Terracotta `#B5432A` accent), or rely on automatic implicit invocation (`policy.allow_implicit_invocation: true`).
- **Main-Agent Reads First:** In both Codex and Antigravity, the main agent MUST read `SKILL.md` and required references (especially `references/instruments/06-electric-monks.md`) directly itself before spawning subagents — never delegate reading or interpreting skill instructions to a subagent.
- **Local HTML Preview:** Generated Dialectical Lens `.html` pages open directly in any desktop browser via `file://` with zero local web server or internet connection required.

---

## Live Demo Preview (Immediate Inspection)

### 1. Interactive Dialectical Lens Demo — `demo/dialectical-lens-demo.html`

Pre-populated with **3 switchable philosophical presets** (*AI Alignment & Governance*, *Meritocracy & Fairness*, *Attention Economy & Free Choice*) featuring overlapping 5-lens mineral-pigment highlighting, an interactive inline SVG Tension & Mediation Map, Dual Electric Monks isolated collision view, Live Custom Text & JSON Studio, Atelier Paper Light / Midnight Study Dark theme sync, and 1-click Karpathy Wiki `.md` + JSON Canvas 1.0 `.canvas` export (with sandboxed-iframe preview & copy modal fallback).

Open from the **parent directory containing `dialectica/`** (or from inside `dialectica/`, open `demo/dialectical-lens-demo.html` directly):

- **macOS:** `open dialectica/demo/dialectical-lens-demo.html` *(from inside `dialectica/`: `open demo/dialectical-lens-demo.html`)*
- **Linux:** `xdg-open dialectica/demo/dialectical-lens-demo.html` *(from inside `dialectica/`: `xdg-open demo/dialectical-lens-demo.html`)*
- **Windows:** Double-click `dialectica\demo\dialectical-lens-demo.html` (or `demo\dialectical-lens-demo.html` from inside `dialectica\`) in File Explorer
- **Antigravity:** Open as a standalone side-pane HTML Artifact (zero CDN; do not wrap in `<agent-embed>`).

### 2. Obsidian JSON Canvas 1.0 Exemplar — `demo/sample-dialectica.canvas`

Drop `demo/sample-dialectica.canvas` into any Obsidian vault to inspect Dialectica's group-first z-index layering, semantic preset color mapping (`"1"`–`"6"` plus Electric Monk hex accents `#8C4A27` / `#2C4D75`), 1.5× CJK card widths, and directional polarity edges — or inspect directly as strict JSON Canvas Spec 1.0 JSON.

---

## Graceful Degradation Matrix

| Missing Capability / Environment | Dialectica Graceful Degradation Behavior |
|---|---|
| **Offline / No Web Search** (`web_search: "disabled"`, airgapped sandbox, or blocked HTTP fetch) | Runs full structural dialectical analysis under `references/sourcing-protocol.md` offline rules; tags unverified references `[MEMORY-CONCEPTUAL]` or `[WORKING-ANALOGY]`; **never fabricates URLs, DOIs, page numbers, or verbatim quotes**. |
| **No Subagents** (`multi_agent` disabled, `max_depth` limit, or single-agent runtime) | Follows Instrument 6 (`references/instruments/06-electric-monks.md`) **3-tier fallback ladder**: Tier 1 Native isolated parallel subagents → Tier 2 Isolated CLI subprocess (when authorized) → Tier 3 **Single-Context Blind-Protocol Simulation** (sealed Monk A pass → sealed Monk B pass → Phase 3 Non-Compromise Collision explicitly tagged `[Degraded: Single-Context Simulation]`). |
| **No Obsidian Installed** | Visualizes dialectical graphs directly in **Dialectical Lens HTML** (`templates/dialectical-lens.html`, including 1-click `.canvas` and Wiki `.md` copy-modal export); in terminal/text-only environments, emits a **Mermaid `graph TD`** diagram (`subgraph` for groups) paired with standard relative Markdown links alongside `[[wikilinks]]`. |
| **No Shell / Pure-Markdown Runtime** | **100% of core Dialectica functionality** (`SKILL.md`, all 6 instrument cards, `sparring-protocol.md` adversarial training & micro-drills, sourcing discipline, Karpathy Wiki `.md`, JSON Canvas authoring, and HTML template instantiation) runs purely on Markdown and native file read/write — zero Python, Node.js, or external CLI runtime required. |
| **Cloud History Sync (Google Drive / Notion / Git)** | In `S5`/`S7`, Dialectica auto-detects connected harness interfaces (`gdrive` CLI/MCP, Notion MCP/CLI, or local Git/Obsidian Vault) per `references/wiki-schema.md` §9, syncing non-scored thinking genealogy (`wiki/profile.md`) and `slug`-keyed Wiki entries with explicit user consent and non-destructive conflict routing. When no cloud/local connector is available, it degrades cleanly to a copyable `[Dialectica Sync Snapshot]`. |

---

## Quick-Start Prompts (Bilingual ZH + EN)

1. **Opening Unpacking (`S1`):** `/dialectica` or `$dialectica` — *"有人说「优绩制虽然残酷，但至少是最公平的筛选机制」，帮我拆开看看这里面藏了什么前提。"*
2. **Head-to-Head Adversarial Arena (`S2` + `sparring-protocol.md`):** *"开一场结构化辩论：『强 AI 开源利大于弊』，我持正方；对手给我攻击压力 9、Steelman 3、理论烈度 5，实战中直接亮剑理论，赛后做六维诊断加 5 分钟微练习（不打分）。"*
3. **Dual Electric Monks Collision / Single-Monk Challenge (`S3` / `/monks`):** *"这场关于「算法推荐是否剥夺自由意志」的争论陷入僵局了，启动双电子僧侣隔离对撞，不要折中；撞完后我挑其中一位电子僧侣直接单挑。"*
4. **Dialectical Lens HTML + Wiki Capture (`S5`):** *"把刚才的讨论整理成 Karpathy LLM Wiki 笔记，并生成一个可交互的思辨显影画布 HTML。"*
5. **Cross-Session Cloud History Sync (`S5` / `S7`):** *"从我的 Google Drive / Notion 同步拉取之前的思辨谱系和未决裂隙，接着上次聊；复盘完再按 slug 同步回去。"*
