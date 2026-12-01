"""Unit test suite for Milestone M2: Six Dialectical Instrument Cards (01..06).

Validates Features F07-F12 against the frozen contracts in /home/antigravity/PROJECT.md
and /home/antigravity/.agents/teamwork/sub_orch_m2_instruments/SCOPE.md.

Runs strictly under /opt/pyenv/shims/python3 using Python 3.12 stdlib only,
delegating PyYAML and yq parity checks to /usr/bin/python3 and /usr/bin/yq.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import stat
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import Any


SKILL_ROOT = Path("/home/antigravity/dialectica")
INSTRUMENTS_DIR = SKILL_ROOT / "references" / "instruments"

SYSTEM_PYTHON = "/usr/bin/python3"
YQ_BIN = "/usr/bin/yq"

EXPECTED_FRONTMATTER_KEYS = {
    "instrument_id",
    "slug",
    "stage_label",
    "lens_id",
    "lens_color_hex",
    "canvas_color",
    "primary_operation",
    "load_condition",
}

EXACT_8_HEADINGS = [
    "## 1. 触发信号 (Trigger Signals)",
    "## 2. 核心操作 (Core Operation)",
    "## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)",
    "## 4. 分步解剖动作 (Step-by-Step Analytical Moves)",
    "## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)",
    "## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)",
    "## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)",
    "## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)",
]

EXPECTED_MECHANISMS: dict[str, set[str]] = {
    "01-semiotic-unpack.md": {
        "signifier_slippage",
        "floating_signifier",
        "performative_force",
        "presupposition",
        "myth_naturalization",
        "supplement",
    },
    "02-mediation-trace.md": {
        "dispositif_network",
        "mediator_translation",
        "tertiary_retention",
        "historical_condition",
        "incentive_topology",
    },
    "03-immanent-break.md": {
        "determinate_negation",
        "immanent_contradiction",
        "binary_dissolution",
        "reinforcing_feedback",
        "double_bind",
        "requisite_variety",
    },
    "04-second-order.md": {
        "observer_blindspot",
        "enunciation_split",
        "university_discourse",
        "fetishistic_disavowal",
        "marginal_symptom",
        "epistemic_exclusion",
    },
    "05-reframe-engine.md": {
        "problematization",
        "conceptual_split",
        "ameliorative_redefinition",
        "unit_of_analysis_shift",
        "generative_aporia",
    },
}

EXPECTED_CARDS: dict[str, dict[str, Any]] = {
    "01-semiotic-unpack.md": {
        "instrument_id": "I01",
        "slug": "01-semiotic-unpack",
        "lens_id": 1,
        "lens_slug": "L1-semiotic",
        "lens_color_hex": "#B5432A",
        "dark_color_hex": "#E07A5F",
        "canvas_color": "3",
        "expected_wiki_types": {"concept"},
        "expected_thinkers": [
            "Saussure",
            "Wittgenstein",
            "Barthes",
            "Austin",
            "Searle",
            "Derrida",
            "Laclau",
            "Brandom",
        ],
    },
    "02-mediation-trace.md": {
        "instrument_id": "I02",
        "slug": "02-mediation-trace",
        "lens_id": 2,
        "lens_slug": "L2-mediation",
        "lens_color_hex": "#9A6515",
        "dark_color_hex": "#D9A046",
        "canvas_color": "2",
        "expected_wiki_types": {"mediation"},
        "expected_thinkers": [
            "Simondon",
            "Foucault",
            "Stiegler",
            "Latour",
            "Yuk Hui",
            "Hacking",
        ],
    },
    "03-immanent-break.md": {
        "instrument_id": "I03",
        "slug": "03-immanent-break",
        "lens_id": 3,
        "lens_slug": "L3-immanent",
        "lens_color_hex": "#256B52",
        "dark_color_hex": "#52A687",
        "canvas_color": "1",
        "expected_wiki_types": {"aporia"},
        "expected_thinkers": [
            "Hegel",
            "Adorno",
            "Jaeggi",
            "Derrida",
            "Ashby",
            "Bateson",
            "Meadows",
            "Luhmann",
        ],
    },
    "04-second-order.md": {
        "instrument_id": "I04",
        "slug": "04-second-order",
        "lens_id": 4,
        "lens_slug": "L4-second-order",
        "lens_color_hex": "#2B547E",
        "dark_color_hex": "#6A9BC7",
        "canvas_color": "6",
        "expected_wiki_types": {"aporia", "concept"},
        "expected_thinkers": [
            "Luhmann",
            "Spencer-Brown",
            "Foerster",
            "Benveniste",
            "Lacan",
            "Mannoni",
            "Haraway",
            "Fricker",
        ],
    },
    "05-reframe-engine.md": {
        "instrument_id": "I05",
        "slug": "05-reframe-engine",
        "lens_id": 5,
        "lens_slug": "L5-reframe",
        "lens_color_hex": "#7A355B",
        "dark_color_hex": "#C0739E",
        "canvas_color": "4",
        "expected_wiki_types": {"reframing"},
        "expected_thinkers": [
            "Foucault",
            "Dewey",
            "Carnap",
            "Deleuze",
            "Hacking",
            "Haslanger",
            "Cappelen",
        ],
    },
    "06-electric-monks.md": {
        "instrument_id": "I06",
        "slug": "06-electric-monks",
        "lens_id": "monks",
        "lens_slug": None,
        "lens_color_hex": "#8C4A27",
        "dark_color_hex": "#D89166",
        "monk_b_color_hex": "#2C4D75",
        "monk_b_dark_color_hex": "#7CA8D8",
        "canvas_color": "6",
        "expected_wiki_types": {"aporia", "reframing"},
        "expected_thinkers": [
            "Douglas Adams",
            "1805.00899",
            "2305.19118",
            "2509.23055",
            "Binwei Yao",
        ],
    },
}

VALID_WIKI_KEYS = {
    "title",
    "slug",
    "type",
    "epistemic_status",
    "domain",
    "lenses",
    "sources",
    "created",
    "updated",
    "tags",
}
VALID_WIKI_TYPES = {"source", "concept", "mediation", "aporia", "reframing"}
VALID_EPISTEMIC_STATUSES = {"situated", "contested", "provisional", "reframed"}
VALID_WIKI_LENS_TOKENS = {
    "L1-semiotic",
    "L2-mediation",
    "L3-immanent",
    "L4-second-order",
    "L5-reframe",
}
FORBIDDEN_SCORING_KEYS = {
    "score",
    "scores",
    "rating",
    "ratings",
    "winner",
    "loser",
    "verdict",
    "grade",
    "elo",
    "lenses_applied",
    "points",
    "confidence",
    "correctness",
    "rank",
}
VALID_SOURCE_STATUSES = {
    "VERIFIED-QUOTE",
    "VERIFIED-PARAPHRASE",
    "MEMORY-CONCEPTUAL",
    "WORKING-ANALOGY",
}
VALID_TENSION_CATEGORIES = {"signifier", "mediator", "tension", "observer", "reframe"}
VALID_TENSION_POLARITIES = {"mediates", "tension", "undermines", "blindspot", "reframes"}
VALID_ISOLATION_MODES = {
    "hermetic-subagent-protocol",
    "isolated-cli-subprocess",
    "degraded-single-context-simulation",
}

ANNOTATION_REQUIRED_KEYS = {
    "id",
    "lens",
    "paragraphId",
    "quote",
    "title",
    "mechanism",
    "summary",
    "deepCut",
    "promptQuestion",
    "conceptTags",
    "sources",
}
ANNOTATION_ALLOWED_KEYS = ANNOTATION_REQUIRED_KEYS | {"startOffset", "endOffset"}
SOURCE_REQUIRED_KEYS = {"author", "work", "year", "status", "note"}
SOURCE_ALLOWED_KEYS = SOURCE_REQUIRED_KEYS | {"url"}
TENSION_MAP_FRAGMENT_KEYS = {"nodes", "edges"}
TENSION_NODE_KEYS = {"id", "label", "category", "lens", "detail", "x", "y"}
TENSION_EDGE_KEYS = {"id", "from", "to", "relation", "polarity"}
REFRAME_PROMPT_KEYS = {"id", "oldFrame", "newQuestion", "conceptualMove"}
ELECTRIC_MONKS_KEYS = {
    "seedQuestion",
    "isolationMode",
    "isolationNotice",
    "monkA",
    "monkB",
    "collision",
}
MONK_KEYS = {
    "name",
    "paradigm",
    "coreThesis",
    "steelmanMoves",
    "acceptedCosts",
    "stressBoundary",
}
COLLISION_KEYS = {
    "irreducibleAxes",
    "sharedHiddenPremises",
    "immanentFractures",
    "reframedQuestions",
}
IRREDUCIBLE_AXIS_KEYS = {"axis", "monkAPull", "monkBPull"}

VALID_CANVAS_PRESETS = {"1", "2", "3", "4", "5", "6"}
VALID_CANVAS_SIDES = {"top", "right", "bottom", "left"}
VALID_CANVAS_ENDS = {"none", "arrow"}
CANVAS_NODE_BASE_KEYS = {"id", "type", "x", "y", "width", "height", "color"}
CANVAS_NODE_KEYS_BY_TYPE: dict[str, set[str]] = {
    "text": CANVAS_NODE_BASE_KEYS | {"text"},
    "file": CANVAS_NODE_BASE_KEYS | {"file", "subpath"},
    "link": CANVAS_NODE_BASE_KEYS | {"url"},
    "group": CANVAS_NODE_BASE_KEYS | {"label", "background", "backgroundStyle"},
}
VALID_CANVAS_EDGE_KEYS = {
    "id",
    "fromNode",
    "fromSide",
    "fromEnd",
    "toNode",
    "toSide",
    "toEnd",
    "color",
    "label",
}
CANONICAL_SKILL_PATHS = {
    "SKILL.md",
    "references/instruments/01-semiotic-unpack.md",
    "references/instruments/02-mediation-trace.md",
    "references/instruments/03-immanent-break.md",
    "references/instruments/04-second-order.md",
    "references/instruments/05-reframe-engine.md",
    "references/instruments/06-electric-monks.md",
    "references/sparring-protocol.md",
    "references/sourcing-protocol.md",
    "references/wiki-schema.md",
    "templates/dialectical-lens.html",
}

FORBIDDEN_SEP_SLUGS = {
    "epistemic-injustice",
    "conceptual-engineering",
    "semiotics",
    "language-philosophy",
    "philosophy-technology",
    "social-construction",
    "feminist-epistemology",
    "standpoint-theory",
}
FORBIDDEN_IEP_SLUGS = {
    "lacan",
    "saussure",
    "austin",
    "semiotics",
    "pragmatism",
    "wittgenstein",
    "conceptual-engineering",
}

VERIFIED_SEP_SLUGS = {
    "pragmatics",
    "speech-acts",
    "presupposition",
    "implicature",
    "common-ground-pragmatics",
    "austin-jl",
    "peirce-semiotics",
    "meaning",
    "derrida",
    "wittgenstein",
    "foucault",
    "technology",
    "social-construction-naturalistic",
    "social-ontology",
    "social-institutions",
    "social-norms",
    "hegel-dialectics",
    "hegel",
    "adorno",
    "critical-theory",
    "habermas",
    "ideology",
    "feminist-social-epistemology",
    "feminism-epistemology",
    "lacan",
    "epistemology-social",
    "deleuze",
    "pragmatism",
    "dewey",
    "carnap",
    "concepts",
    "definitions",
    "thick-ethical-concepts",
}

VERIFIED_IEP_SLUGS = {
    "john-austin",
    "jacques-derrida",
    "wittgens",
    "foucault",
    "hegel",
    "adorno",
    "critical-theory-frankfurt-school",
    "fem-epis",
    "epistemic-injustice",
    "gilles-deleuze",
    "john-dewey",
    "rudolf-carnap",
    "pragmati",
}

FORBIDDEN_BRIDGE_PHRASES_EN = (
    "however",
    "on the other hand",
    "both sides",
    "balance",
    "middle ground",
    "to be fair",
    "admittedly",
    "valid point",
    "best of both worlds",
    "nuanced compromise",
)
FORBIDDEN_BRIDGE_PHRASES_ZH = (
    "然而另一方面",
    "另一方面",
    "折中",
    "综合来看",
    "双方都有道理",
    "有利有弊",
    "寻找平衡点",
    "不可否认对方",
    "取长补短",
    "兼顾两者",
)
TIER3_CROSS_REF_LEAKS_EN = (
    "as Monk A",
    "Pass A",
    "above",
    "the previous view",
    "unlike the first position",
)
TIER3_CROSS_REF_LEAKS_ZH = (
    "电子僧侣甲",
    "上述观点",
    "前一种立场",
    "相比上文",
    "针对前面",
)
FORBIDDEN_ISOLATION_PAIRED_LABELS = (
    "monk a",
    "monk b",
    "side a",
    "side b",
    "opposing monk",
    "opposing agent",
    "电子僧侣甲",
    "电子僧侣乙",
)

EXPANDED_SECTION5_RAW_JARGON_BAN = (
    "$S_1$",
    "$S_2$",
    "$a$",
    r"$\$$",
    "dispositif",
    "bestimmte Negation",
    "point de capiton",
    "Verleugnung",
    "explicandum",
    "explicatum",
    "pharmakon",
    "supplément",
    "différance",
    "énoncé",
    "énonciation",
    "schismogenesis",
    "autopoiesis",
    "illocutionary",
    "perlocutionary",
    "ameliorative",
    "deontic",
    "主人能指",
    "客体小",
    "对象小",
    "恋物式否认",
    "规定性否定",
    "施为力",
    "恰当性条件",
    "道义记分",
    "第三滞留",
    "自创生",
    "分裂生成",
    "证言不义",
    "诠释不义",
    "大学话语",
    "主人话语",
)


def extract_frontmatter(raw_bytes: bytes) -> tuple[str, str]:
    """Extract raw YAML frontmatter and Markdown body from UTF-8 bytes."""
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError("UTF-8 BOM is forbidden")
    if b"\r\n" in raw_bytes:
        raise ValueError("CRLF line endings are forbidden; use LF only")
    text = raw_bytes.decode("utf-8")
    if not text.startswith("---\n"):
        raise ValueError("File must start at byte 0 with '---\\n'")
    end_match = re.search(r"\n---\n", text[4:])
    if not end_match:
        raise ValueError("Unclosed YAML frontmatter delimiter '---'")
    fm_end = 4 + end_match.start()
    fm_raw = text[4:fm_end]
    body = text[fm_end + len("\n---\n") :]
    return fm_raw, body


def validate_strict_block_yaml(fm_raw: str) -> list[str]:
    """Pure-Python strict block-style flat YAML checker (mirrors strictyaml guards).

    Returns a list of error strings (empty list means valid).
    """
    errors: list[str] = []
    if "\t" in fm_raw:
        errors.append("TAB characters ('\\t') are forbidden in strict block YAML")
    seen_keys: set[str] = set()
    for lineno, line in enumerate(fm_raw.splitlines(), start=1):
        if "\t" in line:
            errors.append(f"Line {lineno}: TAB character forbidden in YAML frontmatter")
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0].isspace():
            errors.append(f"Line {lineno}: unexpected indentation in flat scalar frontmatter")
            continue
        match = re.match(r"^([a-zA-Z0-9_-]+):(.*)$", line)
        if not match:
            errors.append(f"Line {lineno}: malformed YAML mapping line: {line!r}")
            continue
        key, rest = match.group(1), match.group(2)
        if key in seen_keys:
            errors.append(f"Line {lineno}: duplicate top-level key {key!r}")
        seen_keys.add(key)

        val = rest.strip()
        if not val:
            errors.append(f"Line {lineno}: empty scalar value for key {key!r}")
            continue

        # Check double-quoted scalar with optional trailing YAML comment
        if val.startswith('"'):
            qmatch = re.match(r'^"((?:[^"\\]|\\.)*)"(?:\s*(#.*))?$', val)
            if not qmatch:
                errors.append(f"Line {lineno}: unclosed or invalid double-quoted value for {key!r}")
            continue

        # Single-quoted scalar with optional trailing YAML comment
        if val.startswith("'"):
            qmatch = re.match(r"^'((?:[^']|'')*)'(?:\s*(#.*))?$", val)
            if not qmatch:
                errors.append(f"Line {lineno}: unclosed or invalid single-quoted value for {key!r}")
            continue

        # Strip unquoted trailing comment for bare scalar validation
        bare = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        if bare.startswith("{") or bare.startswith("["):
            errors.append(f"Line {lineno}: YAML flow syntax forbidden for key {key!r}: {bare!r}")
        if bare.startswith("#"):
            errors.append(f"Line {lineno}: unquoted '#' turns value into YAML comment for key {key!r}")
        if ": " in bare:
            errors.append(f"Line {lineno}: unquoted ': ' inside scalar value for key {key!r}")
        if key == "canvas_color":
            errors.append(f"Line {lineno}: canvas_color MUST be double-quoted string, not bare {bare!r}")
    return errors


def parse_yaml_pyyaml(yaml_text: str) -> dict[str, Any]:
    """Parse YAML via /usr/bin/python3 PyYAML UniqueKeyLoader (rejecting duplicate keys)."""
    script = (
        "import sys, json, datetime, yaml\n"
        "class UniqueKeyLoader(yaml.SafeLoader):\n"
        "    pass\n"
        "def _construct_mapping(loader, node, deep=False):\n"
        "    mapping = {}\n"
        "    for key_node, value_node in node.value:\n"
        "        key = loader.construct_object(key_node, deep=deep)\n"
        "        if key in mapping:\n"
        "            raise ValueError(f'Duplicate YAML key: {key!r}')\n"
        "        mapping[key] = loader.construct_object(value_node, deep=deep)\n"
        "    return mapping\n"
        "UniqueKeyLoader.add_constructor(\n"
        "    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping\n"
        ")\n"
        "data = yaml.load(sys.stdin.read(), Loader=UniqueKeyLoader)\n"
        "print(json.dumps(data, ensure_ascii=False, "
        "default=lambda o: o.isoformat() if isinstance(o, (datetime.date, datetime.datetime)) else str(o)))\n"
    )
    proc = subprocess.run(
        [SYSTEM_PYTHON, "-c", script],
        input=yaml_text,
        text=True,
        capture_output=True,
        check=True,
    )
    result = json.loads(proc.stdout)
    if not isinstance(result, dict):
        raise AssertionError(f"Expected YAML mapping, got {type(result).__name__}")
    return result


def parse_yaml_yq(yaml_text: str) -> dict[str, Any]:
    """Parse YAML via /usr/bin/yq '.' to verify parser parity."""
    proc = subprocess.run(
        [YQ_BIN, "."],
        input=yaml_text,
        text=True,
        capture_output=True,
        check=True,
    )
    result = json.loads(proc.stdout)
    if not isinstance(result, dict):
        raise AssertionError(f"Expected yq JSON object, got {type(result).__name__}")
    return result


def parse_json_no_duplicates(raw_json: str) -> Any:
    """Parse JSON strictly, rejecting duplicate object keys and NaN/Infinity constants."""

    def _reject_dups(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"Duplicate JSON key detected: {k!r}")
            obj[k] = v
        return obj

    def _reject_const(token: str) -> Any:
        raise ValueError(f"Non-standard JSON constant forbidden: {token!r}")

    return json.loads(
        raw_json,
        object_pairs_hook=_reject_dups,
        parse_constant=_reject_const,
    )


def find_null_paths(obj: Any, path: str = "$") -> list[str]:
    """Return JSONPath-like paths for every None (null) value inside obj."""
    hits: list[str] = []
    if obj is None:
        hits.append(path)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            hits.extend(find_null_paths(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            hits.extend(find_null_paths(item, f"{path}[{i}]"))
    return hits


def parse_h2_sections(body: str) -> list[tuple[str, str]]:
    """Fence-aware extraction of top-level `## ` headings and their section bodies."""
    sections: list[tuple[str, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    current_heading: str | None = None
    current_lines: list[str] = []

    for line in body.splitlines():
        stripped = line.lstrip()
        fence_match = re.match(r"^(`{3,}|~{3,})", stripped)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len and stripped[len(marker) :].strip() == "":
                in_fence = False
                fence_char = ""
                fence_len = 0
            if current_heading is not None:
                current_lines.append(line)
            continue

        if not in_fence and line.startswith("## "):
            if current_heading is not None:
                sections.append((current_heading, "\n".join(current_lines).strip()))
            current_heading = line.strip()
            current_lines = []
        else:
            if current_heading is not None:
                current_lines.append(line)

    if current_heading is not None:
        sections.append((current_heading, "\n".join(current_lines).strip()))
    return sections


def extract_fenced_blocks(text: str) -> list[tuple[str, str]]:
    """Extract all fenced code blocks as (language_lower, content)."""
    blocks: list[tuple[str, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    lang = ""
    buf: list[str] = []

    for line in text.splitlines():
        stripped = line.lstrip()
        fence_match = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
        if fence_match:
            marker = fence_match.group(1)
            rest = fence_match.group(2).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                lang = rest.split()[0].lower() if rest else ""
                buf = []
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and rest == "":
                blocks.append((lang, "\n".join(buf)))
                in_fence = False
                fence_char = ""
                fence_len = 0
                lang = ""
                buf = []
                continue
        if in_fence:
            buf.append(line)
    return blocks


def iter_non_fenced_lines(text: str) -> list[tuple[int, str]]:
    """Return (1-based lineno, line) for all lines outside fenced code blocks."""
    result: list[tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        fence_match = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
        if fence_match:
            marker = fence_match.group(1)
            rest = fence_match.group(2).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and rest == "":
                in_fence = False
                fence_char = ""
                fence_len = 0
                continue
        if not in_fence:
            result.append((lineno, line))
    return result


def count_markdown_table_columns(line: str) -> int:
    """Count columns in a pipe-delimited Markdown table row, respecting escaped '\\|'."""
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        raise ValueError(f"Not a valid pipe-delimited Markdown table row: {line!r}")
    inner = stripped[1:-1]
    cells = re.split(r"(?<!\\)\|", inner)
    return len(cells)


def find_numeric_obsidian_tags_in_prose(body: str) -> list[str]:
    """Detect all-numeric Obsidian #tags (e.g. #2026) in non-fenced prose.

    Ignores fenced code blocks, inline code spans, URLs/fragments, #RRGGBB hex codes,
    and ATX Markdown heading markers.
    """
    hits: list[str] = []
    numeric_tag_re = re.compile(r"(?<![A-Za-z0-9_/#\\])#([0-9]+)(?![A-Za-z0-9_-])")
    for lineno, line in iter_non_fenced_lines(body):
        # Strip ATX heading markers at start of line
        cleaned = re.sub(r"^\s*#{1,6}\s+", "", line)
        # Strip inline code spans (double-backtick then single-backtick)
        cleaned = re.sub(r"``[^`\n]+``", " ", cleaned)
        cleaned = re.sub(r"`[^`\n]+`", " ", cleaned)
        # Strip markdown link targets and bare URLs (to ignore #fragments)
        cleaned = re.sub(r"\]\([^)]+\)", "]()", cleaned)
        cleaned = re.sub(r"https?://[^\s)>]+", " ", cleaned)
        # Strip 6-digit hex color tokens (containing at least one A-F hex letter) outside code spans
        cleaned = re.sub(r"#(?=[0-9A-Fa-f]{6}\b)(?=[0-9]*[A-Fa-f])[0-9A-Fa-f]{6}\b", " ", cleaned)
        for match in numeric_tag_re.finditer(cleaned):
            hits.append(f"Line {lineno}: #{match.group(1)} in {line.strip()!r}")
    return hits


def find_nested_double_backtick_defects(text: str) -> list[str]:
    """Detect CommonMark nested double-backtick spans wrapping inner single backticks (`` `...` ``)."""
    hits: list[str] = []
    nested_re = re.compile(r"``\s*`[^`\n]+`\s*``")
    for lineno, line in iter_non_fenced_lines(text):
        for match in nested_re.finditer(line):
            hits.append(f"Line {lineno}: {match.group(0)}")
    return hits


def find_non_fenced_todos(text: str) -> list[str]:
    """Return any [TODO:...] matches outside fenced code blocks."""
    matches: list[str] = []
    for lineno, line in iter_non_fenced_lines(text):
        if re.search(r"\[TODO:", line, re.IGNORECASE):
            matches.append(f"Line {lineno}: {line.strip()}")
    return matches


def collect_keys_recursively(obj: Any) -> set[str]:
    """Collect all dictionary keys recursively inside a JSON/YAML object."""
    keys: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.add(str(k).lower())
            keys.update(collect_keys_recursively(v))
    elif isinstance(obj, list):
        for item in obj:
            keys.update(collect_keys_recursively(item))
    return keys


def is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def contains_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


class TestInstrumentFilesAndHygiene(unittest.TestCase):
    """Class 1: Verify exact file presence, UTF-8/LF hygiene, tables, tags, links, and C1 backticks."""

    def test_exact_six_instrument_files_present_with_zero_stray_entries(self) -> None:
        self.assertTrue(INSTRUMENTS_DIR.is_dir(), f"Missing directory {INSTRUMENTS_DIR}")
        entries = list(INSTRUMENTS_DIR.iterdir())
        for entry in entries:
            self.assertTrue(
                entry.is_file() and not entry.is_symlink(),
                f"Unexpected non-regular entry in {INSTRUMENTS_DIR}: {entry.name!r}",
            )
        actual = sorted(p.name for p in entries)
        expected = sorted(EXPECTED_CARDS.keys())
        self.assertEqual(actual, expected)

    def test_utf8_no_bom_lf_byte0_depth_and_zero_todos(self) -> None:
        for filename in sorted(EXPECTED_CARDS):
            path = INSTRUMENTS_DIR / filename
            raw = path.read_bytes()
            with self.subTest(card=filename):
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM detected")
                self.assertNotIn(b"\r\n", raw, "CRLF detected")
                self.assertTrue(raw.startswith(b"---\n"), "Must begin at byte 0 with ---\\n")
                text = raw.decode("utf-8")
                lines = text.splitlines()
                self.assertGreaterEqual(len(lines), 120, f"{filename} is too shallow ({len(lines)} lines)")
                self.assertEqual(find_non_fenced_todos(text), [])
                self.assertNotIn("[TODO:", text.upper(), "No [TODO:...] placeholders allowed anywhere")

    def test_relative_links_tables_numeric_tags_and_no_nested_double_backticks(self) -> None:
        link_re = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
        table_unescaped_wikilink_re = re.compile(r"\[\[[^\]\\|]+\|[^\]]+\]\]")
        sep_cell_re = re.compile(r"^:?-{3,}:?$")

        for filename in sorted(EXPECTED_CARDS):
            raw = (INSTRUMENTS_DIR / filename).read_bytes()
            _fm, body = extract_frontmatter(raw)
            text = raw.decode("utf-8")
            with self.subTest(card=filename):
                for _label, target in link_re.findall(text):
                    if target.startswith(("http://", "https://", "#")):
                        continue
                    self.assertFalse(target.startswith("/"), f"Leading '/' forbidden in link {target!r}")
                    self.assertNotIn(".agents/skills/dialectica", target)
                    self.assertNotIn("/home/antigravity", target)

                # Prose Obsidian tag hygiene (no numeric-only #tags such as #2026)
                self.assertEqual(
                    find_numeric_obsidian_tags_in_prose(body),
                    [],
                    f"{filename} contains numeric-only Obsidian #tag in prose",
                )

                # C1 regression: zero nested double-backticks wrapping single backticks (`` `...` ``)
                self.assertEqual(
                    find_nested_double_backtick_defects(body),
                    [],
                    f"{filename} contains nested double-backtick rendering defect",
                )

                # Fence-aware Markdown table hygiene: blank lines, escaped [[Page\|Alias]], consistent column counts
                non_fenced = iter_non_fenced_lines(body)
                all_lines = body.splitlines()
                non_fenced_set = {lineno for lineno, _ in non_fenced}

                idx = 0
                while idx < len(all_lines):
                    lineno = idx + 1
                    line = all_lines[idx]
                    is_table_row = (
                        lineno in non_fenced_set
                        and line.lstrip().startswith("|")
                        and line.rstrip().endswith("|")
                    )
                    if not is_table_row:
                        idx += 1
                        continue

                    table_start = idx
                    table_rows: list[tuple[int, str]] = []
                    while idx < len(all_lines):
                        cur_no = idx + 1
                        cur_line = all_lines[idx]
                        if (
                            cur_no in non_fenced_set
                            and cur_line.lstrip().startswith("|")
                            and cur_line.rstrip().endswith("|")
                        ):
                            table_rows.append((cur_no, cur_line))
                            idx += 1
                        else:
                            break
                    table_end = idx - 1

                    # Blank line before and after table
                    if table_start > 0:
                        self.assertEqual(
                            all_lines[table_start - 1].strip(),
                            "",
                            f"{filename}:{table_start + 1} missing blank line before Markdown table",
                        )
                    if table_end + 1 < len(all_lines):
                        self.assertEqual(
                            all_lines[table_end + 1].strip(),
                            "",
                            f"{filename}:{table_end + 1} missing blank line after Markdown table",
                        )

                    self.assertGreaterEqual(
                        len(table_rows),
                        2,
                        f"{filename}:{table_start + 1} Markdown table must have header and separator row",
                    )
                    header_cols = count_markdown_table_columns(table_rows[0][1])
                    self.assertGreaterEqual(header_cols, 2)

                    # Validate separator row
                    sep_cells = [c.strip() for c in re.split(r"(?<!\\)\|", table_rows[1][1].strip()[1:-1])]
                    self.assertEqual(
                        len(sep_cells),
                        header_cols,
                        f"{filename}:{table_rows[1][0]} separator row column count mismatch",
                    )
                    for sc in sep_cells:
                        self.assertRegex(sc, sep_cell_re, f"{filename}:{table_rows[1][0]} invalid table separator {sc!r}")

                    # Validate every row column count & wikilink alias escaping
                    for row_no, row_text in table_rows:
                        self.assertIsNone(
                            table_unescaped_wikilink_re.search(row_text),
                            f"{filename}:{row_no} has unescaped wikilink alias pipe inside Markdown table",
                        )
                        row_cols = count_markdown_table_columns(row_text)
                        self.assertEqual(
                            row_cols,
                            header_cols,
                            f"{filename}:{row_no} Markdown table column count {row_cols} != header {header_cols}",
                        )

    def test_helper_validators_reject_synthetic_malformed_inputs(self) -> None:
        # Duplicate JSON key rejection (M26)
        with self.assertRaises(ValueError):
            parse_json_no_duplicates('{"lens": 99, "lens": 1}')
        # Recursive null detection (M10)
        self.assertEqual(find_null_paths({"a": [{"b": None}]}), ["$.a[0].b"])
        # Prose numeric tag detection (M20 + A08 6-digit all-numeric tag)
        self.assertTrue(find_numeric_obsidian_tags_in_prose("Note referencing #2026 in prose."))
        self.assertTrue(find_numeric_obsidian_tags_in_prose("Six-digit numeric tag #123456 in prose."))
        self.assertEqual(
            find_numeric_obsidian_tags_in_prose("Hex `#202600`, pigment #B5432A, and URL https://a.b/#2026 ok."),
            [],
        )
        # Nested double-backtick detection (C1)
        self.assertTrue(find_nested_double_backtick_defects("Header `` `## [2026-11-28] ingest | T` ``"))
        self.assertEqual(find_nested_double_backtick_defects("Header `## [2026-11-28] ingest | T`"), [])
        # Markdown table column counting (M28)
        self.assertEqual(count_markdown_table_columns(r"| a \| b | [[slug\|alias]] | c |"), 3)
        self.assertEqual(count_markdown_table_columns("| a | b | c | extra |"), 4)


class TestUniformFrontmatterContract(unittest.TestCase):
    """Class 2: Strict block YAML, PyYAML == yq parity, exact 8 keys, string canvas_color, hexes."""

    def test_strict_block_yaml_validator_rejects_malformed_inputs(self) -> None:
        bad_cases = {
            "unquoted_canvas_color": 'canvas_color: 3\n',
            "flow_list": 'tags: [a, b]\n',
            "flow_map": 'meta: {a: 1}\n',
            "duplicate_key": 'slug: "a"\nslug: "b"\n',
            "unquoted_hex_comment": 'lens_color_hex: #B5432A\n',
            "unquoted_colon_space": 'stage_label: Stage 1: Unpack\n',
            "tab_character": 'slug:\t"01-semiotic-unpack"\n',
        }
        for name, sample in bad_cases.items():
            with self.subTest(case=name):
                errs = validate_strict_block_yaml(sample)
                self.assertTrue(errs, f"Validator failed to reject {name}")

    def test_all_six_cards_frontmatter_contract_and_pyyaml_yq_parity(self) -> None:
        hex_re = re.compile(r"^#[0-9A-Fa-f]{6}$")
        for filename, spec in EXPECTED_CARDS.items():
            raw = (INSTRUMENTS_DIR / filename).read_bytes()
            fm_raw, _body = extract_frontmatter(raw)
            with self.subTest(card=filename):
                self.assertEqual(validate_strict_block_yaml(fm_raw), [])
                fm_pyyaml = parse_yaml_pyyaml(fm_raw)
                fm_yq = parse_yaml_yq(fm_raw)
                self.assertEqual(fm_pyyaml, fm_yq, "PyYAML and yq parsed different frontmatter objects")

                self.assertEqual(set(fm_pyyaml.keys()), EXPECTED_FRONTMATTER_KEYS)
                self.assertEqual(fm_pyyaml["instrument_id"], spec["instrument_id"])
                self.assertEqual(fm_pyyaml["slug"], spec["slug"])

                if isinstance(spec["lens_id"], int):
                    self.assertTrue(is_strict_int(fm_pyyaml["lens_id"]))
                    self.assertEqual(fm_pyyaml["lens_id"], spec["lens_id"])
                else:
                    self.assertEqual(fm_pyyaml["lens_id"], spec["lens_id"])

                self.assertIsInstance(fm_pyyaml["lens_color_hex"], str)
                self.assertRegex(fm_pyyaml["lens_color_hex"], hex_re)
                self.assertEqual(fm_pyyaml["lens_color_hex"], spec["lens_color_hex"])

                # CRITICAL Canvas 1.0 contract: canvas_color MUST be str, NEVER int!
                self.assertIsInstance(fm_pyyaml["canvas_color"], str)
                self.assertEqual(fm_pyyaml["canvas_color"], spec["canvas_color"])

                for text_key in ("stage_label", "primary_operation", "load_condition"):
                    self.assertIsInstance(fm_pyyaml[text_key], str)
                    self.assertGreaterEqual(len(fm_pyyaml[text_key].strip()), 12)

                if filename == "06-electric-monks.md":
                    self.assertIn("#8C4A27", fm_raw)
                    self.assertIn("#2C4D75", fm_raw)


class TestExactEightSectionAnatomy(unittest.TestCase):
    """Class 3: Exact 8 ## headings in verbatim order (both fence-aware and column-0 raw)."""

    def test_exact_eight_h2_headings_and_substantive_bodies(self) -> None:
        for filename in sorted(EXPECTED_CARDS):
            raw = (INSTRUMENTS_DIR / filename).read_bytes()
            _fm_raw, body = extract_frontmatter(raw)
            with self.subTest(card=filename):
                first_non_empty = next(line for line in body.splitlines() if line.strip())
                self.assertTrue(first_non_empty.startswith("# "), f"Expected H1 title, got {first_non_empty!r}")

                sections = parse_h2_sections(body)
                headings = [h for h, _ in sections]
                self.assertEqual(headings, EXACT_8_HEADINGS)

                # Enforce zero column-0 `## ` collisions even inside fenced blocks
                raw_col0_h2 = [line.strip() for line in body.splitlines() if line.startswith("## ")]
                self.assertEqual(
                    raw_col0_h2,
                    EXACT_8_HEADINGS,
                    "Column-0 '## ' line detected outside the exact 8 section headings",
                )

                for heading, content in sections:
                    self.assertGreaterEqual(
                        len(content),
                        200,
                        f"{filename} section {heading!r} is too short ({len(content)} chars)",
                    )


class TestAntiPremodernTrapsAndGuardrails(unittest.TestCase):
    """Class 4: §3 Bad-vs-Sharp pairs, RL-2 win/loss guard, I04 anti-ad-hominem, I05 Carnap & reflexivity."""

    def test_section3_has_concrete_bad_vs_sharp_pairs_and_zero_rl2_win_loss_slips(self) -> None:
        for filename in sorted(EXPECTED_CARDS):
            _fm, body = extract_frontmatter((INSTRUMENTS_DIR / filename).read_bytes())
            sec3 = dict(parse_h2_sections(body))[EXACT_8_HEADINGS[2]]
            with self.subTest(card=filename):
                bad_matches = re.findall(r"-\s*\*\*Bad / Pre-Modern Relapse:\*\*\s*(.+)", sec3)
                sharp_matches = re.findall(r"-\s*\*\*Sharp / Non-Premodern Cut:\*\*\s*(.+)", sec3)
                self.assertGreaterEqual(len(bad_matches), 4, f"Expected >= 4 Bad examples in {filename} §3")
                self.assertEqual(len(bad_matches), len(sharp_matches), f"Unmatched Bad/Sharp count in {filename} §3")
                # BUG-4 regression: Sharp cuts must NEVER presuppose win/loss framing
                for sharp_line in sharp_matches:
                    self.assertNotIn("决定输赢", sharp_line, f"RL-2 win/loss slip in {filename} Sharp cut")
                    self.assertNotIn("谁赢谁输", sharp_line, f"RL-2 win/loss slip in {filename} Sharp cut")

    def test_i03_and_i06_explicitly_forbid_scoring_verdicts_and_vulgar_compromise(self) -> None:
        for filename in ("03-immanent-break.md", "06-electric-monks.md"):
            text = (INSTRUMENTS_DIR / filename).read_text(encoding="utf-8")
            with self.subTest(card=filename):
                self.assertTrue(
                    ("打分" in text or "评分" in text) and ("严禁" in text or "零打分" in text or "ZERO" in text)
                )
                self.assertIn("50/50", text)
                self.assertTrue("胜负" in text or "winner/loser" in text.lower())
                self.assertTrue("庸俗" in text and "折中" in text)
        i03_text = (INSTRUMENTS_DIR / "03-immanent-break.md").read_text(encoding="utf-8")
        self.assertIn("外部道德说教", i03_text)
        self.assertIn("bestimmte Negation", i03_text)
        self.assertNotIn("本质上是各说各话", i03_text)

    def test_i04_anti_ad_hominem_hard_ban_and_lacan_plain_prose_gloss(self) -> None:
        _fm, body = extract_frontmatter((INSTRUMENTS_DIR / "04-second-order.md").read_bytes())
        sections = dict(parse_h2_sections(body))
        sec2 = sections[EXACT_8_HEADINGS[1]]
        sec3 = sections[EXACT_8_HEADINGS[2]]
        sec4 = sections[EXACT_8_HEADINGS[3]]

        # Hard ban on personal ad hominem / amateur psychologizing
        self.assertIn("Ad Hominem", sec3)
        self.assertIn("HARD BAN", sec3)
        self.assertIn("读心术", sec3)
        self.assertIn("Ad Hominem", sec4)
        self.assertIn("读心", sec4)

        # Lacan Four Discourses symbols + plain prose gloss + all 4 discourse rotations
        for token in ("$S_1$", "$S_2$", "$a$", r"$\$$", "主人话语", "大学", "质询", "分析者话语", "日常化用"):
            self.assertIn(token, sec2, f"Missing Lacan Four Discourses element {token!r} in I04 §2")

    def test_i05_problematization_carnap_four_criteria_and_reflexive_looping_check(self) -> None:
        _fm, body = extract_frontmatter((INSTRUMENTS_DIR / "05-reframe-engine.md").read_bytes())
        sections = dict(parse_h2_sections(body))
        sec2 = sections[EXACT_8_HEADINGS[1]]
        text = body
        for token in (
            "问题化",
            "problematization",
            "explicandum",
            "explicatum",
            "概念切分",
            "分析单元",
            "回环",
            "looping effect",
            "新教条",
            "空洞造词",
            "折中",
        ):
            self.assertIn(token.lower(), text.lower(), f"Missing I05 core element {token!r}")

        # BUG-3 regression: Carnap's verified 4 explication desiderata (Logical Foundations of Probability, §3)
        for criterion in (
            "similarity",
            "相似性",
            "exactness",
            "精确性",
            "fruitfulness",
            "富产性",
            "simplicity",
            "简洁性",
        ):
            self.assertIn(
                criterion.lower(),
                sec2.lower(),
                f"Missing Carnap explication criterion {criterion!r} in I05 §2",
            )


class TestBilingualPromptsAndResourceHooks(unittest.TestCase):
    """Class 5: §5 assimilation-first ZH+EN prompts, §6 disclaimer + verified citations + 404/date hygiene."""

    def test_section5_has_bilingual_assimilation_first_prompts(self) -> None:
        for filename in sorted(EXPECTED_CARDS):
            _fm, body = extract_frontmatter((INSTRUMENTS_DIR / filename).read_bytes())
            sec5 = dict(parse_h2_sections(body))[EXACT_8_HEADINGS[4]]
            with self.subTest(card=filename):
                zh_prompts = re.findall(r"-\s*\*\*ZH:\*\*\s*(.+)", sec5)
                en_prompts = re.findall(r"-\s*\*\*EN:\*\*\s*(.+)", sec5)
                self.assertGreaterEqual(len(zh_prompts), 6, f"Expected >= 6 ZH prompts in {filename}")
                self.assertEqual(len(zh_prompts), len(en_prompts), f"ZH/EN prompt count mismatch in {filename}")
                for z in zh_prompts:
                    self.assertTrue(contains_cjk(z), f"ZH prompt lacks CJK: {z!r}")
                    for banned in EXPANDED_SECTION5_RAW_JARGON_BAN:
                        self.assertNotIn(
                            banned.lower(),
                            z.lower(),
                            f"Raw jargon {banned!r} leaked into ZH prompt in {filename}: {z!r}",
                        )
                for e in en_prompts:
                    self.assertRegex(e, r"[A-Za-z]{4,}", f"EN prompt lacks English words: {e!r}")
                    for banned in EXPANDED_SECTION5_RAW_JARGON_BAN:
                        self.assertNotIn(
                            banned.lower(),
                            e.lower(),
                            f"Raw jargon {banned!r} leaked into EN prompt in {filename}: {e!r}",
                        )

    def test_section6_non_exhaustive_disclaimer_links_and_verified_thinkers(self) -> None:
        for filename, spec in EXPECTED_CARDS.items():
            text = (INSTRUMENTS_DIR / filename).read_text(encoding="utf-8")
            _fm, body = extract_frontmatter(text.encode("utf-8"))
            sec6 = dict(parse_h2_sections(body))[EXACT_8_HEADINGS[5]]
            with self.subTest(card=filename):
                self.assertIn("references/sourcing-protocol.md", sec6)
                self.assertIn("../sourcing-protocol.md", sec6)
                self.assertTrue("非穷举" in sec6 and "Non-Exhaustive" in sec6)
                for thinker in spec["expected_thinkers"]:
                    self.assertIn(thinker, sec6, f"Expected verified anchor {thinker!r} in {filename} §6")

    def test_citation_and_url_hygiene_blocks_404s_and_obsolete_years(self) -> None:
        # T1 fix: match SEP & IEP URLs WITH or WITHOUT trailing slash
        sep_re = re.compile(r"https?://plato\.stanford\.edu/entries/([a-z0-9-]+)/?(?=[\s`\"')>,;.\]]|$)")
        iep_re = re.compile(r"https?://iep\.utm\.edu/([a-z0-9-]+)/?(?=[\s`\"')>,;.\]]|$)")
        raw_sep_re = re.compile(r"https?://plato\.stanford\.edu/entries/[^\s`\"')>,;.\]]+")
        raw_iep_re = re.compile(r"https?://iep\.utm\.edu/[^\s`\"')>,;.\]]+")

        for filename in sorted(EXPECTED_CARDS):
            text = (INSTRUMENTS_DIR / filename).read_text(encoding="utf-8")
            with self.subTest(card=filename):
                self.assertNotIn("p. 999", text)

                # Every raw SEP/IEP URL must parse cleanly through sep_re / iep_re
                raw_sep = raw_sep_re.findall(text)
                sep_slugs = sep_re.findall(text)
                self.assertEqual(len(raw_sep), len(sep_slugs), f"Malformed SEP URL in {filename}: {raw_sep}")
                self.assertGreaterEqual(len(sep_slugs), 1, f"{filename} must include >= 1 verified SEP URL")
                for slug in sep_slugs:
                    self.assertNotIn(slug, FORBIDDEN_SEP_SLUGS, f"Forbidden 404/soft-404 SEP slug {slug!r} in {filename}")
                    self.assertIn(slug, VERIFIED_SEP_SLUGS, f"Unverified SEP slug {slug!r} in {filename}")

                raw_iep = raw_iep_re.findall(text)
                iep_slugs = iep_re.findall(text)
                self.assertEqual(len(raw_iep), len(iep_slugs), f"Malformed IEP URL in {filename}: {raw_iep}")
                for slug in iep_slugs:
                    self.assertNotIn(slug, FORBIDDEN_IEP_SLUGS, f"Forbidden 404 IEP slug {slug!r} in {filename}")
                    self.assertIn(slug, VERIFIED_IEP_SLUGS, f"Unverified IEP slug {slug!r} in {filename}")

        # Card-specific verified bibliographic hygiene
        i02 = (INSTRUMENTS_DIR / "02-mediation-trace.md").read_text(encoding="utf-8")
        self.assertIn("10.1093/acprof:oso/9780198524021.003.0012", i02)
        self.assertIn("1995", i02)
        self.assertIn("1996", i02)

        i03 = (INSTRUMENTS_DIR / "03-immanent-break.md").read_text(encoding="utf-8")
        self.assertIn("1812–1816", i03)
        self.assertNotIn("1812–1817", i03)
        self.assertNotIn("1812-1817", i03)
        self.assertIn("Legitimation durch Verfahren", i03)
        self.assertIn("1969", i03)
        self.assertIsNone(
            re.search(r"Legitimation durch Verfahren[^\n]{0,30}1983", i03),
            "Obsolete 1983 date attached to Legitimation durch Verfahren",
        )

        i04 = (INSTRUMENTS_DIR / "04-second-order.md").read_text(encoding="utf-8")
        self.assertIn("2007", i04)
        self.assertNotIn("Norton, `2006`", i04)
        self.assertNotIn("Norton, 2006", i04)
        self.assertNotIn("1969–1970/2006", i04)
        self.assertNotIn("no. 212", i04)
        self.assertNotIn("pp. 9–33", i04)
        self.assertNotIn("pp. 9-33", i04)
        self.assertIn("https://iep.utm.edu/epistemic-injustice/", i04)

        i05 = (INSTRUMENTS_DIR / "05-reframe-engine.md").read_text(encoding="utf-8")
        self.assertNotIn("May 1984", i05)
        self.assertNotIn("381–390", i05)
        self.assertNotIn("381-390", i05)

        # BUG-6 fix: verify BOTH unrefereed arXiv preprints individually labeled as preprints
        i06 = (INSTRUMENTS_DIR / "06-electric-monks.md").read_text(encoding="utf-8")
        self.assertIn("Peacemaker or Troublemaker: How Sycophancy Shapes Multi-Agent Debate", i06)
        self.assertIn("Binwei Yao", i06)
        self.assertIn("10.18653/v1/2024.emnlp-main.992", i06)
        self.assertIn("EMNLP 2024", i06)
        for preprint_id in ("1805.00899", "2509.23055"):
            matching_lines = [ln for ln in i06.splitlines() if preprint_id in ln]
            self.assertGreaterEqual(len(matching_lines), 1, f"Missing arXiv ID {preprint_id} in 06-electric-monks.md")
            for ln in matching_lines:
                self.assertIn(
                    "arXiv preprint",
                    ln,
                    f"arXiv:{preprint_id} line lacks explicit 'arXiv preprint' label: {ln!r}",
                )
                self.assertIn(
                    "unrefereed",
                    ln.lower(),
                    f"arXiv:{preprint_id} line lacks explicit 'unrefereed' label: {ln!r}",
                )


class TestSection7DialecticaLensAndWikiSchemas(unittest.TestCase):
    """Class 6: Strict duplicate-free JSON, dialectica-lens/v1, Canvas 1.0, and 10-key Karpathy Wiki YAML."""

    def _validate_canvas_1_0(self, canvas: dict[str, Any], filename: str, expected_color: str) -> None:
        self.assertEqual(set(canvas.keys()), {"nodes", "edges"})
        self.assertEqual(find_null_paths(canvas), [], f"{filename}: null values forbidden in Canvas 1.0")
        nodes = canvas["nodes"]
        edges = canvas["edges"]
        self.assertIsInstance(nodes, list)
        self.assertIsInstance(edges, list)
        self.assertGreaterEqual(len(nodes), 1)

        hex16_re = re.compile(r"^[0-9a-f]{16}$")
        hex_color_re = re.compile(r"^#[0-9A-Fa-f]{6}$")
        seen_ids: set[str] = set()
        node_ids: set[str] = set()
        groups: list[tuple[int, dict[str, Any]]] = []
        non_groups: list[tuple[int, dict[str, Any]]] = []

        for idx, node in enumerate(nodes):
            self.assertIsInstance(node, dict)
            self.assertIn("type", node, f"{filename}: Canvas node missing 'type'")
            ntype = node["type"]
            self.assertIn(ntype, CANVAS_NODE_KEYS_BY_TYPE, f"{filename}: invalid Canvas node type {ntype!r}")

            # T3 fix: strict per-type Canvas 1.0 key allowlist
            allowed_keys = CANVAS_NODE_KEYS_BY_TYPE[ntype]
            extra_keys = set(node.keys()) - allowed_keys
            self.assertEqual(
                extra_keys,
                set(),
                f"{filename}: Canvas {ntype!r} node {node.get('id')!r} has disallowed keys {extra_keys}",
            )

            for req_base in ("id", "type", "x", "y", "width", "height"):
                self.assertIn(req_base, node, f"{filename}: Canvas node missing {req_base!r}")

            nid = node["id"]
            self.assertRegex(nid, hex16_re)
            self.assertNotIn(nid, seen_ids)
            seen_ids.add(nid)
            node_ids.add(nid)

            for geom in ("x", "y", "width", "height"):
                self.assertTrue(is_strict_int(node[geom]), f"{filename}: Canvas node {nid} {geom} must be int")
            self.assertGreater(node["width"], 0)
            self.assertGreater(node["height"], 0)

            if "color" in node:
                color = node["color"]
                self.assertIsInstance(color, str, f"{filename}: Canvas color MUST be string, never int")
                self.assertTrue(
                    color in VALID_CANVAS_PRESETS or bool(hex_color_re.match(color)),
                    f"{filename}: invalid Canvas color {color!r}",
                )

            if ntype == "text":
                self.assertIn("text", node)
                txt = node["text"]
                self.assertIsInstance(txt, str)
                self.assertNotIn("\\n", txt, "Canvas text must use real newlines, never literal \\\\n")
                if contains_cjk(txt):
                    self.assertGreaterEqual(node["width"], 420, "CJK Canvas text card width must be >= 420px")
                non_groups.append((idx, node))
            elif ntype == "file":
                self.assertIn("file", node)
                self.assertIsInstance(node["file"], str)
                if "subpath" in node:
                    self.assertTrue(node["subpath"].startswith("#"))
                non_groups.append((idx, node))
            elif ntype == "link":
                self.assertIn("url", node)
                self.assertIsInstance(node["url"], str)
                non_groups.append((idx, node))
            elif ntype == "group":
                if "backgroundStyle" in node:
                    self.assertIn(node["backgroundStyle"], {"cover", "ratio", "repeat"})
                groups.append((idx, node))

        node_colors = {n.get("color") for n in nodes}
        self.assertIn(expected_color, node_colors, f"{filename}: expected Canvas color {expected_color!r} in nodes")

        # T2 fix: reject partial border bleed (intersects => strictly enclosed AND g_idx < c_idx)
        for g_idx, g in groups:
            gx1, gy1 = g["x"], g["y"]
            gx2, gy2 = gx1 + g["width"], gy1 + g["height"]
            for c_idx, c in non_groups:
                cx1, cy1 = c["x"], c["y"]
                cx2, cy2 = cx1 + c["width"], cy1 + c["height"]
                intersects = not (cx2 <= gx1 or cx1 >= gx2 or cy2 <= gy1 or cy1 >= gy2)
                enclosed = cx1 >= gx1 and cy1 >= gy1 and cx2 <= gx2 and cy2 <= gy2
                if intersects:
                    self.assertTrue(
                        enclosed,
                        f"{filename}: child {c['id']} partially overflows group {g['id']} border",
                    )
                    self.assertLess(
                        g_idx,
                        c_idx,
                        f"{filename}: group {g['id']} must appear before enclosed child {c['id']}",
                    )

        # T2 fix (M31 + M15): on 06-electric-monks.md, ALL 3 child cards must be strictly enclosed in M6 group
        if filename == "06-electric-monks.md":
            self.assertEqual(len(groups), 1, "06-electric-monks.md Canvas must contain exactly 1 M6 group")
            self.assertEqual(len(non_groups), 3, "06-electric-monks.md Canvas must contain 3 child cards (Monk A, Monk B, Phase 3)")
            g_idx, g = groups[0]
            gx1, gy1, gx2, gy2 = g["x"], g["y"], g["x"] + g["width"], g["y"] + g["height"]
            for c_idx, c in non_groups:
                cx1, cy1, cx2, cy2 = c["x"], c["y"], c["x"] + c["width"], c["y"] + c["height"]
                self.assertTrue(
                    cx1 >= gx1 and cy1 >= gy1 and cx2 <= gx2 and cy2 <= gy2,
                    f"06-electric-monks.md: child {c['id']} is NOT strictly enclosed inside M6 group {g['id']}",
                )
                self.assertLess(g_idx, c_idx)

        # Verify sibling non-group cards are disjoint with >= 40px margin
        for i in range(len(non_groups)):
            _, a = non_groups[i]
            ax1, ay1, ax2, ay2 = a["x"], a["y"], a["x"] + a["width"], a["y"] + a["height"]
            for j in range(i + 1, len(non_groups)):
                _, b = non_groups[j]
                bx1, by1, bx2, by2 = b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]
                sep_x = max(bx1 - ax2, ax1 - bx2)
                sep_y = max(by1 - ay2, ay1 - by2)
                self.assertGreaterEqual(
                    max(sep_x, sep_y),
                    40,
                    f"{filename}: sibling Canvas nodes {a['id']} and {b['id']} violate >= 40px separation",
                )

        # Validate edges
        for edge in edges:
            self.assertIsInstance(edge, dict)
            self.assertTrue(set(edge.keys()).issubset(VALID_CANVAS_EDGE_KEYS))
            for req_edge in ("id", "fromNode", "toNode"):
                self.assertIn(req_edge, edge)
            eid = edge["id"]
            self.assertRegex(eid, hex16_re)
            self.assertNotIn(eid, seen_ids)
            seen_ids.add(eid)
            self.assertIn(edge["fromNode"], node_ids)
            self.assertIn(edge["toNode"], node_ids)
            if "fromSide" in edge:
                self.assertIn(edge["fromSide"], VALID_CANVAS_SIDES)
            if "toSide" in edge:
                self.assertIn(edge["toSide"], VALID_CANVAS_SIDES)
            if "fromEnd" in edge:
                self.assertIn(edge["fromEnd"], VALID_CANVAS_ENDS)
            if "toEnd" in edge:
                self.assertIn(edge["toEnd"], VALID_CANVAS_ENDS)
            if "color" in edge:
                ec = edge["color"]
                self.assertIsInstance(ec, str)
                self.assertTrue(ec in VALID_CANVAS_PRESETS or bool(hex_color_re.match(ec)))

    def test_section7_links_json_canvas_and_wiki_frontmatter_across_all_cards(self) -> None:
        slug_re = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        for filename, spec in EXPECTED_CARDS.items():
            _fm, body = extract_frontmatter((INSTRUMENTS_DIR / filename).read_bytes())
            sec7 = dict(parse_h2_sections(body))[EXACT_8_HEADINGS[6]]
            with self.subTest(card=filename):
                # Dual-safe links to wiki-schema.md and dialectical-lens.html
                self.assertIn("references/wiki-schema.md", sec7)
                self.assertIn("../wiki-schema.md", sec7)
                self.assertIn("templates/dialectical-lens.html", sec7)
                self.assertIn("../../templates/dialectical-lens.html", sec7)
                self.assertIn(spec["dark_color_hex"], sec7)
                if "monk_b_dark_color_hex" in spec:
                    self.assertIn(spec["monk_b_dark_color_hex"], sec7)

                blocks = extract_fenced_blocks(sec7)
                json_blocks = [content for lang, content in blocks if lang == "json"]
                yaml_blocks = [content for lang, content in blocks if lang in ("yaml", "yml")]
                self.assertGreaterEqual(len(json_blocks), 2, f"{filename} §7 must have Lens JSON and Canvas JSON blocks")
                self.assertGreaterEqual(len(yaml_blocks), 1, f"{filename} §7 must have Wiki YAML frontmatter block")

                # T4 fixes: duplicate-key rejection (M26) & recursive null ban (M10) & scoring ban (M21)
                parsed_jsons = [parse_json_no_duplicates(jb) for jb in json_blocks]
                for payload in parsed_jsons:
                    self.assertEqual(
                        find_null_paths(payload),
                        [],
                        f"{filename} §7 JSON contains forbidden null values",
                    )
                    keys_lower = collect_keys_recursively(payload)
                    self.assertTrue(
                        keys_lower.isdisjoint(FORBIDDEN_SCORING_KEYS),
                        f"{filename} §7 JSON contains forbidden scoring/verdict keys: {keys_lower & FORBIDDEN_SCORING_KEYS}",
                    )

                # Validate Canvas 1.0 JSON block
                canvas_blocks = [p for p in parsed_jsons if isinstance(p, dict) and set(p.keys()) == {"nodes", "edges"}]
                self.assertEqual(len(canvas_blocks), 1, f"{filename} §7 must include exactly 1 Canvas 1.0 block")
                self._validate_canvas_1_0(canvas_blocks[0], filename, spec["canvas_color"])

                # Validate dialectica-lens/v1 JSON block
                if filename != "06-electric-monks.md":
                    lens_blocks = [p for p in parsed_jsons if isinstance(p, dict) and "annotation" in p]
                    self.assertEqual(len(lens_blocks), 1)
                    lens_obj = lens_blocks[0]
                    expected_top = (
                        {"annotation", "tensionMapFragment", "reframePrompts"}
                        if filename == "05-reframe-engine.md"
                        else {"annotation", "tensionMapFragment"}
                    )
                    self.assertEqual(set(lens_obj.keys()), expected_top, f"{filename}: unexpected top-level keys in §7 JSON")

                    ann = lens_obj["annotation"]
                    self.assertIsInstance(ann, dict)
                    self.assertTrue(
                        ANNOTATION_REQUIRED_KEYS.issubset(ann.keys()),
                        f"{filename}: missing annotation keys {ANNOTATION_REQUIRED_KEYS - set(ann.keys())}",
                    )
                    self.assertTrue(
                        set(ann.keys()).issubset(ANNOTATION_ALLOWED_KEYS),
                        f"{filename}: disallowed extra annotation keys {set(ann.keys()) - ANNOTATION_ALLOWED_KEYS}",
                    )
                    self.assertTrue(is_strict_int(ann["lens"]))
                    self.assertEqual(ann["lens"], spec["lens_id"])

                    # T4 fix (M09): strict startOffset / endOffset / len(quote) consistency
                    self.assertIn("startOffset", ann)
                    self.assertIn("endOffset", ann)
                    self.assertTrue(is_strict_int(ann["startOffset"]) and ann["startOffset"] >= 0)
                    self.assertTrue(is_strict_int(ann["endOffset"]) and ann["endOffset"] > ann["startOffset"])
                    self.assertEqual(
                        ann["endOffset"] - ann["startOffset"],
                        len(ann["quote"]),
                        f"{filename}: endOffset - startOffset must equal len(quote) ({len(ann['quote'])})",
                    )

                    # T4 fix (M27) + A11: annotation.mechanism valid and core text fields non-empty
                    self.assertIn(
                        ann["mechanism"],
                        EXPECTED_MECHANISMS[filename],
                        f"{filename}: invalid annotation.mechanism {ann['mechanism']!r}",
                    )
                    for txt_key in (
                        "id",
                        "paragraphId",
                        "quote",
                        "title",
                        "mechanism",
                        "summary",
                        "deepCut",
                        "promptQuestion",
                    ):
                        self.assertIsInstance(ann[txt_key], str, f"{filename}: annotation.{txt_key} must be str")
                        self.assertTrue(ann[txt_key].strip(), f"{filename}: annotation.{txt_key} must be non-empty")

                    self.assertIsInstance(ann["conceptTags"], list)
                    self.assertGreaterEqual(len(ann["conceptTags"]), 1)
                    self.assertIsInstance(ann["sources"], list)
                    self.assertGreaterEqual(len(ann["sources"]), 1)
                    for src in ann["sources"]:
                        self.assertIsInstance(src, dict)
                        self.assertTrue(SOURCE_REQUIRED_KEYS.issubset(src.keys()))
                        self.assertTrue(
                            set(src.keys()).issubset(SOURCE_ALLOWED_KEYS),
                            f"{filename}: disallowed extra source keys {set(src.keys()) - SOURCE_ALLOWED_KEYS}",
                        )
                        self.assertIn(src["status"], VALID_SOURCE_STATUSES)

                    # T4 fixes (M17, M24): non-empty tensionMapFragment, exact keys, strict int lens matching card
                    tmap = lens_obj["tensionMapFragment"]
                    self.assertEqual(set(tmap.keys()), TENSION_MAP_FRAGMENT_KEYS)
                    self.assertIsInstance(tmap["nodes"], list)
                    self.assertIsInstance(tmap["edges"], list)
                    self.assertGreaterEqual(len(tmap["nodes"]), 1, f"{filename}: tensionMapFragment.nodes must be non-empty")
                    self.assertGreaterEqual(len(tmap["edges"]), 1, f"{filename}: tensionMapFragment.edges must be non-empty")
                    tnode_ids = set()
                    for n in tmap["nodes"]:
                        self.assertEqual(set(n.keys()), TENSION_NODE_KEYS)
                        self.assertIn(n["category"], VALID_TENSION_CATEGORIES)
                        self.assertTrue(is_strict_int(n["lens"]))
                        self.assertEqual(
                            n["lens"],
                            spec["lens_id"],
                            f"{filename}: tensionMapFragment node {n['id']} lens {n['lens']} != {spec['lens_id']}",
                        )
                        self.assertTrue(is_strict_int(n["x"]) and is_strict_int(n["y"]))
                        tnode_ids.add(n["id"])
                    for e in tmap["edges"]:
                        self.assertEqual(set(e.keys()), TENSION_EDGE_KEYS)
                        self.assertIn(e["from"], tnode_ids)
                        self.assertIn(e["to"], tnode_ids)
                        self.assertIn(e["polarity"], VALID_TENSION_POLARITIES)

                    if filename == "05-reframe-engine.md":
                        self.assertGreaterEqual(len(lens_obj["reframePrompts"]), 2)
                        for rp in lens_obj["reframePrompts"]:
                            self.assertEqual(set(rp.keys()), REFRAME_PROMPT_KEYS)
                            for rreq in REFRAME_PROMPT_KEYS:
                                self.assertIsInstance(rp[rreq], str)
                                self.assertTrue(rp[rreq].strip())
                else:
                    monks_blocks = [p for p in parsed_jsons if isinstance(p, dict) and "electricMonks" in p]
                    self.assertEqual(len(monks_blocks), 1)
                    self.assertEqual(set(monks_blocks[0].keys()), {"electricMonks"})
                    em = monks_blocks[0]["electricMonks"]
                    self.assertEqual(set(em.keys()), ELECTRIC_MONKS_KEYS)
                    # T4 fix (M12): strict isolationMode enum validation
                    self.assertIn(em["isolationMode"], VALID_ISOLATION_MODES)

                    for mkey in ("monkA", "monkB"):
                        m = em[mkey]
                        self.assertEqual(set(m.keys()), MONK_KEYS)
                        self.assertIsInstance(m["steelmanMoves"], list)
                        self.assertGreaterEqual(len(m["steelmanMoves"]), 2)
                        self.assertIsInstance(m["acceptedCosts"], list)
                        self.assertGreaterEqual(len(m["acceptedCosts"]), 2)

                        # T6 fix (M18): Monk A/B §7 JSON content must contain ZERO Forbidden Bridge Phrases
                        monk_corpus = "\n".join(
                            [m["coreThesis"], *m["steelmanMoves"], *m["acceptedCosts"], m["stressBoundary"]]
                        )
                        for en_bridge in FORBIDDEN_BRIDGE_PHRASES_EN:
                            self.assertIsNone(
                                re.search(rf"\b{re.escape(en_bridge)}\b", monk_corpus, re.IGNORECASE),
                                f"I06 §7 {mkey} leaked forbidden EN bridge phrase {en_bridge!r}",
                            )
                        for zh_bridge in FORBIDDEN_BRIDGE_PHRASES_ZH:
                            self.assertNotIn(
                                zh_bridge,
                                monk_corpus,
                                f"I06 §7 {mkey} leaked forbidden ZH bridge phrase {zh_bridge!r}",
                            )
                        if mkey == "monkB":
                            for en_leak in TIER3_CROSS_REF_LEAKS_EN:
                                self.assertIsNone(
                                    re.search(rf"\b{re.escape(en_leak)}\b", monk_corpus, re.IGNORECASE),
                                    f"I06 §7 monkB leaked cross-reference token {en_leak!r}",
                                )
                            for zh_leak in TIER3_CROSS_REF_LEAKS_ZH:
                                self.assertNotIn(
                                    zh_leak,
                                    monk_corpus,
                                    f"I06 §7 monkB leaked cross-reference token {zh_leak!r}",
                                )

                    col = em["collision"]
                    self.assertEqual(set(col.keys()), COLLISION_KEYS)
                    for creq in COLLISION_KEYS:
                        self.assertIsInstance(col[creq], list)
                        self.assertGreaterEqual(len(col[creq]), 2)
                    for ax in col["irreducibleAxes"]:
                        self.assertEqual(set(ax.keys()), IRREDUCIBLE_AXIS_KEYS)

                    # Verify I06 Canvas & M4 parity (BUG-5 / C2)
                    canvas_nodes = canvas_blocks[0]["nodes"]
                    self.assertEqual(canvas_nodes[0]["type"], "group")
                    self.assertEqual(canvas_nodes[0]["color"], "6")
                    colors = {n.get("color") for n in canvas_nodes}
                    self.assertIn("#8C4A27", colors)
                    self.assertIn("#2C4D75", colors)
                    self.assertNotIn("#D48A63", sec7)
                    self.assertNotIn("#6C98CC", sec7)
                    self.assertIn("## 双电子僧侣隔离对撞 (Dual Electric Monks Collision)", sec7)
                    self.assertIn("## Dual Electric Monks Collision", sec7)

                # Validate Karpathy Wiki 10-key YAML frontmatter block
                wiki_yaml_raw = yaml_blocks[0].strip()
                if wiki_yaml_raw.startswith("---\n"):
                    wiki_yaml_raw = wiki_yaml_raw[4:]
                if wiki_yaml_raw.endswith("\n---"):
                    wiki_yaml_raw = wiki_yaml_raw[:-4]
                self.assertNotIn("type: dialectical-case", wiki_yaml_raw)
                self.assertNotIn("lenses_applied", wiki_yaml_raw)
                wiki_py = parse_yaml_pyyaml(wiki_yaml_raw)
                wiki_yq = parse_yaml_yq(wiki_yaml_raw)
                self.assertEqual(wiki_py, wiki_yq)
                # A04 polish: reject null values anywhere in Karpathy Wiki YAML frontmatter
                self.assertEqual(
                    find_null_paths(wiki_py),
                    [],
                    f"{filename} §7 Wiki YAML contains forbidden null values",
                )

                self.assertEqual(set(wiki_py.keys()), VALID_WIKI_KEYS)
                # T5 fix (M25): strict kebab-case slug
                self.assertIsInstance(wiki_py["slug"], str)
                self.assertRegex(wiki_py["slug"], slug_re, f"{filename}: invalid Wiki slug {wiki_py['slug']!r}")
                self.assertIn(wiki_py["type"], VALID_WIKI_TYPES)
                self.assertIn(wiki_py["type"], spec["expected_wiki_types"])
                self.assertIn(wiki_py["epistemic_status"], VALID_EPISTEMIC_STATUSES)
                self.assertIsInstance(wiki_py["lenses"], list)
                self.assertTrue(set(wiki_py["lenses"]).issubset(VALID_WIKI_LENS_TOKENS))
                if spec["lens_slug"] is not None:
                    self.assertIn(spec["lens_slug"], wiki_py["lenses"])
                self.assertIsInstance(wiki_py["sources"], list)
                self.assertIsInstance(wiki_py["tags"], list)
                self.assertIn("dialectica", wiki_py["tags"])
                # T5 fix (M19): strip leading '#' before rejecting numeric-only Obsidian tags
                for tag in wiki_py["tags"]:
                    cleaned_tag = str(tag).strip().lstrip("#")
                    self.assertTrue(cleaned_tag, f"Empty Obsidian tag in {filename}")
                    self.assertFalse(
                        cleaned_tag.isdigit(),
                        f"Numeric-only Obsidian tag forbidden: {tag!r}",
                    )
                wiki_keys_lower = collect_keys_recursively(wiki_py)
                self.assertTrue(wiki_keys_lower.isdisjoint(FORBIDDEN_SCORING_KEYS))
                # T5 fix (M29) + A05: true calendar validation & updated >= created
                parsed_dates: dict[str, datetime.date] = {}
                for date_key in ("created", "updated"):
                    date_str = str(wiki_py[date_key])
                    self.assertRegex(date_str, r"^\d{4}-\d{2}-\d{2}$")
                    try:
                        parsed_dates[date_key] = datetime.date.fromisoformat(date_str)
                    except ValueError as exc:
                        self.fail(f"{filename}: invalid calendar date for Wiki {date_key!r}: {date_str!r} ({exc})")
                self.assertGreaterEqual(
                    parsed_dates["updated"],
                    parsed_dates["created"],
                    f"{filename}: Wiki updated date precedes created date",
                )


class TestSection8PlatformAndDegradation(unittest.TestCase):
    """Class 7: Every card's §8 covers Antigravity, Codex (incl. Main-Agent invariant), and offline/no-Obsidian."""

    def test_all_cards_cover_dual_platforms_and_degradation(self) -> None:
        for filename in sorted(EXPECTED_CARDS):
            _fm, body = extract_frontmatter((INSTRUMENTS_DIR / filename).read_bytes())
            sec8 = dict(parse_h2_sections(body))[EXACT_8_HEADINGS[7]]
            with self.subTest(card=filename):
                self.assertIn("Antigravity", sec8)
                self.assertIn("Codex", sec8)
                self.assertIn("Main-Agent Read Invariant", sec8)
                self.assertTrue("离线" in sec8 and "Obsidian" in sec8)
                self.assertIn("MEMORY-CONCEPTUAL", sec8)
                self.assertIn("Mermaid", sec8)


class TestInstrument06ElectricMonksDeepProtocol(unittest.TestCase):
    """Class 8: Deep protocol verification for Instrument 06 (hermetic brief, dispatch templates, 3 tiers)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_text = (INSTRUMENTS_DIR / "06-electric-monks.md").read_text(encoding="utf-8")
        _fm, body = extract_frontmatter(cls.raw_text.encode("utf-8"))
        cls.sections = dict(parse_h2_sections(body))

    def test_three_phases_four_monk_slots_and_four_collision_outputs(self) -> None:
        text = self.raw_text
        for phase_marker in (
            "Phase 1: Asymmetric Paradigm Splitting",
            "Phase 2: Hermetically Isolated Parallel Execution",
            "Phase 3: Non-Compromise Collision",
        ):
            self.assertIn(phase_marker, text)

        for slot in (
            "Core Thesis",
            "coreThesis",
            "Steelman Moves",
            "Steelman Analytical Chain",
            "steelmanMoves",
            "Explicitly Accepted Costs",
            "acceptedCosts",
            "Self-Identified Stress Boundary",
            "stressBoundary",
            "Anti-Hedging Seal",
            "zero cross-visibility",
        ):
            self.assertIn(slot, text)

        for out in (
            "Irreducible Axes of Incompatibility",
            "irreducibleAxes",
            "Shared Hidden Premises",
            "sharedHiddenPremises",
            "Cross-Immanent Fractures",
            "immanentFractures",
            "Reframed Open Questions",
            "reframedQuestions",
            "05-reframe-engine.md",
            "ZERO numeric scores",
            "ZERO winner/loser verdicts",
            "ZERO 50/50 compromise",
        ):
            self.assertIn(out, text)

    def test_sealed_monk_brief_template_is_hermetic_zero_paired_labels(self) -> None:
        """BUG-1 regression: Sealed Monk Brief Template must disclose ZERO paired opposing agent."""
        sec8 = self.sections[EXACT_8_HEADINGS[7]]
        # Explicit main-agent sealing rule above template forbidding paired labels
        self.assertIn("Main-Agent Sealing Rule", sec8)
        self.assertIn("Sealed Monk Brief Template", sec8)

        blocks = extract_fenced_blocks(sec8)
        brief_blocks = [content for lang, content in blocks if lang == "text" and content.lstrip().startswith("ROLE:")]
        self.assertEqual(len(brief_blocks), 1, "Expected exactly 1 Sealed Monk Brief Template fenced text block")
        brief = brief_blocks[0]

        self.assertIn("ROLE: Standalone Dialectical Paradigm Analyst", brief)
        brief_lower = brief.lower()
        for forbidden_paired_label in FORBIDDEN_ISOLATION_PAIRED_LABELS:
            self.assertNotIn(
                forbidden_paired_label,
                brief_lower,
                f"Hermetic isolation leak: paired label {forbidden_paired_label!r} found inside Sealed Monk Brief Template",
            )

    def test_tier1_and_tier2_have_concrete_fenced_copy_ready_dispatch_templates(self) -> None:
        """BUG-2, R2-BUG-1, R2-BUG-2, and R2-NOTE-1 regression guards for Tier 1A/1B/2 templates."""
        sec8 = self.sections[EXACT_8_HEADINGS[7]]
        blocks = extract_fenced_blocks(sec8)

        # Tier 1A: Google Antigravity fenced JSON dispatch template (R2-NOTE-1 + A14)
        ag_blocks = [content for lang, content in blocks if lang == "json" and "invoke_subagent" in content]
        self.assertEqual(len(ag_blocks), 1, "Missing fenced JSON Tier 1A Antigravity invoke_subagent dispatch template")
        ag_payload = parse_json_no_duplicates(ag_blocks[0])
        self.assertIn("parallel_turn_calls", ag_payload)
        self.assertEqual(len(ag_payload["parallel_turn_calls"]), 2)
        for token in ("invoke_subagent", "send_message"):
            self.assertIn(token, ag_blocks[0])
        self.assertNotIn("paradigm_branch_1", ag_blocks[0])
        self.assertNotIn("paradigm_branch_2", ag_blocks[0])

        subagent_names: list[str] = []
        for call in ag_payload["parallel_turn_calls"]:
            self.assertEqual(call.get("tool"), "invoke_subagent")
            args = call["arguments"]
            self.assertIs(args.get("inherit_parent_history"), False)
            self.assertIs(args.get("allow_peer_messaging"), False)

            sname = args.get("subagent_name", "")
            self.assertIsInstance(sname, str)
            self.assertTrue(sname.strip(), "Tier 1A subagent_name must be non-empty")
            self.assertIsNone(
                re.search(r"(?:^|[_-])[12](?:$|[_-])", sname),
                f"Tier 1A subagent_name {sname!r} must not contain numbered _1/_2 pair cues",
            )
            sname_lower = sname.lower()
            prompt_lower = args["prompt"].lower()
            for forbidden_label in FORBIDDEN_ISOLATION_PAIRED_LABELS:
                self.assertNotIn(
                    forbidden_label,
                    sname_lower,
                    f"Tier 1A subagent_name {sname!r} leaked paired label {forbidden_label!r}",
                )
                self.assertNotIn(
                    forbidden_label,
                    prompt_lower,
                    f"Tier 1A prompt leaked paired label {forbidden_label!r}",
                )
            subagent_names.append(sname)

        self.assertEqual(len(set(subagent_names)), 2, "Tier 1A parallel subagent names must be distinct")
        self.assertEqual(
            set(subagent_names),
            {"cybernetic_paradigm_analyst", "dispositif_paradigm_analyst"},
        )

        # Tier 1B: OpenAI Codex fenced TOML config parsed via stdlib tomllib (R2-BUG-2 + A06)
        toml_blocks = [content for lang, content in blocks if lang == "toml" and "[agents]" in content]
        self.assertEqual(len(toml_blocks), 1, "Missing fenced TOML [agents] config for Tier 1B Codex")
        cfg = tomllib.loads(toml_blocks[0])
        self.assertIn("agents", cfg, "Tier 1B TOML must define [agents] table")
        self.assertTrue(is_strict_int(cfg["agents"].get("max_threads")))
        self.assertGreaterEqual(cfg["agents"]["max_threads"], 2)
        self.assertTrue(is_strict_int(cfg["agents"].get("max_depth")))
        self.assertGreaterEqual(cfg["agents"]["max_depth"], 1)

        # Tier 1B Codex spawn_agent prompt isolation check (A01)
        codex_blocks = [content for lang, content in blocks if lang == "text" and "spawn_agent" in content]
        self.assertEqual(len(codex_blocks), 1, "Missing fenced Tier 1B Codex spawn_agent dispatch template")
        for token in ("catalog_prompt.rs", "06-electric-monks.md", "spawn_agent", "wait", "close_agent"):
            self.assertIn(token, codex_blocks[0])
        codex_messages = re.findall(r'message\s*=\s*"([^"]*)"', codex_blocks[0])
        self.assertGreaterEqual(len(codex_messages), 2, "Tier 1B must dispatch 2 isolated spawn_agent messages")
        for msg in codex_messages:
            msg_lower = msg.lower()
            for forbidden_label in FORBIDDEN_ISOLATION_PAIRED_LABELS:
                self.assertNotIn(
                    forbidden_label,
                    msg_lower,
                    f"Tier 1B spawn_agent message leaked paired label {forbidden_label!r}",
                )

        # R2-BUG-2: Tier 2 trigger prose must NOT contradict Tier 1B's max_depth = 1
        tier2_match = re.search(r"#### Tier 2.*?(?=#### Tier 3)", sec8, re.DOTALL)
        self.assertIsNotNone(tier2_match, "Missing Tier 2 section in 06-electric-monks.md §8")
        tier2_prose = tier2_match.group(0)
        self.assertIn("max_depth = 0", tier2_prose)
        self.assertIn("嵌套子代理", tier2_prose)
        self.assertRegex(tier2_prose, r"max_depth\s*=\s*1`?\s*上限")
        self.assertNotIn("Codex 关闭 `multi_agent`、`max_depth=1`", sec8)
        self.assertNotIn("Codex 关闭 multi_agent、max_depth=1", sec8)
        self.assertIsNone(
            re.search(r"关闭[^。\n]{0,40}max_depth\s*=\s*1(?!`?\s*上限)", tier2_prose),
            "Tier 2 trigger prose must not list bare unqualified max_depth=1 as disabled from depth-0",
        )

        # Tier 2: Isolated CLI / Subprocess fenced bash template (R2-BUG-1 + A16 + A17)
        bash_blocks = [content for lang, content in blocks if lang in ("bash", "sh") and "mktemp -d" in content]
        self.assertEqual(len(bash_blocks), 1, "Missing fenced bash Tier 2 isolated subprocess fallback template")
        bash = bash_blocks[0]
        for token in (
            "mktemp -d",
            "chmod 700",
            "brief_a.txt",
            "brief_b.txt",
            "codex exec",
            "--ephemeral",
            "--output-last-message",
            "out_a.md",
            "out_b.md",
            "log_a.txt",
            "log_b.txt",
            "rc_a",
            "rc_b",
            'rm -rf -- "$TMP_MONKS"',
        ):
            self.assertIn(token, bash, f"Missing Tier 2 subprocess template element {token!r}")

        bash_exec_lines = [ln for ln in bash.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
        bash_exec_body = "\n".join(bash_exec_lines)
        self.assertGreaterEqual(bash_exec_body.count("codex exec"), 2, "Tier 2 template must launch TWO parallel codex exec calls")
        self.assertGreaterEqual(bash_exec_body.count("--ephemeral"), 2, "Both Tier 2 subprocess calls must use --ephemeral")
        self.assertGreaterEqual(bash_exec_body.count("2>&1"), 2, "Both Tier 2 subprocess calls must redirect stdout+stderr to isolated logs")
        self.assertNotIn("--resume", bash_exec_body, "Tier 2 subprocess calls must NEVER pass --resume")
        self.assertIsNone(
            re.search(r"\bcodex\s+exec\s+resume\b", bash_exec_body),
            "Tier 2 subprocess calls must NEVER invoke 'codex exec resume'",
        )

        # R2-BUG-1: forbid multi-PID wait that silently swallows Branch-A exit code; enforce race-free dual wait + rc checks
        self.assertIsNone(
            re.search(r'wait\s+"?\$pid_a"?\s+"?\$pid_b"?', bash),
            "Multi-PID wait '$pid_a' '$pid_b' silently swallows Branch-A exit status in GNU bash",
        )
        self.assertIsNone(
            re.search(r'wait\s+"?\$pid_b"?\s+"?\$pid_a"?', bash),
            "Multi-PID wait '$pid_b' '$pid_a' silently swallows Branch-B exit status in GNU bash",
        )
        self.assertRegex(bash_exec_body, r'wait\s+"?\$pid_a"?\s*\|\|\s*rc_a=\$\?')
        self.assertRegex(bash_exec_body, r'wait\s+"?\$pid_b"?\s*\|\|\s*rc_b=\$\?')
        self.assertIn("rc_a != 0", bash_exec_body)
        self.assertIn("rc_b != 0", bash_exec_body)
        self.assertRegex(bash_exec_body, r"\bexit\s+1\b")

        # Defensive rm -rf -- in both EXIT trap and final cleanup (zero bare rm -rf "$TMP_MONKS")
        self.assertGreaterEqual(
            bash_exec_body.count('rm -rf -- "$TMP_MONKS"'),
            2,
            "Tier 2 bash template must use 'rm -rf -- \"$TMP_MONKS\"' in both EXIT trap and final cleanup",
        )
        self.assertIsNone(
            re.search(r'rm\s+-rf\s+"?\$TMP_MONKS"?', bash_exec_body),
            "Tier 2 bash template must pass '--' before \"$TMP_MONKS\" in rm -rf",
        )

        # A17: Tier 2 bash heredoc bodies must contain zero paired labels
        heredocs = re.findall(r"cat\s+<<'EOF'[^\n]*\n(.*?)\nEOF", bash, re.DOTALL)
        self.assertEqual(len(heredocs), 2, "Tier 2 bash template must populate exactly 2 brief heredocs")
        for hd in heredocs:
            hd_lower = hd.lower()
            for forbidden_label in FORBIDDEN_ISOLATION_PAIRED_LABELS:
                self.assertNotIn(
                    forbidden_label,
                    hd_lower,
                    f"Tier 2 bash heredoc leaked paired label {forbidden_label!r}",
                )

        syntax_check = subprocess.run(["/bin/bash", "-n"], input=bash, text=True, capture_output=True)
        self.assertEqual(
            syntax_check.returncode,
            0,
            f"Tier 2 bash template failed bash -n syntax check: {syntax_check.stderr}",
        )

    def test_tier2_bash_template_catches_branch_a_crash_and_cleans_tempdir(self) -> None:
        """Behavioral R2-BUG-1 verification: extracted Tier 2 bash exits 1 on Branch-A crash & cleans TMP_MONKS."""
        sec8 = self.sections[EXACT_8_HEADINGS[7]]
        blocks = extract_fenced_blocks(sec8)
        bash_blocks = [content for lang, content in blocks if lang in ("bash", "sh") and "mktemp -d" in content]
        self.assertEqual(len(bash_blocks), 1)
        bash_script = bash_blocks[0]

        mock_codex_src = (
            "#!/bin/bash\n"
            "set -euo pipefail\n"
            "out_file=''\n"
            "while [[ $# -gt 0 ]]; do\n"
            "  case \"$1\" in\n"
            "    --output-last-message)\n"
            "      out_file=\"$2\"\n"
            "      shift 2\n"
            "      ;;\n"
            "    *)\n"
            "      shift\n"
            "      ;;\n"
            "  esac\n"
            "done\n"
            "brief=$(cat)\n"
            "echo \"CONCURRENT_STDOUT_NOISE\"\n"
            "echo \"CONCURRENT_STDERR_NOISE\" >&2\n"
            "if [[ \"$out_file\" == *out_a.md ]]; then\n"
            "  sleep 0.05\n"
            "  if [[ \"${MOCK_FAIL_A:-0}\" == \"1\" ]]; then\n"
            "    printf 'PARTIAL_CRASH_OUTPUT\\n' > \"$out_file\"\n"
            "    exit 1\n"
            "  fi\n"
            "  printf 'CLEAN_BRANCH_A_RESULT (%d bytes)\\n' \"${#brief}\" > \"$out_file\"\n"
            "  exit 0\n"
            "else\n"
            "  sleep 0.15\n"
            "  printf 'CLEAN_BRANCH_B_RESULT (%d bytes)\\n' \"${#brief}\" > \"$out_file\"\n"
            "  exit 0\n"
            "fi\n"
        )

        with tempfile.TemporaryDirectory(prefix="dialectica_m2_tier2_test_") as tmp_root:
            root_path = Path(tmp_root)
            mock_bin = root_path / "bin"
            sandbox_tmp = root_path / "tmp"
            mock_bin.mkdir(mode=0o700)
            sandbox_tmp.mkdir(mode=0o700)

            mock_codex = mock_bin / "codex"
            mock_codex.write_text(mock_codex_src, encoding="utf-8")
            mock_codex.chmod(mock_codex.stat().st_mode | stat.S_IXUSR)

            base_env = os.environ.copy()
            base_env["PATH"] = f"{mock_bin}:{base_env.get('PATH', '')}"
            base_env["TMPDIR"] = str(sandbox_tmp)

            # Case 1: Branch A crashes (exit 1) while slower Branch B succeeds (exit 0)
            fail_env = base_env.copy()
            fail_env["MOCK_FAIL_A"] = "1"
            res_fail = subprocess.run(
                ["/bin/bash"],
                input=bash_script,
                text=True,
                capture_output=True,
                env=fail_env,
                timeout=15,
            )
            self.assertEqual(res_fail.returncode, 1, f"Expected exit 1 when Branch A fails; stderr={res_fail.stderr!r}")
            self.assertIn("Isolated worker failure (rc_a=1, rc_b=0)", res_fail.stderr)
            self.assertEqual(res_fail.stdout, "", "Partial crash output or noisy logs leaked to stdout on failure")
            self.assertEqual(
                list(sandbox_tmp.iterdir()),
                [],
                f"Leftover temp dirs remained after Branch-A crash: {list(sandbox_tmp.iterdir())}",
            )

            # Case 2: Both branches succeed -> clean separated stdout, zero log interleaving, zero leftover dirs
            ok_env = base_env.copy()
            ok_env["MOCK_FAIL_A"] = "0"
            res_ok = subprocess.run(
                ["/bin/bash"],
                input=bash_script,
                text=True,
                capture_output=True,
                env=ok_env,
                timeout=15,
            )
            self.assertEqual(res_ok.returncode, 0, f"Expected exit 0 when both branches succeed; stderr={res_ok.stderr!r}")
            self.assertIn("CLEAN_BRANCH_A_RESULT", res_ok.stdout)
            self.assertIn("=== ISOLATED OUTPUT BOUNDARY ===", res_ok.stdout)
            self.assertIn("CLEAN_BRANCH_B_RESULT", res_ok.stdout)
            self.assertNotIn("CONCURRENT_STDOUT_NOISE", res_ok.stdout)
            self.assertNotIn("CONCURRENT_STDERR_NOISE", res_ok.stderr)
            self.assertEqual(
                list(sandbox_tmp.iterdir()),
                [],
                f"Leftover temp dirs remained after clean run: {list(sandbox_tmp.iterdir())}",
            )

    def test_codex_main_agent_read_invariant_and_three_tier_degradation_ladder(self) -> None:
        sec8 = self.sections[EXACT_8_HEADINGS[7]]
        self.assertIn("Codex Main-Agent Read Invariant", sec8)
        self.assertIn("catalog_prompt.rs", sec8)
        self.assertIn("亲自读取", sec8)
        self.assertIn("严禁把读取", sec8)

        self.assertIn("Tier 1", sec8)
        self.assertIn("Google Antigravity", sec8)
        self.assertIn("OpenAI Codex", sec8)
        self.assertIn("spawn_agent", sec8)
        self.assertIn("Sealed Monk Brief Template", sec8)

        self.assertIn("Tier 2", sec8)
        self.assertIn("isolated-cli-subprocess", sec8)
        self.assertIn("codex exec", sec8)

        self.assertIn("Tier 3", sec8)
        self.assertIn("[Degraded: Single-Context Simulation]", sec8)
        self.assertIn("degraded-single-context-simulation", sec8)
        self.assertIn("Sequential Cognitive Quarantine", sec8)
        self.assertIn("Pass A", sec8)
        self.assertIn("QUARANTINE RESET", sec8)
        self.assertIn("Pass B", sec8)
        self.assertIn("Pass C", sec8)

    def test_bilingual_forbidden_bridge_phrases_and_tier3_cross_ref_leak_checklist(self) -> None:
        sec8 = self.sections[EXACT_8_HEADINGS[7]]
        for en_phrase in FORBIDDEN_BRIDGE_PHRASES_EN:
            self.assertIn(f'"{en_phrase}"', sec8)
        for zh_phrase in FORBIDDEN_BRIDGE_PHRASES_ZH:
            self.assertIn(f'"{zh_phrase}"', sec8)
        # BUG-6 fix: Tier 3 cross-reference leak tokens
        self.assertIn("跨通道互指泄露禁词表", sec8)
        for en_leak in TIER3_CROSS_REF_LEAKS_EN:
            self.assertIn(f'"{en_leak}"', sec8)
        for zh_leak in TIER3_CROSS_REF_LEAKS_ZH:
            self.assertIn(f'"{zh_leak}"', sec8)


class TestCrossCardStructuralConsistency(unittest.TestCase):
    """Class 9: Cross-card uniqueness and canonical relative link target resolution."""

    def test_unique_ids_slugs_and_lens_ids_across_all_six_cards(self) -> None:
        instrument_ids: list[str] = []
        slugs: list[str] = []
        lens_ids: list[Any] = []
        for filename in sorted(EXPECTED_CARDS):
            fm_raw, _body = extract_frontmatter((INSTRUMENTS_DIR / filename).read_bytes())
            fm = parse_yaml_pyyaml(fm_raw)
            instrument_ids.append(fm["instrument_id"])
            slugs.append(fm["slug"])
            lens_ids.append(fm["lens_id"])

        self.assertEqual(instrument_ids, ["I01", "I02", "I03", "I04", "I05", "I06"])
        self.assertEqual(len(set(slugs)), 6)
        self.assertEqual(lens_ids, [1, 2, 3, 4, 5, "monks"])

    def test_all_relative_markdown_links_resolve_to_canonical_skill_paths(self) -> None:
        link_re = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
        for filename in sorted(EXPECTED_CARDS):
            card_path = INSTRUMENTS_DIR / filename
            text = card_path.read_text(encoding="utf-8")
            with self.subTest(card=filename):
                for _label, target in link_re.findall(text):
                    if target.startswith(("http://", "https://", "#")):
                        continue
                    resolved = (card_path.parent / target).resolve()
                    rel = resolved.relative_to(SKILL_ROOT.resolve()).as_posix()
                    self.assertIn(
                        rel,
                        CANONICAL_SKILL_PATHS,
                        f"{filename}: relative link {target!r} resolved to non-canonical path {rel!r}",
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
