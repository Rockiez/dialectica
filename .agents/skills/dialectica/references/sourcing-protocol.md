---
protocol_id: sourcing-protocol
layer: open-intellectual-resource
version: "1.0"
parent_skill: "../SKILL.md"
paired_schema: "wiki-schema.md"
lens_schema: "dialectica-lens/v1"
load_condition: "Load when citing theories/papers, verifying quotes/DOIs, testing whether a resource passes the 3 Admission Gates, or degrading gracefully offline."
---

# Dialectica 开放思想资源库与一手保真协议 (Open Intellectual Resource Sourcing Protocol)

> 本协议是 Dialectica 外挂层（**无限、动态开放思想资源库**）的操作宪章，由主入口 [`SKILL.md`](../SKILL.md) 按需渐进式加载，并与六张思辨仪器卡（[`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md) 至 [`06-electric-monks.md`](instruments/06-electric-monks.md)）、持久化知识库规范 [`wiki-schema.md`](wiki-schema.md) 及交互显影模板 [`dialectical-lens.html`](../templates/dialectical-lens.html) 协同工作。

---

## 1. 核心架构：封闭内核 × 开放无界资源域 (Core Architecture & Anti-Whitelist Invariant)

Dialectica 严格执行「两层解耦」架构：

1. **稳定内核层（Structured & Strictly Non-Premodern）**：由 [`SKILL.md`](../SKILL.md) 的**反前现代六条红线（RL-1..RL-6）**与六张思辨仪器卡构成，规定「如何分析、如何发问、禁止何种独断与折中」。
2. **开放外挂层（Unbounded & Dynamically Open）**：由本协议规约，对思想资源**不设名单上限、不设学科围栏、不设时代封禁**——任何学科、学派、时期、语言或实证领域的理论、论文、判例、工程规范或艺术文本，只要实时通过第 3 节的三道二元准入门禁，均可接入思辨分析。

### 1.1 反白名单三条铁律 (Three Anti-Whitelist Invariants)

1. **在表不免检（No Membership Immunity）**：出现在第 2 节罗盘簇中的任何哲学家、经典学派或权威期刊论文，均不享有自动准入特权。把黑格尔、拉康、福柯或顶刊实证研究当作独断权威或装饰性行话来使用，立刻触发门禁拒绝（`FAIL`）。
2. **缺表不拒斥（No Omission Penalty）**：未出现在第 2 节罗盘簇中的任何资源，不存在任何排斥推定。2026 年最新预印本、宪法判例、分布式系统论文、人类学民族志、非西方思想或文学隐喻，与经典哲学文本处于完全平等的候选地位。
3. **方法优先于书单（Method-Over-Canon Primacy）**：Dialectica 的哲学厚度来自**非前现代结构化解剖操作**（`instruments/01..06-*.md` + `RL-1..RL-6`），绝非依赖背诵固定思想家书单。

---

## 2. 跨学科思想罗盘簇 (Non-Exhaustive Cross-Disciplinary Compass Clusters)

> **非穷尽声明（Non-Exhaustive Disclaimer）**：以下 8 组跨学科簇（`C1`–`C8`）加上通配接入轨（`C∞`）**仅为启发式检索起点（Compass Starters），绝非封闭白名单（NOT a closed whitelist）**。任何未列明学科的理论、实证研究、制度文献或创作文本，只要通过第 3 节三道二元准入门禁，均可按 2.2 节四步法实时检索并接入。

### 2.1 八大跨学科罗盘簇与通配接入轨 (Compass Clusters C1–C8 & C∞)

| 簇号 | 跨学科思想簇 (ZH / EN) | 启发式锚点示例（非穷尽） | 主要协同仪器 | 已核验检索起点（切勿臆测路径） |
|---|---|---|---|---|
| **C1** | **辩证法与批判理论**<br>Dialectics & Critical Theory | Hegel (*bestimmte Negation* 限定否定)、Marx (现实抽象/商品拜物教)、Adorno (非同一性/*Negative Dialectics*)、Horkheimer、Walter Benjamin、Rahel Jaeggi (生活形式的内在批判)、Nancy Fraser (边界斗争) | [`03-immanent-break.md`](instruments/03-immanent-break.md)、[`02-mediation-trace.md`](instruments/02-mediation-trace.md) | SEP `hegel-dialectics`、`adorno`、`critical-theory`、`marx`；IEP `critical-theory-frankfurt-school` |
| **C2** | **语言哲学、符号学与解构**<br>Language, Semiotics & Deconstruction | Saussure (差异符号)、Peirce (三元符号过程)、Wittgenstein (语言游戏/用法)、Austin (以言行事与适切条件)、Searle (建构性规则)、Barthes (二阶神话)、Derrida (*différance*/替补/颠倒与位移)、Laclau & Mouffe (浮动/空能指)、Brandom (推论主义)、Kristeva | [`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md)、[`03-immanent-break.md`](instruments/03-immanent-break.md) | SEP `pragmatics`、`speech-acts`、`derrida`、`wittgenstein`、`peirce-semiotics`；IEP `jacques-derrida` |
| **C3** | **精神分析与主体性理论**<br>Psychoanalysis & Subjectivity | Freud (症状/*Verleugnung*)、Lacan (四话语拓扑 S₁, S₂, a, S̸；陈述/陈述行为分裂)、Benveniste (陈述位置)、Octave Mannoni (*"Je sais bien, mais quand même..."* 恋物式否认)、Althusser (询唤)、Žižek (意识形态幻象)、Laplanche、Winnicott | [`04-second-order.md`](instruments/04-second-order.md)、[`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md) | SEP `lacan`；检索 `site:iep.utm.edu`、`site:plato.stanford.edu` |
| **C4** | **系统论、控制论与技术/媒介哲学**<br>Systems, Cybernetics & Technics | W. Ross Ashby (必备多样性定律)、Gregory Bateson (双重束缚/分裂生成)、Heinz von Foerster (二阶控制论)、George Spencer-Brown (*Laws of Form* 区分与无标记态)、Niklas Luhmann (自创生与二阶观察盲区)、Gilbert Simondon (技术环境与共个体化)、Bernard Stiegler (第三持存/药 *pharmakon*)、Kittler、McLuhan、Yuk Hui (宇宙技术与递归性)、Donella Meadows (反馈回路与杠杆点) | [`02-mediation-trace.md`](instruments/02-mediation-trace.md)、[`03-immanent-break.md`](instruments/03-immanent-break.md)、[`04-second-order.md`](instruments/04-second-order.md) | SEP `technology`；CrossRef / OpenAlex（如 Yuk Hui DOI `10.5040/9798881812522`） |
| **C5** | **谱系学、STS 与历史认识论**<br>Genealogy, STS & Historical Epistemology | Michel Foucault (考古学/谱系学/装置 *dispositif*/问题化)、Georges Canguilhem (正常与病理)、Gaston Bachelard (认识论障碍)、Bruno Latour (转译中介者 vs 透明传导者)、Donna Haraway (情境化知识与反「上帝视角」)、Ian Hacking (历史本体论与循环效应)、Lorraine Daston (机械客观性)、Sheila Jasanoff (共同生产与社会技术想象) | [`02-mediation-trace.md`](instruments/02-mediation-trace.md)、[`04-second-order.md`](instruments/04-second-order.md)、[`05-reframe-engine.md`](instruments/05-reframe-engine.md) | SEP `foucault`、`social-construction-naturalistic`；IEP `foucault`；CrossRef DOI `10.2307/3178066` |
| **C6** | **分析哲学概念工程与社会认识论**<br>Analytic Conceptual Engineering & Social Epistemology | Rudolf Carnap (阐释 *explication*)、W. V. O. Quine (信念之网)、John Dewey (探究与问题情境)、Sally Haslanger (改善性分析)、Herman Cappelen (概念工程)、Miranda Fricker (证言与诠释认识不公)、Elizabeth Anderson (关系平等)、C. Thi Nguyen (价值捕获/回声室) | [`05-reframe-engine.md`](instruments/05-reframe-engine.md)、[`04-second-order.md`](instruments/04-second-order.md) | SEP `feminist-social-epistemology`、`epistemology-social`、`pragmatism`；IEP `epistemic-injustice`；CrossRef / OpenAlex（Fricker `10.1093/acprof:oso/9780198237907.001.0001`、Haslanger `10.1093/acprof:oso/9780199892631.001.0001`、Cappelen `10.1093/oso/9780198814719.001.0001`）；PhilArchive / OpenAlex `"conceptual engineering"` |
| **C7** | **政治经济学、法哲学与制度理论**<br>Political Economy, Law & Institutional Theory | Karl Polanyi (双向运动与虚拟商品)、Elinor Ostrom (多中心公地治理)、Albert O. Hirschman (退出/呼吁/忠诚)、Katharina Pistor (资本的法典)、Robert Cover (*Nomos* 与叙事)、Amartya Sen (可行能力与比较正义)、Charles Goodhart (指标博弈) | [`02-mediation-trace.md`](instruments/02-mediation-trace.md)、[`03-immanent-break.md`](instruments/03-immanent-break.md)、[`05-reframe-engine.md`](instruments/05-reframe-engine.md) | CrossRef / OpenAlex（按作者与机制关键词检索） |
| **C8** | **认知科学、AI/复杂性与比较/非西方思想**<br>Cognitive Science, AI/Complexity & Comparative/Non-Western Thought | 具身生成认知 (Varela/Thompson/Rosch)、预测加工、多智能体认识论与 AI 安全（`arXiv:1805.00899` *AI safety via debate*，未经同行评审预印本；`arXiv:2305.19118` *Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate*，EMNLP 2024 已发表；`arXiv:2509.23055` *Peacemaker or Troublemaker: How Sycophancy Shapes Multi-Agent Debate*，未经同行评审预印本）、龙树/中观（缘起性空反自性——须经门禁一）、庄子（视角转换——须经门禁一）、京都学派（须经门禁一）、后殖民批判 (Spivak/Mbembe) | [`06-electric-monks.md`](instruments/06-electric-monks.md)、[`04-second-order.md`](instruments/04-second-order.md)、[`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md)、[`05-reframe-engine.md`](instruments/05-reframe-engine.md) | SEP `artificial-intelligence`、`ethics-ai`、`nagarjuna`、`zhuangzi`、`kyoto-school`；IEP `artificial-intelligence`；arXiv (`cs.AI`, `cs.CL`, `cs.CY`, `cs.MA`) |
| **C∞** | **未列明学科与跨界前沿动态接入**<br>Unlisted Disciplines & Frontier Intake | *完全开放通配域*：生态学（营养级联）、分布式系统（CAP/拜占庭容错）、宪法判例、流行病学、建筑媒介、人类学民族志、文学与电影（如 Douglas Adams 的「电子僧侣」隐喻）、实证统计报告 | 任一具备真实结构杠杆的仪器（`01`–`06`） | 见 2.2 节四步接入法 + Tier 2–4 检索 |

### 2.2 未列明学科动态接入四步法 (4-Step Unlisted Intake Procedure)

当对话结构需要 `C1`–`C8` 之外的学科机制时，按以下四步接入：

1. **界定结构缺口（Diagnose Structural Gap）**：明确当前讨论缺的是哪一种具体机制（例如「需要一个解释审计指标如何反向重塑被测者行为的实证机制」），而不是「想找一句高深名言」。
2. **跨学科机制检索（Search by Mechanism）**：用机制关键词（而非哲人姓名）检索第 4 节 Tier 2（CrossRef/OpenAlex）、Tier 3（arXiv/PhilArchive）或领域权威数据库。
3. **串行通过三道门禁（Conjunctive Gates 1 → 2 → 3）**：剔除科学本质主义决定论（门禁一），执行删除测试并绑定具体仪器动作（门禁二），化用为平实锐利语言并标注准确认识论标签（门禁三；跨领域同构隐喻标 `[WORKING-ANALOGY]` 并指明边界）。
4. **原生学科归档（File Under Native Discipline）**：写入 `wiki/sources/` 或 `dialectica-lens/v1` 的 `annotations[].sources[]` 时，保留其真实所属领域标签，无需强行塞入 `C1`–`C8`。

---

## 3. 三道二元准入门禁 (The Three Binary Admission Gates)

任何候选理论、实证论文、古典文献或跨学科机制，采用**全通制二元裁决流（Conjunctive Binary Gate）**：

```text
ADMIT  <==>  Gate 1 (PASS)  AND  Gate 2 (PASS)  AND  Gate 3 (PASS)
```

> **反打分铁律（遵守 RL-2）**：严禁对候选思想资源进行加权量化评级（例如「权威度 8/10」或「理论强度排名」）。每道门禁只输出严格二元结论 **`PASS`** 或 **`FAIL`**，并配套确定性处置路径：**`REJECT`（剔除）**、**`REFRAME`（改写视角重检）** 或 **`REWRITE / DOWNGRADE`（化用重写或降级标签）**。

---

### 3.1 门禁一：非前现代门禁 (Gate 1: Non-Premodern Gate)

#### 二元通过条件（必须同时满足 `G1-1` 至 `G1-4`）

- **`G1-1` 反本质与反目的论（RL-1）**：不将任何概念、人性、社会秩序、文化传统或技术形态视为超历史不变的「天然本质」或必然「终极目的（*telos*）」。
- **`G1-2` 反独断终审（RL-2, RL-5）**：不将该资源当作无需检视自身前提、盲区与历史条件的神圣圣典或科学主义终审判决。
- **`G1-3` 关系化与条件化操作**：必须以关系性、差异性、历史谱系性、语用施为性或系统反身性方式运作（揭示区分、中介、内在矛盾或陈述位置）。
- **`G1-4` 前现代与古典文本特则（Historical Text Rule）**：**绝不按年代一刀切封杀前现代或古典文本**（如亚里士多德、柏拉图、阿奎那、孔子、孟子、龙树、庄子、伊本·赫勒敦等）。古典或前现代文本**当且仅当**通过以下四种非前现代阅读模式之一调动时，判定为 **`PASS`**：
  1. **谱系式（Genealogical）**：追踪当代「常识」背后的历史沉积与语义转折。
  2. **对照式（Contrastive）**：借异质概念秩序使当代框架去自然化——同时**显式标出该古典文本自身的时代排斥与目的论前提**。
  3. **症状式（Symptomatic）**：解剖该文本内部的排除项、沉默者与阿波利亚，揭示区分如何制造边缘。
  4. **显式反本质关系化操作（Explicitly Non-Essentialist Relational Move）**：抽取文本内部真正的反本质操作（如龙树对「自性 *svabhāva*」的缘起解构、庄子的视角转换），严格作为**分析工具**而非神圣教条使用。

#### 门禁一正反案例 (Worked PASS & FAIL Examples)

- **PASS 1.1（对照式 + 反身自警 · 亚里士多德 *Phronesis*）**：在讨论 AI 司法量刑辅助时，援引亚里士多德的「实践智慧（*phronesis*）」作为**历史对照**，暴露当代算法如何用统计合规替代情境化裁量——同时明确指出亚里士多德城邦伦理本身建立在排斥女性与奴隶的目的论等级之上，绝非可直接复辟的黄金标准。*(满足 `G1-1`–`G1-4` → **PASS**)*
- **PASS 1.2（显式反本质关系化 · 龙树 / 庄子）**：在剖析推荐算法所谓「用户真实偏好」时，调动龙树「缘起性空（*pratītyasamutpāda*）」的反自性操作或庄子《齐物论》的是非视角依存，说明「独立偏好」并非脱离界面反馈循环而自存的实体，而非把佛经或道家典籍当作终极真理。*(满足 `G1-1`–`G1-4` → **PASS**)*
- **FAIL 1.1（独断目的论 · 阿奎那 / 儒家名分）**：援引阿奎那自然法或「君君臣臣」宣称：「人类具有先验不变的自然目的与固定名分秩序，因此 AI 参与知识生产本质上违背天理与人性。」*(违反 `G1-1`, `G1-2`, `G1-4`, `RL-1`, `RL-2` → **FAIL**；处置：**REJECT** 或按对照式/谱系式 **REFRAME** 后重检)*
- **FAIL 1.2（现代科学外衣包裹的本质主义）**：援引当代演化心理学或神经科学论文断言：「脑科学已经终极证明人类基因天生自私，所以任何公共治理与制度设计讨论都注定徒劳。」*(违反 `G1-1`, `G1-2`, `RL-1`, `RL-2` → **FAIL**；处置：**REJECT** 决定论结论，改为追问该实验代理指标与制度中介条件)*

---

### 3.2 门禁二：结构杠杆门禁 (Gate 2: Structural Leverage Gate)

#### 二元通过条件（必须同时满足 `G2-1` 至 `G2-3`）

- **`G2-1` 精确绑定仪器动作（Instrument Leverage Mapping）**：必须直接执行或显著锐化至少一项具体仪器操作：
  - [`01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md)：浮动能指/空能指、能指滑动、二阶自然化神话、施为力与适切条件、预设、替补。
  - [`02-mediation-trace.md`](instruments/02-mediation-trace.md)：可能性条件、装置（*dispositif*）分层、技术环境/第三持存、中介转译、反事实历史扰动。
  - [`03-immanent-break.md`](instruments/03-immanent-break.md)：限定否定、二元颠倒与位移、正反馈回路/双重束缚/必备多样性赤字。
  - [`04-second-order.md`](instruments/04-second-order.md)：操作区分与盲区、陈述/陈述行为分裂、四话语拓扑、恋物式否认、边缘症状与认识不公。
  - [`05-reframe-engine.md`](instruments/05-reframe-engine.md)：问题化、改善性概念拆分与工程、分析单位尺度迁移、循环效应压力测试。
  - [`06-electric-monks.md`](instruments/06-electric-monks.md)：为隔离双电子僧侣提供公理自洽、且明确自承代价与压力边界的强范式引擎。
- **`G2-2` 非冗余解析增量**：必须打开常识尚未说清的结构机制、隐性耦合或概念裂隙，而非给显而易见的感想贴高级标签。
- **`G2-3` 删除测试（The Deletion Test）**：把草稿中的**思想家姓名、著作名、学术专名全部删去**。若剩余平实中文句子依然构成一道锋利、自洽、能改变讨论走向的结构切口，判定 **`PASS`**；若删去专名后瞬间塌缩为空洞陈词或逻辑断裂，判定 **`FAIL`**。

#### 门禁二正反案例 (Worked PASS & FAIL Examples)

- **PASS 2.1（Octave Mannoni → `04-second-order.md`）**：用户困惑「为什么我明明看穿推荐算法在操纵我，还是停不下来刷手机？」引入 Mannoni 的恋物式否认机制（*"Je sais bien, mais quand même..."*）揭示主体把「清醒」留给口头意识、把「服从」外包给拇指滑动仪式。
  - *删除测试*：删去 Mannoni 与「恋物式否认」后仍成立——「你发现没有：『看穿算法』并没有瓦解沉迷，反而提供了一张心理免罪符——清醒被留在嘴上，顺从则交给了拇指的滑动惯性。」*(切口锋利自足 → **PASS**)*
- **PASS 2.2（W. Ross Ashby → `03-immanent-break.md`）**：引入 Ashby 必备多样性定律，从系统内部论证为何静态二元审核规则在面对高维反讽语境时必然失控——将归因从「审核员水平差」（违反 `RL-4`）转向结构性多样性赤字。
  - *删除测试*：删去 Ashby 与定律名后仍成立——「当规则库只有『违规/正常』两种状态，而语言反讽有上百种变体时，系统本身的信息带宽就不够吸收语境复杂度，换谁来审都会误杀。」*(切口自足 → **PASS**)*
- **FAIL 2.1（装饰性掉书袋 · 鲍德里亚）**：写道「正如鲍德里亚指出的，这个推荐流让我们彻底堕入了拟像与超真实。」未拆解任何能指滑动、中介转译或反馈机制。
  - *删除测试*：删去鲍德里亚与「拟像/超真实」后只剩「这个推荐流让人觉得不太真实」——塌缩为空洞感叹！*(违反 `G2-2`, `G2-3`, `RL-5` → **FAIL**；处置：**REJECT**)*
- **FAIL 2.2（庸俗折中式借名 · 黑格尔）**：写道「黑格尔辩证法告诉我们事物都有正反两面，所以人工智能既有利也有弊，我们要一分为二地平衡看待。」把限定否定歪曲为各打五十大板。*(违反 `G2-1`, `G2-2`, `G2-3`, `RL-6` → **FAIL**；处置：**REJECT**)*

---

### 3.3 门禁三：化用优先与实证保真门禁 (Gate 3: Assimilation-First & Empirical Fidelity Gate)

#### 二元通过条件（必须同时满足 `G3-1` 至 `G3-3`）

- **`G3-1` 化用优先与实战直接亮剑（Assimilation-First & Direct-Blade Weaving · RL-5）**：在实战对抗与思辨推进（`S1–S4`, `S6` 及 [`sparring-protocol.md`](sparring-protocol.md) 擂台模式）中，坚持**「先通人话、直接亮剑」**——只要候选理论通过门禁二的**删除测试**，就**主动将其核心概念名、学者名与作用机制直接织入锋利白话论证里**（随手用半句日常语言点破机制，让用户在一招一式中真正学到可命名的新武器，彻底告别「藏在后台不给看」导致零知识增量的弊病）；严禁未经白话拆解的经院黑话轰炸，并将完整书目元数据、DOI/URL 与系统延伸线索汇总于 `/meta`、战后复盘、用户追问、**Karpathy Wiki 笔记**（[`wiki-schema.md`](wiki-schema.md)）或 **思辨显影画布**（`dialectica-lens/v1`）。
- **`G3-2` 零编造底线（Zero-Fabrication Rule）**：严禁编造或凭记忆补全逐字原话（verbatim quotes）、页码（如 `p. 142`）、章节号、DOI、arXiv 编号、URL、出版年份或实验统计数字；严禁给凭记忆改写的内容加上引号伪装成直引。
- **`G3-3` 四级认识论标注与预印本诚实**：所有显式归档引用（Wiki、Lens JSON、深度溯源注记）必须且只能附带第 5 节四级认识论标签之一；任何来自 **arXiv** 或 **PhilArchive** 的文献，除非经 Tier 2 独立核验到已发表同行评审版本，否则**必须显式标明预印本/未同行评审状态**。

#### 门禁三正反案例 (Worked PASS & FAIL Examples)

- **PASS 3.1（对话化用 + 归档保真）**：
  - *对话层*：「这里藏着一次巧妙的权威转移：通篇只谈『客观基准』和『安全指标』，仿佛没有任何人在发号施令；可恰恰是这套中立技术口吻，把『谁有权定义安全边界』的政治决断藏到了幕后。」
  - *归档层（Wiki / Lens JSON）*：`Jacques Lacan, Seminar XVII (1969–1970)`（经 Tier 1 SEP `lacan` 词条核验，`[VERIFIED-PARAPHRASE]`）——说明大学话语如何以中立知识位置遮蔽主人能指的裁决位置，零伪造引语与页码。*(满足 `G3-1`–`G3-3` → **PASS**)*
- **PASS 3.2（离线诚实标注）**：在无网环境下拒绝编造阿多诺《否定辩证法》的具体页码，改为在论证中直接化用并点名「阿多诺所说的概念与现实之间的非同一性剩余」，并在复盘/归档注记中诚实标为 `[MEMORY-CONCEPTUAL]`，提醒用户如需精确引文再查一手译本。*(满足 `G3-1`–`G3-3` → **PASS**)*
- **PASS 3.3（实战直接亮剑 + 删除测试通过 · Latour / Ashby）**：在针锋相对的辩论回合中直接织入机制名与学者：「你把内容审核规则看成一劳永逸的闸门，却撞上了 **W. Ross Ashby 的必备多样性定律**——当规则表只有『违规/放行』两种状态，而语境反讽有上百种变体时，治理系统的信息带宽根本吸不住环境复杂度，换谁来执裁都会批量误杀。」*(删去 Ashby 与定律名后句子依然自足锋利，同时用户当场学到一个高杠杆理论武器；复盘再补完整溯源与 `[VERIFIED-PARAPHRASE]` → **PASS**)*
- **FAIL 3.1（经院行话轰炸开场）**：对话第一句直接抛给用户「你落入了拉康大学话语拓扑，其中 $S_2$ 在施动者位压抑了真理位的 $S_1$ 并生产出客体小 $a$」，毫无白话拆解。*(违反 `G3-1`, `RL-5` → **FAIL**；处置：**REWRITE** 为平实化用句)*
- **FAIL 3.2（凭记忆编造直引与页码）**：未实时查阅原文却写出「拉康在《研讨班十七》第 142 页写道：『中立的知识永远是主人最隐蔽的权杖。』」*(违反 `G3-2` → **FAIL**；处置：**STRIP** 伪造引号与页码，降级为无引号 `[MEMORY-CONCEPTUAL]`)*
- **FAIL 3.3（预印本冒充学界定论）**：引用未经同行评审的 PhilArchive 或 arXiv 预印本时宣称「已被国际哲学/AI 学界同行评审铁证确立」。*(违反 `G3-3` → **FAIL**；处置：**DOWNGRADE** 并加注未同行评审预印本声明)*

---

## 4. 四级权威一手检索阶梯 (4-Tier Authoritative Live Retrieval Ladder)

当需要核验概念谱系、文献元数据、同行评审状态或逐字原文时，遵循**由权威到前沿、由平台内置搜索优先到礼貌 API 兜底**的四级检索阶梯：

### 4.1 四级检索来源与端点规范 (Retrieval Tiers & Endpoint Constraints)

| 层级 | 权威来源与标准端点 / URL 模式 | 最佳适用场景 | 检索模式、礼貌限流与实测陷阱规避 |
|---|---|---|---|
| **Tier 1**<br>同行评审哲学百科金标准 | **SEP（斯坦福哲学百科）**：<br>`https://plato.stanford.edu/entries/<slug>/`<br>存档版：`https://plato.stanford.edu/archives/<edition>/entries/<slug>/`<br>**IEP（互联网哲学百科）**：<br>`https://iep.utm.edu/<slug>/` | 同行评审的概念界定、历史谱系与权威一手参考文献（覆盖分析、欧陆、技术与比较哲学） | **严禁臆测词条 slug**：必须先通过平台搜索发现真实路径（`site:plato.stanford.edu <关键词>`、`site:iep.utm.edu <关键词>`）。例如在 SEP 中臆测 `conceptual-engineering` 路径会返回 HTTP 404；在 IEP 中按 SEP 惯例臆测 `speech-acts` 或 `pragmatism` 路径同样会返回 HTTP 404（IEP 规范路径常与 SEP 不同，如 `jacques-derrida`、`epistemic-injustice`、`critical-theory-frankfurt-school`）。已核验示范入口：`https://plato.stanford.edu/entries/ethics-ai/`（Vincent C. Müller，rev. 2026-03-27）、`https://plato.stanford.edu/entries/technology/`。自动化抓取时每次请求间隔 `>= 0.5s` 以避免间歇性连接重置。 |
| **Tier 2**<br>跨学科学术元数据与 DOI 核验 | **CrossRef REST**：<br>`https://api.crossref.org/works`<br>**OpenAlex REST**：<br>`https://api.openalex.org/works` | 全学科（哲学、AI、STS、法学、经济学、认知科学）的精确题名、作者、年份、DOI 与同行评审期刊/出版商核验 | **CrossRef**：`GET /works?query.bibliographic=<title+author>&rows=5&mailto=<email>` 或 `GET /works/{doi}`；必须携带礼貌请求头 `User-Agent: Dialectica/1.0 (mailto:...)` 并保持 `>= 1s` 节奏（连续突发请求会触发 **HTTP 429**；遇 429 立即停止重试并切回平台内置搜索）。<br>**OpenAlex**：索引了约 **80,000+ 条 PhilPapers / PhilArchive 哲学文献记录**！单篇 DOI 核验支持免密钥直查：`GET /works/doi:<doi>` 或 `GET /works/https://doi.org/<doi>`；分页参数使用官方 `per-page`（如 `per-page=5`）。**重要 2026 预算实测**：匿名 `?search=` 与 `?filter=` 集合检索共享出口 IP 每日免费额度，在云端共享 IP 环境下极易返回 **HTTP 429**（提示每日匿名预算耗尽）；如需稳定批量检索应申请免费个人密钥（`https://openalex.org/settings/api`，附 `?api_key=YOUR_KEY`），否则遇 `429` 立即平滑回退至 CrossRef 或平台内置搜索，严禁死循环重试。 |
| **Tier 3**<br>前沿预印本与哲学手稿库 | **arXiv API**：<br>`https://export.arxiv.org/api/query`<br>**PhilArchive**：<br>`https://philarchive.org/rec/{ID}`<br>**PhilPapers**：<br>`https://philpapers.org/rec/{ID}` | AI/LLM/复杂性科学前沿论文（arXiv）与当代哲学最新工作论文（PhilArchive / PhilPapers） | **arXiv API**：返回 Atom 1.0 XML（`?search_query=all:<terms>&max_results=5` 或 `?id_list=1805.00899,2305.19118,2509.23055`）。**强制礼貌频率：`<= 1 req / 3s`**，仅限单连接顺序请求。<br>**PhilPapers / PhilArchive 的 HTTP 403 / Cloudflare 拦截警告**：裸 `curl` 或脚本 HTTP 客户端直连 `philpapers.org`（以及多数情况下直连 `philarchive.org`）会触发 **HTTP 403 Forbidden / Cloudflare 人机质询（`cf-mitigated: challenge`）**。**严禁任何尝试绕过 WAF 或人机验证的行为**；请通过 **OpenAlex**（已索引约 8 万条记录）、平台内置网页搜索（`site:philpapers.org`、`site:philarchive.org`）或用户浏览器侧读取来桥接发现。<br>**强制预印本核验规则**：**arXiv 与 PhilArchive 均不是同行评审（NOT peer-reviewed）预印本库**（PhilArchive 为审核托管电子印本且不铸造 DOI）。引用任一来源前，**必须**经由 Tier 2（CrossRef / OpenAlex）核验是否存在已发表同行评审版本；若未核验到正式出版版本，必须在注记中显式标注 `unrefereed preprint / 未经同行评审预印本`。 |
| **Tier 4**<br>公有领域一手原典与本地档案 | **Wikisource** (`en.wikisource.org`, `zh.wikisource.org`)、**Internet Archive** (`archive.org`)、**Marxists.org** (`www.marxists.org`)、**Project Gutenberg** (`www.gutenberg.org`)、**中国哲学书电子化计划** (`ctext.org`)、官方立法/判例档案、本地不可变 `raw/sources/` | 在输出 `[VERIFIED-QUOTE]` 前进行逐字逐句原典核对 | 只有当逐字原文在本次会话中经 Tier 4 在线文本或本地 `raw/sources/` **直接观测**到时，才允许签发 `[VERIFIED-QUOTE]`。注意：`www.gutenberg.org` 对自动化 `HEAD` / 裸 `curl` 探测可能返回 **HTTP 503**，遇此状态直接切换 Wikisource、Internet Archive 或平台内置搜索。 |

### 4.2 实时核验五步决策流 (5-Step Live Verification Routine)

1. **判断是否触发检索**：日常对话态（`S1/S2`）优先纯化用推进，不必为每句话调用网络；一旦涉及精确事实/实证数据、用户要求出处、或输出 `wiki/sources/*.md` / `dialectica-lens/v1` 已核验条目，必须执行检索。
2. **平台内置搜索优先**：优先使用平台原生检索工具（Antigravity `google_search` / Codex `web_search`），而非直接依赖 shell `curl`。
3. **按需路由至最高权威层级**：哲学核心概念 → Tier 1（SEP/IEP）；已发表跨学科论文与 DOI → Tier 2（CrossRef/OpenAlex）；前沿预印本 → Tier 3 + **强制 Tier 2 同行评审回查**；逐字直引 → Tier 4 或本地 `raw/sources/`。
4. **抽取结构化元数据**：提取 `author`, `work`, `year`, `status`, `note` 与已核验的 `url`/`doi`（拒绝补全未观测到的页码）。
5. **异常无缝降级**：遇到 `403` / `429` / `503` / `404` / DNS 失败或断网，严禁卡死或编造，立即按第 6 节矩阵降级。

---

## 5. 四级认识论溯源卫生规范 (4-Tier Epistemic Attribution Hygiene & Schema Alignment)

### 5.1 四级溯源标签与 `dialectica-lens/v1` 精确映射表

所有归档引用在 Markdown / Karpathy Wiki 中使用方括号标签，在 `dialectica-lens/v1` JSON 的 `annotations[].sources[].status` 字段中使用对应的无括号大写枚举字符串：

| Markdown / Wiki 标签 | `dialectica-lens/v1` `sources[].status` | 严格签发门槛 | 必备元数据字段 | 绝对禁止项 |
|---|---|---|---|---|
| **`[VERIFIED-QUOTE]`** | `"VERIFIED-QUOTE"` | 逐字原文在**当前会话**经 Tier 1–4 实时读取或本地 `raw/sources/` 直接观测确认 | 精确原文串、`author`、`work`、`year`、已核验 `url`/`doi` 或本地 `raw/` 路径（仅在直接观测到时附节号/页码） | 严禁擅自改字；严禁猜页码；严禁把搜索摘要拼凑升级为直引；离线无本地原件时严禁签发 |
| **`[VERIFIED-PARAPHRASE]`** | `"VERIFIED-PARAPHRASE"` | 核心论证、机制或实证结论经 Tier 1–4 权威页面或核验元数据确认后，用己语准确转述 | `author`、`work`、`year`、结构化 `note`、可选已核验 `url`/`doi`（若为 Tier 3 未发表预印本须写明 preprint） | 严禁用引号包裹转述内容；严禁把未审预印本洗白为同行评审共识 |
| **`[MEMORY-CONCEPTUAL]`** | `"MEMORY-CONCEPTUAL"` | 当前会话未做实时核验（离线/沙箱/轻量概念援引），仅凭模型参数记忆调用成熟理论结构 | `author`、概念机制 `note`、透明提示（如「概念性援引，当前会话未实时核验一手文献」） | **零容忍禁令**：严禁出现逐字引号直引、严禁页码、严禁 DOI、严禁 arXiv ID、严禁臆测 URL、严禁无把握年份 |
| **`[WORKING-ANALOGY]`** | `"WORKING-ANALOGY"` | 跨学科结构同构或文学/科学启发模型（如电子僧侣隐喻、控制论多样性、生态级联） | `author` 或来源领域、`note` 中同时写明**借用的结构同构点**与**类比失效边界** | 严禁伪装为因果实证证明或本质论断言（RL-1） |

### 5.2 两层认识论字段严格区分 (`wiki-schema.md` ↔ `sourcing-protocol.md`)

- **页面级状态（`wiki-schema.md` YAML `epistemic_status`）**：枚举严格限定为 `situated | contested | provisional | reframed`，记录整篇 Wiki 笔记的思辨开放度，**严禁**填入 `VERIFIED-PARAPHRASE` 等引用标签，也**严禁**填入量化评级或输赢裁决。
- **引文级溯源（本协议四级标签）**：枚举严格限定为 `VERIFIED-QUOTE | VERIFIED-PARAPHRASE | MEMORY-CONCEPTUAL | WORKING-ANALOGY`，记录单条文献援引的实证核验程度，**严禁**填入 `contested` 等页面状态词。
- **Obsidian 表格引用转义**：在 Wiki 的 Markdown 表格中链接本地来源页时，别名竖线必须转义，例如 `[[ai-neutral-tool-speech\|AI 中立工具论陈述]]`（详见 [`wiki-schema.md`](wiki-schema.md) 第 6 节）。

### 5.3 `dialectica-lens/v1` `annotations[].sources[]` 规范示例 (Valid JSON)

```json
{
  "sources": [
    {
      "author": "AI Governance Debate Seed Text (Local raw/sources/)",
      "work": "raw/sources/2026-11-28-ai-neutral-tool-speech.md",
      "year": "2026",
      "status": "VERIFIED-QUOTE",
      "note": "Exact seed passage directly observed in local immutable raw/sources/ archive (Preset 1); qualifies as VERIFIED-QUOTE via local file provenance without external fabrication."
    },
    {
      "author": "Vincent C. Müller",
      "work": "Ethics of Artificial Intelligence and Robotics (Stanford Encyclopedia of Philosophy, rev. 2026-03-27)",
      "year": "2026",
      "status": "VERIFIED-PARAPHRASE",
      "note": "Peer-reviewed SEP overview mapping technical safety, value alignment, opacity, and governance politics in AI ethics.",
      "url": "https://plato.stanford.edu/entries/ethics-ai/"
    },
    {
      "author": "Binwei Yao et al.",
      "work": "Peacemaker or Troublemaker: How Sycophancy Shapes Multi-Agent Debate (arXiv:2509.23055, unrefereed preprint)",
      "year": "2025",
      "status": "VERIFIED-PARAPHRASE",
      "note": "Empirical analysis of how sycophantic convergence distorts multi-agent debate; transparently marked as an unrefereed arXiv preprint pending Tier 2 peer-reviewed venue verification.",
      "url": "https://arxiv.org/abs/2509.23055"
    },
    {
      "author": "Theodor W. Adorno",
      "work": "Negative Dialectics",
      "year": "1966",
      "status": "MEMORY-CONCEPTUAL",
      "note": "Conceptual reference (unverified live in this session): non-identity between conceptual classification and concrete particulars; zero verbatim quote or page number claimed."
    },
    {
      "author": "Douglas Adams",
      "work": "Dirk Gently's Holistic Detective Agency",
      "year": "1987",
      "status": "WORKING-ANALOGY",
      "note": "Structural metaphor ('Electric Monk') inverted into isolated dual-paradigm stress testing; literary heuristic whose analogy ends at methodological isolation rather than empirical cognition."
    }
  ]
}
```

---

## 6. 平台适配与沙箱/离线降级矩阵 (Platform, Sandbox & Offline Degradation Matrix)

| 运行环境档位 | 可用检索能力 | 首选检索策略 | 强制降级与安全底线 |
|---|---|---|---|
| **Google Antigravity（在线）** | 原生 `google_search` + `read_url_content`（注意：OS 级 shell 沙箱默认阻断终端子进程外网出口；部分 devbox/VM DNS 也可能限制直连） | **首选 `google_search`** 定位真实路径（`site:plato.stanford.edu`、`site:iep.utm.edu`、`site:philarchive.org`、DOI 检索），再用 `read_url_content` 校验原文；不依赖终端裸 `curl`。 | 若 `read_url_content` 遇 DNS/HTTP 失败或 `403`/`429`，可将经核验的搜索元数据概括记为 `[VERIFIED-PARAPHRASE]`，**严禁**把摘要片段升级为 `[VERIFIED-QUOTE]`。 |
| **OpenAI Codex（`web_search`: `live` / `cached` / `disabled`）** | 原生 `web_search`（默认 `cached`，可在 `config.toml` 配为 `live` 或 `disabled`）；`workspace-write` 沙箱默认关闭 shell 联网，除非显式启用 `network_access = true` | **`live`**：执行完整 Tier 1–4 检索与必要礼貌 API 查询。<br>**`cached`**：核验成熟的 SEP/IEP 与经典出版物，提示最新预印本存在时效边界。<br>**`disabled`**：直接进入离线模式。 | **Codex 主代理先读铁律**：主代理必须先亲自读取本协议与 `06-electric-monks.md`，再向子代理派发任务；若开启 shell 联网，严格遵守 arXiv `<= 1 req / 3s` 与 CrossRef/OpenAlex `429` 退避。 |
| **部分封禁 / 限流（`HTTP 403 / 429 / 503 / 404`）** | 部分端点受限 | 确定性回退阶梯：<br>• PhilPapers / PhilArchive `403`（Cloudflare 质询）→ OpenAlex（~8 万索引）或平台 `site:philpapers.org` / `site:philarchive.org`（绝不绕过人机验证）<br>• CrossRef / OpenAlex `429` → 停止重试，切回平台内置搜索或 SEP/IEP（OpenAlex 可选免费 `?api_key=`）<br>• Gutenberg `503` → Wikisource / Internet Archive<br>• SEP / IEP `404` → `site:plato.stanford.edu` / `site:iep.utm.edu` 重寻真实 slug | 严禁为了掩盖 HTTP 错误而脑补缺失元数据；凡未获实证核验的细节一律降级为 `[MEMORY-CONCEPTUAL]` 并彻底删除猜测 URL、DOI 与页码。 |
| **离线 / 气隙 / 零联网工具模式** | 仅可读取本地工作区（`raw/sources/`、`wiki/sources/`），无外网 | 1. **绝不中止思辨对话**：以纯化用方式全功率运行六张思辨仪器卡。<br>2. 优先查阅本地不可变 `raw/sources/`（本地直接观测的逐字原文可合法签发 `[VERIFIED-QUOTE]` 并注明本地路径）。<br>3. 所有非本地理论援引一律标为 `[MEMORY-CONCEPTUAL]` 或 `[WORKING-ANALOGY]`。 | **离线铁禁令**：零外部 `[VERIFIED-QUOTE]`、零页码、零猜测 DOI / arXiv ID / URL。当用户显式索要权威文献或原文直引时，附一句平静透明提示：「当前为离线/受限检索环境，以下引用均以 `[MEMORY-CONCEPTUAL]` 标注，不含实时核验页码或原文直引。」 |

---

## 7. 反前现代征引陷阱与跨文件链接规范 (Anti-Premodern Sourcing Traps & Cross-Link Hygiene)

### 7.1 七大高频征引滑落陷阱与纠偏

1. **陷阱一 · 科学主义独断（Scientistic Dogmatism）**：即便论文经 Tier 2 核验且发表于顶刊，只要被拿来宣告「人性/社会已被科学终极定案」，立刻违反门禁一（RL-1/RL-2）。**纠偏**：用 [`02-mediation-trace.md`](instruments/02-mediation-trace.md) 拆出该研究的代理指标、样本条件与适用边界。
2. **陷阱二 · 预印本洗白（Preprint Laundering）**：引用 arXiv 或 PhilArchive 手稿却隐去预印本身份，冒充同行评审定论。**纠偏**：必须经 Tier 2 核验已发表版本，否则显式注明 `unrefereed preprint`。
3. **陷阱三 · 记忆改写加引号与臆造页码（Quote & Page Hallucination）**：给脑中转述的理论观点加上引号，或随手写 `p. 142` / `§4.1`。**纠偏**：未在当前会话直接看到一手文本，一律去引号、去页码，降级为 `[MEMORY-CONCEPTUAL]`。
4. **陷阱四 · 罗盘退化为白名单（Compass-to-Whitelist Regression）**：拒斥 `C1`–`C8` 以外的法律、生态、工程或非西方资源，或每轮机械复读同一批欧陆哲人名字。**纠偏**：执行 2.2 节 `C∞` 未列明学科四步法。
5. **陷阱五 · 年代傲慢（Chronological Snobbery）**：误把「非前现代」理解成「封杀一切古代思想家」。**纠偏**：严格执行门禁一 `G1-4` 前现代与古典文本特则（谱系/对照/症状/反本质关系化四模式）。
6. **陷阱六 · 对话期书目/黑话轰炸或过度藏拙（Citation Bombing vs. Over-Hiding）**：在实战交锋里堆砌整排 DOI、年份、方括号溯源标签与未解释的经院术语（破坏交锋节奏），或者矫枉过正地把全部理论概念藏死在后台、让用户学不到任何可命名的新武器。**纠偏**：执行 `G3-1` **「实战直接亮剑 + 删除测试」**——交锋中主动织入 1–2 个高杠杆理论机制与学者名（半句白话点破，零黑话压人），把完整 DOI、认识论标签与延伸阅读表留给 `/meta`、战后复盘、[`wiki-schema.md`](wiki-schema.md) 笔记与 [`dialectical-lens.html`](../templates/dialectical-lens.html)。
7. **陷阱七 · 跨文件相对路径与字段漂移（Cross-Link & Schema Drift）**：禁止使用以 `/` 开头的绝对路径、宿主机路径或双重嵌套路径；严禁混用 Wiki 页面级 `epistemic_status` 与引文级四类溯源标签。

### 7.2 规范相对交叉链接清单 (Canonical Relative Links from `dialectica/references/`)

- 核心内核与球童路由：[`../SKILL.md`](../SKILL.md)
- 实战对抗与精准训练协议：[`sparring-protocol.md`](sparring-protocol.md)
- 思辨仪器 1（符号与语用解包）：[`instruments/01-semiotic-unpack.md`](instruments/01-semiotic-unpack.md)
- 思辨仪器 2（条件化与中介追踪）：[`instruments/02-mediation-trace.md`](instruments/02-mediation-trace.md)
- 思辨仪器 3（内在批判与系统反馈）：[`instruments/03-immanent-break.md`](instruments/03-immanent-break.md)
- 思辨仪器 4（二阶观察与陈述位置）：[`instruments/04-second-order.md`](instruments/04-second-order.md)
- 思辨仪器 5（问题域重构与概念工程）：[`instruments/05-reframe-engine.md`](instruments/05-reframe-engine.md)
- 思辨仪器 6（双电子僧侣隔离对撞协议）：[`instruments/06-electric-monks.md`](instruments/06-electric-monks.md)
- LLM Wiki 与 Canvas 规范：[`wiki-schema.md`](wiki-schema.md)
- 伴生交互显影画布模板：[`../templates/dialectical-lens.html`](../templates/dialectical-lens.html)
- JSON Canvas 1.0 示范画布：[`../demo/sample-dialectica.canvas`](../demo/sample-dialectica.canvas)
