"""Markdown, Obsidian hygiene, 1-hop link, and semantic protocol validators."""

from __future__ import annotations

import datetime
import re
from pathlib import Path
from typing import Any

from .paths import FOUR_EPISTEMIC_TAGS, REQUIRED_NINE_LINKS
from .yaml_validator import strip_fenced_blocks, validate_wiki_frontmatter

MD_LINK_RE = re.compile(
    r"(?<!!)\[[^\]]*\]\(\s*(?:<([^>\r\n]+)>|([^)\s]+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)\r\n]*\)))?\s*\)"
)
MD_REF_DEF_RE = re.compile(
    r"(?m)^[ ]{0,3}\[[^\]\r\n]+\]:[ \t]*(?:<([^>\r\n]+)>|(\S+))"
    r"(?:[ \t]+(?:\"[^\"]*\"|'[^']*'|\([^)\r\n]*\)))?[ \t]*$"
)
INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)(?:[^\n]*?)(?<!`)\1(?!`)")
LOG_ENTRY_RE = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\] (ingest|query|lint) \| \S.*$")
PROSE_TAG_RE = re.compile(r"(?<![\w/&#\\])(?:\\\\)*#([A-Za-z0-9_/-]+)")
HEX_COLOR_TOKEN_RE = re.compile(r"^[0-9A-Fa-f]{3}$|^[0-9A-Fa-f]{6}$|^[0-9A-Fa-f]{8}$")
HEX_COLOR_CONTEXT_RE = re.compile(
    r"(?:color|colors|hex|rgb|色|配色|颜色|#[0-9A-Fa-f]{6}\s+)\W*$",
    re.IGNORECASE,
)
GFM_TABLE_SEP_RE = re.compile(
    r"^\s*(?:\|\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\||\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?)\s*$"
)
ORDINAL_NOUN_PREFIX_RE = re.compile(
    r"(?:"
    r"\b(?:Lens|Annotation|Reframe|Case|Stage|Phase|Gate|Rule|Item|Note|Step|Turn|Monk|"
    r"Preset|Prompt|Instrument|Passage|Paragraph|Node|Edge|Tier|Issue|Ref|Section|Part|No\.?)"
    r"|第|滤镜|注记|批注|案例|阶段|步骤|门禁|规则|条目|节点|电子僧侣|仪器|回合|编号"
    r")\s*$",
    re.IGNORECASE,
)
NEGATION_LINE_RE = re.compile(
    r"禁止|严禁|拒斥|绝不|不得|不要|不打分|零打分|无打分|拒绝|反例|坏例|避免|"
    r"不设|不进行|不作|不判|不宣布|无评分|无胜负|零评分|摒弃|不是|"
    r"\bNEVER\b|\bNO\s+(?:SCOR|WIN|VERDICT|GRAD|POINT)|\bforbid|\brefuse|\bprohibit|"
    r"\bzero\b|\bdo\s+not\b|\bdon't\b|\bwithout\b|\bavoid\b|\breject\b|\bban\b|\bnon-|"
    r"\banti-?pattern|\bFAIL\b|❌",
    re.IGNORECASE,
)
DOC_REMEDIATION_LINE_RE = re.compile(
    r"清零|清除|删去|剥离|杜绝|滑落|反模式|陷阱|滑入|复发|非折中|零折中|无折中|"
    r"禁用|庸俗折中审查|抹平矛盾|"
    r"(?:滑落|折中|平滑|违规的?|阿谀|RL-?[1-6]\s*)风险|"
    r"(?:折中|骑墙|滑落|平衡点」?)话术|"
    r"\brelapse\b|\bstrip\b|\bpurge\b|\beliminate\b|"
    r"(?<!/)\bbad(?:\s*/|\s+(?:examples?|cases?|outputs?|relapses?)\b)|\bwrong\s+(?:examples?|outputs?)\b",
    re.IGNORECASE,
)
AFFIRMATIVE_SCOREBOARD_RE = re.compile(
    r"评分标准|满分\s*100|得分计算|本轮得分|宣布获胜|裁定胜负|正方胜出|反方胜出|"
    r"电子僧侣[甲乙AB]胜出|最终获胜方|rubric.*points|award.*score|declare.*winner|"
    r"\bscore\s*[:=]\s*\d|\bwinner\s*[:=]|得分\s*[:：]\s*\d|评分\s*[:：]\s*\d|"
    r"胜方\s*[:：]|\b\d+(?:\.\d+)?\s*/\s*(?:10|100)\b|\belo\b",
    re.IGNORECASE,
)
ARTIFACT_SCOREBOARD_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*/\s*(?:10|100)\b|本轮得分|得分\s*[:：]?\s*\d|满分\s*100|"
    r"评分\s*[:：]?\s*\d|正方胜出|反方胜出|电子僧侣[甲乙AB]胜出|宣布获胜|裁定胜负|"
    r"\bscore\s*[:=]\s*\d|\bwinner\s*[:=]\s*\S|\belo\b|\b(?:monk\s*[ab]\s+wins)\b",
    re.IGNORECASE,
)
AFFIRMATIVE_COMPROMISE_RE = re.compile(
    r"取折中方案|请各退一步|find a balanced middle ground|synthesize a 50/50 compromise|"
    r"双方各打五十大板作为结论|"
    r"双方(?:都有|各有)道理|有利有弊|各有利弊|寻找.{0,16}平衡点|找到.{0,16}平衡点|"
    r"取长补短|兼顾两者|strike a balance|both sides have (?:a |valid )?points?|"
    r"best of both worlds|50/50 compromise|nuanced compromise|middle ground",
    re.IGNORECASE,
)


def strip_code_spans_and_fences(text: str) -> str:
    """Strip fenced code blocks AND inline backtick code spans."""
    no_fences = strip_fenced_blocks(text)
    return INLINE_CODE_RE.sub("", no_fences)


def extract_markdown_links(text: str, *, include_fences: bool = False) -> list[str]:
    """Return raw link targets from CommonMark inline links and reference link definitions."""
    src = text if include_fences else strip_code_spans_and_fences(text)
    if not include_fences:
        src = re.sub(r"<!--.*?-->", "", src, flags=re.DOTALL)
    targets: list[str] = []
    for m in MD_LINK_RE.finditer(src):
        tgt = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
        if tgt:
            targets.append(tgt)
    for m in MD_REF_DEF_RE.finditer(src):
        tgt = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
        if tgt:
            targets.append(tgt)
    return targets


def is_external_or_anchor(target: str) -> bool:
    low = target.lower()
    return (
        low.startswith("http://")
        or low.startswith("https://")
        or low.startswith("mailto:")
        or target.startswith("#")
    )


def validate_skill_links(skill_text: str, skill_root: Path) -> tuple[bool, list[str]]:
    """Enforce Contract #1: all 9 exact 1-hop relative Markdown links, zero bad prefixes, zero dangling targets."""
    errors: list[str] = []
    no_fences = strip_fenced_blocks(skill_text)

    # Check forbidden hardcoded host paths or bad prefixes anywhere outside fences
    bad_patterns = [
        (r"/home/antigravity", "Hardcoded '/home/antigravity' host path in SKILL.md"),
        (r"/Users/", "Hardcoded '/Users/' host path in SKILL.md"),
        (r"[A-Za-z]:\\", "Hardcoded Windows drive path in SKILL.md"),
        (r"references\\instruments\\", "Backslash path separator in SKILL.md"),
        (r"\.agents/skills/dialectica/(?:references|templates|demo)/", "Prefixed '.agents/skills/dialectica/' link in SKILL.md"),
    ]
    for pat, msg in bad_patterns:
        if re.search(pat, no_fences):
            errors.append(msg)

    # Inspect every extracted markdown link target
    links = extract_markdown_links(skill_text, include_fences=False)
    forbidden_indirection = {
        "references/README.md",
        "references/instruments/README.md",
        "references/index.md",
    }
    local_link_targets: set[str] = set()

    for tgt in links:
        if is_external_or_anchor(tgt):
            continue
        clean = tgt.split("#", 1)[0]
        if clean.startswith("/"):
            errors.append(f"SKILL.md link must not start with '/': {tgt}")
            continue
        if clean.startswith("file://") or clean.startswith("~/"):
            errors.append(f"SKILL.md link must be relative to skill root, got {tgt}")
            continue
        if "\\" in clean:
            errors.append(f"SKILL.md link must use forward slashes, got {tgt}")
            continue
        if ".." in Path(clean).parts:
            errors.append(f"SKILL.md link must not traverse '..': {tgt}")
            continue
        if clean.startswith(".agents/skills/dialectica/") or clean.startswith("dialectica/"):
            errors.append(f"SKILL.md link must be relative to skill root (no wrapper prefix): {tgt}")
            continue
        if clean in forbidden_indirection:
            errors.append(f"SKILL.md must not use 2-hop indirection index file: {tgt}")
            continue

        norm = clean[2:] if clean.startswith("./") else clean
        local_link_targets.add(norm)

        resolved = skill_root / norm
        if not resolved.exists():
            errors.append(f"SKILL.md local link target does not exist on disk: {tgt} -> {resolved}")

    # Enforce that ALL 9 frozen paths appear as actual local relative Markdown link targets
    for req in REQUIRED_NINE_LINKS:
        if req not in local_link_targets:
            errors.append(
                f"SKILL.md missing required 1-hop relative Markdown link target [label]({req})"
            )

    # Also detect bad-prefixed bare path references inside link syntax
    if re.search(r"\((?:/references/|\.\./references/|dialectica/references/)", no_fences):
        errors.append("SKILL.md contains non-skill-root-relative path prefix inside link parentheses")

    return len(errors) == 0, errors


def _resolve_contained_stepwise(
    base_dir: Path, rel_path: str, skill_root_resolved: Path
) -> tuple[bool, Path]:
    """Walk rel_path segment-by-segment ensuring NO intermediate step leaves skill_root_resolved."""
    cur = base_dir.resolve()
    if not cur.is_relative_to(skill_root_resolved):
        return False, cur
    for seg in rel_path.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            cur = cur.parent
        else:
            cur = (cur / seg).resolve()
        if not cur.is_relative_to(skill_root_resolved):
            return False, cur
    return True, cur


def validate_local_markdown_links(doc_text: str, doc_path: Path, skill_root: Path) -> tuple[bool, list[str]]:
    """Verify all local markdown links in a doc resolve cleanly strictly inside skill_root without escaping."""
    errors: list[str] = []
    skill_root_resolved = skill_root.resolve()
    for tgt in extract_markdown_links(doc_text, include_fences=False):
        if is_external_or_anchor(tgt):
            continue
        clean = tgt.split("#", 1)[0]
        if not clean:
            continue
        if clean.startswith("/") or clean.startswith("file://") or clean.startswith("~/"):
            errors.append(f"{doc_path.name} contains absolute/non-relative local link: {tgt}")
            continue
        if "\\" in clean or re.match(r"^[A-Za-z]:", clean):
            errors.append(f"{doc_path.name} contains backslash/drive local link: {tgt}")
            continue
        cand1_in, cand1 = _resolve_contained_stepwise(doc_path.parent, clean, skill_root_resolved)
        cand2_in, cand2 = _resolve_contained_stepwise(skill_root, clean, skill_root_resolved)
        if not cand1_in and not cand2_in:
            errors.append(
                f"{doc_path.name} contains path-traversal local link escaping skill root: {tgt!r}"
            )
            continue
        if not ((cand1_in and cand1.exists()) or (cand2_in and cand2.exists())):
            errors.append(
                f"{doc_path.name} contains broken local link {tgt!r} "
                f"(checked {cand1} and {cand2} inside {skill_root_resolved})"
            )
    return len(errors) == 0, errors


def validate_log_entry(line: str) -> tuple[bool, list[str]]:
    """Validate Karpathy grepable log.md entry format and real ISO calendar date."""
    m = LOG_ENTRY_RE.fullmatch(line.strip())
    if not m:
        return False, [
            f"log.md entry does not match '## [YYYY-MM-DD] <ingest|query|lint> | <Title>': {line!r}"
        ]
    date_str = m.group(1)
    try:
        datetime.date.fromisoformat(date_str)
    except ValueError:
        return False, [
            f"log.md entry contains invalid calendar date {date_str!r}: {line!r}"
        ]
    return True, []


def _find_table_line_indices(lines: list[str]) -> set[int]:
    """Identify 0-based line indices belonging to bordered OR borderless GFM pipe tables."""
    table_idxs: set[int] = set()
    n = len(lines)
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            table_idxs.add(i)
        if GFM_TABLE_SEP_RE.match(line):
            table_idxs.add(i)
            if i > 0 and lines[i - 1].strip() and "|" in lines[i - 1]:
                table_idxs.add(i - 1)
            j = i + 1
            while j < n:
                sj = lines[j].strip()
                if not sj or "|" not in sj or sj.startswith("#"):
                    break
                table_idxs.add(j)
                j += 1
    return table_idxs


def validate_obsidian_markdown(
    raw: bytes | str,
    *,
    check_frontmatter: bool = False,
    allow_placeholders: bool = False,
    require_dialectica_tag: bool = False,
    allow_negated_examples: bool = False,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate Obsidian Markdown table escaping, tag hygiene, and optional Karpathy frontmatter."""
    errors: list[str] = []
    parsed: dict[str, Any] = {}

    if isinstance(raw, bytes):
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append("Markdown must not start with UTF-8 BOM")
            return False, errors, parsed
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"Markdown is not valid UTF-8: {exc}")
            return False, errors, parsed
    else:
        if raw.startswith("\ufeff"):
            errors.append("Markdown must not start with UTF-8 BOM")
            return False, errors, parsed
        text = raw

    body_text = text
    if check_frontmatter:
        ok_fm, fm_errs, fm_parsed = validate_wiki_frontmatter(
            text,
            allow_placeholders=allow_placeholders,
            require_dialectica_tag=require_dialectica_tag,
        )
        parsed["frontmatter"] = fm_parsed
        if not ok_fm:
            errors.extend(fm_errs)
        # Strip frontmatter from body scan
        if text.startswith("---\n") or text.startswith("---\r\n"):
            lines = text.splitlines()
            for i in range(1, len(lines)):
                if re.fullmatch(r"---\s*", lines[i]):
                    body_text = "\n".join(lines[i + 1 :])
                    break

    # Strip fenced code blocks and inline backticks BEFORE scanning tables and prose tags
    cleaned = strip_code_spans_and_fences(body_text)
    cleaned_lines = cleaned.splitlines()
    table_line_idxs = _find_table_line_indices(cleaned_lines)

    for idx0, line in enumerate(cleaned_lines):
        line_no = idx0 + 1
        s = line.strip()
        # 1) Markdown table rows (both bordered and borderless GFM pipe tables):
        #    reject unescaped '|' inside [[...]]
        if idx0 in table_line_idxs and "[[" in s:
            for m in re.finditer(r"\[\[([^\]]+)\]\]", s):
                inner = m.group(1)
                if re.search(r"(?<!\\)(?:\\\\)*\|", inner):
                    errors.append(
                        f"Line {line_no}: unescaped '|' inside wikilink [[{inner}]] in Markdown table row "
                        f"(must escape as [[Page\\|Alias]])"
                    )

        # 2) Prose tags: ignore Markdown headings and URLs; reject all-numeric #1234 tags
        if allow_negated_examples and NEGATION_LINE_RE.search(line):
            continue
        if s.startswith("#"):
            # Strip leading markdown heading markers `### ` before checking tags on heading line
            s_scan = re.sub(r"^#{1,6}\s+", "", s)
        else:
            s_scan = s
        # Strip ONLY Markdown link destinations `](...)` and raw URLs so parenthesized `(#2026)` is caught!
        s_scan = re.sub(r"\]\([^)]*\)", "]", s_scan)
        s_scan = re.sub(r"https?://\S+", "", s_scan)
        for tm in PROSE_TAG_RE.finditer(s_scan):
            tag = tm.group(1)
            # Skip 3/6/8-char hex colors with hex letters (e.g. #B5432A), or 6-digit all-numeric
            # hex codes ONLY when preceded within 24 chars by explicit color context.
            if HEX_COLOR_TOKEN_RE.fullmatch(tag) and any(c in "abcdefABCDEF" for c in tag):
                continue
            if re.fullmatch(r"[0-9]{6}", tag) and tm.group(0).startswith("#"):
                prefix_window = s_scan[max(0, tm.start() - 24) : tm.start()]
                if HEX_COLOR_CONTEXT_RE.search(prefix_window):
                    continue
            if re.fullmatch(r"\d+", tag):
                # Skip benign 1-2 digit ordinals immediately preceded by ordinal nouns (e.g. Lens #1)
                if (
                    len(tag) <= 2
                    and tm.group(0).startswith("#")
                    and ORDINAL_NOUN_PREFIX_RE.search(s_scan[: tm.start()])
                ):
                    continue
                errors.append(
                    f"Line {line_no}: Obsidian forbids all-numeric tag '#{tag}' (must contain non-digit char)"
                )

    return len(errors) == 0, errors, parsed


def scan_affirmative_scoreboard(text: str) -> list[str]:
    """Negation-aware anti-scoreboard scanner for specification/skill docs."""
    hits: list[str] = []
    cleaned = strip_fenced_blocks(text)
    for idx, line in enumerate(cleaned.splitlines(), start=1):
        if NEGATION_LINE_RE.search(line) or DOC_REMEDIATION_LINE_RE.search(line):
            continue
        m = AFFIRMATIVE_SCOREBOARD_RE.search(line)
        if m:
            hits.append(f"Line {idx}: affirmative scoreboard/verdict pattern {m.group(0)!r} in {line.strip()!r}")
    return hits


def scan_artifact_scoreboard(text: str) -> list[str]:
    """Strict anti-scoreboard scanner for rendered demo/canvas/wiki artifacts."""
    hits: list[str] = []
    for idx, line in enumerate(text.splitlines(), start=1):
        if NEGATION_LINE_RE.search(line):
            continue
        m = ARTIFACT_SCOREBOARD_RE.search(line)
        if m:
            hits.append(f"Line {idx}: scoreboard/verdict pattern {m.group(0)!r} in {line.strip()!r}")
    return hits


def scan_affirmative_compromise(text: str) -> list[str]:
    hits: list[str] = []
    cleaned = strip_fenced_blocks(text)
    for idx, line in enumerate(cleaned.splitlines(), start=1):
        if NEGATION_LINE_RE.search(line) or DOC_REMEDIATION_LINE_RE.search(line):
            continue
        m = AFFIRMATIVE_COMPROMISE_RE.search(line)
        if m:
            hits.append(f"Line {idx}: affirmative vulgar compromise directive {m.group(0)!r}")
    return hits


# ---------------------------------------------------------------------------
# Semantic Validators (Used by Tier 1 live checks AND Tier 2 dual-verification)
# ---------------------------------------------------------------------------

def validate_red_lines(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    # RL-1: Essentialism & Teleology
    if not (re.search(r"本质主义|essentialis", text, re.I) and re.search(r"目的论|teleolog", text, re.I)):
        errors.append("RL-1 missing essentialism and/or teleology rejection")
    # RL-2: Dogmatic referee & no scoring/verdict
    if not (
        re.search(r"独断裁判|绝对起点|dogmatic|arbiter|referee|God\s*Trick", text, re.I)
        and re.search(r"打分|判输赢|评分|scor|win.?loss|verdict", text, re.I)
    ):
        errors.append("RL-2 missing dogmatic referee / anti-scoring rejection")
    # RL-3: Transparent language
    if not re.search(r"透明语言|transparent\s+language|施为|performative", text, re.I):
        errors.append("RL-3 missing transparent language rejection")
    # RL-4: Linear moral attribution
    if not re.search(r"线性道德归因|道德归因|linear\s+moral|moral\s+attribution", text, re.I):
        errors.append("RL-4 missing linear moral attribution rejection")
    # RL-5: Scholastic authority bullying
    if not re.search(r"经院|权威压人|scholastic|authority|jargon|术语.*压", text, re.I):
        errors.append("RL-5 missing scholastic authority rejection")
    # RL-6: Vulgar compromise
    if not re.search(r"庸俗折中|vulgar\s+compromise|各打五十大板|有利有弊|both.?sides|平衡点", text, re.I):
        errors.append("RL-6 missing vulgar compromise rejection")
    # Pre-output self-check & recovery
    if not re.search(r"输出前|自检|self-?check|pre-?output|纠偏|恢复|recovery|重写", text, re.I):
        errors.append("Missing operational pre-output self-check / recovery directive")
    return len(errors) == 0, errors


def validate_caddie_routing(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not re.search(r"球童|Caddie|隐形路由|invisible\s+routing", text, re.I):
        errors.append("Missing Caddie invisible routing concept")
    if not re.search(r"1\s*[-–—~至到]\s*2|一到两|一两|最多\s*2", text, re.I):
        errors.append("Missing per-turn 1-2 instrument loading budget")

    states = [
        ("S1 Opening", r"开场|opening|\bS1\b"),
        ("S2 Provocation", r"对抗|深化|provocation|sparring|\bS2\b"),
        ("S3 Stuck/Dogmatic Loop", r"僵局|独断循环|stuck|dogmatic\s+loop|\bS3\b"),
        ("S4 Conceptual Collapse", r"塌缩|困惑|collapse|confusion|\bS4\b"),
        ("S5 Reflection", r"复盘|反观|reflection|\bS5\b"),
        ("S6 Deliberate Practice", r"刻意练习|deliberate\s+practice|micro.?drill|微练习|\bS6\b"),
        ("S7 Cross-Session", r"跨会话|cross.?session|\bS7\b"),
    ]
    for label, pat in states:
        if not re.search(pat, text, re.I):
            errors.append(f"Caddie routing missing state: {label}")

    if not re.search(r"化用优先|assimilation-?first|自然语言|日常语言", text, re.I):
        errors.append("Missing assimilation-first natural prose mandate")
    if not re.search(
        r"机械.*五阶|机械.*罗列|stage.?dump|dump.*all\s*5|全量.*五阶|禁止.*五步|不要.*第一步|按顺序堆砌|不机械",
        text,
        re.I,
    ):
        errors.append("Missing anti-mechanical-stage-dumping rule")
    return len(errors) == 0, errors


def validate_coaching_continuity(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    modes = [
        ("Opening", r"开场|opening"),
        ("Sparring", r"对抗|sparring|挑衅|反驳"),
        ("Reflection", r"复盘|reflection"),
        ("Deliberate Practice", r"刻意练习|微练习|drill|deliberate\s+practice"),
        ("Cross-Session", r"跨会话|cross.?session"),
    ]
    for label, pat in modes:
        if not re.search(pat, text, re.I):
            errors.append(f"Coaching continuity missing mode: {label}")

    if not re.search(
        r"不打分|零打分|禁止打分|拒绝.*打分|无打分|判输赢|no.?scor|no.?grad|no.?winner|win.?loss",
        text,
        re.I,
    ):
        errors.append("Coaching continuity missing explicit refusal of grading / win-loss verdicts")
    if not re.search(
        r"结构诊断|盲区|盲点|区分|思维轨迹|structural\s+diagnostic|blind.?spot|trace",
        text,
        re.I,
    ):
        errors.append("Coaching continuity missing structural diagnostics / blind-spot tracing")
    if not re.search(
        r"思辨|辩证|问题|张力|重构|追问|探索|dialectic|inquiry|tension|refram|question",
        text,
        re.I,
    ):
        errors.append("Coaching continuity missing dialectical inquiry / structural vitality orientation")
    return len(errors) == 0, errors


def validate_main_agent_invariant(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    has_phrase = bool(re.search(r"main-agent-reads-(?:skill|first)", text, re.I))
    has_main = bool(re.search(r"主代理|主会话|主\s*Agent|main[- ]agent", text, re.I))
    has_read = bool(
        re.search(
            r"自行读取|亲自读取|先.*(?:读取|加载)|必须.*(?:读|加载)|自行加载|亲自加载|"
            r"must\s+read|read.*itself|reads?[-\s]+(?:first|skill)|"
            r"不.*委派.*(?:读|加载)|do\s+not\s+delegate\s+reading",
            text,
            re.I,
        )
    )
    if not (has_phrase or (has_main and has_read)):
        errors.append("Missing Codex main-agent-reads-first invariant")
    return len(errors) == 0, errors


def validate_electric_monks_protocol(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not re.search(r"范式拆分|非对称|paradigm\s+split", text, re.I):
        errors.append("Instrument 6 missing Phase 1 Asymmetric Paradigm Splitting")
    if not re.search(r"隔离|平行|互不可见|hermetic|isolated", text, re.I):
        errors.append("Instrument 6 missing Phase 2 Hermetically Isolated Parallel Execution")
    if not (
        re.search(r"不可化约|irreducible", text, re.I)
        and re.search(r"共享.*前提|隐含前提|shared.*premise", text, re.I)
    ):
        errors.append("Instrument 6 missing Phase 3 Irreducible Axes & Shared Hidden Premises")
    if not re.search(r"代价|成本|accepted\s+cost", text, re.I):
        errors.append("Instrument 6 missing Explicitly Accepted Costs requirement")
    if not re.search(r"压力边界|失效边界|边界|stress\s+boundary", text, re.I):
        errors.append("Instrument 6 missing Stress Boundary requirement")
    # 3-tier degradation
    if not re.search(r"subagent|子代理|原生.*子代理|native\s+subagent", text, re.I):
        errors.append("Instrument 6 missing Tier 1 native isolated subagent mode")
    if not re.search(r"CLI|subprocess|子进程|codex\s+exec", text, re.I):
        errors.append("Instrument 6 missing Tier 2 CLI subprocess degradation")
    if not re.search(
        r"单上下文盲协议|Single-?Context\s+Blind-?Protocol|认知隔离|Quarantine",
        text,
        re.I,
    ):
        errors.append("Instrument 6 missing Tier 3 Single-Context Blind-Protocol Fallback")
    ok_ma, errs_ma = validate_main_agent_invariant(text)
    if not ok_ma:
        errors.extend(errs_ma)
    return len(errors) == 0, errors


def validate_sourcing_gates(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not re.search(r"开放|无上限|无限|unbounded|非穷尽|non-exhaustive", text, re.I):
        errors.append("sourcing-protocol.md missing open/unbounded resource compass declaration")
    if not re.search(r"非前现代门禁|Non-?Premodern\s+Gate|门禁\s*1|Gate\s*1", text, re.I):
        errors.append("sourcing-protocol.md missing Gate 1 (Non-Premodern Gate)")
    if not re.search(r"结构杠杆门禁|Structural\s+Leverage\s+Gate|门禁\s*2|Gate\s*2", text, re.I):
        errors.append("sourcing-protocol.md missing Gate 2 (Structural Leverage Gate)")
    if not re.search(r"删除测试|Deletion\s+Test", text, re.I):
        errors.append("sourcing-protocol.md missing Deletion Test under Gate 2")
    if not re.search(
        r"化用优先|实证保真|Assimilation-?First|Empirical\s+Fidelity|门禁\s*3|Gate\s*3",
        text,
        re.I,
    ):
        errors.append("sourcing-protocol.md missing Gate 3 (Assimilation-First & Empirical Fidelity)")
    pass_count = len(re.findall(r"\bPASS\b|通过\s*示例|通过例", text))
    fail_count = len(re.findall(r"\bFAIL\b|拦截\s*示例|驳回\s*示例|不通过", text))
    if pass_count < 3:
        errors.append(f"sourcing-protocol.md needs >= 3 worked PASS examples (found {pass_count})")
    if fail_count < 3:
        errors.append(f"sourcing-protocol.md needs >= 3 worked FAIL examples (found {fail_count})")
    return len(errors) == 0, errors


def validate_sourcing_retrieval(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    required_endpoints = [
        ("SEP", r"\bSEP\b|Stanford\s+Encyclopedia|plato\.stanford\.edu"),
        ("IEP", r"\bIEP\b|Internet\s+Encyclopedia|iep\.utm\.edu"),
        ("CrossRef", r"\bCrossRef\b|api\.crossref\.org|crossref\.org"),
        ("OpenAlex", r"\bOpenAlex\b|api\.openalex\.org|openalex\.org"),
        ("arXiv", r"\barXiv\b|export\.arxiv\.org|arxiv\.org"),
        ("PhilPapers", r"\bPhilPapers\b|philpapers\.org"),
        ("PhilArchive", r"\bPhilArchive\b|philarchive\.org"),
    ]
    for name, pat in required_endpoints:
        if not re.search(pat, text, re.I):
            errors.append(f"sourcing-protocol.md missing academic endpoint: {name}")

    if not re.search(r"3\s*(?:秒|s\b|sec)", text, re.I):
        errors.append("sourcing-protocol.md missing arXiv <=1 req / 3s polite rate limit")
    if not re.search(r"403|Cloudflare", text, re.I):
        errors.append("sourcing-protocol.md missing PhilPapers HTTP 403 / Cloudflare caveat")
    if not re.search(
        r"非同行评审|未经同行评审|未.*同行评审|not\s+peer.?reviewed|unrefereed|预印本|preprint",
        text,
        re.I,
    ):
        errors.append("sourcing-protocol.md missing PhilArchive/arXiv unrefereed preprint caveat")

    for tag in FOUR_EPISTEMIC_TAGS:
        if tag not in text:
            errors.append(f"sourcing-protocol.md missing exact epistemic attribution tag: {tag}")

    if not (
        re.search(r"Antigravity", text, re.I)
        and re.search(r"Codex", text, re.I)
        and re.search(r"离线|offline|气隙|air-?gapped|无网|沙箱|sandbox", text, re.I)
    ):
        errors.append("sourcing-protocol.md missing Antigravity / Codex / Offline degradation matrix")

    return len(errors) == 0, errors


def validate_wiki_schema_doc(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    # 3 Karpathy layers + immutable raw/
    if not (
        re.search(r"raw/", text)
        and re.search(r"不可变|只读|immutable|read-?only|永不修改", text, re.I)
    ):
        errors.append("wiki-schema.md missing immutable raw/ layer rule")
    for subdir in ("sources/", "concepts/", "mediations/", "aporias/", "reframings/"):
        if subdir not in text:
            errors.append(f"wiki-schema.md missing wiki/{subdir} directory")
    # 2 nav files
    if "index.md" not in text:
        errors.append("wiki-schema.md missing index.md navigation catalog")
    if "log.md" not in text:
        errors.append("wiki-schema.md missing log.md chronological log")
    # 3 ops
    if not re.search(r"\bIngest\b|摄入", text, re.I):
        errors.append("wiki-schema.md missing Ingest operation")
    if not (re.search(r"\bQuery\b|查询", text, re.I) and re.search(r"file-?back|回写|归档回写", text, re.I)):
        errors.append("wiki-schema.md missing Query + file-back operation")
    if not re.search(r"\bLint\b|巡检|体检", text, re.I):
        errors.append("wiki-schema.md missing Lint operation")
    # No-Obsidian fallback
    if not (re.search(r"Mermaid", text, re.I) and "dialectical-lens.html" in text):
        errors.append("wiki-schema.md missing no-Obsidian fallback (Mermaid + dialectical-lens.html)")
    return len(errors) == 0, errors
