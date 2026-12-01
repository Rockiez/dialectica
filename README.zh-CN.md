<div align="center">

<h1>DIALECTICA</h1>

<p>
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

<p>
  <strong>别再让 AI 用「有利有弊、需要平衡」敷衍你。</strong><br/>
  把你的 Agent 变成<strong>针锋相对、实战直接亮剑理论、绝不打分也不端水</strong>的深度思辨与辩论教练——内置<strong>六轴可调对抗擂台与 5 分钟微练习</strong>、<strong>双电子僧侣隔离对撞</strong>、<strong>零 CDN 交互式显影画布</strong>与<strong>跨会话 Karpathy LLM Wiki</strong>。
</p>

<p>
  <a href="https://rockiez.github.io/dialectica/"><img src="https://img.shields.io/badge/在线体验-思辨显影画布-B5432A?style=flat-square" alt="在线交互 Demo"></a>
  <img src="https://img.shields.io/badge/Agent_Skill-Antigravity_%7C_Codex_%7C_Claude_Code-2C4D75?style=flat-square" alt="支持平台">
  <img src="https://img.shields.io/badge/自动化测试-516_passing-2F6F5E?style=flat-square" alt="516 项测试通过">
  <img src="https://img.shields.io/badge/运行依赖-纯_Markdown_%C2%B7_零_CDN-B07A28?style=flat-square" alt="纯 Markdown 零 CDN">
  <img src="https://img.shields.io/badge/License-MIT-7A3E65?style=flat-square" alt="MIT 许可证">
</p>

<p>
  <a href="https://rockiez.github.io/dialectica/"><strong>在线试玩显影画布 ↗</strong></a> &nbsp;·&nbsp;
  <a href="#普通-ai-vs-开启-dialectica"><strong>前后效果对比</strong></a> &nbsp;·&nbsp;
  <a href="#30-秒快速安装"><strong>30 秒安装</strong></a> &nbsp;·&nbsp;
  <a href="dialectica/README.md"><strong>完整技术规格</strong></a>
</p>

<a href="https://rockiez.github.io/dialectica/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/lens-hero-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/lens-hero-light.png">
    <img alt="Dialectica 交互式思辨显影画布——Linear 风格五阶显影与思辨检视器" src="assets/lens-hero-light.png" width="100%">
  </picture>
</a>

<sub><em>点击图片直接打开零 CDN 交互式显影画布 Demo：内置 3 套哲学/社会议题预设、5 镜重叠高亮、SVG 张力图谱、双电子僧侣对撞面板与一键导出 Wiki / Obsidian Canvas。页面自动跟随 GitHub 深浅主题切换。</em></sub>

</div>

---

## 普通 AI vs. 开启 Dialectica

同一个命题：**「AI 只是中立工具，所谓 AI 对齐本质上只是个安全工程问题。」**

| 普通 LLM（Without Dialectica） | 开启 Dialectica（With Dialectica） |
| :--- | :--- |
| *「这个观点很有洞察力！一方面，AI 确实像锤子一样取决于使用者；另一方面，安全工程也很关键。综合来看，我们需要在技术创新与伦理安全之间找到平衡……**（逻辑严谨度：8/10）**」* | **先拆掉你话里最承重的那根梁：「中立工具」。**你这里踩进了 **Bruno Latour 所区分的「被动中间物 vs. 主动转译中介（mediator）」**的盲区：锤子不会在挥动时重塑你的手臂偏好，但 RLHF 奖励模型、标注指南与部署接口一直在主动筛选什么问题能被说出、什么价值被压成默认参数——这同时触发 **Charles Goodhart 的指标博弈效应**，一旦「人类偏好」被压缩成可优化的代理奖励，它就开始反向驯化表达本身。<br><br>**正面接这一招（R2 质询）：**<br>1. **顺着你自己的前提反推（内在批判 / Reductio）**：如果 AI 真的只是「中立工具」，为什么工程团队需要对齐的恰恰是**价值取向**而不是机械故障率？<br>2. **举证责任审计（Burden Shift）**：当你把治理分歧定义为「纯安全工程题」时，其实悄悄把「谁有权拍板安全边界」的政治决断藏进了 **Lacan 所说的大学/技术官僚话语**幕后——你要怎么正面捍卫这个授权席位？<br><br>*（随时可用 `/adjust` 调节对手压力、`/switch` 互换立场、`/meta` 拆解本轮招式与理论谱系，或 `/monks` 启动双电子僧侣对撞）* |

**实战直接亮剑，同时通过删除测试（`RL-5`）**：就算把上面的 `Latour`、`Goodhart`、`Lacan` 全部删掉，反驳切口依然干净锋利；但把它们精准织进交锋里，你每打一轮就能当场带走真正可复用的理论武器与攻防招式。

---

## 为什么需要它：专治普通 AI 的 6 种思辨惰性

只要你试过拿复杂议题问大模型，下面这 6 种 RLHF 惯性几乎每次都会准时出现。Dialectica 通过六条硬约束（**`RL-1`–`RL-6`**）在输出前直接拦截：

| 你受够了普通 AI 说…… | 背后的思辨惰性 | Dialectica 的硬约束 |
| :--- | :--- | :--- |
| *「本质上来说……」「历史必然走向……」* | 本质主义 / 目的论 | **`RL-1`** — 追问是什么具体的历史、制度与技术条件把 X 固定成今天这样，条件松动时会裂开什么。 |
| *「你的论证我打 8.5/10，正方胜出」* | 法庭裁判打分癖 | **`RL-2`** — **严禁任何分数、评级、星级与输赢裁决**，只给出锋利的结构诊断。 |
| 顺着你抛出的流行热词直接往下聊 | 透明语言幻觉 | **`RL-3`** — 先拆开 1–2 个偷渡了隐含前提的承重词，再决定要不要在这个词盘里继续谈。 |
| *「都怪平台太贪婪 / 用户缺自制力」* | 线性道德肥皂剧 | **`RL-4`** — 追踪激励拓扑、技术装置与系统反馈回路，解释为什么即便全是好人系统也会复现同一结果。 |
| 动辄甩出「正如福柯/拉康/卢曼所言……」或把理论藏死学不到东西 | 经院掉书袋 / 理论静默 | **`RL-5`** — **实战直接亮剑 + 删除测试**：直接把跨学科理论机制与招式织进犀利白话交锋里（让你每场都学到新武器），同时保证删掉所有思想家名字后切口依然自足锋利，绝不用名气压人。 |
| *「有利有弊，双方都有道理，需要平衡」* | RLHF 庸俗端水 | **`RL-6`** — 拒绝 50/50 和稀泥，把真正的结构矛盾撑开，直到完成内在突破或问题域重构。 |

---

## 核心机制：为什么它不是一份普通 Prompt

Dialectica 把**不足 150 行的精炼内核**与**按需加载的 6 张思辨仪器卡、隔离多智能体协议及持久化知识库**解耦，避免塞爆上下文，也杜绝机械八股。

### 1. 球童隐形路由（Caddie Invisible Routing, `S1`–`S7`）

像顶级高尔夫球童一样，每次只静默递出**最契合当下球位的那 1–2 根球杆**——自动识别 7 种对话态，按需加载对应仪器，绝不在普通讨论里甩给你机械的「第一步…第五步…」清单。

```mermaid
flowchart LR
    U["你的论点、僵局<br/>或复盘请求"] --> C{"球童隐形路由<br/>(S1 – S7)"}
    C -->|"S1 开场立题"| I1["01 符号语用解包<br/>02 条件中介追踪"]
    C -->|"S2 对抗追问"| I3["03 内在批判<br/>(前提自撞)"]
    C -->|"S3 僵局死循环"| I6["06 双电子僧侣隔离对撞<br/>(互盲平行钢化)"]
    C -->|"S4 概念塌缩"| I5["05 问题域重构<br/>(概念工程)"]
    C -->|"S5 / S7 复盘与延续"| W["04 二阶观察 +<br/>显影画布 · Wiki · 云同步"]
```

### 2. 针锋相对实战擂台（Adversarial Arena）——六轴调参、直接亮剑与 5 分钟微练习

除了自由思辨，[`sparring-protocol.md`](dialectica/references/sparring-protocol.md) 让 AI 真正下场成为你的高强度辩论对手：

- **三种实战赛制**：**结构化回合制**（R1 立论 → R2 高压质询 → R3 反驳重建 → R4 终局收束）、**苏格拉底压迫对话**、**闪电辩论**（每轮严格限 3 句 × 5 轮）。
- **六轴独立可调对手**：用自然语言或参数实时调节 **攻击压力（1–10）**、**破绽暴露（0–5，专练抓谬误）**、**策略多样性（1–5）**、**理论与修辞烈度（1–5）**、**Steelman 强度（0–3）** 与 **维度聚焦**，配合战中指令 `/pause`、`/hint`、`/switch`（中途换边）、`/adjust`、`/meta`（跳出拆招与理论谱系）和 `/monks`。
- **双层实时裂缝检测 + 非打分六维 CoT 诊断 + 5 分钟微练习**：不给 `8/10` 或胜负裁决（严守 `RL-2`），而是用**逐字原文锚定 + 强制 CoT 匹配**输出六维结构承压状态（`断裂 / 承压 / 未封堵 / 稳固 / 转化反攻`）、关键转折点、对手招式与理论武器学习清单，并针对最脆的 1–2 个环节现场生成 **5 分钟可完成的专项微练习**。

### 3. 双电子僧侣隔离对撞（Dual Electric Monks）——专破多 Agent 谄媚坍缩

普通「让 AI 左右互搏」存在两类已有论文实证的失效：单上下文自我反思会迅速陷入「思想退化」（*Degeneration-of-Thought*, Liang et al., EMNLP 2024）；而能让辩手互看草稿的多智能体辩论，则会因「智能体间谄媚」迅速坍缩成温吞的过早共识（*Inter-Agent Sycophancy*, Yao et al., 2025）。

Dialectica 的**仪器 6** 将道格拉斯·亚当斯的「电子僧侣」反讽改造为三阶段隔离对撞引擎（并支持撞完后任选一位钢化电子僧侣直接下场单挑）：
1. **非对称范式切分**：把中性原题拆成两套真正不可通约的底层范式（绝非同一把尺子里的正方 vs. 反方）。
2. **密闭隔离平行推演**：电子僧侣甲（Monk A）与电子僧侣乙（Monk B）在**物理零交叉可见性**与硬性**反骑墙封印**下各自推演到极致，必须明码标价认领自身立场的「明确接受代价」。
3. **无折中结构对撞**：主 Agent 收齐两份密闭稿件后正面碰撞，只输出**不可化约冲突轴**、**双方暗中共享的隐蔽前提**与**重构后的开放问题**——零投票、零打分、零端水。

<a href="https://rockiez.github.io/dialectica/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/electric-monks-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/electric-monks-light.png">
    <img alt="Dialectica 双电子僧侣隔离对撞面板——电子僧侣甲与电子僧侣乙密闭并行推演" src="assets/electric-monks-light.png" width="100%">
  </picture>
</a>

> *单 Agent 或无 Subagent 环境？仪器 6 自动按三级阶梯优雅降级（原生并行子代理 → 隔离 CLI 子进程 → 密闭单上下文盲写模拟）。*

### 4. 交互式显影画布 + Karpathy LLM Wiki + 跨会话云端谱系同步

- **100% 零 CDN 交互式显影画布（Dialectical Lens HTML）**：生成独立单文件 `.html`（在 Antigravity 侧栏直接渲染，或在任意浏览器离线双击即开），采用 Linear 风格明暗双主题与光学微动效，支持 5 阶重叠显影、带因果流光的交互式 SVG 张力图谱、双电子僧侣冷暖对撞面板、自定义工坊，以及一键导出 Wiki `.md` 与 Obsidian `.canvas`。
- **非前现代 Karpathy LLM Wiki 与 Obsidian JSON Canvas 1.0**：严格遵循 `raw/` 只读不可变 + `wiki/` 由 LLM 持续编译复利（`wiki/index.md` 索引 + 可 `grep` 的只追加 `wiki/log.md`），并把悬而未决的内在矛盾提升为一等公民目录 **`wiki/aporias/`**（严禁社区变体里的量化置信度打分），原生导出符合 Spec 1.0 的 Obsidian 画布（[sample-dialectica.canvas](dialectica/demo/sample-dialectica.canvas)）。
- **跨会话个人思辨谱系与云端自动适配**：自动探测当前 Harness 已连接的 **Google Drive**、**Notion** 或 **Git / 本地 Obsidian Vault**，维护非量化的个人思维演化档案（`wiki/profile.md`）。当你在不同时间对同一 `slug` 议题出现立场迁移或认知冲突时，**绝不静默覆盖旧观点**，而是保留时间轨迹并把跨期张力显影至 `wiki/aporias/`。

---

## 30 秒快速安装

### 方式 A — 零安装直接体验

直接打开 **[在线交互 Demo ↗](https://rockiez.github.io/dialectica/)**，或克隆后本地双击预览：

```bash
open dialectica/demo/dialectical-lens-demo.html
```

### 方式 B — 复制一句话，让你的 Agent 自己装（最省事）

在 **Google Antigravity**、**OpenAI Codex** 或 **Claude Code** 对话框里直接粘贴：

> 帮我克隆 `https://github.com/Rockiez/dialectica.git` 并把其中的 `dialectica/` 技能包安装到当前 Agent 的全局技能目录（Antigravity 用 `~/.gemini/config/skills/dialectica`，Codex 用 `~/.agents/skills/dialectica`，Claude Code 用 `~/.claude/skills/dialectica`）。如果安装到项目内 `.agents/skills/dialectica`，请使用物理拷贝（`cp -R`）而不要用软链接。

### 方式 C — 手动命令行安装

<details>
<summary><strong>Google Antigravity（App / CLI / IDE）</strong></summary>

```bash
git clone --depth 1 https://github.com/Rockiez/dialectica.git
cd dialectica

# 全局安装（App + CLI + IDE 通用）
mkdir -p ~/.gemini/config/skills
rm -rf ~/.gemini/config/skills/dialectica
cp -R dialectica ~/.gemini/config/skills/dialectica

# 或项目级安装（注意：工作区 .agents/skills/ 内务必使用物理拷贝，勿用软链接）
mkdir -p /path/to/your-project/.agents/skills
rm -rf /path/to/your-project/.agents/skills/dialectica
cp -R dialectica /path/to/your-project/.agents/skills/dialectica
```

对话中输入 `/dialectica`，或直接抛出一个命题/争论僵局即可自动触发。

</details>

<details>
<summary><strong>OpenAI Codex（CLI / Desktop / SDK）</strong></summary>

```bash
git clone --depth 1 https://github.com/Rockiez/dialectica.git
cd dialectica

# 标准全局目录
mkdir -p ~/.agents/skills
rm -rf ~/.agents/skills/dialectica
cp -R dialectica ~/.agents/skills/dialectica
```

输入 `$dialectica`、从 `/skills` 中选择 **Dialectica**，或依靠自动语义激活即可。*（旧版 `~/.codex/skills/dialectica` 亦可兼容。）*

</details>

<details>
<summary><strong>Claude Code 及其他兼容 Agent Skills 的客户端</strong></summary>

```bash
git clone --depth 1 https://github.com/Rockiez/dialectica.git
cd dialectica

mkdir -p ~/.claude/skills
rm -rf ~/.claude/skills/dialectica
cp -R dialectica ~/.claude/skills/dialectica
```

输入 `/dialectica` 调用，完整遵循开放的 [Agent Skills 规范](https://agentskills.io/specification)。

</details>

### 装完立刻试这 3 句（10 秒体感差距）

```text
1. 开启一场针锋相对的实战对抗（直接亮剑理论 + 赛后六维诊断与微练习）：
   /dialectica 开一场结构化辩论：「强 AI 开源利大于弊」，我持正方。对手给我攻击压力 9、Steelman 3、理论烈度 5，实战中直接亮剑理论，赛后给我非打分六维诊断和 5 分钟微练习。

2. 用双电子僧侣撞开争论僵局（还可挑一位电子僧侣直接单挑）：
   关于「算法推荐到底在赋能还是驯化人的自由意志」，启动双电子僧侣隔离对撞，不要折中；撞完后让我和其中一位电子僧侣打一场。

3. 复盘沉淀为显影画布与持久化知识库：
   把刚才的讨论整理成 Karpathy LLM Wiki，同步到我的 Notion / Google Drive，并生成交互式思辨显影画布 HTML。
```

---

## Dialectica 绝不做什么

- **绝不是辩论赛评分裁判**：永远不会给你打 `8.5/10`、列评分表或宣判正反方胜负——而是用逐字锚定的六维结构承压诊断和 5 分钟靶向微练习帮你真正升级。
- **绝不是空洞掉书袋的哲学词典**：严禁拿哲学家名字和黑话压人（严守删除测试），但也不再藏拙——实战交锋中直接把高杠杆理论机制织进锋利白话里，让你每场都学到新武器。
- **绝不是顺从讨好型助手**：如果你想听「你说的很有道理」或「正反两面各有优劣」，普通聊天已经够用了。

核心能力 **100% 纯 Markdown 运行、零 Python/Node 依赖**；即使处于离线无搜索、无 Subagent、无 Obsidian 或无云端插件的环境，也能完整优雅降级——详见 [完整规格与优雅降级矩阵](dialectica/README.md#graceful-degradation-matrix)。

---

## 工程架构与 516 项自动化验证

<details>
<summary><strong>技能包目录结构（15 项核心交付件）</strong></summary>

```text
dialectica/
├── SKILL.md                                  # 核心内核 (<150 行)：RL-1..RL-6、球童路由与实战亮剑
├── README.md                                 # 契约锁定的双平台技术规格与降级矩阵
├── agents/openai.yaml                        # Codex 界面元数据、主色 (#B5432A) 与隐式触发策略
├── references/
│   ├── instruments/
│   │   ├── 01-semiotic-unpack.md             # 仪器 01：符号与语用解包
│   │   ├── 02-mediation-trace.md             # 仪器 02：条件化与技术/历史中介追踪
│   │   ├── 03-immanent-break.md              # 仪器 03：内在批判与系统反馈
│   │   ├── 04-second-order.md                # 仪器 04：二阶观察与陈述位置
│   │   ├── 05-reframe-engine.md              # 仪器 05：问题域重构与概念工程
│   │   └── 06-electric-monks.md              # 仪器 06：双电子僧侣隔离对撞协议
│   ├── sparring-protocol.md                  # 实战擂台引擎：3 赛制、六轴调控、直接亮剑、六维诊断与 5 分钟微练习
│   ├── sourcing-protocol.md                  # 开放思想溯源协议（3 道准入闸门 + 4 级认识论标签）
│   └── wiki-schema.md                        # Karpathy LLM Wiki、跨会话云端同步 (§9) 与 Canvas 1.0
├── templates/dialectical-lens.html           # 零 CDN 交互式思辨显影画布模板
└── demo/
    ├── dialectical-lens-demo.html            # 3 套预设交互实机 Demo（同步托管于 docs/index.html）
    └── sample-dialectica.canvas              # 17 节点 / 15 边 Obsidian JSON Canvas 1.0 示范画布
```

- `.agents/skills/dialectica/` — 与 `dialectica/` 逐字节一致的物理镜像（零软链接），供工作区自动发现。
- `tests/` — `170` 项单元测试 + `346` 项 Tiers 1–5 端到端与对抗测试 + `30` 项防空转变异验证套件。
- 设计规范与架构契约：[`DESIGN.md`](DESIGN.md) · [`PROJECT.md`](PROJECT.md) · [`TEST_INFRA.md`](TEST_INFRA.md) · [`TEST_READY.md`](TEST_READY.md)。

</details>

<details>
<summary><strong>运行 516 项自动化验证套件</strong></summary>

```bash
# 单元测试（170 项；需 Python 3.11+、PyYAML 及用于 M4 UI 测试的 Playwright）
DIALECTICA_SKILL_DIR="$(pwd)/dialectica" python3 -m unittest discover -s tests/unit -p 'test_m*.py'

# 完整 Tiers 1-5 端到端与对抗测试（346 项；需 Playwright Chromium/Firefox）
DIALECTICA_TARGET_ROOT="$(pwd)" python3 tests/e2e/run_e2e.py --tier 1-5
```

</details>

---

<div align="center">
<sub>MIT License · 献给宁愿掀翻糟糕框架、也不愿在被操纵的辩题里赢下 8.5 分的思考者。</sub>
</div>
