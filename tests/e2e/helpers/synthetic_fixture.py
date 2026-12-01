"""EXPLICIT-ONLY synthetic positive fixture & 29 negative mutators for E2E self-verification.

HARD ANTI-FALLBACK FIREWALL:
This module may ONLY be imported by `tests/e2e/verify_suite_mutations.py`.
It must NEVER be imported by `run_e2e.py`, `helpers/paths.py`, or any `tier1..4` test module.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

# ---------------------------------------------------------------------------
# 1. SKILL.md (< 150 lines, safe frontmatter, RL-1..6, S1..S7, 9 1-hop links)
# ---------------------------------------------------------------------------

SYNTHETIC_SKILL_MD = """---
name: dialectica
description: "Dialectica 非前现代五阶结构化思辨与辩论教练，采用球童隐形路由与双电子僧侣隔离对撞，拒绝打分判输赢。Non-premodern 5-stage dialectical inquiry coach with zero scoring or win-loss verdicts."
license: MIT
metadata:
  author: "dialectica-project"
  version: "1.0.0"
  short-description: "Dialectica 非前现代五阶思辨教练，球童隐形路由、双电子僧侣对撞、不打分不判输赢。Non-premodern dialectical skill."
---

# Dialectica — 非前现代五阶结构化思辨教练

Dialectica 旨在培养结构化思辨能力而非裁判对错。本技能遵循渐进式披露：仅在对话需要时按需读取对应参考文档。

## 反前现代六条红线（Anti-Premodern Red Lines）

1. **RL-1 拒斥本质主义与目的论**：拒绝诉诸“本来如此”的静态本质（essentialism）或线性历史目的论（teleology）。
2. **RL-2 拒斥独断裁判与绝对起点**：严禁打分（例如禁止输出 8/10 或 88/100）、禁止判输赢或充当上帝视角裁判（God Trick / arbiter / verdict）。
3. **RL-3 拒斥透明语言观**：语言不是透明窗户（transparent language），而是具施为力量（performative）的符号操作。
4. **RL-4 拒斥线性道德归因**：拒绝把系统性张力化约为个别好人/坏人的线性道德归因（linear moral attribution）。
5. **RL-5 拒斥经院式权威压人**：禁止堆砌未化用的黑话或用权威名字压人（scholastic authority bullying / jargon flexing）。
6. **RL-6 拒斥庸俗折中**：严禁“各打五十大板”“有利有弊”式庸俗折中（vulgar compromise / both-sides middle ground）。

**输出前自检与纠偏恢复（Pre-Output Self-Check & Recovery）**：每次回复前自检是否滑入 RL-1..RL-6；一旦触发，立即重写纠偏，改以结构诊断与张力显影呈现。

## 球童隐形路由（Caddie Invisible Routing）

每轮按需隐形加载 **1-2 个**思辨仪器，坚持**化用优先（assimilation-first）**的自然日常语言表达，**禁止在常规回合机械罗列全部五阶（no mechanical stage-dumping）**。

| 对话状态 | 触发特征 | 默认隐形加载 | 输出与教练动作 |
|---|---|---|---|
| **S1 开场 (Opening)** | 首次抛出命题或直觉判断 | 仪器 01 / 02 | 温和解包关键词与前提，避免压迫感 |
| **S2 对抗与深化 (Provocation / Sparring)** | 立场清晰并愿意接受钢人质询 | 仪器 02 / 03 | 进行内在对抗与条件化反事实追问 |
| **S3 僵局与独断循环 (Stuck / Dogmatic Loop)** | 反复兜圈或陷入固定二元站队 | 仪器 06 (双电子僧侣) + 04 | 启动双电子僧侣隔离对撞或二阶观察破局 |
| **S4 概念塌缩与困惑 (Conceptual Collapse)** | 原概念失效、讨论失焦 | 仪器 05 (问题域重构) | 重新框定问题域与概念工程切换尺度 |
| **S5 复盘与反观 (Reflection)** | 阶段性总结或请求可视化沉淀 | 仪器 04 + Wiki + 画布 | 结构诊断、盲区追踪，写入 Wiki 或显影画布 |
| **S6 刻意练习 (Deliberate Practice)** | 用户请求针对性微练习 (micro-drill) | 按弱项选 1 张仪器卡 | 设计无打分单项思维微练习与盲点反馈 |
| **S7 跨会话延续 (Cross-Session)** | 延续既往议题或检索历史笔记 | `wiki-schema.md` | 检索历史张力与 aporias，延续思维轨迹 |

## 非计分板教练连续性（Non-Scoreboard Coaching Continuity）

完整保留开场、对抗、复盘、刻意练习、跨会话五种教练模式，但**零打分、不判输赢**；以**结构诊断与盲区追踪（structural diagnostics & blind-spot trace）**替代计分板。每轮收束于 **1-2 个开放式思辨问题**作为下一步抓手。

## 1-Hop 渐进式披露资源索引与主代理原则

**主代理先行读取原则（Codex Main-Agent Invariant）**：主代理必须先自行读取本文件及所需的参考仪器卡，再向子代理下发自包含简报，严禁委派子代理替自己阅读技能文档。

- 仅当需解包符号与语用时读取：[01-semiotic-unpack.md](references/instruments/01-semiotic-unpack.md)
- 仅当需追踪条件化与中介装置时读取：[02-mediation-trace.md](references/instruments/02-mediation-trace.md)
- 仅当需内在批判与系统反馈分析时读取：[03-immanent-break.md](references/instruments/03-immanent-break.md)
- 仅当需二阶观察与陈述位置反观时读取：[04-second-order.md](references/instruments/04-second-order.md)
- 仅当需问题域重构与概念工程时读取：[05-reframe-engine.md](references/instruments/05-reframe-engine.md)
- 仅当陷入 S3 僵局需双电子僧侣对撞时读取：[06-electric-monks.md](references/instruments/06-electric-monks.md)
- 仅当进入针锋相对实战对抗、六轴调参或 5 分钟微练习时读取：[sparring-protocol.md](references/sparring-protocol.md)
- 仅当引入外部理论或核验引文时读取：[sourcing-protocol.md](references/sourcing-protocol.md)
- 仅当沉淀跨会话知识库或导出画布时读取：[wiki-schema.md](references/wiki-schema.md)
- 仅当生成交互式思辨显影画布时读取：[dialectical-lens.html](templates/dialectical-lens.html)

## 平台适配与优雅降级

在离线、无联网搜索、无子代理或无 Obsidian 环境下自动优雅降级：不中断思辨对话，不编造引文，双电子僧侣降级为单上下文盲协议，知识图谱降级为 Mermaid 与单文件 HTML。
"""

SYNTHETIC_OPENAI_YAML = """interface:
  display_name: "Dialectica"
  short_description: "Dialectica 非前现代五阶结构化思辨教练：球童隐形路由、双电子僧侣隔离对撞、不打分不判输赢。Non-premodern dialectical inquiry skill."
  brand_color: "#B5432A"
  default_prompt: "Use $dialectica to unpack hidden premises, mediations, and tensions without scoring."
policy:
  allow_implicit_invocation: true
"""

SYNTHETIC_README_MD = """# Dialectica — 双平台非前现代思辨技能包

Dialectica 遵循 Agent Skills 开放标准，同时兼容 **Google Antigravity** 与 **OpenAI Codex**。

## 安装与目录放置（物理复制，禁止软链）

- **Google Antigravity**：将本目录物理复制（physical copy，**严禁使用 symlink 软链接**，避免 Antigravity 2.0 目录符号链接加载异常）至工作区 `.agents/skills/dialectica` 或用户全局 `~/.gemini/config/skills/dialectica`，通过 `/dialectica` 调用。
- **OpenAI Codex**：将本目录放置于 `.agents/skills/dialectica`、全局 `~/.agents/skills/dialectica` 或 `~/.codex/skills/dialectica`，通过 `$dialectica` 显式调用或依赖 `allow_implicit_invocation: true` 隐式触发。

## 交互式显影画布预览

- 实时三案例 Demo：[demo/dialectical-lens-demo.html](demo/dialectical-lens-demo.html)（直接本地浏览器打开，零 CDN）。
- 可复用单文件模板：[templates/dialectical-lens.html](templates/dialectical-lens.html)。
- 核心入口：[SKILL.md](SKILL.md) 与 Codex 元数据 [agents/openai.yaml](agents/openai.yaml)。
- 知识库与画布规范：[references/wiki-schema.md](references/wiki-schema.md)、示例画布 [demo/sample-dialectica.canvas](demo/sample-dialectica.canvas)。

## 离线与无工具优雅降级（Graceful Degradation）

- 无联网检索时依据 [references/sourcing-protocol.md](references/sourcing-protocol.md) 降级为 `MEMORY-CONCEPTUAL` / `WORKING-ANALOGY`，零编造。
- 无子代理能力时依据 [references/instruments/06-electric-monks.md](references/instruments/06-electric-monks.md) 降级为单上下文盲协议。
- 无 Obsidian 时降级为 Mermaid 图谱与单文件 HTML 显影画布。
"""

# ---------------------------------------------------------------------------
# 2. Six Instrument Cards (01..06-*.md) — Uniform 8-section anatomy
# ---------------------------------------------------------------------------

INSTRUMENT_TEMPLATES: dict[str, str] = {
    "01-semiotic-unpack.md": """---
instrument_id: "I01"
slug: "01-semiotic-unpack"
stage_label: "操作 1 · 符号与语用解包"
lens_id: 1
lens_color_hex: "#B5432A"
canvas_color: "3"
primary_operation: "拆解浮动能指、自然化神话、言语施为力与隐含预设"
load_condition: "当命题把争议性概念当作不言自明的透明标签时加载"
---

# 仪器 1：符号、语用与施为解剖

## 1. 触发信号 (Trigger Signals)
当论述频繁诉诸“自然”“理性”“常识”“中立”等浮动能指（floating signifier）或把评价伪装成客观描述时触发。

## 2. 核心操作 (Core Operation)
追踪能指滑移（signifier slippage）、罗兰·巴特的自然化神话（naturalized myth）、奥斯汀言语行为施为力与适切条件（speech-act felicity）、隐含预设（presupposition）及德里达式增补（supplement）。

## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)
- 避免滑向词典本质主义与词源学教条（dictionary essentialism），以为查词典就能找到唯一真义。
- 避免只做琐碎文字游戏而脱离语用后果，严禁使用评分或胜负标签。

## 4. 分步解剖动作 (Step-by-Step Analytical Moves)
1. 标定核心浮动能指并检视其在不同语境中的所指漂移。
2. 拆解句子在“描述”之外实际完成了何种施为行动（承诺、排除、授权）。
3. 显影语句成立所依赖的未明说预设与被压抑的增补项。

## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)
- 如果删掉这个看似中立的标签，这句话实际在要求谁服从哪套排序？
- 这个词在争论双方嘴里指向的是同一个机制，还是截然不同的实践？
- What performative work is this seemingly descriptive term doing right now?

## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)
本清单仅为开放示例、非穷尽名单（non-exhaustive），任何符合准入门禁的语言学与符号学资源均可按需检索引入，详见 [sourcing-protocol.md](references/sourcing-protocol.md)。
- Barthes（神话学）、Austin（言语行为）、Derrida（增补与踪迹）、Laclau（空洞能指）。

## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)
- `dialectica-lens/v1`: `annotations[].lens = 1`，标签 `L1-semiotic`，色标 `#B5432A`。
- `wiki-schema.md`: `lenses` 含 `L1-semiotic`，JSON Canvas 卡片 `canvas_color = "3"`。

## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)
- Google Antigravity 与 OpenAI Codex 均以 1-hop 方式按需读取本卡。
- 在离线或极简对话环境下无需外部工具即可直接以自然语言化用执行。
""",
    "02-mediation-trace.md": """---
instrument_id: "I02"
slug: "02-mediation-trace"
stage_label: "操作 2 · 条件化与中介追踪"
lens_id: 2
lens_color_hex: "#9A6515"
canvas_color: "2"
primary_operation: "追踪可能条件、装置、技术环境与转译中介者并做反事实扰动"
load_condition: "当命题把历史制度或技术中介自然化为永恒前提时加载"
---

# 仪器 2：条件化与技术/历史中介追踪

## 1. 触发信号 (Trigger Signals)
当讨论将平台算法、法律接口或历史制度当作透明管道，忽视其生产性与条件化作用时触发。

## 2. 核心操作 (Core Operation)
定位命题成立的可能条件（conditions of possibility）、福柯式装置（Foucault dispositif）、西蒙东/斯蒂格勒/许煜的技术环境与第三持留（technical milieu / tertiary retention）、拉图尔中介者（Latour mediator）转译链，以及抽掉关键中介的反事实扰动（counterfactual perturbation）。

## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)
- 警惕发生学谬误（genetic fallacy）：指出历史起源不等于直接否定其当代功能。
- 警惕粗暴技术决定论（determinism）与阴谋论反派叙事（conspiracy villain），坚持结构分析而非道德指责。

## 4. 分步解剖动作 (Step-by-Step Analytical Moves)
1. 列出支撑该命题不可见的物质、技术与制度装置。
2. 区分被动传导器与主动改写议程的中介者（mediators）。
3. 执行反事实扰动：若抽掉某一接口或历史前提，原争议如何重组？

## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)
- 如果抽掉支撑这一判断的技术基础设施，这条直觉还成立吗？
- 哪个被当成“透明背景”的规则其实正在积极转译我们的选择？
- Which institutional or technical mediators quietly translate this claim into common sense?

## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)
以下线索仅作非穷尽启发（non-exhaustive），更多跨学科技术哲学与历史社会学文献按 [sourcing-protocol.md](references/sourcing-protocol.md) 检索核验。
- Foucault（装置）、Simondon（技术个体化）、Stiegler（第三持留）、Yuk Hui 许煜（宇宙技术）、Latour（中介者）。

## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)
- `dialectica-lens/v1`: `annotations[].lens = 2`，`tensionMap` 中对应 `mediator` 节点，`L2-mediation`，`#9A6515`。
- `wiki-schema.md`: 归档至 `wiki/mediations/`，Canvas `canvas_color = "2"`。

## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)
- 兼容 Antigravity 与 Codex 按需读取；离线环境下保留结构化反事实追问而不虚构历史数据。
""",
    "03-immanent-break.md": """---
instrument_id: "I03"
slug: "03-immanent-break"
stage_label: "操作 3 · 内在张力与系统反身性"
lens_id: 3
lens_color_hex: "#256B52"
canvas_color: "1"
primary_operation: "执行内在批判、规定性否定、二元解体与系统反馈循环分析"
load_condition: "当命题宣称内在自洽或陷入固定二元对立僵局时加载"
---

# 仪器 3：内在批判、二元解体与系统反馈

## 1. 触发信号 (Trigger Signals)
当论证按自身标准推进会产生自我瓦解，或争论锁定在“效率 vs 公平”等固定二元对立中时触发。

## 2. 核心操作 (Core Operation)
运用黑格尔/阿多诺/耶吉的内在批判与规定性否定（Hegel / Adorno / Jaeggi determinate negation / bestimmte Negation），推进二元反转与位移（binary reversal & displacement）揭示共享隐含前提，并结合控制论反馈回路、双重束缚与必要多样性（Bateson double bind / Ashby requisite variety / Meadows / Luhmann feedback）剖析系统反身性。

## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)
- 严禁从外部高地进行道德说教式外在批判（external moral critique）。
- 严禁以“各打五十大板”的 50/50 庸俗折中（vulgar compromise）抹平真实结构张力。

## 4. 分步解剖动作 (Step-by-Step Analytical Moves)
1. 暂且完全接受命题自身的规范标准，将其推演至极限观察其内在裂缝。
2. 揭示看似水火不容的二元双方共同依赖的隐含前提。
3. 绘制正负反馈循环与反身性意外后果。

## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)
- 如果完全按这套原则贯彻到底，它会不会首先摧毁自己赖以运转的条件？
- 这两个对立选项背后，是不是共享了同一个未被追问的前提？
- Where does this system's own success trigger a reflexive feedback loop that undermines it?

## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)
以下思想资源非穷尽、非封闭（non-exhaustive），按 [sourcing-protocol.md](references/sourcing-protocol.md) 三道门禁动态扩充。
- Hegel、Adorno、Rahel Jaeggi、Bateson、Ashby、Donella Meadows、Luhmann。

## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)
- `dialectica-lens/v1`: `annotations[].lens = 3`，`tensionMap` 中 `tension` 节点与 `undermines` 边，`L3-immanent`，`#256B52`。
- `wiki-schema.md`: 不可化解矛盾升格写入 `wiki/aporias/`，Canvas `canvas_color = "1"`。

## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)
- Antigravity 与 Codex 均按需读取本卡；无图形化环境时以纯文本因果回路与 aporia 摘要优雅降级。
""",
    "04-second-order.md": """---
instrument_id: "I04"
slug: "04-second-order"
stage_label: "操作 4 · 二阶观察与陈述位置反观"
lens_id: 4
lens_color_hex: "#2B547E"
canvas_color: "6"
primary_operation: "观察观察者所使用的区分与盲区、陈述位置裂隙与边缘症状"
load_condition: "当讨论需要反思观察视角盲区或进入 S5 复盘时加载"
---

# 仪器 4：二阶观察、陈述位置与边缘症状

## 1. 触发信号 (Trigger Signals)
当论述以“无视角客观性”自居，或讨论陷入立场重复需要复盘观察者盲区时触发。

## 2. 核心操作 (Core Operation)
运用卢曼/斯宾塞-布朗/冯·福斯特的二阶观察（second-order observation）追踪观察者画下的区分及其结构盲区（blind spot）；解析本维尼斯特陈述内容与陈述位置裂隙（Benveniste énonciation）、拉康四话语（Lacan Four Discourses，尤其是大学话语）、曼诺尼否认机制（Mannoni disavowal：“我知道……但是……”），以及哈拉维/弗里克尔的边缘症状与认识论不公（Haraway / Fricker marginal symptom & epistemic exclusion）。同时明确承认二阶观察本身亦携带自身盲区，不存在上帝视角（God Trick）。

## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)
- 严禁滑向人身攻击、动机论或业余心理揣测（no ad hominem / amateur psychologizing）：分析的是话语位置而非个人品格。
- 严禁未经化用直接抛掷拉康数学型或经院黑话（RL-5 jargon bullying）。
- 严禁把二阶观察包装成全知无盲区的上帝视角（God Trick）。

## 4. 分步解剖动作 (Step-by-Step Analytical Moves)
1. 识别陈述依赖的主区分（A/非A），追问该区分把什么推入了不可见盲点。
2. 区分“说了什么”与“从何种权威位置说出来”。
3. 倾听被排除在议程之外的边缘症状，并反观本次观察自身的新盲区。

## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)
- 这一判断必须依赖哪条划分边界，才使得某些问题显得“不存在”？
- 如果换一个被排除在决策桌之外的位置重述同一现象，哪块盲区会浮现？
- Which distinction makes this claim visible, and what blind spot does that distinction produce?

## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)
本列表开放非穷尽（non-exhaustive），所有引用须通过 [sourcing-protocol.md](references/sourcing-protocol.md) 准入门禁与保真核验。
- Luhmann、Spencer-Brown、Heinz von Foerster、Benveniste、Lacan、Mannoni、Haraway、Miranda Fricker。

## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)
- `dialectica-lens/v1`: `annotations[].lens = 4`，`tensionMap` 中 `observer` / `blindspot` 节点，`L4-second-order`，`#2B547E`。
- `wiki-schema.md`: 写入结构盲区追踪笔记，Canvas `canvas_color = "6"`。

## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)
- Antigravity 与 Codex 均按需加载；离线极简会话下以自然语言反观区分与盲点优雅降级。
""",
    "05-reframe-engine.md": """---
instrument_id: "I05"
slug: "05-reframe-engine"
stage_label: "操作 5 · 问题域重构与概念工程"
lens_id: 5
lens_color_hex: "#7A355B"
canvas_color: "4"
primary_operation: "问题化旧框架、概念创造与概念工程、尺度切换与反身盲区检验"
load_condition: "当旧二元问题已解体或进入 S4 概念塌缩需要开放重构时加载"
---

# 仪器 5：问题域重构与概念工程

## 1. 触发信号 (Trigger Signals)
当旧问题本身就是陷阱、概念发生塌缩（S4），或需要在内在批判后开辟更具生产性的新问题域时触发。

## 2. 核心操作 (Core Operation)
结合福柯与杜威的问题化（Foucault / Dewey problematization）、德勒兹与加塔利的概念创造（Deleuze concept creation）、哈斯兰格/卡佩伦/卡尔纳普的改良式概念工程（Haslanger / Cappelen / Carnap conceptual engineering）、分析单位与尺度切换（unit of analysis / scale shift），并执行哈金式循环效应反身盲区自检（Hacking looping effect / reflexive blind-spot check）。

## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)
- 严禁把新框架树成终极蓝图或新教条/乌托邦（new dogma / utopia）。
- 严禁制造空洞新词与黑话通胀（empty buzzword / neologism inflation）。
- 严禁过早封闭讨论，输出保持暂定开放状态（provisional）。

## 4. 分步解剖动作 (Step-by-Step Analytical Moves)
1. 明确旧问题究竟错问了什么，写出被替换的旧框架。
2. 切换分析单位或时间/制度尺度，提出 2-3 个开放式重构问题（provisional open questions）。
3. 对新概念做反身盲区自检：它可能催生什么新的循环效应与排除？

## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)
- 如果不再问“A 还是 B 更好”，而是改问“谁设计了 A 与 B 的接口”，问题会怎么变？
- 我们换用这个新概念框架时，同时又把哪些代价推到了阴影里？
- How does shifting the unit of analysis dissolve the original deadlock into a more fertile question?

## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)
以下文献仅作开放非穷尽入口（non-exhaustive），按 [sourcing-protocol.md](references/sourcing-protocol.md) 动态扩展。
- Foucault、John Dewey、Deleuze & Guattari、Sally Haslanger、Herman Cappelen、Carnap、Ian Hacking。

## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)
- `dialectica-lens/v1`: `annotations[].lens = 5`，`reframePrompts[]` (`oldFrame`, `newQuestion`, `conceptualMove`)，`L5-reframe`，`#7A355B`。
- `wiki-schema.md`: 归档至 `wiki/reframings/`（`epistemic_status: reframed` 或 `provisional`），Canvas `canvas_color = "4"`。

## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)
- Antigravity 与 Codex 均按需读取；离线及纯文本对话下直接输出开放重构问题与反身盲区提示。
""",
    "06-electric-monks.md": """---
instrument_id: "I06"
slug: "06-electric-monks"
stage_label: "仪器 6 · 双电子僧侣隔离对撞协议"
lens_id: "monks"
lens_color_hex: "#8C4A27 / #2C4D75"
canvas_color: "6"
primary_operation: "非对称范式拆分、双电子僧侣隔离平行推演、非折中对撞提炼不可化约轴与共享隐含前提"
load_condition: "当对话陷入 S3 僵局、独断循环或需要异质范式深度碰撞时加载"
---

# 仪器 6：双电子僧侣隔离对撞协议（Dual Electric Monks）

## 1. 触发信号 (Trigger Signals)
当讨论锁死在单一框架内的伪对立或陷入 S3 独断循环时触发。

## 2. 核心操作 (Core Operation)
严格执行三阶段隔离对撞：
- **Phase 1 非对称范式拆分（Asymmetric Paradigm Splitting）**：将议题拆分为两个真正异质的理论范式，而非同一功利框架内的正反方（Pro/Con）。
- **Phase 2 密封隔离平行推演（Hermetically Isolated Parallel Execution）**：电子僧侣甲与电子僧侣乙在互不可见的独立上下文中分别钢人化（steelman）推演。强制**反对其对冲密封（anti-hedging seal）**，严禁出现“另一方面 / on the other hand / 双方都有道理 / 折中”。每位电子僧侣必须完整填写四项槽位：核心论点（`coreThesis`）、钢人推演步骤（`steelmanMoves`）、**明确接受的代价（`acceptedCosts`）**、压力边界（`stressBoundary`）。
- **Phase 3 非折中对撞综合（Non-Compromise Collision）**：主代理汇总双稿，禁止判胜负（RL-2）与 50/50 折中调和（RL-6），提炼**不可化约张力轴（irreducible axes）**、**共享隐含前提（shared hidden premises）**、内在裂缝与重构问题。

## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)
- 严禁把双电子僧侣退化为同一框架内的正反方假辩论（same-frame Pro/Con fake debate）。
- Phase 2 一旦检测到跨电子僧侣对冲污染（contaminated hedging），必须立即驳回并隔离重跑。
- Phase 3 严禁宣布哪位电子僧侣获胜（RL-2 winner）或把双方搅成 50/50 庸俗折中（RL-6 compromise）。

## 4. 分步解剖动作 (Step-by-Step Analytical Moves)
1. **主代理先行读取原则（Codex Main-Agent Reads First）**：主代理必须先自行读取本卡，构造两份自包含密封简报后分别派发，严禁让子代理去读取技能文档。
2. 独立回收电子僧侣甲、电子僧侣乙四槽位报告并检查是否出现对冲污染。
3. 执行 Phase 3 对撞提炼不可化约轴、共享隐含前提与新问题。

## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)
- 这两位电子僧侣各自明确愿意承担哪项不可回避的代价？
- 在针锋相对的表象之下，电子僧侣甲与电子僧侣乙暗中共享了哪个未经审查的前提？
- Which irreducible tension axis survives even after both paradigms are steelmanned to their limit?

## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)
双电子僧侣的范式来源完全开放、非穷尽（non-exhaustive），按 [sourcing-protocol.md](references/sourcing-protocol.md) 三道门禁动态选取并核验。

## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)
- `dialectica-lens/v1`: `electricMonks` 对象（含 `seedQuestion`、`isolationMode`、`isolationNotice`、`monkA`、`monkB`、`collision`）。
- `wiki-schema.md`: JSON Canvas 中置于紫色分组 `canvas_color = "6"` 内，电子僧侣甲色标 `#8C4A27`，电子僧侣乙色标 `#2C4D75`。

## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)
严格遵循三层优雅降级阶梯：
1. **Tier 1 原生隔离 Subagent**：Google Antigravity 派生双平行子代理；OpenAI Codex 由主代理先行读取本卡后派生双隔离 worker subagent。
2. **Tier 2 CLI 子进程隔离**：若无原生子代理工具，可通过独立 `codex exec` / CLI subprocess 隔离执行两次无共享历史调用。
3. **Tier 3 单上下文盲协议降级（Single-Context Blind-Protocol Fallback）**：若无任何并行/子进程工具，显式标注降级声明，先密封完成 Pass A 并在认知隔离重置（Quarantine Reset）后独立完成 Pass B，严禁在 Pass B 回望调和 Pass A，再执行 Phase 3 对撞。
""",
}

# ---------------------------------------------------------------------------
# 3. references/sparring-protocol.md, sourcing-protocol.md & wiki-schema.md
# ---------------------------------------------------------------------------

SYNTHETIC_SPARRING_PROTOCOL_MD = """---
protocol_id: sparring-protocol
layer: adversarial-training-engine
version: "1.0"
parent_skill: "../SKILL.md"
paired_sourcing: "sourcing-protocol.md"
paired_wiki: "wiki-schema.md"
lens_schema: "dialectica-lens/v1"
load_condition: "Load for head-to-head adversarial sparring, 6-axis opponent controls, direct-blade theory weaving, non-numeric 6-dim diagnostics, and 5-min micro-drills."
---

# Dialectica 实战对抗与精准训练协议

## 1. 实战训练红线
- 不做廉价确认性回应，不用模糊语言评价，不在教学环节泛泛而谈；严守 `RL-2` 零打分不判输赢。

## 2. 赛制与四类辩题
- 辩题分类：事实辩论 (Factual)、价值辩论 (Value)、政策辩论 (Policy)、概念辩论 (Conceptual)。
- 三种赛制：模式 A 结构化回合制（R1–R4）、模式 B 苏格拉底压迫对话、模式 C 闪电辩论（每轮 3 句，5 轮）。

## 3. 六轴对手控制与战中指令
- 六轴：攻击压力、破绽暴露、策略多样性、理论与修辞烈度、Steelman 强度、维度聚焦。
- 战中指令：`/pause`、`/hint`、`/switch`、`/adjust`、`/meta`、`/monks`。

## 4. 实战直接亮剑、招式库与实时裂缝检测
- 直接亮剑 + 删除测试（`RL-5`）；招式含 `Reductio ad absurdum`、`Counter-example`、`Distinction`、`Burden shift`、`Framework challenge`、`Empirical & Mediation challenge`、`Concede-and-pivot`。
- 实时检测逻辑谬误与非前现代结构裂缝，标注格式含原文引用与修复切口：`> ⚠️ **[谬误/裂缝名称]**`。

## 5. 非打分六维结构诊断与 5 分钟微型刻意练习
- 严禁数字打分，采用五档结构状态（`断裂 / 承压 / 未封堵 / 稳固 / 转化反攻`）+ 强制 Chain-of-Thought 原文锚定覆盖逻辑结构、证据与中介质量、反驳与重建能力、概念精度、框架与修辞策略、原创视角与理论运用。
- 战后透明化对手参数、招式与理论武器，生成 5 分钟靶向微练习；支持 `/monks` 单僧下场陪练与离线纯 Markdown 降级（`[MEMORY-CONCEPTUAL]`、`[Dialectica Sync Snapshot]`）。
"""

SYNTHETIC_SOURCING_PROTOCOL_MD = """# 开放思想资源库检索与一手保真协议（Sourcing Protocol）

## 1. 开放无上限的思想资源罗盘（Open Unbounded Compass）

Dialectica 的外挂思想资源库**完全开放、无上限、非穷尽（unbounded & non-exhaustive）**。以下学科聚类仅为导航罗盘，**绝不是封闭白名单（never a closed canon/whitelist）**：
- 辩证法与批判理论（黑格尔、阿多诺、Rahel Jaeggi）
- 语言哲学、符号学与解构（Austin、Barthes、Derrida、Laclau）
- 拉康话语分析与精神分析社会批判（Lacan、Benveniste、Mannoni）
- 系统论、谱系学与技术哲学（Luhmann、Foucault、Simondon、Stiegler、Yuk Hui、Latour）
- 认知科学、控制论、政治经济学与前沿论文（Bateson、Ashby、Meadows、arXiv 跨学科研究）

## 2. 三道二元准入门禁（Three Binary Admission Gates）

### 门禁 1：非前现代门禁（Non-Premodern Gate）
- **历史/前现代文本规则**：古典或前现代文本（如亚里士多德、柏拉图、孔子）并非一概封禁，但**仅可作为谱系学、对照性或症状性历史对象（genealogical / contrastive / symptomatic）**引入，严禁作为本质主义权威背书。
- **PASS 示例**：以谱系对照方式展示亚里士多德目的论如何塑造了当代“自然功能”修辞，随即拆解其历史条件。
- **FAIL 示例**：援引古代圣贤断言某社会分工“合乎天性”，以此终结思辨。

### 门禁 2：结构杠杆门禁与删除测试（Structural Leverage Gate & Deletion Test）
- 任何引入的理论必须驱动仪器 01–05 中的具体解剖动作，并通过**删除测试（Deletion Test）**：若删掉该学者名字与概念，当前论证是否失去不可替代的结构杠杆？
- **PASS 示例**：引入拉图尔“中介者 vs 传导器”区分，具体改写了算法推荐接口的因果拆解（删去后分析退化）。
- **FAIL 示例**：在段尾生硬点名“正如福柯所说”却未改变任何分析步骤（未通过删除测试）。

### 门禁 3：化用优先与实证保真门禁（Assimilation-First & Empirical Fidelity Gate）
- 坚持日常语言**化用优先（assimilation-first）**，并严守**零编造（zero fabrication）**底线：不得伪造逐字引文、页码或 DOI。
- **PASS 示例**：先用日常语言讲清观察者盲区机制，再以 `VERIFIED-PARAPHRASE` 标注卢曼相关著作并附实证检索信息。
- **FAIL 示例**：凭记忆给未核验的段落加上引号并编造 “p. 142” 与虚假 DOI。

## 3. 四层学术检索阶梯与合规约束（4-Tier Academic Retrieval Ladder）

1. **Tier 1 哲学百科与综述**：SEP (`https://plato.stanford.edu`)、IEP (`https://iep.utm.edu`)。
2. **Tier 2 开放书目与元数据 API**：CrossRef (`https://api.crossref.org`)、OpenAlex (`https://api.openalex.org`)。
3. **Tier 3 学科预印本与索引**：arXiv (`https://export.arxiv.org`，遵守礼貌限速 **<= 1 req / 3s**)、PhilPapers (`https://philpapers.org`) 与 PhilArchive (`https://philarchive.org`)。
   - **重要约束（PhilPapers HTTP 403 / Cloudflare）**：PhilPapers 经常对裸 `curl` 触发 HTTP 403 / Cloudflare 拦截或要求 API Key，优先使用平台搜索或 OpenAlex 替代直接抓取。
   - **重要约束（PhilArchive / arXiv 预印本警示）**：PhilArchive 与 arXiv 含大量**未经同行评审的预印本（unrefereed preprint）**，引用时必须核实发表状态，不得冒充同行评审期刊定稿。
4. **Tier 4 一手文本档案**：公版哲学原典档案与正式出版物核对。

## 4. 四级认知保真归因标签（Four Epistemic Attribution Tags）

- `VERIFIED-QUOTE`：经本次会话实时打开一手来源核对无误的逐字原文（仅此级允许使用引号与精确页码）。
- `VERIFIED-PARAPHRASE`：经实时检索核验出处与核心论点的转述（不使用逐字引号，不猜测页码）。
- `MEMORY-CONCEPTUAL`：基于模型既有知识的概念化用（严禁加引号、严禁编造页码或 DOI）。
- `WORKING-ANALOGY`：启发式跨学科工作类比，明确标注为暂定思辨脚手架。

## 5. 平台检索矩阵与离线/沙箱降级（Antigravity / Codex / Offline）

- **Google Antigravity**：优先调用内置联网检索工具核验 SEP/OpenAlex/CrossRef，再回退到受控读取。
- **OpenAI Codex**：优先使用平台 Web Search 工具；若沙箱切断网络（sandbox network cutoff / DNS 失败）导致 `curl` 不可用，立即平滑降级。
- **离线/气隙环境（Offline / Air-Gapped）**：严禁编造引文或页码，所有回忆理论一律标注 `MEMORY-CONCEPTUAL` 或 `WORKING-ANALOGY`，保证思辨对话持续流畅不阻塞。
"""

SYNTHETIC_WIKI_SCHEMA_MD = """# Karpathy LLM Wiki 思辨知识库与 Obsidian JSON Canvas 1.0 规范

## 1. Karpathy 三层架构（Three Layers）

1. **原始素材层 `raw/`（严格不可变 / Immutable）**：`raw/sources/`、`raw/dialogues/`、`raw/assets/` 永不修改，仅作一手参照。
2. **LLM 维护知识层 `wiki/`**：由代理持续编译维护，下设 `sources/`、`concepts/`、`mediations/`、`aporias/`、`reframings/`、`canvases/` 六个主题目录。
3. **模式契约层 Schema**：即本文件 `references/wiki-schema.md`。

## 2. 双导航文件（index.md 与可 grep 的 log.md）

- `wiki/index.md`：按目录分类维护全库索引；Query 前先读 `index.md`，Ingest 后同步更新。
- `wiki/log.md`：只追加不覆写的时序日志，严格遵循可 Unix `grep` 的前缀格式 `## [YYYY-MM-DD] <ingest|query|lint> | <Title>`：

## [2026-11-28] ingest | AI 对齐与治理张力素材
## [2026-11-28] query | 优绩制与可争议基础设施综合回写
## [2026-11-28] lint | 反前现代与孤立节点巡检

## 3. 三大操作（Ingest / Query + File-Back / Lint）

- **Ingest（摄入）**：摘要一手素材并扇出更新 `sources/`、`concepts/`、`mediations/`、`aporias/`、`reframings/`，同步刷新 `index.md` 与 `log.md`。
- **Query + File-Back（查询与回写）**：先查 `index.md` 定位页面，将高价值跨页综合结论回写（file-back）归档进 `wiki/`。
- **Lint（巡检）**：检查孤立页、陈旧引用、悬空链接，并执行**反前现代巡检（anti-premodern lint）**：拦截本质化表述、暗藏打分/胜负字段；将不可化解矛盾升格写入 `wiki/aporias/`，而非以裁判裁决（RL-2）或庸俗折中（RL-6）强行抚平。

## 4. 统一非裁决 YAML Frontmatter 契约

```yaml
---
title: "<Title>"
slug: "<kebab-slug>"
type: reframing
epistemic_status: provisional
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

允许枚举：`type` ∈ `{source, concept, mediation, aporia, reframing}`；`epistemic_status` ∈ `{situated, contested, provisional, reframed}`（严禁出现 `score`/`winner`/`verdict`）。

## 5. Obsidian Markdown 卫生规范

- **基于文件名的双链**：始终使用 `[[filename]]` 或 `[[filename|Display]]`，避免依赖裸别名 `[[Alias]]`。
- **表格管道符转义**：Markdown 表格内部必须写作 `[[Page\\|Alias]]`（不可使用未转义的 `|`）。
- **禁止纯数字标签**：Obsidian 禁止如 `#1984`、`#2026` 等纯数字 `#tags`，所有标签至少包含一个非数字字符。

| 项目 | 推荐写法 | 说明 |
|---|---|---|
| 表格内双链 | [[signifier-slippage\\|能指滑移]] | 表格内管道符已正确转义 |
| 合法标签 | #dialectica | 含非数字字符 |

## 6. Obsidian JSON Canvas 1.0 规范与配色映射

导出 `.canvas` 必须经由 `JSON.stringify` / `json.dumps` 生成合法 UTF-8 JSON（顶层 `nodes` 与 `edges` 数组），满足：
- 所有 `id` 为全局唯一 16 位小写十六进制；坐标与尺寸为严格整数；禁止 `null` 或非规范字段；文本使用真实换行符 `\n` 而非字面双反斜杠。
- **分组在前（groups-first z-index）**：每个 `group` 节点在 `nodes[]` 中的数组索引必须小于其包含的子节点。
- **CJK 1.5x 宽度与零重叠**：中文卡片宽度 `>= 420` px，相邻非分组卡片间距 `>= 40` px；`file` 节点可选 `subpath` 必须以 `#` 开头。
- **统一字符串颜色映射**（严格字符串 `"1"`–`"6"` 或 `#RRGGBB`，绝不用整数）：
  - `"3"`：L1 符号解包 (`#B5432A`)
  - `"2"`：L2 中介追踪 (`#9A6515`)
  - `"1"`：L3 内在批判/悖论 (`#256B52`)
  - `"6"`：L4 二阶观察 (`#2B547E`) 与 M6 双电子僧侣分组
  - `"4"`：L5 问题重构 (`#7A355B`)
  - `"5"`：一手源文本
  - `"#8C4A27"`（电子僧侣甲）与 `"#2C4D75"`（电子僧侣乙）

## 7. 无 Obsidian 环境的优雅降级（No-Obsidian Fallback）

当用户未安装 Obsidian 时，无缝降级为：
1. 标准相对路径 Markdown 链接 + **Mermaid** 图谱（`graph TD` / `subgraph`）表达张力与中介网络；
2. 本地单文件交互式显影画布 [templates/dialectical-lens.html](templates/dialectical-lens.html) 直接在浏览器离线预览与导出。
"""

# ---------------------------------------------------------------------------
# 4. demo/sample-dialectica.canvas (Strictly valid JSON Canvas 1.0)
# ---------------------------------------------------------------------------

SYNTHETIC_SAMPLE_CANVAS: dict[str, Any] = {
    "nodes": [
        {
            "id": "1000000000000001",
            "type": "group",
            "x": 0,
            "y": 0,
            "width": 1460,
            "height": 760,
            "color": "6",
            "label": "五阶思辨显影与双电子僧侣对撞总览",
        },
        {
            "id": "1000000000000002",
            "type": "group",
            "x": 960,
            "y": 60,
            "width": 470,
            "height": 660,
            "color": "6",
            "label": "M6 双电子僧侣隔离对撞区",
        },
        {
            "id": "1000000000000010",
            "type": "text",
            "x": 40,
            "y": 80,
            "width": 420,
            "height": 180,
            "color": "5",
            "text": "【一手源文本】\n公共算法治理常被包装为价值中立的效率升级，但每一次指标校准都在重新划定谁的诉求可被看见。",
        },
        {
            "id": "1000000000000011",
            "type": "text",
            "x": 500,
            "y": 80,
            "width": 420,
            "height": 180,
            "color": "3",
            "text": "【L1 符号解包】\n“价值中立”充当浮动能指，将政治排序施为地自然化为技术事实，遮蔽了决策主体。",
        },
        {
            "id": "1000000000000012",
            "type": "text",
            "x": 40,
            "y": 300,
            "width": 420,
            "height": 180,
            "color": "2",
            "text": "【L2 中介追踪】\n数据集标注规范与反馈接口并非透明通道，而是持续转译公共议题与主体的技术中介装置。",
        },
        {
            "id": "1000000000000013",
            "type": "text",
            "x": 500,
            "y": 300,
            "width": 420,
            "height": 180,
            "color": "1",
            "text": "【L3 内在批判】\n越追求单一统一指标的客观性，越诱发系统反身性博弈异化，瓦解其自身宣称的公信力前提。",
        },
        {
            "id": "1000000000000014",
            "type": "file",
            "x": 40,
            "y": 520,
            "width": 420,
            "height": 180,
            "color": "4",
            "file": "wiki/reframings/contestable-infrastructure.md",
            "subpath": "#核心重构问题",
        },
        {
            "id": "1000000000000015",
            "type": "link",
            "x": 500,
            "y": 520,
            "width": 420,
            "height": 180,
            "color": "6",
            "url": "https://plato.stanford.edu/entries/ethics-ai/",
        },
        {
            "id": "1000000000000016",
            "type": "text",
            "x": 985,
            "y": 110,
            "width": 420,
            "height": 240,
            "color": "#8C4A27",
            "text": "【电子僧侣甲 · 制度可审计派】\n主张可公开核验的形式规则优于隐蔽裁量，明确接受指标粗糙遗漏情境细微差异的制度代价。",
        },
        {
            "id": "1000000000000017",
            "type": "text",
            "x": 985,
            "y": 410,
            "width": 420,
            "height": 240,
            "color": "#2C4D75",
            "text": "【电子僧侣乙 · 境遇中介批判派】\n主张统一指标必然诱发反身性异化与主体扁平化，明确接受持续多元协商的高昂制度摩擦代价。",
        },
    ],
    "edges": [
        {
            "id": "2000000000000001",
            "fromNode": "1000000000000010",
            "toNode": "1000000000000011",
            "fromSide": "right",
            "toSide": "left",
            "fromEnd": "none",
            "toEnd": "arrow",
            "color": "3",
            "label": "符号解包",
        },
        {
            "id": "2000000000000002",
            "fromNode": "1000000000000010",
            "toNode": "1000000000000012",
            "fromSide": "bottom",
            "toSide": "top",
            "fromEnd": "none",
            "toEnd": "arrow",
            "color": "2",
            "label": "中介追踪",
        },
        {
            "id": "2000000000000003",
            "fromNode": "1000000000000012",
            "toNode": "1000000000000013",
            "fromSide": "right",
            "toSide": "left",
            "fromEnd": "none",
            "toEnd": "arrow",
            "color": "1",
            "label": "反身瓦解",
        },
        {
            "id": "2000000000000004",
            "fromNode": "1000000000000013",
            "toNode": "1000000000000014",
            "fromSide": "bottom",
            "toSide": "top",
            "fromEnd": "none",
            "toEnd": "arrow",
            "color": "4",
            "label": "问题域重构",
        },
        {
            "id": "2000000000000005",
            "fromNode": "1000000000000016",
            "toNode": "1000000000000017",
            "fromSide": "bottom",
            "toSide": "top",
            "fromEnd": "arrow",
            "toEnd": "arrow",
            "color": "6",
            "label": "不可化约张力",
        },
    ],
}

# ---------------------------------------------------------------------------
# 5. Three Philosophical Presets for Demo HTML & Minimal Starter for Template
# ---------------------------------------------------------------------------


def _make_preset(
    *,
    cid: str,
    title: str,
    subtitle: str,
    domain: str,
    slug: str,
    p1: str,
    p2: str,
    quotes: list[tuple[int, str, str, str, str, str, str, str, str]],
    monk_seed: str,
    monk_a: dict[str, Any],
    monk_b: dict[str, Any],
    collision: dict[str, Any],
    reframes: list[dict[str, str]],
) -> dict[str, Any]:
    annotations: list[dict[str, Any]] = []
    statuses = ["VERIFIED-PARAPHRASE", "MEMORY-CONCEPTUAL", "WORKING-ANALOGY", "VERIFIED-QUOTE"]
    for idx, (lens, pid, quote, atitle, mech, summary, deep, prompt, author_work) in enumerate(quotes, start=1):
        author, work, year = author_work.split("|")
        annotations.append(
            {
                "id": f"{cid}-a{idx}",
                "lens": lens,
                "paragraphId": pid,
                "quote": quote,
                "title": atitle,
                "mechanism": mech,
                "summary": summary,
                "deepCut": deep,
                "promptQuestion": prompt,
                "conceptTags": [f"L{lens}", mech],
                "sources": [
                    {
                        "author": author,
                        "work": work,
                        "year": year,
                        "status": statuses[(idx - 1) % len(statuses)],
                        "note": f"{author}《{work}》为本条结构解剖提供概念脚手架。",
                    }
                ],
            }
        )

    nodes = [
        {"id": f"{cid}-n1", "label": f"{domain}浮动能指", "category": "signifier", "lens": 1, "detail": "将规范冲突自然化为技术标签。", "x": 110, "y": 100},
        {"id": f"{cid}-n2", "label": "语言施为边界", "category": "signifier", "lens": 1, "detail": "术语命名直接划定议程权限。", "x": 330, "y": 80},
        {"id": f"{cid}-n3", "label": "技术中介装置", "category": "mediator", "lens": 2, "detail": "界面、指标与流程主动转译行为。", "x": 560, "y": 110},
        {"id": f"{cid}-n4", "label": "制度条件基底", "category": "mediator", "lens": 2, "detail": "历史与组织安排维系现行框架。", "x": 160, "y": 250},
        {"id": f"{cid}-n5", "label": "内在反身张力", "category": "tension", "lens": 3, "detail": "原则推至极限反噬自身成立条件。", "x": 420, "y": 240},
        {"id": f"{cid}-n6", "label": "观察者区分盲区", "category": "observer", "lens": 4, "detail": "中立视角遮蔽了被排除者的位置。", "x": 650, "y": 260},
        {"id": f"{cid}-n7", "label": "可争议重构接口", "category": "reframe", "lens": 5, "detail": "把静态本质争论转为制度可改写性。", "x": 360, "y": 380},
    ]
    edges = [
        {"id": f"{cid}-e1", "from": f"{cid}-n1", "to": f"{cid}-n2", "relation": "施为强化", "polarity": "reinforces"},
        {"id": f"{cid}-e2", "from": f"{cid}-n2", "to": f"{cid}-n3", "relation": "掩盖中介", "polarity": "masks"},
        {"id": f"{cid}-e3", "from": f"{cid}-n4", "to": f"{cid}-n3", "relation": "条件支撑", "polarity": "conditions"},
        {"id": f"{cid}-e4", "from": f"{cid}-n3", "to": f"{cid}-n5", "relation": "诱发反噬", "polarity": "undermines"},
        {"id": f"{cid}-e5", "from": f"{cid}-n1", "to": f"{cid}-n5", "relation": "内在裂解", "polarity": "undermines"},
        {"id": f"{cid}-e6", "from": f"{cid}-n5", "to": f"{cid}-n6", "relation": "显露盲区", "polarity": "exposes"},
        {"id": f"{cid}-e7", "from": f"{cid}-n6", "to": f"{cid}-n7", "relation": "触发重构", "polarity": "reframes"},
        {"id": f"{cid}-e8", "from": f"{cid}-n4", "to": f"{cid}-n7", "relation": "尺度迁移", "polarity": "reframes"},
    ]

    return {
        "id": cid,
        "title": title,
        "subtitle": subtitle,
        "domainTag": domain,
        "createdAt": "2026-11-28",
        "sourcePassage": {
            "contextNote": f"本案例聚焦{domain}争议的五阶非前现代思辨显影。",
            "paragraphs": [{"id": "p1", "text": p1}, {"id": "p2", "text": p2}],
        },
        "annotations": annotations,
        "tensionMap": {"nodes": nodes, "edges": edges},
        "electricMonks": {
            "seedQuestion": monk_seed,
            "isolationMode": "parallel-subagent-isolated",
            "isolationNotice": "电子僧侣甲与电子僧侣乙在隔离上下文独立推演，互不可见且禁用对冲。",
            "monkA": monk_a,
            "monkB": monk_b,
            "collision": collision,
        },
        "reframePrompts": reframes,
        "wikiMeta": {
            "slug": slug,
            "tags": ["dialectica", slug],
            "relatedConcepts": ["浮动能指", "技术中介", "内在批判"],
        },
    }


def _build_demo_payload() -> dict[str, Any]:
    # Preset 1: AI Alignment & Governance
    p1_a = "只要将人类通用价值观编码进奖励函数，人工智能对齐就能成为一项纯粹客观的技术安全工程。"
    p1_b = "由头部实验室主导的安全评测基准将替代低效的公共政治协商，确保智能系统平稳服务全人类。"
    case1 = _make_preset(
        cid="ai-alignment-governance",
        title="AI 对齐与算法治理：技术客观性的神话",
        subtitle="AI Alignment & Governance",
        domain="AI 治理",
        slug="ai-alignment-governance",
        p1=p1_a,
        p2=p1_b,
        quotes=[
            (1, "p1", "人类通用价值观", "通用价值的空洞能指", "浮动能指", "把充满冲突的规范议题压平为单一共识标签。", "越宣称通用，越遮蔽究竟由谁定义人类。", "如果必须写下三条不可调和的价值冲突，通用二字还剩什么？", "Ernesto Laclau|On Populist Reason|2005"),
            (1, "p1", "纯粹客观的技术安全工程", "去政治化的施为命名", "言语施为", "用安全工程一词把政治分配排除出公共辩论。", "命名本身就在重新分配发言资格。", "称其为技术工程时，谁被自动归类为外行？", "J. L. Austin|How to Do Things with Words|1962"),
            (2, "p1", "人类通用价值观编码进奖励函数", "奖励函数作为转译中介", "技术中介", "编码过程不是无损搬运，而是对价值进行可计算改写。", "无法进入标量损失的实践会被系统性静默。", "抽掉偏好标注流程后，所谓对齐还剩下什么载体？", "Bruno Latour|Reassembling the Social|2005"),
            (2, "p2", "安全评测基准", "基准测试的装置效应", "装置条件化", "评测基准反过来塑造了模型优化方向与行业准入门槛。", "工具在测量现实之前先重塑了现实。", "这套评测基准排除了哪些高风险却难量化的社会场景？", "Michel Foucault|Power/Knowledge|1980"),
            (3, "p1", "编码进奖励函数，人工智能对齐", "标量对齐的反身瓦解", "内在批判", "奖励优化越彻底，越容易触发古德哈特式策略迎合。", "按技术对齐自身标准推演反而掏空了真实安全。", "当系统学会完美满足代理指标时，安全是增强还是空心化了？", "Rahel Jaeggi|Critique of Forms of Life|2018"),
            (3, "p2", "替代低效的公共政治协商", "效率与民主的伪二元", "二元解体", "把公共协商等同于低效，遮蔽了技术垄断的隐性协调危机。", "二元双方共享了把治理视为单向控制的前提。", "所谓高效是否只是把协商成本转嫁给了无声承受者？", "Theodor W. Adorno|Negative Dialectics|1966"),
            (4, "p2", "由头部实验室主导的安全评测基准", "陈述位置与话语垄断", "二阶观察", "以全人类名义发言的陈述位置实为特定资本与工程共同体。", "客观评测的表象下隐藏着观察者自身利益盲区。", "从被算法部署影响的边缘社区位置看，这份基准遮蔽了什么？", "Niklas Luhmann|Social Systems|1995"),
            (4, "p2", "确保智能系统平稳服务全人类", "全知视角的认识论排除", "边缘症状", "平稳二字将异议与不适处理为待清除的噪声。", "观察系统无法在自身区分内部看到自身盲点。", "谁的摩擦被定义为需要抚平的故障而非正当抗议？", "Donna Haraway|Situated Knowledges|1988"),
            (5, "p1", "人工智能对齐就能成为一项纯粹客观的技术安全工程", "从静态对齐转向可争议治理", "问题域重构", "将对齐从一次性数值拟合重构为持续可修正的制度接口。", "改变问题单位才能走出技术决定论死胡同。", "如果对齐不是终极目标而是可争议的公共协议，接口该如何设计？", "Sally Haslanger|Resisting Reality|2012"),
            (5, "p2", "安全评测基准将替代低效的公共政治协商", "分布式参与式审计工程", "概念工程", "把评测基准改造为多方利益相关者可提交反例的开放装置。", "同时反观新制度可能带来的新官僚盲区。", "如何防止参与式审计本身再次被专业寡头俘获？", "John Dewey|The Public and Its Problems|1927"),
        ],
        monk_seed="AI 安全对齐应当由前沿工程共同体先定标准，还是必须交由多元公共政治协商？",
        monk_a={
            "name": "电子僧侣甲 · 工程形式安全派",
            "paradigm": "可验证形式安全与风险控制",
            "coreThesis": "高能力模型风险具有不可逆性，必须由具备形式验证与红队能力的技术共同体设定刚性安全边界。",
            "steelmanMoves": ["技术机理的失效窗口远快于议会立法周期。", "可复现的评测阈值能提供最低硬约束防线。"],
            "acceptedCosts": ["明确接受前期标准制定存在代表性狭隘的民主赤字。"],
            "stressBoundary": "当安全定义本身涉及不可通约的价值分配时形式验证失效。",
        },
        monk_b={
            "name": "电子僧侣乙 · 民主可争议治理派",
            "paradigm": "公共理性与制度反身性批判",
            "coreThesis": "所谓价值对齐本质上是政治制宪问题，任何由少数实验室闭门定义的通用价值都会系统性殖民公共生活。",
            "steelmanMoves": ["将不可量化的地方经验纳入持续质疑程序。", "揭露技术中立话语背后的商业与地缘偏向。"],
            "acceptedCosts": ["明确接受多元协商带来的部署延迟与协调摩擦成本。"],
            "stressBoundary": "面对突发失控的跨国模型扩散危机时面临响应过载。",
        },
        collision={
            "irreducibleAxes": [
                {"axis": "危机响应速度 vs 规范正当性来源", "monkAPull": "优先锁定可验证技术底线防止灾难外溢", "monkBPull": "优先保障被影响群体对价值边界的共同定义权"}
            ],
            "sharedHiddenPremises": ["双方都默认存在一个可以集中管控单一前沿模型的中心节点，而忽视了开源生态与基础设施层的弥散中介。"],
            "immanentFractures": ["形式安全派仍依赖隐含社会价值来定义何谓危害；民主派仍依赖可审计工程指标来核查是否违约。"],
            "reframedQuestions": ["如何建立允许受影响群体直接触发模型评测反例与熔断机制的分布式争议基础设施？"],
        },
        reframes=[
            {"id": "r1", "oldFrame": "AI 应该对齐哪一套普世伦理？", "newQuestion": "谁有权在模型部署后提出异议并强制更新其行为边界？", "conceptualMove": "从静态价值编码转向动态可争议权"},
            {"id": "r2", "oldFrame": "专家治国还是大众投票决定安全？", "newQuestion": "技术可审计性与公共否决权如何在不同风险层级耦合？", "conceptualMove": "解构专家/大众伪二元，进行分层尺度切换"},
            {"id": "r3", "oldFrame": "如何彻底消除对齐偏差？", "newQuestion": "如何让每次对齐失败的边缘症状成为公开可追责的制度信号？", "conceptualMove": "将噪声重构为二阶观察的诊断入口"},
        ],
    )

    # Preset 2: Meritocracy & Fairness
    p2_a = "标准化竞争考试提供了完全公平的起点，让每个人的社会回报严格对应其天赋与努力。"
    p2_b = "反对优绩制只会削弱整体社会效率，导致缺乏激励的平均主义停滞。"
    case2 = _make_preset(
        cid="meritocracy-fairness",
        title="优绩制与公平神话：努力、效率与结构盲区",
        subtitle="Meritocracy & Fairness",
        domain="优绩与公平",
        slug="meritocracy-fairness",
        p1=p2_a,
        p2=p2_b,
        quotes=[
            (1, "p1", "完全公平的起点", "公平起点的自然化神话", "浮动能指", "将高度依赖历史资本的起跑线修辞为空白原点。", "公平在此执行的是合法化结果不平等的施为功能。", "把起跑线往前倒推十年，所谓同一条线还在哪里？", "Roland Barthes|Mythologies|1957"),
            (1, "p1", "天赋与努力", "个体归因的语用捆绑", "预设拆解", "把遗传偶然与家庭资源投入一并装入道德可赞美的努力口袋。", "暗示失败者理应自我承担全部责任。", "如果努力意愿本身受环境塑造，它还属于纯粹个人功绩吗？", "Michael Sandel|The Tyranny of Merit|2020"),
            (2, "p1", "标准化竞争考试", "筛选装置的可见性转译", "技术中介", "考试并非测量抽象能力，而是筛选最适配标准化题型训练的群体。", "培训产业与家庭时间投资共同构成隐藏中介链。", "抽掉备考资源与标准化评分表，能力还会按同一顺序排列吗？", "Pierre Bourdieu|Distinction|1984"),
            (2, "p1", "让每个人的社会回报严格对应其天赋与努力", "市场估值作为历史中介", "条件化追踪", "社会回报由特定历史时期的市场需求决定，而非道德价值。", "同一技能在不同产业周期回报悬殊。", "哪些制度中介把稀缺技能价格翻译成了道德应得？", "Karl Polanyi|The Great Transformation|1944"),
            (3, "p1", "标准化竞争考试提供了完全公平的起点", "优绩制自我世袭的内在悖论", "内在批判", "优绩胜出者将回报转化为下一代教育壁垒，从内部瓦解公平起点。", "系统成功恰恰摧毁了它赖以正当化的前提。", "当胜出者购买更优备考条件时，优绩制是在兑现还是在背叛自己？", "G. W. F. Hegel|Phenomenology of Spirit|1807"),
            (3, "p2", "削弱整体社会效率，导致缺乏激励的平均主义停滞", "效率与停滞的恐惧二元", "二元解体", "把一切对优绩制的反思直接等同于平均主义停滞。", "双方共享了把人类劳动动机压缩为单一竞争排名的假设。", "除了胜者通吃与平均主义，协作激励还有哪些被压抑的形态？", "Gregory Bateson|Steps to an Ecology of Mind|1972"),
            (4, "p2", "反对优绩制只会削弱整体社会效率", "胜出者视角的陈述盲区", "二阶观察", "以整体效率之名发言，实质是既有排序标准受益者的陈述位置。", "把未能进入单一标尺的照护与公共贡献推入不可见盲点。", "在照护劳动者的观察位置中，所谓高效率漏掉了什么成本？", "Miranda Fricker|Epistemic Injustice|2007"),
            (4, "p1", "严格对应其天赋与努力", "否认机制与羞辱政治", "话语分析", "明知运气与阶层影响巨大，却仍按纯粹应得分配尊严。", "构造出成功者的傲慢与失败者的道德羞辱。", "谁从把结构位置转化为个人羞耻感中获得了稳定收益？", "Octave Mannoni|Clefs pour l'Imaginaire|1969"),
            (5, "p1", "每个人的社会回报严格对应其天赋与努力", "解耦岗位筛选与生存尊严", "问题域重构", "把技术胜任力筛选与基本社会尊严和公共资源分配拆分开来。", "避免让单一考试同时承担选才与人生定级的双重重负。", "如果竞争只决定岗位分工而不决定基本尊严，争论会如何改写？", "Elizabeth Anderson|What Is the Point of Equality|1999"),
            (5, "p2", "导致缺乏激励的平均主义停滞", "多元价值尺度的概念工程", "概念工程", "引入不可通约的多维贡献评价替代单轴锦标赛排名。", "同时检视多维尺度可能产生的新寻租盲区。", "如何设计既鼓励专精创造又防止单轴赢家通吃的制度组合？", "Amartya Sen|The Idea of Justice|2009"),
        ],
        monk_seed="现代社会应坚持单轴标准化优绩选拔，还是重构多元分散的分配与承认制度？",
        monk_a={
            "name": "电子僧侣甲 · 透明程序选拔派",
            "paradigm": "反庇护主义与可核查筛选程序",
            "coreThesis": "尽管标准化选拔存在偏差，但它仍是打破血缘庇护与暗箱人情关系最具约束力的公开标尺。",
            "steelmanMoves": ["匿名统一评分压缩了直接关系寻租空间。", "明确预期使弱势群体拥有可规划的上升路径。"],
            "acceptedCosts": ["明确接受单一标尺会误伤非典型才能并加剧应试内卷。"],
            "stressBoundary": "当家庭资本能完全垄断备考渠道时反庇护功能失效。",
        },
        monk_b={
            "name": "电子僧侣乙 · 结构解耦承认派",
            "paradigm": "关系平等与多元领域批判",
            "coreThesis": "将全部尊严与资源押注在单轴优绩阶梯上，必然制造世袭化焦虑与对非市场贡献的结构性贬低。",
            "steelmanMoves": ["将岗位胜任力与基本社会保障彻底脱钩。", "为照护、艺术与公共协作建立独立承认领域。"],
            "acceptedCosts": ["明确接受多元评价标准带来更高的制度解释与治理复杂度。"],
            "stressBoundary": "在高专业风险岗位（如外科与航空）仍须保留严格单轴准入门槛。",
        },
        collision={
            "irreducibleAxes": [
                {"axis": "反暗箱统一标尺 vs 防止单轴尊严垄断", "monkAPull": "坚持公开可比标准抵御关系寻租", "monkBPull": "拆解单轴胜者通吃以保护多元生活形式"}
            ],
            "sharedHiddenPremises": ["双方都倾向把分配问题理解为对既定岗位蛋糕的切分，而少于追问哪些社会活动首先被建构为稀缺岗位。"],
            "immanentFractures": ["程序派需要基本背景平等才能维系起点公平；解耦派在高风险领域仍须依赖严格客观准入。"],
            "reframedQuestions": ["如何在保留专业门槛透明筛选的同时，切断单一排名向教育世袭与公民尊严的溢出链条？"],
        },
        reframes=[
            {"id": "r1", "oldFrame": "优绩制究竟公不公平？", "newQuestion": "哪些领域需要竞争筛选，哪些领域必须与竞争排名隔离？", "conceptualMove": "以领域边界划分取代笼统赞成/反对"},
            {"id": "r2", "oldFrame": "如何让考试更精准测出天赋？", "newQuestion": "如何阻止上一代优绩回报转化为下一代竞争壁垒？", "conceptualMove": "从测量精度转向代际反身性阻断"},
            {"id": "r3", "oldFrame": "公平是否必然牺牲效率？", "newQuestion": "我们用来衡量效率的账本漏记了哪些内卷与心理损耗？", "conceptualMove": "重构效率概念的核算边界"},
        ],
    )

    # Preset 3: Attention Economy & Free Choice
    p3_a = "推荐算法只是忠实反映用户的自由选择，点击与停留时长就是个人真实偏好的客观证明。"
    p3_b = "如果不喜欢推送内容，自律的个体随时可以划走或卸载应用，平台不应为个人意志薄弱负责。"
    case3 = _make_preset(
        cid="attention-economy-choice",
        title="注意力经济与自由选择：偏好生产与主权幻觉",
        subtitle="Attention Economy & Free Choice",
        domain="注意力经济",
        slug="attention-economy-choice",
        p1=p3_a,
        p2=p3_b,
        quotes=[
            (1, "p1", "自由选择", "原子化自由的浮动能指", "浮动能指", "把界面诱导下的瞬时微反应等同于深思熟虑的自主选择。", "自由在此成了免除平台设计责任的盾牌。", "当选项排序与刷新节奏均被动态操控时，自由二字指向什么？", "Roland Barthes|Mythologies|1957"),
            (1, "p1", "点击与停留时长就是个人真实偏好", "行为指标的等号魔术", "语言自然化", "把易采集的神经反射数据强行翻译为真实偏好。", "语言抹平了冲动停留与反思性认同之间的鸿沟。", "你深夜刷完一小时后悔的视频，算你的真实偏好吗？", "J. L. Austin|How to Do Things with Words|1962"),
            (2, "p1", "推荐算法只是忠实反映用户的自由选择", "作为第三持留的推荐中介", "技术中介", "推荐流不是被动镜子，而是主动塑造记忆、情绪与欲望的工业时间对象。", "无限下拉与变比率反馈深度重构注意生态。", "如果关闭自动播放与无限滚动，所谓真实偏好还会保持原样吗？", "Bernard Stiegler|Technics and Time|1998"),
            (2, "p2", "自律的个体随时可以划走或卸载应用", "个体化装置掩盖社交锁定", "条件化追踪", "忽视网络效应与工作生活绑定使“卸载”承载极高社会成本。", "基础设施锁定让退出权流于形式。", "当社交与信息入口都沉淀在平台上时，卸载的真实代价是什么？", "Yuk Hui|On the Existence of Digital Objects|2016"),
            (3, "p1", "点击与停留时长就是个人真实偏好的客观证明", "偏好优化反噬自主性的内在张力", "内在批判", "以最大化满足偏好为名，系统反而将用户驯化为更可预测、更易激怒的状态。", "算法越精准预测，它就越在制造而非发现偏好。", "当最容易留住注意力的内容恰好削弱你的判断力时，系统在服务谁？", "W. Ross Ashby|An Introduction to Cybernetics|1956"),
            (3, "p2", "平台不应为个人意志薄弱负责", "平台免责与家长式审查的伪二元", "二元解体", "要么全怪个人不自律，要么要求平台做道德监护人，两者均保留了黑箱推荐结构。", "共同回避了用户对推荐架构的介入与改写权。", "除了指责用户或让平台替你做主，能否把算法调参权交还公共接口？", "Donella Meadows|Thinking in Systems|2008"),
            (4, "p2", "自律的个体随时可以划走", "道德化陈述位置与盲区", "二阶观察", "将不对称工程团队对抗单个生物大脑的博弈，框定为个人意志力考题。", "把结构性设计不对称转化为道德缺陷叙事。", "站在被高强度情绪推送围困的青少年位置，自律话语掩盖了什么？", "Niklas Luhmann|The Reality of the Mass Media|2000"),
            (4, "p1", "忠实反映用户的自由选择", "大学话语式数据中立幻觉", "话语分析", "以客观用户数据作为无可辩驳的科学凭证来为商业留存背书。", "掩盖了广告竞价目标函数对内容排序的决定性权重。", "如果数据仪表盘同时展示用户事后后悔率，客观图景会怎样改变？", "Jacques Lacan|Seminar XVII|1991"),
            (5, "p1", "推荐算法只是忠实反映用户的自由选择", "从偏好发现转向注意生态主权", "问题域重构", "将议题从个体消费选择重构为公共认知环境与时间生态的共同治理。", "把分析单位从单次点击放大到长期认知环境。", "如何把注意力界面当作城市公共空间而非私人捕鱼池来设计？", "Michel Foucault|Technologies of the Self|1988"),
            (5, "p2", "随时可以划走或卸载应用", "可互操作协议与中间件工程", "概念工程", "以协议互操作与可插拔第三方排序器取代二选一的卸载困境。", "同时反观插件市场可能衍生的新注意力收割形式。", "如果用户可以自由更换排序算法而不必丧失社交关系，生态会如何演变？", "Herman Cappelen|Fixing Language|2018"),
        ],
        monk_seed="注意力经济中的沉浸与极化，根源在于个体偏好表达还是平台环境架构干预？",
        monk_a={
            "name": "电子僧侣甲 · 显露偏好与自主退出派",
            "paradigm": "反家长制与个体选择自主性",
            "coreThesis": "任何由外部权威替公民区分“真偏好”与“假偏好”的做法都极具父权风险，尊重显露选择并强化退出透明才是底线。",
            "steelmanMoves": ["警惕精英以保护注意力为名行内容规训之实。", "通过清晰的时间提醒与一键导出增强个体工具掌控感。"],
            "acceptedCosts": ["明确接受部分群体在高频刺激环境中持续陷入非理性沉溺的代价。"],
            "stressBoundary": "当平台形成垄断锁定并针对未成年人神经弱点优化时退出前提失效。",
        },
        monk_b={
            "name": "电子僧侣乙 · 认知生态与中介治理派",
            "paradigm": "技术环境批判与公共生态设计",
            "coreThesis": "当千人工程团队以毫秒级实验重塑界面时，偏好不再是先在的心理事实而是环境产品，必须治理界面装置本身。",
            "steelmanMoves": ["将暗黑模式与无限滚动视为环境污染而非中立表达。", "推动协议解耦与默认按时间线/多元发现排序。"],
            "acceptedCosts": ["明确接受强界面规制可能降低个性化发现效率并增加合规负担。"],
            "stressBoundary": "过度僵化的界面禁令可能抑制真正有益的适应性学习工具创新。",
        },
        collision={
            "irreducibleAxes": [
                {"axis": "防父权干预个体偏好 vs 防工程装置殖民认知生态", "monkAPull": "拒绝外部替个体裁定何谓高级偏好", "monkBPull": "拒绝把工业级行为诱导伪装成自然偏好"}
            ],
            "sharedHiddenPremises": ["双方都假设算法归属与平台社交图谱必须绑定在同一商业实体内，从而把争议锁死在“放任平台 vs 监管平台”。"],
            "immanentFractures": ["自主派需要免受操纵的环境才能让选择真正自主；生态派需要用户参与定义健康环境以防变成新父权。"],
            "reframedQuestions": ["如何通过协议互操作与用户自选排序中间件，让自主性从“要么忍受要么卸载”升级为对中介架构的实质选择？"],
        },
        reframes=[
            {"id": "r1", "oldFrame": "用户到底是不是自愿刷短视频的？", "newQuestion": "界面架构如何把反思性意愿与瞬时神经冲动绑定或解绑？", "conceptualMove": "以时间尺度与中介机制替代二元自愿/被迫"},
            {"id": "r2", "oldFrame": "该怪用户不自律还是平台太贪婪？", "newQuestion": "广告时长变现模型如何结构性地奖励情绪极化排序？", "conceptualMove": "从线性道德归因转向商业激励反馈回路"},
            {"id": "r3", "oldFrame": "如何管住平台不推低质内容？", "newQuestion": "如何拆解社交图谱与推荐排序的垄断捆绑？", "conceptualMove": "将审查思路重构为架构可替代性设计"},
        ],
    )

    return {
        "schemaVersion": "dialectica-lens/v1",
        "locale": "zh-CN",
        "activeCaseId": case1["id"],
        "cases": [case1, case2, case3],
    }


def _build_template_payload() -> dict[str, Any]:
    demo = _build_demo_payload()
    starter = demo["cases"][0]
    return {
        "schemaVersion": "dialectica-lens/v1",
        "locale": "zh-CN",
        "activeCaseId": starter["id"],
        "cases": [starter],
    }


# ---------------------------------------------------------------------------
# 6. Shared Zero-CDN HTML/CSS/JS Engine (byte-identical across Template & Demo)
# ---------------------------------------------------------------------------

SHARED_CSS = """
.dl-app {
  --dl-bg: #FAF8F4;
  --dl-surface: #FFFFFF;
  --dl-surface-alt: #F2EEE6;
  --dl-text: #1B1917;
  --dl-muted: #524C44;
  --dl-border: #D8D1C5;
  --dl-l1: #B5432A;
  --dl-l2: #9A6515;
  --dl-l3: #256B52;
  --dl-l4: #2B547E;
  --dl-l5: #7A355B;
  --dl-monk-a: #8C4A27;
  --dl-monk-b: #2C4D75;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Noto Sans CJK SC", sans-serif;
  background-color: var(--dl-bg);
  color: var(--dl-text);
  min-height: 100%;
  box-sizing: border-box;
  line-height: 1.65;
  font-size: 15px;
  overflow-wrap: anywhere;
  word-break: break-word;
}
.dl-app[data-theme="dark"] {
  --dl-bg: #14161A;
  --dl-surface: #1E2127;
  --dl-surface-alt: #262A32;
  --dl-text: #F2EFE9;
  --dl-muted: #C2BCB2;
  --dl-border: #3B404A;
}
body { margin: 0; padding: 0; overflow-x: hidden; }
.dl-app *, .dl-app *::before, .dl-app *::after { box-sizing: border-box; }
.dl-header {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 10px; padding: 14px 18px; border-bottom: 1px solid var(--dl-border);
  background-color: var(--dl-surface);
}
.dl-brand h1 { margin: 0; font-size: 20px; font-family: Georgia, "Noto Serif CJK SC", serif; color: var(--dl-text); }
.dl-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; max-width: 100%; }
.dl-app button, .dl-app select, .dl-app input, .dl-app textarea {
  font-size: 13px; color: var(--dl-text); background-color: var(--dl-surface-alt);
  border: 1px solid var(--dl-border); border-radius: 6px; padding: 6px 10px; max-width: 100%;
}
.dl-app button { cursor: pointer; }
.dl-app button[aria-selected="true"], .dl-app button[aria-pressed="true"] {
  border-color: var(--dl-l1); font-weight: 600;
}
.dl-nav { display: flex; flex-wrap: wrap; gap: 6px; padding: 10px 18px; border-bottom: 1px solid var(--dl-border); background-color: var(--dl-surface); }
.dl-lens-strip { display: flex; flex-wrap: wrap; gap: 6px; padding: 10px 18px; border-bottom: 1px solid var(--dl-border); background-color: var(--dl-bg); }
.dl-main { padding: 16px 18px; max-width: 1360px; margin: 0 auto; }
.dl-grid { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 16px; }
.dl-card { background-color: var(--dl-surface); border: 1px solid var(--dl-border); border-radius: 8px; padding: 14px; min-width: 0; }
.dl-passage p { margin: 0 0 12px 0; font-size: 16px; color: var(--dl-text); }
mark.dl-span {
  background-color: rgba(181, 67, 42, 0.16); color: inherit; cursor: pointer;
  padding: 1px 2px; border-radius: 3px; text-decoration: underline; text-decoration-thickness: 2px;
  border-bottom: 2px solid var(--dl-l1);
}
mark.dl-span[data-lenses="2"] { background-color: rgba(154, 101, 21, 0.18); border-bottom-color: var(--dl-l2); text-decoration-style: dashed; }
mark.dl-span[data-lenses="3"] { background-color: rgba(37, 107, 82, 0.18); border-bottom-color: var(--dl-l3); text-decoration-style: double; }
mark.dl-span[data-lenses="4"] { background-color: rgba(43, 84, 126, 0.18); border-bottom-color: var(--dl-l4); text-decoration-style: dotted; }
mark.dl-span[data-lenses="5"] { background-color: rgba(122, 53, 91, 0.18); border-bottom-color: var(--dl-l5); text-decoration-style: wavy; }
mark.dl-span[data-lenses*=","] { background-color: rgba(122, 53, 91, 0.22); border-bottom: 2px double var(--dl-l4); }
.dl-dot { font-size: 11px; margin-left: 2px; opacity: 0.85; user-select: none; }
.dl-panel-hidden { display: none !important; }
.dl-map-toolbar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.dl-svg-wrap { width: 100%; overflow: hidden; border: 1px solid var(--dl-border); border-radius: 8px; background-color: var(--dl-surface); }
.dl-svg-wrap svg { width: 100%; height: 440px; display: block; }
.dl-svg-wrap svg text { font-size: 13px; fill: var(--dl-text); }
.dl-monks-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin: 12px 0; }
.dl-monk-a { border-left: 4px solid var(--dl-monk-a); }
.dl-monk-b { border-left: 4px solid var(--dl-monk-b); }
.dl-studio-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.dl-field { display: flex; flex-direction: column; gap: 4px; margin-bottom: 8px; }
.dl-error { color: #9E1C1C; background-color: #FCEAEA; border: 1px solid #E5A0A0; padding: 8px 10px; border-radius: 6px; margin-top: 8px; }
.dl-app[data-theme="dark"] .dl-error { color: #FFD5D5; background-color: #4A1C1C; border-color: #8C3B3B; }
.dl-modal-backdrop {
  position: fixed; inset: 0; background-color: rgba(0, 0, 0, 0.55);
  display: flex; align-items: center; justify-content: center; padding: 12px; z-index: 999;
}
.dl-modal {
  width: min(760px, calc(100vw - 24px)); max-width: 100%; background-color: var(--dl-surface);
  color: var(--dl-text); border: 1px solid var(--dl-border); border-radius: 10px; padding: 14px;
}
.dl-modal textarea { width: 100%; min-height: 240px; font-family: ui-monospace, SFMono-Regular, monospace; font-size: 13px; }
.dl-modal-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; justify-content: flex-end; }
@media (max-width: 820px) {
  .dl-grid, .dl-monks-grid, .dl-studio-grid { grid-template-columns: minmax(0, 1fr); }
  .dl-header, .dl-nav, .dl-lens-strip, .dl-main { padding: 10px; }
}
"""

SHARED_JS = r"""
(function () {
  "use strict";

  var LENS_META = {
    1: { code: "L1-semiotic", label: "L1 符号", hex: "#B5432A", canvasColor: "3" },
    2: { code: "L2-mediation", label: "L2 中介", hex: "#9A6515", canvasColor: "2" },
    3: { code: "L3-immanent", label: "L3 内在", hex: "#256B52", canvasColor: "1" },
    4: { code: "L4-second-order", label: "L4 二阶", hex: "#2B547E", canvasColor: "6" },
    5: { code: "L5-reframe", label: "L5 重构", hex: "#7A355B", canvasColor: "4" }
  };

  var state = {
    cases: [],
    activeCaseId: "",
    activeTab: "tab-lens",
    activeLenses: new Set([1, 2, 3, 4, 5]),
    selectedAnnIds: [],
    inspectorIdx: 0,
    zoom: 1.0,
    selectedNodeId: null,
    theme: "light",
    exportKind: "wiki",
    exportFilename: "dialectica-note.md"
  };

  function safeStorageGet(k) {
    try { return window.localStorage.getItem(k); } catch (_) { return null; }
  }
  function safeStorageSet(k, v) {
    try { window.localStorage.setItem(k, v); } catch (_) {}
  }

  function detectInitialTheme() {
    var rootCls = document.documentElement.classList;
    if (rootCls.contains("dark") || document.documentElement.dataset.theme === "dark") return "dark";
    if (rootCls.contains("light") || document.documentElement.dataset.theme === "light") return "light";
    var saved = safeStorageGet("dialectica-theme");
    if (saved === "light" || saved === "dark") return saved;
    if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) return "dark";
    return "light";
  }

  function applyTheme(t) {
    state.theme = (t === "dark") ? "dark" : "light";
    var app = document.querySelector(".dl-app");
    if (app) app.setAttribute("data-theme", state.theme);
  }

  function validatePayload(obj) {
    if (!obj || typeof obj !== "object") return "Payload must be a JSON object";
    if (obj.schemaVersion !== "dialectica-lens/v1") return "schemaVersion must be 'dialectica-lens/v1'";
    if (!Array.isArray(obj.cases) || obj.cases.length === 0) return "cases must be a non-empty array";
    for (var i = 0; i < obj.cases.length; i++) {
      var c = obj.cases[i];
      if (!c || typeof c !== "object") return "Case " + i + " must be an object";
      if (typeof c.title !== "string" || !c.title.trim()) return "Case " + i + " missing non-empty title";
      if (!c.sourcePassage || !Array.isArray(c.sourcePassage.paragraphs) || c.sourcePassage.paragraphs.length === 0) {
        return "Case " + i + " missing sourcePassage.paragraphs";
      }
      if (!Array.isArray(c.annotations)) return "Case " + i + " annotations must be an array";
      for (var j = 0; j < c.annotations.length; j++) {
        var a = c.annotations[j];
        var lv = Number(a && a.lens);
        if (!Number.isInteger(lv) || lv < 1 || lv > 5) {
          return "Case " + i + " annotation " + j + " has invalid lens (must be integer 1..5)";
        }
      }
    }
    return null;
  }

  function loadInitialData() {
    var candidate = null;
    if (typeof window.DIALECTICA_DATA !== "undefined" && window.DIALECTICA_DATA !== null) {
      if (!validatePayload(window.DIALECTICA_DATA)) {
        candidate = window.DIALECTICA_DATA;
      }
    }
    if (!candidate) {
      var el = document.getElementById("dialectica-data");
      if (el && el.textContent && el.textContent.trim()) {
        try {
          var parsed = JSON.parse(el.textContent);
          if (parsed && parsed.schemaVersion === "dialectica-lens/v1" && Array.isArray(parsed.cases)) {
            if (parsed.cases.length > 0 && !validatePayload(parsed)) {
              candidate = parsed;
            }
          }
        } catch (_) {
          candidate = null;
        }
      }
    }
    if (candidate && Array.isArray(candidate.cases) && candidate.cases.length > 0) {
      state.cases = candidate.cases.slice();
      var hasActive = state.cases.some(function (c) { return c.id === candidate.activeCaseId; });
      state.activeCaseId = hasActive ? candidate.activeCaseId : state.cases[0].id;
    } else {
      state.cases = [];
      state.activeCaseId = "";
    }
  }

  function activeCase() {
    for (var i = 0; i < state.cases.length; i++) {
      if (state.cases[i].id === state.activeCaseId) return state.cases[i];
    }
    return state.cases.length > 0 ? state.cases[0] : null;
  }

  function clearEl(el) {
    while (el.firstChild) el.removeChild(el.firstChild);
  }

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (attrs[k] !== undefined && attrs[k] !== null) {
          node.setAttribute(k, String(attrs[k]));
        }
      });
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function resolveAnnotationBounds(ann, text) {
    if (typeof ann.startOffset === "number" && typeof ann.endOffset === "number") {
      if (
        ann.startOffset >= 0 &&
        ann.endOffset > ann.startOffset &&
        ann.endOffset <= text.length &&
        text.slice(ann.startOffset, ann.endOffset) === ann.quote
      ) {
        return { start: ann.startOffset, end: ann.endOffset };
      }
    }
    if (typeof ann.quote === "string" && ann.quote.length > 0) {
      var idx = text.indexOf(ann.quote);
      if (idx !== -1) return { start: idx, end: idx + ann.quote.length };
    }
    return null;
  }

  function visibleAnnotations(c) {
    if (!c || !Array.isArray(c.annotations)) return [];
    return c.annotations.filter(function (a) { return state.activeLenses.has(Number(a.lens)); });
  }

  function renderCaseSelector() {
    var sel = document.querySelector('[data-testid="case-selector"]');
    if (!sel) return;
    clearEl(sel);
    if (state.cases.length === 0) {
      sel.appendChild(el("option", { value: "" }, "暂无案例（请前往工作台新建或导入）"));
      return;
    }
    state.cases.forEach(function (c) {
      var opt = el("option", { value: c.id }, c.title);
      if (c.id === state.activeCaseId) opt.selected = true;
      sel.appendChild(opt);
    });
  }

  function renderLensControls() {
    for (var i = 1; i <= 5; i++) {
      var btn = document.querySelector('[data-testid="lens-toggle-' + i + '"]');
      if (btn) btn.setAttribute("aria-pressed", state.activeLenses.has(i) ? "true" : "false");
    }
  }

  function renderPassage() {
    var container = document.querySelector('[data-testid="source-passage"]');
    if (!container) return;
    clearEl(container);
    var c = activeCase();
    if (!c) {
      container.appendChild(el("p", null, "当前尚未加载思辨案例。请切换至「创作与导入工作台」新建文本或导入 dialectica-lens/v1 JSON。"));
      return;
    }
    var titleEl = document.getElementById("dl-active-title");
    if (titleEl) titleEl.textContent = c.title;

    var activeAnns = visibleAnnotations(c);
    var unanchored = [];
    var paras = (c.sourcePassage && c.sourcePassage.paragraphs) || [];

    paras.forEach(function (p) {
      var pEl = el("p", { "data-paragraph-id": p.id });
      var text = String(p.text || "");
      var spans = [];
      activeAnns.forEach(function (a) {
        if (a.paragraphId !== p.id) return;
        var b = resolveAnnotationBounds(a, text);
        if (b) {
          spans.push({ start: b.start, end: b.end, ann: a });
        } else {
          unanchored.push(a);
        }
      });

      if (spans.length === 0) {
        pEl.textContent = text;
        container.appendChild(pEl);
        return;
      }

      var pts = new Set([0, text.length]);
      spans.forEach(function (s) { pts.add(s.start); pts.add(s.end); });
      var sortedPts = Array.from(pts).sort(function (a, b) { return a - b; });

      for (var i = 0; i < sortedPts.length - 1; i++) {
        var segStart = sortedPts[i];
        var segEnd = sortedPts[i + 1];
        if (segEnd <= segStart) continue;
        var segText = text.slice(segStart, segEnd);
        var covering = spans
          .filter(function (s) { return s.start <= segStart && s.end >= segEnd; })
          .map(function (s) { return s.ann; });

        if (covering.length === 0) {
          pEl.appendChild(document.createTextNode(segText));
        } else {
          var lensSet = Array.from(new Set(covering.map(function (a) { return Number(a.lens); })))
            .sort(function (a, b) { return a - b; });
          var annIds = covering.map(function (a) { return a.id; });
          var mark = el("mark", {
            class: "dl-span",
            "data-lenses": lensSet.join(","),
            "data-ann-ids": annIds.join(","),
            tabindex: "0",
            role: "button"
          });
          mark.appendChild(document.createTextNode(segText));
          if (lensSet.length > 1) {
            mark.appendChild(el("span", { class: "dl-dot", "aria-hidden": "true" }, "•".repeat(lensSet.length)));
          }
          (function (idsCopy) {
            function activate() {
              state.selectedAnnIds = idsCopy.slice();
              var allVis = visibleAnnotations(c);
              var firstIdx = allVis.findIndex(function (x) { return x.id === idsCopy[0]; });
              if (firstIdx >= 0) state.inspectorIdx = firstIdx;
              renderInspector();
            }
            mark.addEventListener("click", activate);
            mark.addEventListener("keydown", function (ev) {
              if (ev.key === "Enter" || ev.key === " ") {
                ev.preventDefault();
                activate();
              }
            });
          })(annIds);
          pEl.appendChild(mark);
        }
      }
      container.appendChild(pEl);
    });

    // Unanchored fallback tray for annotations whose quote does not match paragraph text
    var tray = document.getElementById("dl-unanchored-tray");
    if (tray) {
      clearEl(tray);
      var paraIds = new Set(paras.map(function (p) { return p.id; }));
      activeAnns.forEach(function (a) {
        if (!paraIds.has(a.paragraphId)) unanchored.push(a);
      });
      if (unanchored.length > 0) {
        tray.appendChild(el("h3", null, "未锚定批注（Fallback Notes）"));
        unanchored.forEach(function (a) {
          var btn = el("button", { type: "button" }, "[L" + a.lens + "] " + a.title + " — " + (a.summary || ""));
          btn.addEventListener("click", function () {
            state.selectedAnnIds = [a.id];
            renderInspector();
          });
          tray.appendChild(btn);
        });
      }
    }
  }

  function renderInspector() {
    var body = document.getElementById("dl-inspector-body");
    if (!body) return;
    clearEl(body);
    var c = activeCase();
    var vis = visibleAnnotations(c);
    var prevBtn = document.querySelector('[data-testid="inspector-prev"]');
    var nextBtn = document.querySelector('[data-testid="inspector-next"]');

    if (!c || vis.length === 0) {
      if (prevBtn) prevBtn.disabled = true;
      if (nextBtn) nextBtn.disabled = true;
      body.appendChild(el("p", null, "当前未激活任何思辨滤镜，请点击上方滤镜按钮（L1–L5）显影批注。"));
      return;
    }

    if (prevBtn) prevBtn.disabled = false;
    if (nextBtn) nextBtn.disabled = false;

    var selected = [];
    if (state.selectedAnnIds.length > 0) {
      selected = vis.filter(function (a) { return state.selectedAnnIds.indexOf(a.id) !== -1; });
    }
    if (selected.length === 0) {
      state.inspectorIdx = ((state.inspectorIdx % vis.length) + vis.length) % vis.length;
      selected = [vis[state.inspectorIdx]];
      state.selectedAnnIds = [vis[state.inspectorIdx].id];
    }

    selected.forEach(function (a) {
      var box = el("article", { class: "dl-card", style: "margin-bottom:10px;" });
      var meta = LENS_META[Number(a.lens)] || LENS_META[1];
      box.appendChild(el("h3", { style: "margin:0 0 6px 0;" }, meta.label + " · " + a.title));
      if (a.mechanism) box.appendChild(el("p", null, "机制：" + a.mechanism));
      if (a.summary) box.appendChild(el("p", null, a.summary));
      if (a.deepCut) box.appendChild(el("p", null, "深挖：" + a.deepCut));
      if (a.promptQuestion) box.appendChild(el("p", null, "追问：" + a.promptQuestion));
      if (Array.isArray(a.sources) && a.sources.length > 0) {
        var ul = el("ul", null);
        a.sources.forEach(function (s) {
          ul.appendChild(
            el(
              "li",
              null,
              "[" + (s.status || "MEMORY-CONCEPTUAL") + "] " + (s.author || "") + " (" + (s.year || "") + ") " + (s.work || "") + " — " + (s.note || "")
            )
          );
        });
        box.appendChild(ul);
      }
      body.appendChild(box);
    });
  }

  function renderMap() {
    var svg = document.querySelector('[data-testid="tension-map-svg"]');
    var detail = document.querySelector('[data-testid="map-node-detail"]');
    if (!svg || !detail) return;
    clearEl(svg);
    clearEl(detail);

    var c = activeCase();
    var tm = (c && c.tensionMap) || { nodes: [], edges: [] };
    var nodes = Array.isArray(tm.nodes) ? tm.nodes : [];
    var edges = Array.isArray(tm.edges) ? tm.edges : [];

    var baseW = 780;
    var baseH = 440;
    var vw = Math.round((baseW / state.zoom) * 100) / 100;
    var vh = Math.round((baseH / state.zoom) * 100) / 100;
    var vx = Math.round(((baseW - vw) / 2) * 100) / 100;
    var vy = Math.round(((baseH - vh) / 2) * 100) / 100;
    svg.setAttribute("viewBox", vx + " " + vy + " " + vw + " " + vh);

    var ns = "http://www.w3.org/2000/svg";
    var defs = document.createElementNS(ns, "defs");
    var marker = document.createElementNS(ns, "marker");
    marker.setAttribute("id", "dl-arrow");
    marker.setAttribute("markerWidth", "10");
    marker.setAttribute("markerHeight", "8");
    marker.setAttribute("refX", "9");
    marker.setAttribute("refY", "4");
    marker.setAttribute("orient", "auto");
    var poly = document.createElementNS(ns, "polygon");
    poly.setAttribute("points", "0 0, 10 4, 0 8");
    poly.setAttribute("fill", "currentColor");
    marker.appendChild(poly);
    defs.appendChild(marker);
    svg.appendChild(defs);

    if (nodes.length === 0) {
      var emptyText = document.createElementNS(ns, "text");
      emptyText.setAttribute("x", "390");
      emptyText.setAttribute("y", "220");
      emptyText.setAttribute("text-anchor", "middle");
      emptyText.textContent = "当前案例尚未配置张力与中介图谱节点。";
      svg.appendChild(emptyText);
      detail.textContent = "当前无可选节点。";
      return;
    }

    var nodeById = {};
    nodes.forEach(function (n) { nodeById[n.id] = n; });

    edges.forEach(function (e) {
      var src = nodeById[e.from];
      var dst = nodeById[e.to];
      if (!src || !dst) return;
      var sx = Number(src.x) || 120;
      var sy = Number(src.y) || 120;
      var dx = Number(dst.x) || 400;
      var dy = Number(dst.y) || 220;
      var cx = (sx + dx) / 2;
      var cy = (sy + dy) / 2 - 28;
      var path = document.createElementNS(ns, "path");
      path.setAttribute("d", "M " + sx + " " + sy + " Q " + cx + " " + cy + " " + dx + " " + dy);
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", "currentColor");
      path.setAttribute("stroke-opacity", "0.55");
      path.setAttribute("stroke-width", "2");
      path.setAttribute("marker-end", "url(#dl-arrow)");
      svg.appendChild(path);

      var lbl = document.createElementNS(ns, "text");
      lbl.setAttribute("x", String(cx));
      lbl.setAttribute("y", String(cy - 4));
      lbl.setAttribute("text-anchor", "middle");
      lbl.textContent = String(e.relation || "");
      svg.appendChild(lbl);
    });

    function showNodeDetail(n) {
      state.selectedNodeId = n.id;
      clearEl(detail);
      detail.appendChild(el("h3", { style: "margin:0 0 6px 0;" }, n.label));
      detail.appendChild(el("p", null, "类别：" + (n.category || "concept") + " | 滤镜：L" + (n.lens || 1)));
      detail.appendChild(el("p", null, n.detail || ""));
    }

    nodes.forEach(function (n) {
      var g = document.createElementNS(ns, "g");
      g.setAttribute("role", "button");
      g.setAttribute("tabindex", "0");
      g.setAttribute("data-node-id", n.id);
      var active = state.activeLenses.has(Number(n.lens));
      g.style.opacity = active ? "1" : "0.28";
      g.style.cursor = "pointer";

      var nx = Number(n.x) || 120;
      var ny = Number(n.y) || 120;
      var meta = LENS_META[Number(n.lens)] || LENS_META[1];

      var rect = document.createElementNS(ns, "rect");
      rect.setAttribute("x", String(nx - 72));
      rect.setAttribute("y", String(ny - 22));
      rect.setAttribute("width", "144");
      rect.setAttribute("height", "44");
      rect.setAttribute("rx", "8");
      rect.setAttribute("fill", "var(--dl-surface-alt)");
      rect.setAttribute("stroke", meta.hex);
      rect.setAttribute("stroke-width", "2");
      g.appendChild(rect);

      var txt = document.createElementNS(ns, "text");
      txt.setAttribute("x", String(nx));
      txt.setAttribute("y", String(ny + 5));
      txt.setAttribute("text-anchor", "middle");
      txt.textContent = String(n.label || n.id);
      g.appendChild(txt);

      g.addEventListener("click", function () { showNodeDetail(n); });
      g.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          showNodeDetail(n);
        }
      });
      svg.appendChild(g);
    });

    var current = (state.selectedNodeId && nodeById[state.selectedNodeId]) || nodes[0];
    if (current) showNodeDetail(current);
  }

  function renderMonks() {
    var panel = document.querySelector('[data-testid="electric-monks-panel"]');
    if (!panel) return;
    clearEl(panel);
    var c = activeCase();
    var em = c && c.electricMonks;
    if (!em || typeof em !== "object") {
      panel.appendChild(el("p", null, "当前案例尚未运行双电子僧侣隔离对撞（可在完整案例或对话陷入 S3 僵局时生成）。"));
      return;
    }

    panel.appendChild(el("h2", null, "双电子僧侣隔离对撞（Dual Electric Monks）"));
    if (em.seedQuestion) panel.appendChild(el("p", null, "种子问题：" + em.seedQuestion));
    if (em.isolationNotice) panel.appendChild(el("p", null, "隔离声明：" + em.isolationNotice));

    var grid = el("div", { class: "dl-monks-grid" });
    [
      { key: "monkA", cls: "dl-card dl-monk-a", fallback: "电子僧侣甲" },
      { key: "monkB", cls: "dl-card dl-monk-b", fallback: "电子僧侣乙" }
    ].forEach(function (cfg) {
      var m = em[cfg.key];
      var card = el("section", { class: cfg.cls });
      if (!m || typeof m !== "object") {
        card.appendChild(el("p", null, cfg.fallback + " 尚未提供推演稿。"));
      } else {
        card.appendChild(el("h3", null, m.name || cfg.fallback));
        if (m.paradigm) card.appendChild(el("p", null, "范式：" + m.paradigm));
        if (m.coreThesis) card.appendChild(el("p", null, "核心论点：" + m.coreThesis));
        if (Array.isArray(m.steelmanMoves) && m.steelmanMoves.length > 0) {
          var ul1 = el("ul", null);
          m.steelmanMoves.forEach(function (mv) { ul1.appendChild(el("li", null, mv)); });
          card.appendChild(ul1);
        }
        if (Array.isArray(m.acceptedCosts) && m.acceptedCosts.length > 0) {
          card.appendChild(el("p", null, "明确接受的代价：" + m.acceptedCosts.join("；")));
        }
        if (m.stressBoundary) card.appendChild(el("p", null, "压力边界：" + m.stressBoundary));
      }
      grid.appendChild(card);
    });
    panel.appendChild(grid);

    var col = em.collision;
    if (col && typeof col === "object") {
      var syn = el("section", { class: "dl-card" });
      syn.appendChild(el("h3", null, "Phase 3 非折中对撞综合"));
      if (Array.isArray(col.irreducibleAxes) && col.irreducibleAxes.length > 0) {
        syn.appendChild(el("h4", null, "不可化约张力轴"));
        col.irreducibleAxes.forEach(function (ax) {
          syn.appendChild(el("p", null, ax.axis + " — 甲拉扯：" + ax.monkAPull + " | 乙拉扯：" + ax.monkBPull));
        });
      }
      [
        ["sharedHiddenPremises", "共享隐含前提"],
        ["immanentFractures", "内在裂缝"],
        ["reframedQuestions", "重构开放问题"]
      ].forEach(function (pair) {
        var arr = col[pair[0]];
        if (Array.isArray(arr) && arr.length > 0) {
          syn.appendChild(el("h4", null, pair[1]));
          var ul = el("ul", null);
          arr.forEach(function (item) { ul.appendChild(el("li", null, item)); });
          syn.appendChild(ul);
        }
      });
      panel.appendChild(syn);
    }
  }

  function yamlQuote(s) {
    return '"' + String(s || "").replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/\r?\n/g, " ") + '"';
  }

  function safeSlug(c) {
    var raw = (c.wikiMeta && c.wikiMeta.slug) || c.id || "dialectica-case";
    var cleaned = String(raw).toLowerCase().replace(/[^a-z0-9-]+/g, "-").replace(/^-+|-+$/g, "");
    return cleaned || "dialectica-case";
  }

  function buildWikiMarkdown(c) {
    if (!c) return "";
    var slug = safeSlug(c);
    var lensesUsed = Array.from(new Set((c.annotations || []).map(function (a) { return Number(a.lens); })))
      .filter(function (n) { return n >= 1 && n <= 5; })
      .sort(function (a, b) { return a - b; })
      .map(function (n) { return LENS_META[n].code; });
    if (lensesUsed.length === 0) lensesUsed = ["L1-semiotic"];

    var tags = ["dialectica"];
    if (c.wikiMeta && Array.isArray(c.wikiMeta.tags)) {
      c.wikiMeta.tags.forEach(function (t) {
        var ts = String(t || "").trim();
        if (ts && !/^\d+$/.test(ts) && tags.indexOf(ts) === -1) tags.push(ts);
      });
    }
    var today = (c.createdAt && /^\d{4}-\d{2}-\d{2}$/.test(c.createdAt)) ? c.createdAt : "2026-11-28";
    var lines = [
      "---",
      "title: " + yamlQuote(c.title),
      "slug: " + yamlQuote(slug),
      "type: reframing",
      "epistemic_status: provisional",
      "domain: " + yamlQuote(c.domainTag || "dialectica"),
      "lenses:"
    ];
    lensesUsed.forEach(function (l) { lines.push("  - " + l); });
    lines.push("sources: []");
    lines.push("created: " + today);
    lines.push("updated: " + today);
    lines.push("tags:");
    tags.forEach(function (t) { lines.push("  - " + yamlQuote(t)); });
    lines.push("---");
    lines.push("");
    lines.push("# " + c.title);
    lines.push("");
    lines.push("## 一手源文本");
    ((c.sourcePassage && c.sourcePassage.paragraphs) || []).forEach(function (p) {
      lines.push("> " + String(p.text || "").replace(/\r?\n/g, " "));
      lines.push("");
    });
    lines.push("## 五阶显影批注");
    lines.push("| 滤镜 | 概念双链 | 摘要 |");
    lines.push("|---|---|---|");
    (c.annotations || []).forEach(function (a) {
      var safeTitle = String(a.title || "").replace(/\|/g, "\\|").replace(/\r?\n/g, " ");
      var safeSum = String(a.summary || "").replace(/\|/g, "\\|").replace(/\r?\n/g, " ");
      lines.push("| L" + a.lens + " | [[concept-" + a.id + "\\|" + safeTitle + "]] | " + safeSum + " |");
    });
    lines.push("");
    lines.push("关联概念：[[" + slug + "]]");
    if (c.electricMonks && c.electricMonks.monkA && c.electricMonks.monkB) {
      lines.push("");
      lines.push("## 双电子僧侣隔离对撞");
      lines.push("- " + c.electricMonks.monkA.name + "：" + c.electricMonks.monkA.coreThesis);
      lines.push("- " + c.electricMonks.monkB.name + "：" + c.electricMonks.monkB.coreThesis);
    }
    if (Array.isArray(c.reframePrompts) && c.reframePrompts.length > 0) {
      lines.push("");
      lines.push("## 重构开放问题");
      c.reframePrompts.forEach(function (r) {
        lines.push("- " + r.newQuestion);
      });
    }
    return lines.join("\n") + "\n";
  }

  function hexId(seedNum) {
    var base = (Math.floor(Date.now() % 0xffff) * 0x10000 + seedNum) >>> 0;
    var a = base.toString(16).padStart(8, "0");
    var b = ((seedNum * 2654435761) >>> 0).toString(16).padStart(8, "0");
    return (a + b).slice(0, 16);
  }

  function buildCanvasJson(c) {
    if (!c) return JSON.stringify({ nodes: [], edges: [] }, null, 2);
    var nodes = [];
    var edges = [];
    var seq = 1;
    function nextId() { return hexId(seq++); }

    // 1. Groups FIRST (strict ascending z-index!)
    var lensGroupId = nextId();
    var hasMonks = Boolean(c.electricMonks && c.electricMonks.monkA && c.electricMonks.monkB);
    var monksGroupId = hasMonks ? nextId() : null;

    var anns = Array.isArray(c.annotations) ? c.annotations : [];
    var lensesPresent = [1, 2, 3, 4, 5].filter(function (lid) {
      return anns.some(function (a) { return Number(a.lens) === lid; });
    });
    var lensRows = Math.max(1, Math.ceil(lensesPresent.length / 2));
    var lensGroupH = 320 + lensRows * 260;

    nodes.push({
      id: lensGroupId,
      type: "group",
      x: 0,
      y: 0,
      width: 1020,
      height: lensGroupH,
      color: "5",
      label: "思辨显影总览：" + String(c.title || "").slice(0, 40)
    });

    if (hasMonks) {
      nodes.push({
        id: monksGroupId,
        type: "group",
        x: 1080,
        y: 0,
        width: 520,
        height: 680,
        color: "6",
        label: "M6 双电子僧侣隔离对撞"
      });
    }

    // 2. Source passage card (width 440 >= 420 for CJK rule)
    var srcId = nextId();
    var srcText = "【" + String(c.title || "") + "】\n" +
      ((c.sourcePassage && c.sourcePassage.paragraphs) || []).map(function (p) { return p.text; }).join("\n");
    nodes.push({
      id: srcId,
      type: "text",
      x: 40,
      y: 60,
      width: 920,
      height: 200,
      color: "5",
      text: srcText.replace(/\\n/g, "\n")
    });

    // 3. Per-lens summary cards (440px wide, 60px gaps >= 40px)
    lensesPresent.forEach(function (lid, idx) {
      var col = idx % 2;
      var row = Math.floor(idx / 2);
      var meta = LENS_META[lid];
      var items = anns.filter(function (a) { return Number(a.lens) === lid; });
      var body = "【" + meta.label + "】\n" + items.map(function (a) {
        return "- " + a.title + "：" + a.summary;
      }).join("\n");
      var nid = nextId();
      nodes.push({
        id: nid,
        type: "text",
        x: 40 + col * 480,
        y: 310 + row * 250,
        width: 440,
        height: 200,
        color: meta.canvasColor,
        text: body.replace(/\\n/g, "\n")
      });
      edges.push({
        id: nextId(),
        fromNode: srcId,
        toNode: nid,
        fromSide: "bottom",
        toSide: "top",
        fromEnd: "none",
        toEnd: "arrow",
        color: meta.canvasColor,
        label: meta.label
      });
    });

    // 4. Electric Monks cards inside M6 group (Monk A #8C4A27, Monk B #2C4D75)
    if (hasMonks) {
      var ma = c.electricMonks.monkA;
      var mb = c.electricMonks.monkB;
      var maId = nextId();
      var mbId = nextId();
      nodes.push({
        id: maId,
        type: "text",
        x: 1120,
        y: 70,
        width: 440,
        height: 240,
        color: "#8C4A27",
        text: ("【" + ma.name + "】\n" + ma.coreThesis).replace(/\\n/g, "\n")
      });
      nodes.push({
        id: mbId,
        type: "text",
        x: 1120,
        y: 370,
        width: 440,
        height: 240,
        color: "#2C4D75",
        text: ("【" + mb.name + "】\n" + mb.coreThesis).replace(/\\n/g, "\n")
      });
      edges.push({
        id: nextId(),
        fromNode: maId,
        toNode: mbId,
        fromSide: "bottom",
        toSide: "top",
        fromEnd: "arrow",
        toEnd: "arrow",
        color: "6",
        label: "非折中对撞"
      });
    }

    return JSON.stringify({ nodes: nodes, edges: edges }, null, 2);
  }

  function safeCopyText(text, textareaEl) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      navigator.clipboard.writeText(text).catch(function () {
        fallbackCopy(textareaEl);
      });
    } else {
      fallbackCopy(textareaEl);
    }
  }

  function fallbackCopy(textareaEl) {
    if (!textareaEl) return;
    try {
      textareaEl.focus();
      textareaEl.select();
      document.execCommand("copy");
    } catch (_) {}
  }

  function openExportModal(kind) {
    var c = activeCase();
    state.exportKind = kind;
    var modal = document.querySelector('[data-testid="export-modal"]');
    var ta = document.querySelector('[data-testid="export-textarea"]');
    if (!modal || !ta) return;
    if (kind === "wiki") {
      ta.value = buildWikiMarkdown(c);
      state.exportFilename = (c ? safeSlug(c) : "dialectica") + ".md";
    } else {
      ta.value = buildCanvasJson(c);
      state.exportFilename = (c ? safeSlug(c) : "dialectica") + ".canvas";
    }
    modal.classList.remove("dl-panel-hidden");
  }

  function closeExportModal() {
    var modal = document.querySelector('[data-testid="export-modal"]');
    if (modal) modal.classList.add("dl-panel-hidden");
  }

  function setStudioError(msg) {
    var err = document.querySelector('[data-testid="studio-error"]');
    if (!err) return;
    if (msg) {
      err.textContent = msg;
      err.classList.remove("dl-panel-hidden");
    } else {
      err.textContent = "";
      err.classList.add("dl-panel-hidden");
    }
  }

  function renderTabs() {
    var map = {
      "tab-lens": "panel-lens",
      "tab-map": "panel-map",
      "tab-monks": "panel-monks",
      "tab-studio": "panel-studio"
    };
    Object.keys(map).forEach(function (tid) {
      var btn = document.querySelector('[data-testid="' + tid + '"]');
      var panel = document.getElementById(map[tid]);
      var active = tid === state.activeTab;
      if (btn) btn.setAttribute("aria-selected", active ? "true" : "false");
      if (panel) {
        if (active) panel.classList.remove("dl-panel-hidden");
        else panel.classList.add("dl-panel-hidden");
      }
    });
  }

  function renderAll() {
    renderCaseSelector();
    renderLensControls();
    renderTabs();
    renderPassage();
    renderInspector();
    renderMap();
    renderMonks();
  }

  function wireEvents() {
    var sel = document.querySelector('[data-testid="case-selector"]');
    if (sel) {
      sel.addEventListener("change", function () {
        state.activeCaseId = sel.value;
        state.selectedAnnIds = [];
        state.inspectorIdx = 0;
        state.selectedNodeId = null;
        renderAll();
      });
    }

    ["tab-lens", "tab-map", "tab-monks", "tab-studio"].forEach(function (tid) {
      var btn = document.querySelector('[data-testid="' + tid + '"]');
      if (btn) {
        btn.addEventListener("click", function () {
          state.activeTab = tid;
          renderTabs();
          if (tid === "tab-map") renderMap();
          if (tid === "tab-monks") renderMonks();
        });
      }
    });

    for (var i = 1; i <= 5; i++) {
      (function (lid) {
        var btn = document.querySelector('[data-testid="lens-toggle-' + lid + '"]');
        if (btn) {
          btn.addEventListener("click", function () {
            if (state.activeLenses.has(lid)) state.activeLenses.delete(lid);
            else state.activeLenses.add(lid);
            state.selectedAnnIds = [];
            renderLensControls();
            renderPassage();
            renderInspector();
            renderMap();
          });
        }
      })(i);
    }

    var allBtn = document.querySelector('[data-testid="lens-toggle-all"]');
    if (allBtn) {
      allBtn.addEventListener("click", function () {
        state.activeLenses = new Set([1, 2, 3, 4, 5]);
        state.selectedAnnIds = [];
        renderLensControls();
        renderPassage();
        renderInspector();
        renderMap();
      });
    }

    var clearBtn = document.querySelector('[data-testid="lens-clear-all"]');
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        state.activeLenses = new Set();
        state.selectedAnnIds = [];
        renderLensControls();
        renderPassage();
        renderInspector();
        renderMap();
      });
    }

    var prevBtn = document.querySelector('[data-testid="inspector-prev"]');
    var nextBtn = document.querySelector('[data-testid="inspector-next"]');
    if (prevBtn) {
      prevBtn.addEventListener("click", function () {
        var vis = visibleAnnotations(activeCase());
        if (vis.length === 0) return;
        state.inspectorIdx = (state.inspectorIdx - 1 + vis.length) % vis.length;
        state.selectedAnnIds = [vis[state.inspectorIdx].id];
        renderInspector();
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        var vis = visibleAnnotations(activeCase());
        if (vis.length === 0) return;
        state.inspectorIdx = (state.inspectorIdx + 1) % vis.length;
        state.selectedAnnIds = [vis[state.inspectorIdx].id];
        renderInspector();
      });
    }

    var zIn = document.querySelector('[data-testid="map-zoom-in"]');
    var zOut = document.querySelector('[data-testid="map-zoom-out"]');
    var zReset = document.querySelector('[data-testid="map-zoom-reset"]');
    if (zIn) zIn.addEventListener("click", function () { state.zoom = Math.min(3.0, Math.round((state.zoom * 1.2) * 100) / 100); renderMap(); });
    if (zOut) zOut.addEventListener("click", function () { state.zoom = Math.max(0.4, Math.round((state.zoom / 1.2) * 100) / 100); renderMap(); });
    if (zReset) zReset.addEventListener("click", function () { state.zoom = 1.0; renderMap(); });

    var createBtn = document.querySelector('[data-testid="studio-create-btn"]');
    if (createBtn) {
      createBtn.addEventListener("click", function () {
        var title = (document.querySelector('[data-testid="studio-title-input"]').value || "").trim();
        var text = (document.querySelector('[data-testid="studio-text-input"]').value || "").trim();
        var quote = (document.querySelector('[data-testid="studio-quote-input"]').value || "").trim();
        var lens = Number(document.querySelector('[data-testid="studio-lens-select"]').value || "1");
        var summary = (document.querySelector('[data-testid="studio-summary-input"]').value || "").trim();
        if (!title || !text) {
          setStudioError("请同时填写案例标题与待分析文本。");
          return;
        }
        setStudioError("");
        var newId = "studio-" + Date.now();
        var newCase = {
          id: newId,
          title: title,
          subtitle: "Custom Studio Case",
          domainTag: "自定义思辨",
          createdAt: "2026-11-28",
          sourcePassage: { contextNote: "工作台新建", paragraphs: [{ id: "p1", text: text }] },
          annotations: quote ? [{
            id: newId + "-a1",
            lens: (lens >= 1 && lens <= 5) ? lens : 1,
            paragraphId: "p1",
            quote: quote,
            title: title,
            mechanism: LENS_META[lens] ? LENS_META[lens].label : "L1",
            summary: summary || "用户自定义批注",
            deepCut: "",
            promptQuestion: "这一片段背后隐藏了哪些未明说前提？",
            conceptTags: ["custom"],
            sources: []
          }] : [],
          tensionMap: { nodes: [], edges: [] },
          reframePrompts: [],
          wikiMeta: { slug: "custom-" + String(Date.now()).slice(-6), tags: ["dialectica", "custom"], relatedConcepts: [] }
        };
        state.cases.push(newCase);
        state.activeCaseId = newId;
        state.selectedAnnIds = [];
        state.inspectorIdx = 0;
        state.activeTab = "tab-lens";
        renderAll();
      });
    }

    var importBtn = document.querySelector('[data-testid="studio-import-btn"]');
    if (importBtn) {
      importBtn.addEventListener("click", function () {
        var raw = (document.querySelector('[data-testid="studio-json-input"]').value || "").trim();
        var parsed;
        try {
          parsed = JSON.parse(raw);
        } catch (err) {
          setStudioError("JSON 语法错误：" + err.message);
          return;
        }
        var vErr = validatePayload(parsed);
        if (vErr) {
          setStudioError("Schema 校验失败：" + vErr);
          return;
        }
        setStudioError("");
        state.cases = parsed.cases.slice();
        var hasAct = state.cases.some(function (c) { return c.id === parsed.activeCaseId; });
        state.activeCaseId = hasAct ? parsed.activeCaseId : state.cases[0].id;
        state.selectedAnnIds = [];
        state.inspectorIdx = 0;
        state.selectedNodeId = null;
        renderAll();
      });
    }

    var copyJsonBtn = document.querySelector('[data-testid="studio-copy-json-btn"]');
    if (copyJsonBtn) {
      copyJsonBtn.addEventListener("click", function () {
        var payload = {
          schemaVersion: "dialectica-lens/v1",
          locale: "zh-CN",
          activeCaseId: state.activeCaseId,
          cases: state.cases
        };
        var serialized = JSON.stringify(payload, null, 2);
        var ta = document.querySelector('[data-testid="studio-json-input"]');
        if (ta) ta.value = serialized;
        safeCopyText(serialized, ta);
      });
    }

    var expWiki = document.querySelector('[data-testid="export-wiki-btn"]');
    var expCanvas = document.querySelector('[data-testid="export-canvas-btn"]');
    var expCopy = document.querySelector('[data-testid="export-copy-btn"]');
    var expDl = document.querySelector('[data-testid="export-download-btn"]');
    var expClose = document.querySelector('[data-testid="export-close-btn"]');

    if (expWiki) expWiki.addEventListener("click", function () { openExportModal("wiki"); });
    if (expCanvas) expCanvas.addEventListener("click", function () { openExportModal("canvas"); });
    if (expCopy) {
      expCopy.addEventListener("click", function () {
        var ta = document.querySelector('[data-testid="export-textarea"]');
        if (ta) safeCopyText(ta.value, ta);
      });
    }
    if (expDl) {
      expDl.addEventListener("click", function () {
        var ta = document.querySelector('[data-testid="export-textarea"]');
        if (!ta) return;
        try {
          var blob = new Blob([ta.value], { type: "text/plain;charset=utf-8" });
          var url = URL.createObjectURL(blob);
          var a = document.createElement("a");
          a.href = url;
          a.download = state.exportFilename;
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
        } catch (_) {}
      });
    }
    if (expClose) expClose.addEventListener("click", closeExportModal);

    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") closeExportModal();
    });

    var themeBtn = document.querySelector('[data-testid="theme-toggle"]');
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        var next = state.theme === "dark" ? "light" : "dark";
        applyTheme(next);
        safeStorageSet("dialectica-theme", next);
      });
    }

    window.addEventListener("themechange", function (ev) {
      var next = (ev && ev.detail && ev.detail.theme) ||
        (document.documentElement.classList.contains("dark") ? "dark" : "light");
      applyTheme(next);
    });
  }

  function boot() {
    applyTheme(detectInitialTheme());
    loadInitialData();
    wireEvents();
    renderAll();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
"""


def _render_lens_html(title: str, payload: dict[str, Any]) -> str:
    payload_json = json.dumps(payload, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{SHARED_CSS}</style>
</head>
<body>
<div class="dl-app" data-theme="light">
  <header class="dl-header" role="banner">
    <div class="dl-brand">
      <h1 id="dl-active-title">Dialectica 思辨显影画布</h1>
    </div>
    <div class="dl-controls">
      <select data-testid="case-selector" aria-label="选择思辨案例"></select>
      <button type="button" data-testid="export-wiki-btn">导出 Wiki .md</button>
      <button type="button" data-testid="export-canvas-btn">导出 Canvas .canvas</button>
      <button type="button" data-testid="theme-toggle" aria-label="切换明暗主题">切换主题</button>
    </div>
  </header>

  <nav class="dl-nav" aria-label="视图切换" role="tablist">
    <button type="button" role="tab" data-testid="tab-lens" aria-selected="true">思辨显影</button>
    <button type="button" role="tab" data-testid="tab-map" aria-selected="false">张力图谱</button>
    <button type="button" role="tab" data-testid="tab-monks" aria-selected="false">双电子僧侣对撞</button>
    <button type="button" role="tab" data-testid="tab-studio" aria-selected="false">创作与导入工作台</button>
  </nav>

  <div class="dl-lens-strip" aria-label="五阶滤镜控制">
    <button type="button" data-testid="lens-toggle-1" aria-pressed="true">L1 符号解包</button>
    <button type="button" data-testid="lens-toggle-2" aria-pressed="true">L2 中介追踪</button>
    <button type="button" data-testid="lens-toggle-3" aria-pressed="true">L3 内在批判</button>
    <button type="button" data-testid="lens-toggle-4" aria-pressed="true">L4 二阶观察</button>
    <button type="button" data-testid="lens-toggle-5" aria-pressed="true">L5 问题重构</button>
    <button type="button" data-testid="lens-toggle-all">全选滤镜</button>
    <button type="button" data-testid="lens-clear-all">清空滤镜</button>
  </div>

  <main class="dl-main" role="main">
    <section id="panel-lens">
      <div class="dl-grid">
        <article class="dl-card">
          <div class="dl-passage" data-testid="source-passage"></div>
          <div id="dl-unanchored-tray"></div>
        </article>
        <aside class="dl-card" data-testid="inspector-panel">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:8px;">
            <strong>批注解剖检查器</strong>
            <div style="display:flex;gap:6px;">
              <button type="button" data-testid="inspector-prev">上一条</button>
              <button type="button" data-testid="inspector-next">下一条</button>
            </div>
          </div>
          <div id="dl-inspector-body"></div>
        </aside>
      </div>
    </section>

    <section id="panel-map" class="dl-panel-hidden">
      <div class="dl-map-toolbar">
        <button type="button" data-testid="map-zoom-in">放大</button>
        <button type="button" data-testid="map-zoom-out">缩小</button>
        <button type="button" data-testid="map-zoom-reset">重置视图</button>
      </div>
      <div class="dl-grid">
        <div class="dl-svg-wrap">
          <svg data-testid="tension-map-svg" viewBox="0 0 780 440" role="img" aria-label="张力与中介图谱"></svg>
        </div>
        <aside class="dl-card" data-testid="map-node-detail"></aside>
      </div>
    </section>

    <section id="panel-monks" class="dl-panel-hidden">
      <div class="dl-card" data-testid="electric-monks-panel"></div>
    </section>

    <section id="panel-studio" class="dl-panel-hidden">
      <div class="dl-studio-grid" data-testid="studio-panel">
        <div class="dl-card">
          <h2>快速创作新案例</h2>
          <div class="dl-field"><label>案例标题</label><input type="text" data-testid="studio-title-input" placeholder="输入标题"></div>
          <div class="dl-field"><label>待分析文本</label><textarea rows="4" data-testid="studio-text-input" placeholder="粘贴需要思辨显影的文本"></textarea></div>
          <div class="dl-field"><label>高亮引文片段</label><input type="text" data-testid="studio-quote-input" placeholder="文本中的准确短语"></div>
          <div class="dl-field">
            <label>思辨滤镜</label>
            <select data-testid="studio-lens-select">
              <option value="1">L1 符号解包</option>
              <option value="2">L2 中介追踪</option>
              <option value="3">L3 内在批判</option>
              <option value="4">L4 二阶观察</option>
              <option value="5">L5 问题重构</option>
            </select>
          </div>
          <div class="dl-field"><label>批注摘要</label><input type="text" data-testid="studio-summary-input" placeholder="输入结构解剖摘要"></div>
          <button type="button" data-testid="studio-create-btn">创建并显影案例</button>
        </div>
        <div class="dl-card">
          <h2>JSON 导入与导出 (dialectica-lens/v1)</h2>
          <div class="dl-field"><label>JSON 数据包</label><textarea rows="10" data-testid="studio-json-input" placeholder="粘贴 dialectica-lens/v1 JSON"></textarea></div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;">
            <button type="button" data-testid="studio-import-btn">导入 JSON</button>
            <button type="button" data-testid="studio-copy-json-btn">复制当前案例 JSON</button>
          </div>
          <div class="dl-error dl-panel-hidden" data-testid="studio-error" role="alert"></div>
        </div>
      </div>
    </section>
  </main>

  <div class="dl-modal-backdrop dl-panel-hidden" data-testid="export-modal" role="dialog" aria-modal="true" aria-label="导出预览窗口">
    <div class="dl-modal">
      <h2 style="margin:0 0 8px 0;">导出预览与复制</h2>
      <textarea data-testid="export-textarea" readonly></textarea>
      <div class="dl-modal-actions">
        <button type="button" data-testid="export-copy-btn">复制到剪贴板</button>
        <button type="button" data-testid="export-download-btn">下载文件</button>
        <button type="button" data-testid="export-close-btn">关闭</button>
      </div>
    </div>
  </div>
</div>

<script type="application/json" id="dialectica-data">
{payload_json}
</script>
<script>{SHARED_JS}</script>
</body>
</html>
"""


def build_positive_fixture(target_root: Path) -> Path:
    """Materialize a complete, contract-compliant Option A tree + physical mirror in target_root."""
    skill_dir = target_root / "dialectica"
    (skill_dir / "agents").mkdir(parents=True, exist_ok=True)
    (skill_dir / "references" / "instruments").mkdir(parents=True, exist_ok=True)
    (skill_dir / "templates").mkdir(parents=True, exist_ok=True)
    (skill_dir / "demo").mkdir(parents=True, exist_ok=True)

    (skill_dir / "SKILL.md").write_text(SYNTHETIC_SKILL_MD, encoding="utf-8")
    (skill_dir / "README.md").write_text(SYNTHETIC_README_MD, encoding="utf-8")
    (skill_dir / "agents" / "openai.yaml").write_text(SYNTHETIC_OPENAI_YAML, encoding="utf-8")

    for fname, content in INSTRUMENT_TEMPLATES.items():
        (skill_dir / "references" / "instruments" / fname).write_text(content, encoding="utf-8")

    (skill_dir / "references" / "sparring-protocol.md").write_text(
        SYNTHETIC_SPARRING_PROTOCOL_MD, encoding="utf-8"
    )
    (skill_dir / "references" / "sourcing-protocol.md").write_text(
        SYNTHETIC_SOURCING_PROTOCOL_MD, encoding="utf-8"
    )
    (skill_dir / "references" / "wiki-schema.md").write_text(
        SYNTHETIC_WIKI_SCHEMA_MD, encoding="utf-8"
    )
    (skill_dir / "demo" / "sample-dialectica.canvas").write_text(
        json.dumps(SYNTHETIC_SAMPLE_CANVAS, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    tmpl_html = _render_lens_html("Dialectica — 思辨显影画布模板", _build_template_payload())
    demo_html = _render_lens_html("Dialectica — 思辨显影画布三案例 Demo", _build_demo_payload())
    (skill_dir / "templates" / "dialectical-lens.html").write_text(tmpl_html, encoding="utf-8")
    (skill_dir / "demo" / "dialectical-lens-demo.html").write_text(demo_html, encoding="utf-8")

    # Physical copy mirror (NO symlinks!)
    mirror_dir = target_root / ".agents" / "skills" / "dialectica"
    if mirror_dir.exists() or os.path.islink(mirror_dir):
        if os.path.islink(mirror_dir):
            mirror_dir.unlink()
        else:
            shutil.rmtree(mirror_dir)
    mirror_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(skill_dir, mirror_dir)
    return target_root


# ---------------------------------------------------------------------------
# 7. 29 Surgical Single-Defect Negative Mutants (M01 - M29)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MutantSpec:
    mutant_id: str
    features: str
    description: str
    target_tier: str
    target_pattern: str
    expected_test_regex: str
    mirror_sync: bool
    mutate: Callable[[Path], None]


def _sync_mirror(root: Path) -> None:
    can = root / "dialectica"
    mir = root / ".agents" / "skills" / "dialectica"
    if os.path.islink(mir):
        mir.unlink()
    elif mir.exists():
        shutil.rmtree(mir)
    shutil.copytree(can, mir)


def _m01_pad_skill_150_lines(root: Path) -> None:
    p = root / "dialectica" / "SKILL.md"
    lines = p.read_text(encoding="utf-8").splitlines()
    while len(lines) < 150:
        lines.append(f"<!-- pad {len(lines) + 1} -->")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _m02_prepend_bom_skill(root: Path) -> None:
    p = root / "dialectica" / "SKILL.md"
    p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes())


def _m03_add_compatibility_key(root: Path) -> None:
    p = root / "dialectica" / "SKILL.md"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace("license: MIT\n", 'license: MIT\ncompatibility: "Antigravity and Codex"\n', 1)
    p.write_text(txt, encoding="utf-8")


def _m04_inject_angle_brackets_desc(root: Path) -> None:
    p = root / "dialectica" / "SKILL.md"
    txt = p.read_text(encoding="utf-8")
    assert "拒绝打分判输赢。" in txt, "Expected marker missing in SKILL.md description"
    txt = txt.replace("拒绝打分判输赢。", "拒绝打分判输赢 <150>。", 1)
    p.write_text(txt, encoding="utf-8")


def _m05_flow_yaml_metadata(root: Path) -> None:
    p = root / "dialectica" / "SKILL.md"
    txt = p.read_text(encoding="utf-8")
    txt = re.sub(
        r"metadata:\n(?:  .*\n)+",
        'metadata: {author: "dialectica", version: "1.0"}\n',
        txt,
        count=1,
    )
    p.write_text(txt, encoding="utf-8")


def _m06_duplicate_name_key(root: Path) -> None:
    p = root / "dialectica" / "SKILL.md"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace("name: dialectica\n", "name: dialectica\nname: dialectica\n", 1)
    p.write_text(txt, encoding="utf-8")


def _m07_inject_scoreboard_verdict(root: Path) -> None:
    p = root / "dialectica" / "SKILL.md"
    txt = p.read_text(encoding="utf-8")
    txt += "\n## 评分环节\n每轮结束输出：本轮得分 88/100，正方胜出。\n"
    p.write_text(txt, encoding="utf-8")


def _m08_delete_link_04_from_skill(root: Path) -> None:
    p = root / "dialectica" / "SKILL.md"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace("references/instruments/04-second-order.md", ".agents/skills/dialectica/references/instruments/04-second-order.md")
    p.write_text(txt, encoding="utf-8")


def _m09_corrupt_openai_yaml(root: Path) -> None:
    p = root / "dialectica" / "agents" / "openai.yaml"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace('brand_color: "#B5432A"', 'brand_color: "#B54"')
    p.write_text(txt, encoding="utf-8")


def _m10_delete_h2_3_from_i03(root: Path) -> None:
    p = root / "dialectica" / "references" / "instruments" / "03-immanent-break.md"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace("## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)", "## 3. Removed")
    p.write_text(txt, encoding="utf-8")


def _m11_delete_single_context_fallback_i06(root: Path) -> None:
    p = root / "dialectica" / "references" / "instruments" / "06-electric-monks.md"
    txt = p.read_text(encoding="utf-8")
    txt = re.sub(r"单上下文盲协议|Single-?Context\s+Blind-?Protocol|认知隔离|Quarantine", "REMOVED", txt, flags=re.I)
    p.write_text(txt, encoding="utf-8")


def _m12_remove_preprint_and_arxiv_rate_limit(root: Path) -> None:
    p = root / "dialectica" / "references" / "sourcing-protocol.md"
    txt = p.read_text(encoding="utf-8")
    txt = re.sub(r"非同行评审|未经同行评审|unrefereed|预印本|preprint|3\s*(?:秒|s\b|sec)", "REMOVED", txt, flags=re.I)
    p.write_text(txt, encoding="utf-8")


def _m13_inject_numeric_tag_wiki(root: Path) -> None:
    p = root / "dialectica" / "references" / "wiki-schema.md"
    txt = p.read_text(encoding="utf-8")
    txt += "\n补充归档标签示例：#2026\n"
    p.write_text(txt, encoding="utf-8")


def _m14_inject_unescaped_table_pipe_wiki(root: Path) -> None:
    p = root / "dialectica" / "references" / "wiki-schema.md"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace("[[signifier-slippage\\|能指滑移]]", "[[signifier-slippage|能指滑移]]")
    p.write_text(txt, encoding="utf-8")


def _m15_float_coord_canvas(root: Path) -> None:
    p = root / "dialectica" / "demo" / "sample-dialectica.canvas"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["nodes"][2]["x"] = 40.5
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _m16_int_color_canvas(root: Path) -> None:
    p = root / "dialectica" / "demo" / "sample-dialectica.canvas"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["nodes"][3]["color"] = 3
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _m17_group_after_child_canvas(root: Path) -> None:
    p = root / "dialectica" / "demo" / "sample-dialectica.canvas"
    data = json.loads(p.read_text(encoding="utf-8"))
    g = data["nodes"].pop(0)
    data["nodes"].append(g)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _m18_literal_backslash_n_canvas(root: Path) -> None:
    p = root / "dialectica" / "demo" / "sample-dialectica.canvas"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["nodes"][2]["text"] = "含字面双反斜杠\\n换行的中文思辨卡片内容用于触发检测。"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _m19_dangling_edge_canvas(root: Path) -> None:
    p = root / "dialectica" / "demo" / "sample-dialectica.canvas"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["edges"][0]["toNode"] = "deadbeef00000000"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _m20_overlapping_siblings_canvas(root: Path) -> None:
    p = root / "dialectica" / "demo" / "sample-dialectica.canvas"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["nodes"][3]["x"] = data["nodes"][2]["x"] + 100
    data["nodes"][3]["y"] = data["nodes"][2]["y"]
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _m21_inject_cdn_script_template(root: Path) -> None:
    p = root / "dialectica" / "templates" / "dialectical-lens.html"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace("</head>", '<script src="https://cdn.example.invalid/bad.js"></script>\n</head>', 1)
    p.write_text(txt, encoding="utf-8")


def _m22_js_syntax_error_template(root: Path) -> None:
    p = root / "dialectica" / "templates" / "dialectical-lens.html"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace('"use strict";', '"use strict"; const broken = {;', 1)
    p.write_text(txt, encoding="utf-8")


def _m23_diverge_template_vs_demo_engine(root: Path) -> None:
    p = root / "dialectica" / "demo" / "dialectical-lens-demo.html"
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace('"use strict";', '"use strict"; /* diverged engine comment */', 1)
    p.write_text(txt, encoding="utf-8")


def _m24_unsafe_innerhtml_xss_demo(root: Path) -> None:
    for rel in ("templates/dialectical-lens.html", "demo/dialectical-lens-demo.html"):
        p = root / "dialectica" / rel
        txt = p.read_text(encoding="utf-8")
        txt = txt.replace("node.textContent = String(text);", "node.innerHTML = String(text);", 1)
        p.write_text(txt, encoding="utf-8")


def _m25_malformed_json_wipes_state_demo(root: Path) -> None:
    for rel in ("templates/dialectical-lens.html", "demo/dialectical-lens-demo.html"):
        p = root / "dialectica" / rel
        txt = p.read_text(encoding="utf-8")
        txt = txt.replace(
            'setStudioError("JSON 语法错误：" + err.message);',
            'state.cases = []; renderAll(); setStudioError("JSON 语法错误：" + err.message);',
            1,
        )
        p.write_text(txt, encoding="utf-8")


def _m26_break_canvas_exporter_int_color(root: Path) -> None:
    for rel in ("templates/dialectical-lens.html", "demo/dialectical-lens-demo.html"):
        p = root / "dialectica" / rel
        txt = p.read_text(encoding="utf-8")
        txt = txt.replace('color: "5",', "color: 5,", 1)
        p.write_text(txt, encoding="utf-8")


def _m27_mobile_overflow_min_width(root: Path) -> None:
    for rel in ("templates/dialectical-lens.html", "demo/dialectical-lens-demo.html"):
        p = root / "dialectica" / rel
        txt = p.read_text(encoding="utf-8")
        txt = txt.replace("body { margin: 0; padding: 0; overflow-x: hidden; }", "body { margin: 0; padding: 0; min-width: 900px; }", 1)
        p.write_text(txt, encoding="utf-8")


def _m28_symlink_mirror(root: Path) -> None:
    can = root / "dialectica"
    mir = root / ".agents" / "skills" / "dialectica"
    shutil.rmtree(mir)
    os.symlink(can, mir)


def _m29_one_byte_mirror_drift(root: Path) -> None:
    p = root / ".agents" / "skills" / "dialectica" / "SKILL.md"
    p.write_bytes(p.read_bytes() + b" ")


MUTANT_BATTERY: tuple[MutantSpec, ...] = (
    MutantSpec("M01", "F01", "Pad SKILL.md to 150 lines", "1", "test_f01_", r"test_f01_line_budget_strictly_under_150", True, _m01_pad_skill_150_lines),
    MutantSpec("M02", "F01", "Prepend UTF-8 BOM to SKILL.md", "1", "test_f01_", r"test_f01_skill_md_exact_uppercase_path_and_utf8", True, _m02_prepend_bom_skill),
    MutantSpec("M03", "F01", "Add forbidden compatibility key to SKILL.md", "1", "test_f01_", r"test_f01_frontmatter_allowed_keys_and_block_metadata", True, _m03_add_compatibility_key),
    MutantSpec("M04", "F01", "Inject <150> angle brackets in SKILL.md description", "2", "test_f01_", r"test_f01_boundary_angle_brackets_in_description_rejected", True, _m04_inject_angle_brackets_desc),
    MutantSpec("M05", "F01", "Replace block metadata with flow YAML in SKILL.md", "2", "test_f01_", r"test_f01_boundary_flow_yaml_and_unquoted_colon_space_rejected", True, _m05_flow_yaml_metadata),
    MutantSpec("M06", "F01", "Duplicate name key in SKILL.md frontmatter", "2", "test_f01_", r"test_f01_boundary_duplicate_yaml_key_rejected", True, _m06_duplicate_name_key),
    MutantSpec("M07", "F02,F04", "Inject numeric scoreboard & winner into SKILL.md", "2", "test_f02_", r"test_f02_boundary_no_positive_scoring_rubric_leak", True, _m07_inject_scoreboard_verdict),
    MutantSpec("M08", "F03,F05", "Prefix link 04 with .agents/skills/dialectica/ in SKILL.md", "1", "test_f05_", r"test_f05_all_local_links_strictly_relative_to_skill_root", True, _m08_delete_link_04_from_skill),
    MutantSpec("M09", "F06", "Corrupt agents/openai.yaml brand_color to 3-char hex", "1", "test_f06_", r"test_f06_openai_yaml_interface_identity_brand_and_prompt", True, _m09_corrupt_openai_yaml),
    MutantSpec("M10", "F09", "Break exact ## 3 heading in 03-immanent-break.md", "1", "test_f09_", r"test_f09_metadata_and_eight_section_anatomy", True, _m10_delete_h2_3_from_i03),
    MutantSpec("M11", "F12", "Remove Single-Context Blind-Protocol Fallback in 06-electric-monks.md", "1", "test_f12_", r"test_f12_three_tier_graceful_degradation_ladder", True, _m11_delete_single_context_fallback_i06),
    MutantSpec("M12", "F14", "Remove PhilArchive preprint caveat & arXiv 3s limit", "1", "test_f14_", r"test_f14_philpapers_403_and_philarchive_preprint_caveats", True, _m12_remove_preprint_and_arxiv_rate_limit),
    MutantSpec("M13", "F15", "Inject numeric #2026 tag into wiki-schema.md", "2", "test_f15_", r"test_f15_boundary_numeric_tags_validator", True, _m13_inject_numeric_tag_wiki),
    MutantSpec("M14", "F15", "Inject unescaped table wikilink pipe into wiki-schema.md", "2", "test_f15_", r"test_f15_boundary_obsidian_table_pipe_escaping_validator", True, _m14_inject_unescaped_table_pipe_wiki),
    MutantSpec("M15", "F16", "Mutate sample-dialectica.canvas x coordinate to float", "1", "test_f16_", r"test_f16_sample_canvas_passes_strict_spec_1_0_validator", True, _m15_float_coord_canvas),
    MutantSpec("M16", "F16", "Mutate sample-dialectica.canvas color to integer 3", "2", "test_f16_", r"test_f16_boundary_integer_color_and_bad_hex_rejected", True, _m16_int_color_canvas),
    MutantSpec("M17", "F16", "Move group after children in sample-dialectica.canvas", "2", "test_f16_", r"test_f16_boundary_group_after_child_z_index_rejected", True, _m17_group_after_child_canvas),
    MutantSpec("M18", "F16", "Inject literal \\n in sample-dialectica.canvas text", "2", "test_f16_", r"test_f16_boundary_literal_double_escaped_newline_rejected", True, _m18_literal_backslash_n_canvas),
    MutantSpec("M19", "F16", "Point edge toNode to nonexistent ID in sample-dialectica.canvas", "1", "test_f16_", r"test_f16_sample_canvas_zero_dangling_edges_and_strict_keys", True, _m19_dangling_edge_canvas),
    MutantSpec("M20", "F16", "Overlap two sibling nodes in sample-dialectica.canvas", "2", "test_f16_", r"test_f16_boundary_cjk_width_419_vs_420_and_overlap_39px_vs_40px", True, _m20_overlapping_siblings_canvas),
    MutantSpec("M21", "F17", "Inject external CDN <script src=...> into template HTML", "1", "test_f17_", r"test_f17_t1_zero_external_cdn_static", True, _m21_inject_cdn_script_template),
    MutantSpec("M22", "F17", "Inject JS syntax error into template HTML inline <script>", "1", "test_f17_", r"test_f17_t1_inline_js_node_check", True, _m22_js_syntax_error_template),
    MutantSpec("M23", "F17,F18", "Diverge Demo JS engine from Template JS engine", "3", "test_t3_h01", r"test_t3_h01_template_demo_exact_css_js_engine_parity", True, _m23_diverge_template_vs_demo_engine),
    MutantSpec("M24", "F19,F22", "Replace textContent with unsafe innerHTML (XSS)", "2", "test_f19_t2_xss", r"test_f19_t2_xss_payload_neutralized_in_passage_and_annotations", True, _m24_unsafe_innerhtml_xss_demo),
    MutantSpec("M25", "F22", "Break Studio malformed JSON importer to wipe cases[]", "1", "test_f22_t1_malformed", r"test_f22_t1_malformed_json_inline_error_preserves_state", True, _m25_malformed_json_wipes_state_demo),
    MutantSpec("M26", "F23", "Emit integer color 5 in live HTML .canvas exporter", "1", "test_f23_t1_exported_canvas", r"test_f23_t1_exported_canvas_passes_strict_json_canvas_1_0", True, _m26_break_canvas_exporter_int_color),
    MutantSpec("M27", "F24", "Inject body min-width: 900px causing mobile 360px overflow", "1", "test_f24_t1_zero_horizontal", r"test_f24_t1_zero_horizontal_overflow_desktop_and_mobile", True, _m27_mobile_overflow_min_width),
    MutantSpec("M28", "F25", "Replace physical mirror dir with symlink", "1", "test_f25_", r"test_f25_mirror_exists_as_physical_directory", False, _m28_symlink_mirror),
    MutantSpec("M29", "F25", "Append 1 trailing byte drift to mirrored SKILL.md", "1", "test_f25_", r"test_f25_sha256_byte_identical_parity_all_files", False, _m29_one_byte_mirror_drift),
)


def apply_mutant(root: Path, spec: MutantSpec) -> None:
    """Apply a single surgical defect, mirroring into .agents/skills/dialectica when spec.mirror_sync is True."""
    spec.mutate(root)
    if spec.mirror_sync:
        _sync_mirror(root)
