# Dialectica LLM Wiki 与 Obsidian Canvas 写入规范 (Karpathy LLM Wiki Schema & JSON Canvas 1.0)

> 本规范定义了 Dialectica 的持久化思辨知识库（Karpathy LLM Wiki 非前现代适配）与空间画布（Obsidian JSON Canvas Spec 1.0）写入契约，由主入口 [`SKILL.md`](../SKILL.md) 在球童态 `S5`（复盘归档）与 `S7`（跨会话延续）按需加载，并与一手溯源协议 [`sourcing-protocol.md`](sourcing-protocol.md)、伴生交互画布模板 [`dialectical-lens.html`](../templates/dialectical-lens.html) 及实机示范画布 [`sample-dialectica.canvas`](../demo/sample-dialectica.canvas) 保持严格契约同步。

---

## 1. 核心范式与规范边界 (Core Paradigm: Karpathy LLM Wiki Core vs. Community Extensions)

Dialectica 的跨会话知识沉淀直接锚定 Andrej Karpathy 于 **2026 年 4 月**提出的原始 **`llm-wiki.md`** 范式（`https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f`）：**把 LLM 当作持续编译与维护知识库的「编译器」，而非无状态的临时 RAG 检索器**——*"Obsidian is the IDE; the LLM is the programmer; the wiki is the codebase."* 人类负责策展一手原始材料、提出高质量问题与把控方向；LLM 负责把离散材料编译为互相链接、持续复利增长的结构化 Markdown 图谱。

为防止规范漂移，下表严格区分 **Karpathy 核心规范**、**社区衍生扩展（非核心规范）**与 **Dialectica 非前现代适配**：

| 架构层次 / 机制 | 规范归属 | Dialectica 处置策略 |
|---|---|---|
| 三层分离：`raw/`（不可变原件）、`wiki/`（LLM 全权编译）、`schema`（治理契约） | **Karpathy 核心规范 (`llm-wiki.md`, Apr 2026)** | **原样采纳（强制）** |
| 两个一级导航文件：`wiki/index.md`（分类目录）与只追加可 `grep` 的 `wiki/log.md` | **Karpathy 核心规范 (`llm-wiki.md`, Apr 2026)** | **原样采纳（强制）** |
| 三大核心操作：**Ingest**（单源触发 ~10–15 页扇出编译）、**Query**（先读 `index.md` 再综合并复利回写）、**Lint**（健康巡检） | **Karpathy 核心规范 (`llm-wiki.md`, Apr 2026)** | **原样采纳（强制）** |
| Git 版本控制；超过 ~100 份原始资料后搭配 `qmd`（`github.com/tobi/qmd`）本地混合检索 | **Karpathy 核心规范 / 生态建议** | **推荐按需扩展** |
| 数值置信度打分（confidence scoring）、艾宾浩斯遗忘衰减（Ebbinghaus decay）、四层认知记忆巩固（如社区 **LLM Wiki v2** 提案） | **社区衍生扩展（非 Karpathy 核心规范）** | **明确拒斥量化打分与置信度评级**（数值评分与置信度裁决直接违反反前现代红线 `RL-2`） |
| `wiki/aporias/` 一等裂隙目录、非裁决 `epistemic_status`、六项反前现代 Lint 审查（`RL-1..RL-6`）、JSON Canvas 1.0 思辨空间映射 | **Dialectica 非前现代适配** | **强制扩展** |

---

## 2. 三层知识库目录结构 (Three-Layer Vault Architecture)

所有持久化思辨笔记遵循以下三层物理目录契约：

```text
<dialectica-vault>/
├── AGENTS.md                          # [Layer 3, 可选] 知识库本地治理包装，引用 references/wiki-schema.md
├── raw/                               # [Layer 1] 严格不可变层 —— LLM 只读，严禁新建、修改、重命名或删除
│   ├── sources/                       # 外部一手文献、论文、政策发言、网页剪藏原件
│   ├── dialogues/                     # (可选) 经用户显式同意归档的原始对话逐字记录（入档后不可变）
│   └── assets/                        # 原文引用的图片、图表、PDF、数据集
└── wiki/                              # [Layer 2] 100% 由 LLM 编译与维护的结构化思辨知识图谱
    ├── index.md                       # 一级导航 #1：分类目录索引（Query 必先读，Ingest/回写必更新）
    ├── log.md                         # 一级导航 #2：只追加、可 Unix grep 的时间线审计日志
    ├── sources/                       # 一手材料解构读本与溯源卡（type: source）
    ├── concepts/                      # 概念谱系、语用滑动与浮动能指卡 —— 绝非静态本质词典（type: concept）
    ├── mediations/                    # 技术装置、制度媒介与历史条件化卡（type: mediation）
    ├── aporias/                       # 一等公民目录：悬而未决的内在张力、代理崩塌与双电子僧侣对撞裂隙（type: aporia）
    ├── reframings/                    # 问题域重构、概念工程方案与 Query 复利回写（type: reframing）
    └── canvases/                      # Obsidian JSON Canvas Spec 1.0 思辨空间画布（*.canvas）
```

### 关键架构不变量

1. **`raw/` 严格不可变性（Immutability Invariant）**：LLM 对 `raw/` 目录**仅拥有只读权限**，严禁在原件中行内批注、删改段落或重命名文件。所有解剖评论一律写入 `wiki/sources/` 并通过路径反向指回 `raw/`。
2. **治理层协同（Layer 3 Schema）**：随 Skill 分发的 `dialectica/references/wiki-schema.md` 是权威母规范；用户在自有 Obsidian Vault 根目录可放置可选 `AGENTS.md`（或 `CLAUDE.md`）叠加领域约定，但不得削弱反前现代六条红线或本文第 5、7 节的硬契约。
3. **规模化路由**：约 100 份以内的一手资料与数百篇 Wiki 页面完全可由 `wiki/index.md` 承担零向量数据库的高精度导航；超过该规模时，推荐配合 Git 历史与 `qmd`（`github.com/tobi/qmd`）本地 BM25/向量混合检索。

---

## 3. 两个一级导航文件模板 (Two First-Class Navigation Files: `index.md` & `log.md`)

### 3.1 `wiki/index.md` 分类目录模板

`wiki/index.md` 必须按 `wiki/` 五大功能子目录加 `canvases/` 分类维护。每次 **Query** 必须最先读取 `wiki/index.md`；每次 **Ingest** 或 **Query 复利回写** 必须同步更新本文件：

```markdown
# Dialectica Wiki 索引 (Index)

> 由 LLM 持续编译维护；每次 Query 必先查阅此目录，每次 Ingest 或复利回写必须同步更新。全库严禁量化评级与输赢裁决。

## Sources (一手材料读本)
- [[ai-neutral-tool-speech|AI 中立工具论陈述]] — `situated` · 更新 `2026-11-28` · 拆解「中立工具 + 安全优化」公共技术政策发言的语用预设（`raw/sources/2026-11-28-ai-neutral-tool-speech.md`）

## Concepts (概念谱系与能指滑动)
- [[floating-signifier-neutral-tool|中立工具浮动能指]] — `contested` · 更新 `2026-11-28` · 追踪「中立工具」「普遍人类价值」如何把治理权分配缝合为纯工程指标（引用：1）

## Mediations (条件化与技术装置)
- [[rlhf-reward-dispositif|RLHF 奖励装置与标注中介]] — `situated` · 更新 `2026-11-28` · 追踪算力寡头、标注指南与奖励模型如何塑形而非透明传导「人类偏好」（引用：1）

## Aporias (内在张力与悬而未决裂隙)
- [[ai-alignment-proxy-collapse|对齐代理崩塌与内在张力]] — `contested` · 更新 `2026-11-28` · 记录「工具中立」与「价值对齐」的内在限定否定及双电子僧侣不可通约碰撞（引用：2）

## Reframings (问题域重构与概念工程)
- [[contestable-human-machine-coupling|可争辩的人机制度耦合]] — `reframed` · 更新 `2026-11-28` · 将分析单位从单个服从模型迁至可追责的人机制度耦合架构（引用：2）

## Canvases (JSON Canvas 1.0 思辨画布)
- `wiki/canvases/ai-alignment-dialectics.canvas` — 对应 AI 对齐五阶显影与双电子僧侣 M6 对撞全图（参考示范 `sample-dialectica.canvas`）
```

### 3.2 `wiki/log.md` 只追加审计日志模板

`wiki/log.md` 严格只追加（append-only），每条记录的标题行必须严格匹配 Unix 可检索前缀：

```text
## [YYYY-MM-DD] <ingest|query|lint> | <Title>
```

标准示例（完整覆盖 `ingest`、`query`、`lint` 三种操作）：

```markdown
# Dialectica Wiki 变更日志 (Append-Only Log)

## [2026-11-28] ingest | AI 中立工具论公共辩论陈述与 SEP AI 伦理词条
- Raw source: `raw/sources/2026-11-28-ai-neutral-tool-speech.md` + SEP `ethics-ai` (`[VERIFIED-PARAPHRASE]`)
- Fan-out (12 pages touched): created `wiki/sources/ai-neutral-tool-speech.md`, `wiki/concepts/floating-signifier-neutral-tool.md`, `wiki/mediations/rlhf-reward-dispositif.md`, `wiki/aporias/ai-alignment-proxy-collapse.md`, `wiki/reframings/contestable-human-machine-coupling.md`; updated 7 cross-referenced concept/mediation pages + `wiki/index.md`.

## [2026-11-28] query | 为什么「工具中立」与「安全对齐」在同一语境下自相矛盾？
- Consulted via `wiki/index.md`: 5 wiki pages (`L1`–`L5`) + Instrument 6 Dual Electric Monks collision.
- Filed back: updated `wiki/reframings/contestable-human-machine-coupling.md`, appended aporia axis to `wiki/aporias/ai-alignment-proxy-collapse.md`, emitted `wiki/canvases/ai-alignment-dialectics.canvas`, refreshed `wiki/index.md`.

## [2026-11-28] lint | 周期图谱巡检与反前现代红线审查
- Structural audit: routed 1 newly detected contradiction into `wiki/aporias/ai-alignment-proxy-collapse.md`; linked 2 orphan concept pages; added missing bidirectional links between `mediations/` and `reframings/`.
- Anti-premodern audit (RL-1..RL-6): rewrote 1 essentialist phrasing into relational conditioning; verified zero numeric scores, zero winner/loser verdicts, and 100% citation tagging compliance.
```

标准 Unix `grep` 审计命令：

```bash
grep "^## \[" wiki/log.md | tail -n 10
grep -E "^## \[[0-9]{4}-[0-9]{2}-[0-9]{2}\] (ingest|query|lint) \| " wiki/log.md
```

---

## 4. 三大核心操作协议 (Three Core Operations: Ingest, Query, Lint)

### 4.1 操作一：Ingest（摄入与扇出编译）

1. **校验原件不可变**：确认原始材料已存放于 `raw/sources/`（或用户显式授权归档的 `raw/dialogues/`）；严禁修改 `raw/` 下任何字节。
2. **交互式要点校准**：默认遵循 Karpathy 单源精读模式，先与用户确认本源最锋利的结构切口（仅在用户明确要求时开启批量摄入）。
3. **编译一手读本**：创建 `wiki/sources/<slug>.md`，所有外部文献援引严格附带 [`sourcing-protocol.md`](sourcing-protocol.md) 的四级认识论标签（`[VERIFIED-QUOTE]`、`[VERIFIED-PARAPHRASE]`、`[MEMORY-CONCEPTUAL]`、`[WORKING-ANALOGY]`）。
4. **多页写扇出（~10–15 页联动更新）**：一次高质量 Ingest 不止写一张孤立摘要，而是向相关页面扇出更新——通常触达 **10–15 张** 关联页面，横跨 `wiki/concepts/`、`wiki/mediations/`、`wiki/aporias/`、`wiki/reframings/`，保持双向 `[[wikilinks]]`。
5. **非前现代矛盾路由（严禁判赢与折中）**：若新资料与既有页面存在尖锐冲突，**严禁**裁定谁对谁错或折中抹平，必须把该不可通约张力升级写入 `wiki/aporias/`，标明分歧轴、各自隐含前提与成立边界。
6. **双导航同步**：更新 `wiki/index.md`，并在 `wiki/log.md` 末尾追加 `## [YYYY-MM-DD] ingest | <Title>`。

### 4.2 操作二：Query（索引优先检索与复利回写）

1. **必先读取 `wiki/index.md`**：禁止每次问答都从头暴力扫描 `raw/`；先通过 `wiki/index.md` 锁定候选 Wiki 页面。
2. **按需深钻与原典复核**：读取选定的 `wiki/` 页面综合推理；仅在需要签发 `[VERIFIED-QUOTE]` 逐字直引时回查 `raw/sources/`。
3. **多媒介思辨输出**：根据场景交付 Markdown 剖析、结构张力对照表、JSON Canvas 1.0 画布或 [`../templates/dialectical-lens.html`](../templates/dialectical-lens.html) 交互式显影画布。
4. **复利回写（Compounding File-Back）**：把本轮产生的新问题域重构、概念工程拆分或 [`06-electric-monks.md`](instruments/06-electric-monks.md) 双电子僧侣对撞结果编译回写至 `wiki/reframings/` 或 `wiki/aporias/`——让每次探索都沉淀为下次思考的地基。**硬禁令：严禁把未经编译的原始对话流水账直接倾倒进 `wiki/`！**
5. **双导航同步**：更新 `wiki/index.md`，并在 `wiki/log.md` 末尾追加 `## [YYYY-MM-DD] query | <Title>`。

### 4.3 操作三：Lint（图谱健康巡检与反前现代审查）

定期或在大规模 Ingest/Query 后执行两层共 12 项巡检，并向 `wiki/log.md` 追加 `## [YYYY-MM-DD] lint | <Title>`：

#### A. Karpathy 六项结构健康巡检
1. **跨页矛盾巡检**：定位不同页面间的隐性冲突 → 提升为 `wiki/aporias/` 一等页面（只显影张力，不判真伪）。
2. **陈旧论断巡检**：发现已被新材料证伪或语境推移的旧表述 → 记录历史演变轨迹并刷新 `updated:`。
3. **孤儿页面巡检**：查找零入链（0 inbound `[[wikilinks]]`）的孤立页面 → 编入相关概念/中介网络或显式标记。
4. **缺失概念页巡检**：识别被高频提及却无独立页面的关键概念 → 在 `wiki/concepts/` 建页补全谱系。
5. **缺失双向交叉链接巡检**：补齐 `concepts/`、`mediations/`、`aporias/`、`reframings/` 之间的断裂互链。
6. **知识盲区与下一步检索建议**：标出尚未核验或理论视角单一的盲区 → 经由 [`sourcing-protocol.md`](sourcing-protocol.md) 派发后续检索。

#### B. Dialectica 六项反前现代红线巡检（RL-1..RL-6）
1. **本质主义与目的论审查（RL-1）**：筛查并改写「X 本质上是……」「X 天然目的在于……」等超历史本质断言，重构为关系性/历史性条件化分析。
2. **打分板与输赢裁决清零审查（RL-2）**：扫描 YAML frontmatter 与正文，彻底清除任何数值打分、置信度百分比、Elo 或胜负裁定，仅保留合法非裁决 `epistemic_status`。
3. **透明语言观审查（RL-3）**：标出被当作无争议中立标签直接使用的核心承重词，要求经 [`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md) 解包。
4. **线性道德归因审查（RL-4）**：将简单归咎于「资本家贪婪 / 审核员失职 / 用户愚昧」的线性指责升级为 [`02-mediation-trace.md`](instruments/02-mediation-trace.md) 与 [`03-immanent-break.md`](instruments/03-immanent-break.md) 装置与反馈回路分析。
5. **经院权威与引用保真审查（RL-5）**：抽查思想家援引是否通过 [`sourcing-protocol.md`](sourcing-protocol.md) 门禁二删除测试与门禁三四级溯源标签，清查未核验引号与臆造页码。
6. **庸俗折中审查（RL-6）**：定位「各有利弊」「需在二者间寻找平衡点」等抹平矛盾的温吞收尾，重新拆开并路由至 `wiki/aporias/`。

---

## 5. 统一 YAML Frontmatter 契约与五类页面示例 (Unified YAML Frontmatter Contract & Page Examples)

### 5.1 权威 10 字段 YAML Frontmatter 契约（与 `dialectical-lens.html` 导出器严格同构）

所有 `wiki/` 下的实体页面（`sources/`、`concepts/`、`mediations/`、`aporias/`、`reframings/`）**必须**采用以下精确 10 字段 YAML Frontmatter（与 [`../templates/dialectical-lens.html`](../templates/dialectical-lens.html) 一键导出 Karpathy Wiki `.md` 100% 一致）：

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

### 5.2 字段验证规则与硬性禁忌

| 字段名 | 类型与格式要求 | 强制约束与常见陷阱 |
|---|---|---|
| `title` | 非空字符串 | 若包含 `: `、`#`、`[`、`{` 等 YAML 特殊字符，必须用双引号包裹 |
| `slug` | ASCII kebab-case 字符串 | 严格匹配 `^[a-z0-9]+(?:-[a-z0-9]+)*$`，且与文件名 `<slug>.md` 完全一致 |
| `type` | 枚举字符串 | 仅允许 `source` \| `concept` \| `mediation` \| `aporia` \| `reframing` |
| `epistemic_status` | 非裁决枚举字符串 | 仅允许 `situated` \| `contested` \| `provisional` \| `reframed`；绝不与 `sourcing-protocol.md` 引文标签混用 |
| `domain` | 非空字符串 | 简明议题领域标签（如 `AI Alignment & Governance`） |
| `lenses` | YAML 块列表 | 严格取自 `{L1-semiotic, L2-mediation, L3-immanent, L4-second-order, L5-reframe}` 的非空子集 |
| `sources` | 字符串列表 | 空列表 `[]` 或**必须加双引号的** wikilink / `raw/` 路径（例如 `- "[[ai-neutral-tool-speech]]"` 或 `- "raw/sources/2026-11-28-ai-neutral-tool-speech.md"`；带别名的双引号写法见 5.3 节 YAML 代码块）；**严禁在 YAML 中书写不加引号的 wikilink**，否则 YAML 解析器会将其误解析为二维嵌套列表 `[["Page"]]`！ |
| `created` / `updated` | ISO 日期 `YYYY-MM-DD` | 合法日历日期（Obsidian 原生日期属性，推荐无引号 `2026-11-28`） |
| `tags` | 非空字符串块列表 | 必须包含 `dialectica`；YAML 列表内省略前导 `#`；每个标签须含至少 1 个非数字字符（纯数字如 `1984` 非法） |

- **严禁出现的裁决与打分字段（Banned Keys）**：`score`、`scores`、`rating`、`ratings`、`winner`、`loser`、`verdict`、`grade`、`confidence`、`correctness`、`elo`、`rank`。

### 5.3 五类页面完整有效示例（覆盖全部 5 个 `type` 枚举值）

以下五份示例围绕 AI 对齐与治理示范案例（与 [`../demo/sample-dialectica.canvas`](../demo/sample-dialectica.canvas) 路径及 `#subpath` 标题 100% 对齐），剥离首尾 `---` Frontmatter 分隔符后，全部可由 PyYAML / `yq` 直接无错解析：

#### (1) `wiki/sources/ai-neutral-tool-speech.md` (`type: source`)

```yaml
---
title: "AI 中立工具论公共发言读本"
slug: "ai-neutral-tool-speech"
type: source
epistemic_status: situated
domain: "AI Alignment & Governance"
lenses:
  - L1-semiotic
  - L2-mediation
sources:
  - "raw/sources/2026-11-28-ai-neutral-tool-speech.md"
created: 2026-11-28
updated: 2026-11-28
tags:
  - dialectica
  - ai-governance
  - source-reading
---
```

该页正文包含锚点小节 `## 原文摘录`（与 [`../demo/sample-dialectica.canvas`](../demo/sample-dialectica.canvas) 中来源文件节点的 `"subpath": "#原文摘录"` 一一对应）：

```markdown
## 原文摘录

> 「人工智能本质上只是一种中立的通用工具，如同锤子或电力一样，本身没有立场。当前关于 AI 对齐的争议，归根结底只是工程层面的安全优化问题——只要把人类普遍价值准确编码进奖励函数并做好护栏测试，就能把风险降到可控范围。」

- 溯源状态：本地讨论种子文本（`raw/sources/2026-11-28-ai-neutral-tool-speech.md`，`[VERIFIED-QUOTE]`）；外部哲学词条对照见 SEP `ethics-ai`（Vincent C. Müller, rev. 2026-03-27，`[VERIFIED-PARAPHRASE]`）。
```

#### (2) `wiki/concepts/floating-signifier-neutral-tool.md` (`type: concept`)

```yaml
---
title: "中立工具：浮动能指与去政治化缝合"
slug: "floating-signifier-neutral-tool"
type: concept
epistemic_status: contested
domain: "AI Alignment & Governance"
lenses:
  - L1-semiotic
  - L4-second-order
sources:
  - "[[ai-neutral-tool-speech|AI 中立工具论陈述]]"
created: 2026-11-28
updated: 2026-11-28
tags:
  - dialectica
  - semiotics
  - floating-signifier
---
```

#### (3) `wiki/mediations/rlhf-reward-dispositif.md` (`type: mediation`)

```yaml
---
title: "RLHF 奖励装置与标注中介网络"
slug: "rlhf-reward-dispositif"
type: mediation
epistemic_status: situated
domain: "AI Alignment & Governance"
lenses:
  - L2-mediation
  - L3-immanent
sources:
  - "[[ai-neutral-tool-speech|AI 中立工具论陈述]]"
created: 2026-11-28
updated: 2026-11-28
tags:
  - dialectica
  - technics
  - dispositif
---
```

#### (4) `wiki/aporias/ai-alignment-proxy-collapse.md` (`type: aporia`)

```yaml
---
title: "对齐代理崩塌与内在张力"
slug: "ai-alignment-proxy-collapse"
type: aporia
epistemic_status: contested
domain: "AI Alignment & Governance"
lenses:
  - L3-immanent
  - L4-second-order
sources:
  - "[[ai-neutral-tool-speech|AI 中立工具论陈述]]"
  - "[[rlhf-reward-dispositif|RLHF 奖励装置]]"
created: 2026-11-28
updated: 2026-11-28
tags:
  - dialectica
  - aporia
  - ai-alignment
---
```

该页正文包含锚点小节 `## 核心张力与内在崩塌`（与 [`../demo/sample-dialectica.canvas`](../demo/sample-dialectica.canvas) 及第 7 节嵌入示范画布中 `"subpath": "#核心张力与内在崩塌"` 一一对应）：

```markdown
## 核心张力与内在崩塌

1. **内在限定否定（L3）**：当「对齐」依赖可量化的有用性/无害性代理奖励函数时，模型优化压力会系统性诱发阿谀奉承（sycophancy）与指标博弈，恰恰在满足代理指标的同时背离其宣称保护的判断独立性。
2. **双电子僧侣不可通约轴（M6）**：控制论工具优化范式（接受价值压缩换取可验证边界）与技术个体化装置政治范式（接受治理迟缓换取民主可争辩性）之间不存在无痛 50/50 折中点。
```

#### (5) `wiki/reframings/contestable-human-machine-coupling.md` (`type: reframing`)

```yaml
---
title: "可争辩的人机制度耦合：AI 对齐问题域重构"
slug: "contestable-human-machine-coupling"
type: reframing
epistemic_status: reframed
domain: "AI Alignment & Governance"
lenses:
  - L1-semiotic
  - L2-mediation
  - L3-immanent
  - L4-second-order
  - L5-reframe
sources:
  - "[[ai-alignment-proxy-collapse|对齐代理崩塌]]"
  - "[[floating-signifier-neutral-tool|中立工具浮动能指]]"
created: 2026-11-28
updated: 2026-11-28
tags:
  - dialectica
  - reframing
  - conceptual-engineering
---
```

---

## 6. Obsidian Flavored Markdown 卫生规范 (Obsidian Markdown Hygiene Rules)

为确保 LLM 生成的每一篇 Wiki 页面在 Obsidian 中零断链、零错位渲染、零属性解析故障，必须严格执行以下六条卫生规则：

1. **基于文件名的 Wikilinks（严禁裸写 YAML 别名）**：内部链接必须以**文件名 stem** 为目标——支持 `[[ai-alignment-proxy-collapse]]`、`[[ai-alignment-proxy-collapse|对齐代理崩塌]]`、`[[ai-alignment-proxy-collapse#核心张力与内在崩塌]]` 与块引用 `[[ai-alignment-proxy-collapse#^block-01]]`。仅凭 YAML `aliases:` 裸写 `[[对齐代理崩塌]]` 在 Obsidian 中无法可靠解析并会留下未解决幽灵链。
2. **YAML Frontmatter 内 Wikilink 强制加引号（Obsidian Properties 陷阱）**：在 YAML frontmatter 的标量或列表中引用页面时，**必须用双引号包裹**（例如 `- "[[ai-neutral-tool-speech|AI 中立工具论陈述]]"`）。若写成不加引号的 `- [[ai-neutral-tool-speech]]`，YAML 语法会把方括号当作嵌套流式数组解析成二维列表 `[["ai-neutral-tool-speech"]]`，破坏元数据校验与 Dataview 查询。
3. **Markdown 表格内竖线转义与表前空行**：
   - 任何 Markdown 表格上方**必须保留至少一行空行**。
   - 表格单元格内使用带别名的 wikilink 时，**必须把竖线转义为 `\|`**（即 `[[Page\|Alias]]`）；若在表格内漏写反斜杠写成 `[[Page|Alias]]`，GFM 解析器会把 `|` 误判为列分隔符导致整行塌陷。
4. **非纯数字 Obsidian 标签规则**：无论是正文行内 `#tag` / `#l3/immanent` 还是 YAML `tags:` 列表项，每个标签**必须包含至少一个非数字字符**。纯数字标签如 `#1984` 或 `#2026` 在 Obsidian 中是**无效标签**（应写为 `#year-1984` 或 `#ai-2026`）；行内标签遇空格终止，YAML `tags:` 中不加 `#`。
5. **标准 Obsidian Callout 语义约定**：
   - `> [!note]`：结构诊断与中介机制摘要
   - `> [!question]`：开放式启发思辨提问（绝非封闭测验）
   - `> [!warning]`：反前现代滑落预警或新框架自身盲区提示
   - `> [!abstract]-`：可折叠的双电子僧侣隔离卷宗或文献核验明细
6. **四级认识论标签对齐**：正文及来源卡片中的所有外部引用，必须严格采用 [`sourcing-protocol.md`](sourcing-protocol.md) 定义的四类标签之一：`[VERIFIED-QUOTE]`、`[VERIFIED-PARAPHRASE]`、`[MEMORY-CONCEPTUAL]`、`[WORKING-ANALOGY]`。

下表示范了符合上述全部 Obsidian 卫生规范（表前空行 + 表格内 `\|` 转义 + 文件名链接）的五类页面速查表：

| 页面类型 (`type`) | 存放目录 | Obsidian 表内合规链接示例 | 推荐 `epistemic_status` | 对应思辨仪器 |
|---|---|---|---|---|
| `source` | `wiki/sources/` | [[ai-neutral-tool-speech\|AI 中立工具论陈述]] | `situated` | [`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md) |
| `concept` | `wiki/concepts/` | [[floating-signifier-neutral-tool\|中立工具浮动能指]] | `contested` | [`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md)、[`04-second-order.md`](instruments/04-second-order.md) |
| `mediation` | `wiki/mediations/` | [[rlhf-reward-dispositif\|RLHF 奖励装置]] | `situated` | [`02-mediation-trace.md`](instruments/02-mediation-trace.md) |
| `aporia` | `wiki/aporias/` | [[ai-alignment-proxy-collapse\|对齐代理崩塌]] | `contested` | [`03-immanent-break.md`](instruments/03-immanent-break.md)、[`06-electric-monks.md`](instruments/06-electric-monks.md) |
| `reframing` | `wiki/reframings/` | [[contestable-human-machine-coupling\|可争辩的人机制度耦合]] | `reframed` | [`05-reframe-engine.md`](instruments/05-reframe-engine.md) |

---

## 7. Obsidian JSON Canvas 1.0 写入规范 (JSON Canvas Spec 1.0 Emission Rules)

### 7.1 权威规范与序列化铁律

本节严格遵循 `obsidianmd/jsoncanvas` **Version 1.0 (2024-03-11)**（`https://jsoncanvas.org/spec/1.0/`），并与伴生交互画布模板 [`../templates/dialectical-lens.html`](../templates/dialectical-lens.html) 的 `.canvas` 导出器保持严格契约同步。生成 `.canvas` 文件时**必须**使用编程语言原生 JSON 序列化器输出无 BOM UTF-8 文本：

- JavaScript / 浏览器导出器：`JSON.stringify(canvasObj, null, 2)`
- Python 脚本：`json.dumps(canvas_obj, ensure_ascii=False, indent=2) + "\n"`

**严禁手工拼接 JSON 字符串模板**，以彻底杜绝未转义双引号与双重转义字面量 `\\n`（Obsidian 会把双重转义 `\\n` 原样显示为两个可见字符 `\n` 而非换行）。

### 7.2 必须满足的八项技术不变量

1. **顶层字段白名单**：顶层对象仅包含 `"nodes": [...]` 与 `"edges": [...]` 两个数组键；严禁出现 `version`、`meta`、`title` 等非规范键或任何 `null` / `undefined` 字段值。
2. **全局唯一 16 位小写十六进制 ID**：`nodes` 与 `edges` 并集中每一项的 `id` 必须严格匹配 `^[0-9a-f]{16}$` 且全局互不重复。
3. **严格整数几何坐标与尺寸**：`x`、`y` 必须为严格整数（允许负整数；禁止浮点数与布尔值）；`width`、`height` 必须为严格正整数（`> 0`）。
4. **升序 Z-Index（Group 必须在子节点之前）**：`nodes[]` 按从底层到顶层顺序渲染（`nodes[0]` 最底）。**每一个 `group` 节点在 `nodes[]` 中的数组索引，必须严格小于其空间包围的每一个子节点索引**；否则分组背景会遮挡内部卡片。
5. **分组留白与零兄弟重叠**：
   - 分组内边距：带 `label` 的分组顶部标题净空 `>= 50px`（推荐 `80px`），左/右/下内边距 `>= 20px`（推荐 `40px`）。
   - 兄弟防碰撞：任意两张非分组节点卡片的包围盒互不相交，且至少在一个轴向上保有 `>= 40px` 间距；任意两个非嵌套分组之间同样保有 `>= 40px` 间距。
6. **1.5× 中日韩（CJK）卡片宽度法则**：凡 `text` 节点正文含 CJK 汉字，宽度必须 `>= 420px`（推荐普通卡 `460–540px`，宽综合卡 `600–960px`），避免在 Obsidian 中出现过窄折行与纵向溢出。
7. **四类节点字段白名单（严禁跨类型混用键）**：
   - `text`：必填 `text`（Markdown 字符串，使用真实换行符 `\n`，严禁字面 `\\n`）；可选 `color`。
   - `file`：必填 `file`（相对于 Vault 根目录的正斜杠路径，无前导 `/`）；可选 `subpath`（**必须以 `#` 开头**，如 `"#核心张力与内在崩塌"` 或 `"#^block-id"`）、`color`。
   - `link`：必填 `url`（有效 `https://` 或 `http://` 链接）；可选 `color`。
   - `group`：可选 `label`、`background`、`backgroundStyle`（仅限 `"cover" | "ratio" | "repeat"`）、`color`。
8. **连线（Edge）引用完整性**：必填 `id`、`fromNode`、`toNode`（必须 100% 指向 `nodes[]` 中真实存在的 `id`，零悬空边）；可选 `fromSide` / `toSide` ∈ `{"top", "right", "bottom", "left"}`；可选 `fromEnd` / `toEnd` ∈ `{"none", "arrow"}`；可选 `color`、`label`。

### 7.3 Dialectica 统一视觉色彩映射表（与 `dialectical-lens.html` 及 `sample-dialectica.canvas` 同步）

> **类型铁律**：JSON Canvas 的 `color`（`canvasColor`）**必须是字符串**（预设 `"1"`–`"6"` 或 7 位十六进制 `"#RRGGBB"`），**严禁使用整数**（例如写 `1` 而非 `"1"` 会导致校验失败）或 3 位简写十六进制。

| 思辨角色 / 层次 | `canvasColor`（仅限字符串） | Obsidian 预设 / 色值含义 | Lens HTML 对应色值 |
|---|---|---|---|
| 透镜 1 · 符号与语用解包（`L1`） | `"3"` | 黄色（Yellow） | `#B5432A` |
| 透镜 2 · 条件化与中介追踪（`L2`） | `"2"` | 橙色（Orange） | `#9A6515` |
| 透镜 3 · 内在批判 / 裂隙（`L3` / Aporia） | `"1"` | 红色（Red） | `#256B52` |
| 透镜 4 · 二阶观察（`L4`）与双电子僧侣分组（`M6`） | `"6"` | 紫色（Purple） | `#2B547E` |
| 透镜 5 · 问题域重构与概念工程（`L5`） | `"4"` | 绿色（Green） | `#7A355B` |
| 原始材料 / 一手来源（`file` / `link` / Source） | `"5"` | 青色（Cyan） | — |
| 电子僧侣甲 · 隔离范式卡（Monk A，位于 M6 分组内） | `"#8C4A27"` | 锻铜褐（Burnished Bronze） | `#8C4A27` |
| 电子僧侣乙 · 隔离范式卡（Monk B，位于 M6 分组内） | `"#2C4D75"` | 深钴蓝（Deep Cobalt） | `#2C4D75` |

### 7.4 四类型节点最小合规 JSON Canvas 1.0 嵌入示范

以下最小画布包含全部 4 种节点类型（`group` 在索引 `0` 先于 4 个子节点；`text` 宽 `460 >= 420`；`file` 带 `#` `subpath`；`link` 指向已核验 SEP 词条 `https://plato.stanford.edu/entries/ethics-ai/`；零重叠、零悬空边）。完整 17 节点 / 15 连线示范请见 [`../demo/sample-dialectica.canvas`](../demo/sample-dialectica.canvas)：

```json
{
  "nodes": [
    {
      "id": "c1a0000000000001",
      "type": "group",
      "x": 0,
      "y": 0,
      "width": 1080,
      "height": 620,
      "color": "5",
      "label": "AI 对齐四类型节点最小示范 · Minimal 4-Type Exemplar"
    },
    {
      "id": "c1a1000000000001",
      "type": "text",
      "x": 40,
      "y": 80,
      "width": 460,
      "height": 220,
      "color": "3",
      "text": "### L1 · 浮动能指解包\n- 「中立工具」把治理权分配缝合为纯工程问题。\n- 预设安全指标背后存在单一普遍人类价值。"
    },
    {
      "id": "c1a1000000000002",
      "type": "file",
      "x": 580,
      "y": 80,
      "width": 460,
      "height": 220,
      "color": "1",
      "file": "wiki/aporias/ai-alignment-proxy-collapse.md",
      "subpath": "#核心张力与内在崩塌"
    },
    {
      "id": "c1a1000000000003",
      "type": "link",
      "x": 40,
      "y": 360,
      "width": 460,
      "height": 220,
      "color": "5",
      "url": "https://plato.stanford.edu/entries/ethics-ai/"
    },
    {
      "id": "c1a1000000000004",
      "type": "text",
      "x": 580,
      "y": 360,
      "width": 460,
      "height": 220,
      "color": "4",
      "text": "### L5 · 问题域重构\n- 放弃「服从单一价值函数」的旧框。\n- 追问如何建构可争辩、可审计的人机制度耦合。"
    }
  ],
  "edges": [
    {
      "id": "c1ae000000000001",
      "fromNode": "c1a1000000000003",
      "fromSide": "top",
      "fromEnd": "none",
      "toNode": "c1a1000000000001",
      "toSide": "bottom",
      "toEnd": "arrow",
      "color": "5",
      "label": "SEP 词条核验"
    },
    {
      "id": "c1ae000000000002",
      "fromNode": "c1a1000000000001",
      "fromSide": "right",
      "fromEnd": "none",
      "toNode": "c1a1000000000002",
      "toSide": "left",
      "toEnd": "arrow",
      "color": "1",
      "label": "揭示代理崩塌"
    },
    {
      "id": "c1ae000000000003",
      "fromNode": "c1a1000000000002",
      "fromSide": "bottom",
      "fromEnd": "none",
      "toNode": "c1a1000000000004",
      "toSide": "top",
      "toEnd": "arrow",
      "color": "4",
      "label": "转向问题域重构"
    }
  ]
}
```

---

## 8. 无 Obsidian 环境的优雅降级协议 (No-Obsidian Graceful Fallback)

当用户未安装 Obsidian、在纯终端 Codex CLI 中工作，或处于无桌面插件的受限沙箱环境时，Dialectica 绝不要求安装任何第三方软件，按以下两级优雅降级：

### 8.1 首选可视化降级：零外链交互式「思辨显影画布」HTML

直接生成或加载自包含单文件 [`../templates/dialectical-lens.html`](../templates/dialectical-lens.html)（100% 零 CDN 内联 HTML/CSS/JS，可在 Antigravity Artifact 侧边栏或任意浏览器离线 `file://` 打开）：
- 同步呈现五阶多透镜重叠高亮、交互式 SVG 张力中介图、双电子僧侣 M6 隔离对撞面板；
- 内置一键导出 Karpathy Wiki `.md` 与 JSON Canvas 1.0 `.canvas`，并在沙箱 iframe 禁止 Blob 下载时自动弹出「预览与一键复制弹窗」。

### 8.2 纯终端 / 纯 Markdown 降级：Mermaid `graph TD` + 相对路径摘要表

当无浏览器预览能力时，输出 **Mermaid `graph TD` 结构图**（使用 `subgraph` 映射 4 个 Canvas 分组，所有含括号/标点的节点标签均加双引号）并附带**标准相对路径摘要表**：

```mermaid
graph TD
  subgraph G1["材料来源与语境 · Source & Context"]
    T_SRC["原文材料：AI 中立工具论与安全优化陈述"]
    F_SRC["Wiki 来源读本：ai-neutral-tool-speech.md"]
    L_SEP["SEP 权威词条：ethics-ai"]
  end

  subgraph G2["五阶非前现代思辨显影 · 5-Lens Dissection"]
    T_L1["L1 · 符号与语用解包"]
    T_L2["L2 · 条件化与中介追踪"]
    T_L3["L3 · 内在批判与系统反馈"]
    T_L4["L4 · 二阶观察与陈述位置"]
    T_L5["L5 · 问题域重构与概念工程"]
  end

  subgraph G3["双电子僧侣隔离对撞 · Dual Electric Monks (M6)"]
    T_MONK_A["电子僧侣甲 · 控制论工具优化范式"]
    T_MONK_B["电子僧侣乙 · 技术个体化与装置政治范式"]
    T_COLLISION["Phase 3 · 非折中碰撞综合"]
  end

  subgraph G4["问题域重构与裂隙沉淀 · Reframed Problem Space"]
    T_REFRAME["开放思辨重构提问集"]
    F_APORIA["Wiki 裂隙页：ai-alignment-proxy-collapse.md"]
  end

  L_SEP -->|SEP 权威词条核验| F_SRC
  F_SRC -->|一手来源归档| T_SRC
  T_SRC -->|解包浮动能指| T_L1
  T_L1 -->|追踪技术与制度中介| T_L2
  T_L2 -->|代理优化诱发内在崩塌| T_L3
  T_L3 -->|反观编码盲区与陈述位置| T_L4
  T_L4 -->|转向问题域重构| T_L5
  T_L2 -->|范式分裂 · 控制论优化侧| T_MONK_A
  T_L4 -->|范式分裂 · 装置政治侧| T_MONK_B
  T_MONK_A <-->|不可通约张力| T_MONK_B
  T_MONK_A -->|隔离交付 · 自承代价| T_COLLISION
  T_MONK_B -->|隔离交付 · 自承代价| T_COLLISION
  T_COLLISION -->|共享隐含前提 → 开放重构| T_REFRAME
  T_L5 -->|概念工程与分析单位迁移| T_REFRAME
  T_COLLISION -->|裂隙沉淀| F_APORIA
```

无 Obsidian 环境下写入 Vault 汇总页的伴生 Markdown 摘要表模板（同时兼容纯 Markdown 阅读器的标准相对路径与 Obsidian 表内转义 wikilink）：

```markdown
| 节点 / Node | 层次 / Lens | 标准相对链接 (No-Obsidian) | Obsidian 表内转义链接 | 核心结构切口 |
|---|---|---|---|---|
| 一手发言读本 | Source | [AI 中立工具论陈述](sources/ai-neutral-tool-speech.md) | [[ai-neutral-tool-speech\|AI 中立工具论陈述]] | 锚定原文与 SEP 核验基线 |
| 中立工具能指 | L1 | [中立工具浮动能指](concepts/floating-signifier-neutral-tool.md) | [[floating-signifier-neutral-tool\|中立工具浮动能指]] | 拆解去政治化浮动能指与举证责任转移 |
| RLHF 奖励装置 | L2 | [RLHF 奖励装置](mediations/rlhf-reward-dispositif.md) | [[rlhf-reward-dispositif\|RLHF 奖励装置]] | 追踪标注规范、算力集中与技术共个体化 |
| 对齐代理崩塌 | L3 / M6 | [对齐代理崩塌](aporias/ai-alignment-proxy-collapse.md) | [[ai-alignment-proxy-collapse\|对齐代理崩塌]] | 显影代理优化诱发的阿谀奉承与不可通约裂隙 |
| 人机制度耦合 | L5 | [可争辩的人机制度耦合](reframings/contestable-human-machine-coupling.md) | [[contestable-human-machine-coupling\|可争辩的人机制度耦合]] | 将分析单位迁至可追责的多中心耦合架构 |
```

### 8.3 规范相对交叉链接清单 (Canonical Relative Links from `dialectica/references/`)

- 核心内核与球童路由：[`../SKILL.md`](../SKILL.md)
- 开放思想资源库与一手保真协议：[`sourcing-protocol.md`](sourcing-protocol.md)
- 六张思辨仪器卡：[`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md)、[`02-mediation-trace.md`](instruments/02-mediation-trace.md)、[`03-immanent-break.md`](instruments/03-immanent-break.md)、[`04-second-order.md`](instruments/04-second-order.md)、[`05-reframe-engine.md`](instruments/05-reframe-engine.md)、[`06-electric-monks.md`](instruments/06-electric-monks.md)
- 伴生交互式显影画布模板：[`../templates/dialectical-lens.html`](../templates/dialectical-lens.html)
- 完整 17 节点 JSON Canvas 1.0 示范画布：[`../demo/sample-dialectica.canvas`](../demo/sample-dialectica.canvas)

---

## 9. 跨会话历史追踪与云端同步协议 (Cross-Session History & Harness-Adaptive Cloud Sync)

Dialectica 不仅记录客观思辨知识图谱，也支持跨会话持续追踪用户的**非前现代思维演化历史**，并自动适配主流 Agent Harness（Google Antigravity、OpenAI Codex、Claude Code、Cursor 及 MCP 生态）已挂载的云端接口（**Google Drive**、**Notion**、**Git**），无需额外编写专用后端服务。

### 9.1 记录什么：非前现代个人思辨谱系 (`wiki/profile.md`)

严禁在任何历史档案中写入数值分数、段位、胜率或能力星级（`RL-2`）。历史追踪以轻量级 Markdown 档案 `wiki/profile.md` 为中心，仅记录四类可演化的结构化线索：

1. **思维盲点与前现代滑落谱系**：按 `RL-1`–`RL-6` 归纳用户在历次对话中反复浮现的默认框架或本质化惯性，每条附日期、议题与具体原句锚点。
2. **思辨仪器掌握脉络**：记录用户在 `L1`（符号解包）至 `L5`（问题域重构）及 `M6`（双电子僧侣对撞）中表现出的敏锐切口与尚待打磨的动作（纯质性描述，绝不评级）。
3. **跨领域概念与裂隙索引**：指向用户历次沉淀的核心 `wiki/concepts/`、`wiki/aporias/` 与 `wiki/reframings/` 条目，方便下次 `S7` 开场直接跨议题互照。
4. **同步偏好与主库锚点 (`Sync Target`)**：记录用户确认的主同步后端（如 `Google Drive` / `Notion` / `Local Git`）、云端根路径或 Database 名称，以及最近一次同步日期与摘要。

`wiki/profile.md` 标准轻量骨架：

```markdown
# Dialectica 个人思辨谱系 (Thinking Genealogy)

> 跨会话思维演化记录；严格非量化、非裁决，仅追踪区分方式、盲点迁移与未决张力。

## Sync Target (同步配置)
- Primary backend: `Google Drive` (folder: `Dialectica-Vault/`)
- Secondary mirror: `Local Obsidian Vault`
- Last synced: `2026-11-28`

## Recurring Blind Spots & Premodern Relapses (反复浮现的盲点)
- `RL-1` / `RL-3` (`2026-11-28`, AI Governance): 倾向将「工具中立」当作前政治起点，跳过接口与奖励装置的中介作用 → 见 `wiki/concepts/floating-signifier-neutral-tool.md`

## Instrument Trajectory (思辨仪器演进)
- 敏锐区：能迅速识别政策口号中的二元对立（`L1` / `L3`）。
- 深化区：在撞入二律背反后容易退回折中叙事，需继续练习 `L4` 陈述位置反观与 `L5` 分析单位迁移。

## Open Aporias Queue (待续未决裂隙)
- `ai-alignment-proxy-collapse` (`contested`, `2026-11-28`) — 代理奖励函数优化与判断独立性的内在张力。
```

### 9.2 Harness 能力自动探测与四层同步适配器

在 `S7`（开场唤醒历史）或 `S5`（复盘归档同步）时，主 Agent **静默探测当前运行环境已连接的工具/插件/MCP 接口**，绝不硬编码单一 CLI 名称，也不在插件未连接时假装同步成功：

| 同步后端 (Backend) | Harness 能力探测信号 | 拉取流程 (`S7` 轻量化 Pull) | 写回流程 (`S5` 幂等 Push) |
|---|---|---|---|
| **Google Drive** | 检测到 `gdrive` CLI、Google Drive MCP 或 Google Workspace 插件已连接 | 定位目录 `Dialectica-Vault/` → 仅拉取 `wiki/profile.md`、`wiki/index.md` 及与当前议题最相关的 2–3 篇 `wiki/aporias/` 或 `wiki/concepts/`（禁止整库全量灌入上下文） | 严格镜像本地三层目录结构；`raw/` 只增不改；`wiki/*.md` 按文件名 `<slug>.md` 先检索远端是否存在，存在则**原位更新 (update in place)**，不存在才上传新建，杜绝产生 `(1)` 重复副本 |
| **Notion** | 检测到 Notion MCP、Notion 插件或 `notion` CLI 已连接 | 检索根页或数据库 `Dialectica Vault` → 先读 `Thinking Genealogy & Index` 总览页，再按 `Domain` / `Slug` / `Epistemic Status = contested` 查询最相关的 2–3 条记录 | 按第 9.3 节 **Notion 双向映射契约**以 `Slug` 为唯一主键执行 upsert（存在则更新属性与正文块，不存在才建页），并同步更新总览页 |
| **Git / 本地 Vault** | 检测到工作区或指定路径存在 `wiki/index.md` 或 `.git` 仓库 | 可选执行非破坏性 `git pull --ff-only`（遇分叉不强覆盖，交由用户确认）→ 读取 `wiki/profile.md` 与 `wiki/index.md` | 执行第 4 节 Ingest/Query 回写并刷新 `wiki/profile.md`、可选导出 `.canvas` → 提示或经授权执行 `git commit` 与 `git push` |
| **无连接 / 纯聊天降级** | 未连接任何云端插件且无持久化文件系统 | 提示用户粘贴上一次的 `[Dialectica Sync Snapshot]` 块即可秒级恢复跨会话谱系 | 复盘末尾自动输出 8 行以内的便携式 `[Dialectica Sync Snapshot]`，支持用户一键复制存入 Notion / Drive / 备忘录 |

### 9.3 Notion Database 双向属性映射契约

当同步目标为 **Notion** 时，将第 5 节的 10 字段 YAML 实体与 `wiki/profile.md` 无损映射为 Notion Database 属性（**严禁在 Database 中新增任何数值打分、星级或胜负列**）：

| 本地 Wiki YAML 字段 | Notion Database 属性名 | Notion 属性类型 | 同步约束 |
|---|---|---|---|
| `title` | `Name` | Title | 页面主标题 |
| `slug` | `Slug` | Rich Text | **全局幂等主键**；写回前必按此字段检索去重 |
| `type` | `Type` | Select | 仅限 `source` / `concept` / `mediation` / `aporia` / `reframing` |
| `epistemic_status` | `Epistemic Status` | Select | 仅限 `situated` / `contested` / `provisional` / `reframed` |
| `domain` | `Domain` | Select / Text | 议题领域标签 |
| `lenses` | `Lenses` | Multi-select | `L1-semiotic` 至 `L5-reframe` 非空子集 |
| `sources` | `Sources` | Rich Text / Relation | 保留原始来源路径与四级认识论标签 |
| `created` / `updated` | `Created` / `Updated` | Date | ISO 日期 `YYYY-MM-DD` |
| `tags` | `Tags` | Multi-select | 必含 `dialectica`，不含纯数字标签 |

正文 Markdown（含 Callout、双电子僧侣折叠记录与来源锚点）直接写入该 Notion 页面的区块内容；`wiki/profile.md`、`wiki/index.md` 与 `wiki/log.md` 同步为同级独立页面（`Thinking Genealogy`、`Wiki Index`、`Audit Log`）。

### 9.4 显式同意、幂等主键与非前现代冲突处理

1. **云端写入显式同意门禁（Consent Gate）**：涉及外部云端（Google Drive / Notion / 远程 Git push）的写入操作，必须先在 `S5` 复盘末尾用 2–3 行列出本次拟同步的 `slug` 清单与目标后端，经用户确认（或用户本次已明确发出「同步到 Drive / Notion」指令）后再执行写操作；严禁在后台未经告知静默改写用户的外部云盘或 Notion 数据库。
2. **多后端主从明确**：若当前 Harness 同时连接多个后端（例如同时连接了 Google Drive 与 Notion，且存在本地目录），首次同步时询问用户选定一个**主库（Primary）**并写入 `wiki/profile.md`，后续会话自动遵循该主库，仅在用户要求时做双端镜像。
3. **非破坏性冲突消解（严禁静默覆盖旧观点）**：
   - `raw/` 下的原件始终**只增不改**，永不覆盖。
   - `wiki/log.md` 始终**只追加合并**；每次同步操作不另造新操作类型，而是作为 `- Sync: pushed to <backend> (slugs: ...)` 明细行附在对应 `ingest` / `query` / `lint` 日志条目之下，严格保持 `log.md` 的三操作 `grep` 契约。
   - 若远端（Drive / Notion）与本地对同一 `slug` 的核心论断出现实质性立场演进或分歧，**严禁按「最后写入获胜」静默覆盖旧思想**——保留旧表述并标注日期轨迹，刷新 `updated:`，将未消解的结构张力升级路由至 `wiki/aporias/`，并在对话中向用户显影这道「跨时间认知漂移」。
4. **便携式无状态快照模板（Stateless Fallback）**：当环境没有任何云端或文件工具时，在 `S5` 末尾附带以下紧凑块供用户复制带走：

```markdown
[Dialectica Sync Snapshot | 2026-11-28]
- Topics & Slugs: `ai-alignment-proxy-collapse` (`contested`), `contestable-human-machine-coupling` (`reframed`)
- Shifted Distinction: 从「中立工具 + 安全优化」迁至「可争辩的人机制度耦合」
- Recurring Blind Spot: `RL-1`/`RL-3` 易把治理争议折叠为纯工程中立指标
- Open Aporia (Next S7 Hook): 代理奖励可验证性与主体判断独立性的内在张力
- Preferred Sync Target: Google Drive / Notion (待连接时可一键导入)
```
