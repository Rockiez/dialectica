"""Unit tests for Dialectica Milestone M1: Core Kernel, Platform Metadata & Packaging (F01-F06).

Runs with pure Python 3.12 stdlib under `/opt/pyenv/shims/python3` and invokes
`/usr/bin/python3` (PyYAML 6.x) and `/usr/bin/yq` (3.x) as real external YAML
parsers to validate the strict multi-parser intersection across `skills-ref`
(`strictyaml`), Google Antigravity, Codex Rust `parser.rs`, and Codex
`quick_validate.py`.

IMPORTANT PARALLELISM INVARIANT:
Milestones M2, M3, and M4 run concurrently with M1. Therefore, this test module
NEVER asserts filesystem `.exists()` on any M2 (`references/instruments/*`),
M3 (`references/sourcing-protocol.md`, `references/wiki-schema.md`,
`demo/sample-dialectica.canvas`), or M4 (`templates/dialectical-lens.html`,
`demo/dialectical-lens-demo.html`) deliverable. All `SKILL.md` link checks are
enforced strictly against the frozen 9-path contract in `PROJECT.md`.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import unicodedata
import unittest
from pathlib import Path
from typing import Any


SKILL_DIR = Path(os.environ.get("DIALECTICA_SKILL_DIR", "/home/antigravity/dialectica"))
PYYAML_PYTHON = "/usr/bin/python3"
YQ_BIN = "/usr/bin/yq"

ALLOWED_FM_KEYS = frozenset({"name", "description", "license", "metadata"})
FORBIDDEN_FM_KEYS = frozenset({"compatibility", "allowed-tools"})

CONTRACTED_RESOURCE_PATHS = (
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
)

CANONICAL_PACKAGE_PATHS = (
    "SKILL.md",
    "README.md",
    "agents/openai.yaml",
    *CONTRACTED_RESOURCE_PATHS,
    "demo/dialectical-lens-demo.html",
    "demo/sample-dialectica.canvas",
)

CANONICAL_PACKAGE_DIRS = (
    "agents",
    "references",
    "references/instruments",
    "templates",
    "demo",
)

EXOTIC_LINEBREAKS = (
    "\r",
    "\x0b",
    "\x0c",
    "\x1c",
    "\x1d",
    "\x1e",
    "\x85",
    "\u2028",
    "\u2029",
)

FORBIDDEN_INVISIBLE_CHARS = (
    ("\u200b", "ZERO WIDTH SPACE (U+200B)"),
    ("\u200c", "ZERO WIDTH NON-JOINER (U+200C)"),
    ("\u200d", "ZERO WIDTH JOINER (U+200D)"),
    ("\u2060", "WORD JOINER (U+2060)"),
    ("\ufeff", "BYTE ORDER MARK / ZWNBSP (U+FEFF)"),
    ("\u00a0", "NO-BREAK SPACE (U+00A0)"),
    ("\u00ad", "SOFT HYPHEN (U+00AD)"),
    ("\u200e", "LEFT-TO-RIGHT MARK (U+200E)"),
    ("\u200f", "RIGHT-TO-LEFT MARK (U+200F)"),
    ("\u061c", "ARABIC LETTER MARK (U+061C)"),
    ("\u202a", "LEFT-TO-RIGHT EMBEDDING (U+202A)"),
    ("\u202b", "RIGHT-TO-LEFT EMBEDDING (U+202B)"),
    ("\u202c", "POP DIRECTIONAL FORMATTING (U+202C)"),
    ("\u202d", "LEFT-TO-RIGHT OVERRIDE (U+202D)"),
    ("\u202e", "RIGHT-TO-LEFT OVERRIDE (U+202E)"),
    ("\u2066", "LEFT-TO-RIGHT ISOLATE (U+2066)"),
    ("\u2067", "RIGHT-TO-LEFT ISOLATE (U+2067)"),
    ("\u2068", "FIRST STRONG ISOLATE (U+2068)"),
    ("\u2069", "POP DIRECTIONAL ISOLATE (U+2069)"),
)

BOMS = (
    (b"\xef\xbb\xbf", "UTF-8 BOM"),
    (b"\xff\xfe", "UTF-16 LE BOM"),
    (b"\xfe\xff", "UTF-16 BE BOM"),
)


class M1ValidationError(AssertionError):
    """Raised when an M1 deliverable or synthetic fixture violates a contract."""


_PYYAML_STRICT_SCRIPT = r"""
import json
import sys
import yaml

src = sys.stdin.read()
opts = json.loads(sys.argv[1])
allow_seq = opts.get("allow_sequences", False)
req_quoted_strs = opts.get("require_quoted_string_values", False)
req_unquoted_keys = opts.get("require_unquoted_keys", False)
forbid_block_scalars = opts.get("forbid_block_scalars", True)

# 1. Event-stream strictyaml-equivalent checks
events = list(yaml.parse(src))
stack = []  # entries: ["map", expecting_key: bool] or ["seq"]
for ev in events:
    if isinstance(ev, yaml.AliasEvent):
        raise ValueError(f"YAML alias forbidden: *{ev.anchor}")
    if getattr(ev, "anchor", None) is not None:
        raise ValueError(f"YAML anchor forbidden: &{ev.anchor}")
    if getattr(ev, "tag", None) is not None:
        raise ValueError(f"Explicit YAML tag forbidden: {ev.tag}")

    is_key = bool(stack and stack[-1][0] == "map" and stack[-1][1])

    if isinstance(ev, yaml.MappingStartEvent):
        if ev.flow_style:
            raise ValueError("YAML flow mapping ({...}) is forbidden")
        if stack and stack[-1][0] == "map":
            stack[-1][1] = not stack[-1][1]
        stack.append(["map", True])
    elif isinstance(ev, yaml.MappingEndEvent):
        stack.pop()
    elif isinstance(ev, yaml.SequenceStartEvent):
        if ev.flow_style:
            raise ValueError("YAML flow sequence ([...]) is forbidden")
        if not allow_seq:
            raise ValueError("YAML sequences are forbidden here")
        if stack and stack[-1][0] == "map":
            stack[-1][1] = not stack[-1][1]
        stack.append(["seq"])
    elif isinstance(ev, yaml.SequenceEndEvent):
        stack.pop()
    elif isinstance(ev, yaml.ScalarEvent):
        if ev.style is None and ": " in ev.value:
            raise ValueError(f"Unquoted scalar contains ': ': {ev.value!r}")
        if is_key and req_unquoted_keys and ev.style is not None:
            raise ValueError(f"Mapping key must be unquoted: {ev.value!r}")
        if (not is_key) and forbid_block_scalars and ev.style in ("|", ">"):
            raise ValueError(f"YAML block scalar ({ev.style!r}) is forbidden: {ev.value!r}")
        if (not is_key) and req_quoted_strs:
            # Permit unquoted YAML 1.2 booleans true/false ONLY; all other scalars must be quoted (' or ")
            if ev.style is None:
                if ev.value not in ("true", "false"):
                    raise ValueError(f"String value must be quoted: {ev.value!r}")
            elif ev.style not in ('"', "'"):
                raise ValueError(
                    f"String value must use single/double quotes (not {ev.style!r}): {ev.value!r}"
                )
        if stack and stack[-1][0] == "map":
            stack[-1][1] = not stack[-1][1]


# 2. Duplicate-key-rejecting SafeLoader
class UniqueKeySafeLoader(yaml.SafeLoader):
    pass


def _construct_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"duplicate YAML key: {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeySafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_mapping,
)

data = yaml.load(src, Loader=UniqueKeySafeLoader)
# Strict json.dumps without default=str catches unquoted datetime.date coercion
print(json.dumps(data, ensure_ascii=False))
"""


def strict_type_equal(a: object, b: object) -> bool:
    """Recursive equality requiring identical Python types (rejects True == 1)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(strict_type_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(strict_type_equal(x, y) for x, y in zip(a, b))
    return a == b


def parse_yaml_with_pyyaml_strict(
    yaml_text: str,
    *,
    allow_sequences: bool = False,
    require_quoted_string_values: bool = False,
    require_unquoted_keys: bool = False,
    forbid_block_scalars: bool = True,
) -> Any:
    """Parse YAML via `/usr/bin/python3` PyYAML with strictyaml-equivalent checks."""
    opts = json.dumps(
        {
            "allow_sequences": allow_sequences,
            "require_quoted_string_values": require_quoted_string_values,
            "require_unquoted_keys": require_unquoted_keys,
            "forbid_block_scalars": forbid_block_scalars,
        }
    )
    proc = subprocess.run(
        [PYYAML_PYTHON, "-c", _PYYAML_STRICT_SCRIPT, opts],
        input=yaml_text,
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=10,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip()
        raise M1ValidationError(f"PyYAML strict parse failed: {err}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise M1ValidationError(f"PyYAML JSON decode failed: {exc}") from exc


def parse_yaml_with_yq(yaml_text: str) -> Any:
    """Parse YAML via `/usr/bin/yq '.'` and reject multi-doc concatenated output."""
    proc = subprocess.run(
        [YQ_BIN, "."],
        input=yaml_text,
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=10,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip()
        raise M1ValidationError(f"yq parse failed: {err}")
    if not proc.stdout.strip():
        raise M1ValidationError("yq produced empty output")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise M1ValidationError(f"yq emitted invalid or multi-document JSON: {exc}") from exc


def parse_yaml_dual(
    yaml_text: str,
    *,
    allow_sequences: bool = False,
    require_quoted_string_values: bool = False,
    require_unquoted_keys: bool = False,
    forbid_block_scalars: bool = True,
) -> Any:
    """Parse YAML via BOTH PyYAML strict and yq and assert strict recursive type parity."""
    py_data = parse_yaml_with_pyyaml_strict(
        yaml_text,
        allow_sequences=allow_sequences,
        require_quoted_string_values=require_quoted_string_values,
        require_unquoted_keys=require_unquoted_keys,
        forbid_block_scalars=forbid_block_scalars,
    )
    yq_data = parse_yaml_with_yq(yaml_text)
    if not strict_type_equal(py_data, yq_data):
        raise M1ValidationError(
            f"PyYAML and yq parsed divergent structures/types:\nPyYAML={py_data!r}\nyq={yq_data!r}"
        )
    return py_data


def validate_text_hygiene_and_lines(
    raw_bytes: bytes,
    *,
    check_single_trailing_newline: bool = True,
) -> tuple[str, int]:
    """Validate UTF-8 no-BOM encoding, Unix LF, invisible Unicode, trailing spaces, and wc -l parity."""
    for bom, label in BOMS:
        if raw_bytes.startswith(bom):
            raise M1ValidationError(f"File must not start with {label}")
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise M1ValidationError(f"Invalid UTF-8 encoding: {exc}") from exc

    for ch in EXOTIC_LINEBREAKS:
        if ch in text:
            raise M1ValidationError(f"Forbidden line break character detected: {ch!r}")

    for ch, label in FORBIDDEN_INVISIBLE_CHARS:
        if ch in text:
            raise M1ValidationError(f"Forbidden invisible Unicode character detected: {label}")

    for ch in text:
        code = ord(ch)
        if (code < 32 and ch not in ("\n", "\t")) or code == 127:
            raise M1ValidationError(f"Forbidden control character detected: U+{code:04X}")
        if ch != " " and unicodedata.category(ch) == "Zs":
            char_name = unicodedata.name(ch, f"U+{code:04X}")
            raise M1ValidationError(
                f"Forbidden non-ASCII Unicode space separator (Zs) detected: {char_name} (U+{code:04X})"
            )

    if not raw_bytes.endswith(b"\n"):
        raise M1ValidationError("File must end with a trailing Unix LF ('\\n')")
    if check_single_trailing_newline and raw_bytes.endswith(b"\n\n"):
        raise M1ValidationError("File must end with exactly one trailing LF (no trailing blank line)")

    lines = text.splitlines()
    for lineno, line in enumerate(lines, start=1):
        if line != line.rstrip(" \t"):
            raise M1ValidationError(
                f"Trailing whitespace (space/tab) detected on line {lineno}: {line!r}"
            )

    nl_count = text.count("\n")
    sl_count = len(lines)
    wc_proc = subprocess.run(
        ["wc", "-l"],
        input=raw_bytes,
        capture_output=True,
        check=True,
        timeout=5,
    )
    wc_count = int(wc_proc.stdout.strip())
    if not (nl_count == sl_count == wc_count):
        raise M1ValidationError(
            f"Line count mismatch: count('\\n')={nl_count}, splitlines()={sl_count}, wc -l={wc_count}"
        )
    return text, wc_count


def validate_skill_dir_casing(skill_dir: Path) -> None:
    """Verify exact uppercase `SKILL.md` filename casing via os.listdir."""
    if not skill_dir.is_dir():
        raise M1ValidationError(f"Skill directory does not exist: {skill_dir}")
    entries = os.listdir(skill_dir)
    matches = [entry for entry in entries if entry.lower() == "skill.md"]
    if matches != ["SKILL.md"]:
        raise M1ValidationError(
            f"Expected exact uppercase 'SKILL.md' entry in {skill_dir}; found {matches!r}"
        )


def _strip_fenced_code_blocks(text: str) -> str:
    """Replace fenced code blocks (``` or ~~~) with blank lines while preserving line count."""
    out: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        fence_match = re.match(r"^[ ]{0,3}(`{3,}|~{3,})", line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len and line[fence_match.end() :].strip() == "":
                in_fence = False
            out.append("")
            continue
        out.append("" if in_fence else line)
    return "\n".join(out)


def _strip_indented_code_blocks(text: str) -> str:
    """Replace 4-space / tab indented CommonMark code blocks with blank lines.

    Preserves line count and avoids stripping legitimate nested list sub-items.
    """
    lines = text.splitlines()
    out: list[str] = []
    in_indented_code = False
    prev_was_blank_or_block_break = True
    prev_nonblank_was_list = False
    list_marker_re = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
    block_break_re = re.compile(r"^[ ]{0,3}(?:#{1,6}(?:\s|$)|(?:[-*_]\s*){3,}$)")

    for line in lines:
        if not line.strip():
            out.append("")
            prev_was_blank_or_block_break = True
            continue

        is_indented_4 = line.startswith("    ") or line.startswith("\t")
        is_list_item = bool(list_marker_re.match(line))

        if in_indented_code:
            if is_indented_4:
                out.append("")
                continue
            in_indented_code = False

        if is_indented_4 and prev_was_blank_or_block_break:
            # Outside an active list, any 4-space indented line after a blank line/block break
            # is a CommonMark indented code block; inside a list, non-list-marker 4-space lines
            # after a blank line are stripped so links cannot hide in indented code.
            if (not prev_nonblank_was_list) or (not is_list_item):
                in_indented_code = True
                out.append("")
                continue

        out.append(line)
        prev_was_blank_or_block_break = bool(block_break_re.match(line))
        prev_nonblank_was_list = is_list_item

    return "\n".join(out)


def _strip_block_html_comments(text: str) -> str:
    """Strip CommonMark block-level HTML comments (starting at col 0-3 with `<!--`) preserving line count."""
    lines = text.splitlines()
    out: list[str] = []
    in_comment = False
    for line in lines:
        if not in_comment:
            m = re.match(r"^[ ]{0,3}<!--", line)
            if m:
                end_idx = line.find("-->", m.end())
                if end_idx != -1:
                    out.append(line[end_idx + 3 :])
                else:
                    in_comment = True
                    out.append("")
                continue
            out.append(line)
        else:
            end_idx = line.find("-->")
            if end_idx != -1:
                in_comment = False
                out.append(line[end_idx + 3 :])
            else:
                out.append("")
    return "\n".join(out)


def _strip_inline_code_spans_in_block(block: str) -> str:
    """Replace CommonMark inline code spans (`...`, ``...``, etc.) within a single block.

    Respects backslash-escaped backticks outside code spans (CommonMark §6.1:
    backslashes escape punctuation outside code spans, but are literal inside).
    Preserves newline count when stripping multi-line inline code spans.
    """
    out: list[str] = []
    i = 0
    n = len(block)
    while i < n:
        if block[i] == "\\" and i + 1 < n and block[i + 1] in ("`", "\\"):
            out.append(block[i : i + 2])
            i += 2
            continue
        if block[i] == "`":
            j = i
            while j < n and block[j] == "`":
                j += 1
            tick_count = j - i
            k = j
            matched_end = -1
            while k < n:
                if block[k] == "`":
                    m = k
                    while m < n and block[m] == "`":
                        m += 1
                    if m - k == tick_count:
                        matched_end = m
                        break
                    k = m
                else:
                    k += 1
            if matched_end != -1:
                nl_count = block[i:matched_end].count("\n")
                out.append(("\n" * nl_count) + " ")
                i = matched_end
                continue
            out.append(block[i:j])
            i = j
            continue
        out.append(block[i])
        i += 1
    return "".join(out)


def _strip_inline_code_spans(text: str) -> str:
    """Strip CommonMark inline code spans without crossing blank-line paragraph boundaries."""
    parts = re.split(r"(\n[ \t]*\n)", text)
    return "".join(
        part if idx % 2 == 1 else _strip_inline_code_spans_in_block(part)
        for idx, part in enumerate(parts)
    )


def _strip_markdown_code(text: str) -> str:
    """Strip fenced code blocks, 4-space indented code blocks, inline code spans, and HTML comments."""
    unfenced = _strip_fenced_code_blocks(text)
    unindented = _strip_indented_code_blocks(unfenced)
    no_block_comments = _strip_block_html_comments(unindented)
    no_inline_code = _strip_inline_code_spans(no_block_comments)
    return re.sub(
        r"<!--.*?-->",
        lambda m: "\n" * m.group(0).count("\n"),
        no_inline_code,
        flags=re.DOTALL,
    )


def _extract_fenced_code_blocks(text: str) -> list[tuple[str, str]]:
    """Return list of (info_string, block_content) for all fenced code blocks in Markdown."""
    blocks: list[tuple[str, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    info = ""
    buf: list[str] = []
    for line in text.splitlines():
        fence_match = re.match(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$", line)
        if fence_match:
            marker = fence_match.group(1)
            rest = fence_match.group(2).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                info = rest
                buf = []
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and rest == "":
                blocks.append((info, "\n".join(buf)))
                in_fence = False
                info = ""
                buf = []
                continue
        if in_fence:
            buf.append(line)
    if in_fence:
        raise M1ValidationError("Unclosed fenced code block detected in Markdown document")
    return blocks


def _extract_markdown_section(body: str, heading_pattern: str, level: int) -> str:
    """Extract the content of a Markdown heading section at exact `level` up to next <= level heading."""
    in_fence = False
    fence_char = ""
    fence_len = 0
    collecting = False
    collected: list[str] = []
    heading_re = re.compile(r"^[ ]{0,3}(#{1,6})\s+(.+?)\s*$")
    target_re = re.compile(heading_pattern, re.IGNORECASE)

    for line in body.splitlines():
        fence_match = re.match(r"^[ ]{0,3}(`{3,}|~{3,})", line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len and line[fence_match.end() :].strip() == "":
                in_fence = False
            if collecting:
                collected.append(line)
            continue

        if not in_fence:
            hm = heading_re.match(line)
            if hm:
                h_level = len(hm.group(1))
                h_title = hm.group(2)
                if collecting and h_level <= level:
                    break
                if not collecting and h_level == level and target_re.search(h_title):
                    collecting = True
                    continue

        if collecting:
            collected.append(line)

    if not collecting:
        raise M1ValidationError(
            f"Missing required level-{level} Markdown section matching {heading_pattern!r}"
        )
    return "\n".join(collected)


def _parse_top_level_bullets(block: str) -> list[str]:
    """Parse top-level Markdown bullet items (plus their indented sub-lines) into discrete entries."""
    entries: list[str] = []
    current: list[str] = []
    for line in block.splitlines():
        if re.match(r"^(?:-|\*)\s+", line):
            if current:
                entries.append("\n".join(current))
            current = [line]
        elif current and (line.startswith("  ") or line.startswith("\t")):
            current.append(line)
        elif not line.strip():
            if current:
                entries.append("\n".join(current))
                current = []
        else:
            if current:
                entries.append("\n".join(current))
                current = []
    if current:
        entries.append("\n".join(current))
    return entries


def _split_markdown_table_cells(raw_row: str, *, doc_name: str = "Markdown", lineno: int = 0) -> list[str]:
    """Split a pipe-bordered Markdown table row into cells on unescaped `|` characters."""
    stripped = raw_row.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        loc = f" on line {lineno}" if lineno else ""
        raise M1ValidationError(
            f"{doc_name} malformed table row{loc} (must start and end with '|'): {raw_row!r}"
        )
    inner = stripped[1:-1]
    cells: list[str] = []
    buf: list[str] = []
    i = 0
    n = len(inner)
    while i < n:
        if inner[i] == "\\" and i + 1 < n and inner[i + 1] in ("|", "\\"):
            buf.append(inner[i : i + 2])
            i += 2
            continue
        if inner[i] == "|":
            cells.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(inner[i])
        i += 1
    cells.append("".join(buf).strip())
    return cells


def _validate_all_markdown_tables(text: str, *, doc_name: str = "Markdown") -> list[list[list[str]]]:
    """Validate every Markdown table outside code fences for exact header/separator/row column counts."""
    unfenced = _strip_fenced_code_blocks(text)
    lines = unfenced.splitlines()
    sep_re = re.compile(r"^\|(?:\s*:?-+:?\s*\|)+\s*$")
    tables: list[list[list[str]]] = []
    i = 0
    n = len(lines)
    while i < n - 1:
        if lines[i].lstrip().startswith("|") and sep_re.match(lines[i + 1].strip()):
            header_cells = _split_markdown_table_cells(lines[i], doc_name=doc_name, lineno=i + 1)
            sep_cells = _split_markdown_table_cells(lines[i + 1], doc_name=doc_name, lineno=i + 2)
            expected_cols = len(header_cells)
            if len(sep_cells) != expected_cols:
                raise M1ValidationError(
                    f"{doc_name} table separator on line {i + 2} has {len(sep_cells)} columns, "
                    f"expected {expected_cols} to match header: {lines[i + 1]!r}"
                )
            table_rows: list[list[str]] = []
            i += 2
            while i < n and lines[i].lstrip().startswith("|"):
                cells = _split_markdown_table_cells(lines[i], doc_name=doc_name, lineno=i + 1)
                if len(cells) != expected_cols:
                    raise M1ValidationError(
                        f"{doc_name} table data row on line {i + 1} has {len(cells)} columns, "
                        f"expected {expected_cols}: {lines[i]!r}"
                    )
                table_rows.append(cells)
                i += 1
            tables.append(table_rows)
            continue
        i += 1
    return tables


def _parse_markdown_table_rows(section_text: str) -> list[list[str]]:
    """Extract Markdown table data rows (validating strict column-count parity across every table)."""
    rows: list[list[str]] = []
    for table_rows in _validate_all_markdown_tables(section_text):
        rows.extend(table_rows)
    return rows


def _check_codex_quick_validate_todo_lines(body: str) -> None:
    """Mirror Codex quick_validate.py fence-tracking `[TODO:...]` line rejection."""
    in_fence = False
    fence_char = ""
    fence_len = 0
    for lineno, line in enumerate(body.splitlines(), start=1):
        fence_match = re.match(r"^[ ]{0,3}(`{3,}|~{3,})", line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
            continue
        if not in_fence and re.match(r"^[ ]{0,3}\[TODO:[^\n]*\][ \t]*$", line, re.IGNORECASE):
            raise M1ValidationError(f"Unfenced [TODO:...] placeholder on body line {lineno}: {line!r}")


def validate_skill_frontmatter_and_hygiene(
    raw_bytes: bytes,
    *,
    expected_dir_name: str = "dialectica",
    min_lines: int = 1,
) -> dict[str, Any]:
    """Validate F01: SKILL.md byte hygiene, line budget (<150), and 4-parser frontmatter."""
    text, line_count = validate_text_hygiene_and_lines(raw_bytes)
    if line_count >= 150:
        raise M1ValidationError(f"SKILL.md exceeds <150 line budget: {line_count} lines")
    if line_count < min_lines:
        raise M1ValidationError(f"SKILL.md is unexpectedly short: {line_count} < {min_lines} lines")

    for leak in (".agents/teamwork", "/home/antigravity"):
        if leak in text:
            raise M1ValidationError(f"SKILL.md must not leak internal path {leak!r}")

    if not raw_bytes.startswith(b"---\n"):
        raise M1ValidationError("SKILL.md must start at byte 0 with exact '---\\n'")

    match = re.match(r"^---\n(.*?)\n---(?:\n|\Z)", text, re.DOTALL)
    if not match:
        raise M1ValidationError("SKILL.md missing clean closing '---' frontmatter delimiter")

    fm_text = match.group(1)
    body = text[match.end() :]

    if "---" in fm_text:
        raise M1ValidationError("Frontmatter must not contain literal '---' (breaks skills-ref split)")

    # Exact skills-ref/parser.py split parity
    split_parts = text.split("---", 2)
    if len(split_parts) < 3 or split_parts[0] != "" or split_parts[1].strip("\n") != fm_text.strip("\n"):
        raise M1ValidationError("Frontmatter delimiter split diverges from skills-ref split('---', 2)")

    if "\t" in fm_text:
        raise M1ValidationError("YAML frontmatter must not contain tab characters")

    if "<" in fm_text or ">" in fm_text:
        raise M1ValidationError("Raw YAML frontmatter must not contain '<' or '>' characters")

    fm = parse_yaml_dual(
        fm_text,
        allow_sequences=False,
        require_quoted_string_values=False,
        require_unquoted_keys=True,
        forbid_block_scalars=True,
    )
    if not isinstance(fm, dict):
        raise M1ValidationError(f"Frontmatter must be a YAML mapping, got {type(fm).__name__}")

    keys = set(fm.keys())
    forbidden_present = keys & FORBIDDEN_FM_KEYS
    if forbidden_present:
        raise M1ValidationError(f"Forbidden frontmatter keys present: {sorted(forbidden_present)}")
    extra_keys = keys - ALLOWED_FM_KEYS
    if extra_keys:
        raise M1ValidationError(f"Disallowed frontmatter keys present: {sorted(extra_keys)}")
    if "name" not in fm or "description" not in fm:
        raise M1ValidationError("Frontmatter must define both 'name' and 'description'")

    # name checks (strict intersection of skills-ref + Codex quick_validate.py)
    name = fm["name"]
    if type(name) is not str:
        raise M1ValidationError(f"Frontmatter 'name' must be str, got {type(name).__name__}")
    if name != name.strip() or not (1 <= len(name) <= 64):
        raise M1ValidationError(f"Frontmatter 'name' has invalid length or surrounding whitespace: {name!r}")
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise M1ValidationError(f"Frontmatter 'name' must match strict ASCII ^[a-z0-9-]+$: {name!r}")
    if name.startswith("-") or name.endswith("-") or "--" in name:
        raise M1ValidationError(f"Frontmatter 'name' must not start/end with '-' or contain '--': {name!r}")
    if unicodedata.normalize("NFKC", name) != name:
        raise M1ValidationError(f"Frontmatter 'name' is not NFKC-normalized: {name!r}")
    if name != "dialectica":
        raise M1ValidationError(f"Frontmatter 'name' must be 'dialectica', got {name!r}")
    if name != expected_dir_name:
        raise M1ValidationError(
            f"Frontmatter 'name' ({name!r}) must match skill directory name ({expected_dir_name!r})"
        )

    # description checks (unstripped exact length, single-line, no surrounding spaces)
    desc = fm["description"]
    if type(desc) is not str:
        raise M1ValidationError(f"Frontmatter 'description' must be str, got {type(desc).__name__}")
    if "\n" in desc:
        raise M1ValidationError("Frontmatter 'description' must be a single-line string (no embedded newlines)")
    if desc != desc.strip():
        raise M1ValidationError("Frontmatter 'description' must not have leading or trailing whitespace")
    if len(desc) > 1024:
        raise M1ValidationError(f"Frontmatter 'description' exceeds 1024 chars: {len(desc)}")
    if not (240 <= len(desc) <= 420):
        raise M1ValidationError(
            f"Frontmatter 'description' length must be within 240..420 chars (unstripped), got {len(desc)}"
        )
    if "<" in desc or ">" in desc:
        raise M1ValidationError("Frontmatter 'description' must not contain '<' or '>'")
    if ": " in desc or "#" in desc:
        raise M1ValidationError("Frontmatter 'description' must not contain ': ' or '#'")
    if re.search(r"\[TODO:", desc, re.IGNORECASE):
        raise M1ValidationError("Frontmatter 'description' must not contain '[TODO:'")
    if not re.search(r"[\u4e00-\u9fff]", desc):
        raise M1ValidationError("Frontmatter 'description' must contain Chinese (CJK) triggers")
    if not re.search(
        r"(?i)\b(dialectic\w*|non-premodern|critique|semiotic\w*|argument\w*|thinking|unpack\w*|inquiry)\b",
        desc,
    ):
        raise M1ValidationError("Frontmatter 'description' must contain English dialectical triggers")
    if not re.search(
        r"(?:不打分|不判输赢|绝不打分|无打分|无输赢|拒绝.*裁判|不评输赢|"
        r"\bno\s+(?:scor\w*|win[-/ ]?loss|verdict\w*|grading)\b|"
        r"\bwithout\s+scor\w*|\bnever\s+scor\w*|\bdo\s+not\s+use\s+for\s+debate\s+scor\w*|"
        r"\bnon-verdict\b|\bnot\s+a\s+debate\s+judge\b)",
        desc,
        re.IGNORECASE,
    ):
        raise M1ValidationError("Frontmatter 'description' missing explicit anti-scoring negative boundary")

    # optional license check
    if "license" in fm:
        if type(fm["license"]) is not str or not fm["license"].strip() or fm["license"] != fm["license"].strip():
            raise M1ValidationError(f"Frontmatter 'license' must be a trimmed non-empty str, got {fm['license']!r}")

    # optional metadata check (strict non-empty flat map<string, string>, NO short-description)
    if "metadata" in fm:
        meta = fm["metadata"]
        if not isinstance(meta, dict) or not meta:
            raise M1ValidationError("Frontmatter 'metadata' must be a non-empty flat mapping")
        for k, v in meta.items():
            if type(k) is not str or type(v) is not str:
                raise M1ValidationError(
                    f"Frontmatter metadata must be map<string, string>; got {k!r}: {v!r} ({type(v).__name__})"
                )
            if not k.strip() or not v.strip():
                raise M1ValidationError(
                    f"Frontmatter metadata key and value must be non-empty strings; got {k!r}: {v!r}"
                )
            if v != v.strip() or "\n" in v:
                raise M1ValidationError(
                    f"Frontmatter metadata value must be single-line trimmed str; got {k!r}: {v!r}"
                )
            if k.lower() in ("short-description", "short_description"):
                raise M1ValidationError(
                    f"Frontmatter metadata must NOT set {k!r} (overrides Codex DiscoveryV2 catalog description)"
                )

    # Zero [TODO:...] anywhere in file (fenced or unfenced) + Codex fence check
    if re.search(r"\[TODO:[^\]]*\]", text, re.IGNORECASE):
        raise M1ValidationError("SKILL.md must not contain any [TODO:...] placeholder")
    _check_codex_quick_validate_todo_lines(body)

    return {
        "frontmatter": fm,
        "body": body,
        "text": text,
        "line_count": line_count,
        "fm_text": fm_text,
    }


def validate_skill_links(body: str) -> list[str]:
    """Validate F05: exact 9 contracted 1-hop relative links (1-to-1) and zero path leaks.

    NEVER calls `.exists()` on M2/M3/M4 files because those milestones build in parallel.
    """
    forbidden_substrings = (
        ".agents/skills/dialectica",
        ".agents/teamwork",
        "/home/antigravity",
        "../",
        "references/instruments/README.md",
        "references/README.md",
    )
    for bad in forbidden_substrings:
        if bad in body:
            raise M1ValidationError(f"Forbidden path prefix or indirection in SKILL.md body: {bad!r}")

    # Reject stray './' or './/' relative path prefix anywhere in raw body (including backticks)
    if re.search(r"(?<![A-Za-z0-9_.-])\./[A-Za-z0-9_./-]", body):
        raise M1ValidationError("SKILL.md body must not contain './' path prefixes")

    # Strip fenced code blocks, 4-space indented code blocks, inline code spans, and HTML comments
    stripped_body = _strip_markdown_code(body)

    # Reject Markdown reference-style link definitions (single-line or multiline) outside code/comments
    ref_defs = re.findall(
        r"(?m)^[ ]{0,3}\[(?:[^\]\n]|\n(?!\n))+\]:[ \t]*(?:\n[ \t]*)?\S+",
        stripped_body,
    )
    if ref_defs:
        raise M1ValidationError(
            f"Markdown reference-style link definitions are forbidden in SKILL.md: {ref_defs!r}"
        )

    # Reject raw HTML anchor/image tags and <file://...> autolinks outside code/comments
    if re.search(r"<a\b[^>]*\bhref\s*=", stripped_body, re.IGNORECASE):
        raise M1ValidationError("Raw HTML <a href=...> links are forbidden in SKILL.md")
    if re.search(r"<img\b[^>]*\bsrc\s*=", stripped_body, re.IGNORECASE):
        raise M1ValidationError("Raw HTML <img src=...> tags are forbidden in SKILL.md")
    if re.search(r"<file://[^>\s]+>", stripped_body, re.IGNORECASE):
        raise M1ValidationError("Raw <file://...> autolinks are forbidden in SKILL.md")

    contracted_set = set(CONTRACTED_RESOURCE_PATHS)
    rel_targets: list[str] = []
    valid_link_positions: set[int] = set()

    for match in re.finditer(r"(!?)\[[^\]\n]*\]\(([^)\n]*)\)", stripped_body):
        bang, raw_inside = match.group(1), match.group(2)
        if bang == "!":
            raise M1ValidationError(
                f"Markdown image links are forbidden in SKILL.md: ![...]({raw_inside})"
            )
        dest = raw_inside.strip()
        title_match = re.match(r"^(.*?)\s+(?:\"[^\"]*\"|'[^']*')$", dest)
        if title_match:
            dest = title_match.group(1)

        if not dest:
            raise M1ValidationError("Empty Markdown link destination in SKILL.md")
        if "<" in dest or ">" in dest:
            raise M1ValidationError(f"Angle-bracketed Markdown link destination forbidden: {dest!r}")
        if any(ch.isspace() for ch in dest):
            raise M1ValidationError(f"Whitespace in Markdown link destination is forbidden: {dest!r}")
        if dest.startswith(("http://", "https://", "mailto:")):
            valid_link_positions.add(match.start(2) - 2)
            continue
        if "#" in dest:
            raise M1ValidationError(
                f"Fragment anchor ('#') is forbidden in SKILL.md relative link: {dest!r}"
            )
        if dest.startswith(("/", "./", "~")) or ".." in dest or "\\" in dest:
            raise M1ValidationError(f"Non-canonical relative link target in SKILL.md: {dest!r}")
        if ".agents/skills/" in dest or ".agents/teamwork" in dest or "/home/" in dest:
            raise M1ValidationError(f"Platform or devbox path leak in SKILL.md link: {dest!r}")
        if dest not in contracted_set:
            raise M1ValidationError(
                f"Unauthorized or misspelled relative link in SKILL.md: {dest!r} "
                f"(allowed strictly: {sorted(contracted_set)})"
            )
        valid_link_positions.add(match.start(2) - 2)
        rel_targets.append(dest)

    # General `](...)` scan catches nested brackets, escaped brackets, multiline link text, and
    # multiline destinations that evade simple single-line `[...](...)` matching.
    for evasive in re.finditer(r"(?<!\\)(?:\\\\)*\]\(([^)]*)\)", stripped_body):
        bracket_paren_idx = evasive.start(1) - 2
        if bracket_paren_idx not in valid_link_positions:
            raise M1ValidationError(
                f"Non-canonical or evasive Markdown link syntax detected in SKILL.md: "
                f"...]({evasive.group(1)!r})"
            )

    found_set = set(rel_targets)
    missing = sorted(contracted_set - found_set)
    if missing:
        raise M1ValidationError(f"SKILL.md missing required 1-hop relative link(s): {missing}")

    if len(rel_targets) != len(CONTRACTED_RESOURCE_PATHS):
        duplicates = sorted({p for p in rel_targets if rel_targets.count(p) > 1})
        raise M1ValidationError(
            f"SKILL.md must link each of the {len(CONTRACTED_RESOURCE_PATHS)} contracted paths "
            f"exactly once; got {len(rel_targets)} links (duplicates: {duplicates})"
        )

    return rel_targets


def _validate_heading_hierarchy(text: str, *, doc_name: str = "Markdown") -> None:
    """Reject skipped heading levels (e.g. H1 -> H3 before H2) outside code fences."""
    unfenced = _strip_fenced_code_blocks(text)
    prev_level = 0
    for lineno, line in enumerate(unfenced.splitlines(), start=1):
        m = re.match(r"^[ ]{0,3}(#{1,6})\s+\S", line)
        if not m:
            continue
        level = len(m.group(1))
        if prev_level == 0:
            if level != 1:
                raise M1ValidationError(
                    f"{doc_name} first heading must be H1 (#), found H{level} on line {lineno}"
                )
        elif level > prev_level + 1:
            raise M1ValidationError(
                f"{doc_name} skips heading level (H{prev_level} -> H{level}) on line {lineno}: {line!r}"
            )
        prev_level = level


_NEG_EN_ZH_PAT = r"(?:\b(?:no|never|ban|forbid|avoid|do\s+not|don't)\b|禁止|严禁|绝不|不得|不要|勿)"
_STAGE_DUMP_TARGET_PAT = (
    r"(?:stage[- ]?dump\w*|dump(?:ing)?[^.;；\n。！？]{0,30}(?:stage|5|five|五步|机械)|"
    r"mechanical[^.;；\n。！？]{0,25}(?:5[- ]?stage|five[- ]?stage|checklist|stage[- ]?dump\w*)|"
    r"(?:5[- ]?stage|five[- ]?stage)[^.;；\n。！？]{0,25}(?:checklist|dump\w*)|"
    r"emit\w*[^.;；\n。！？]{0,30}(?:5[- ]?stage|five[- ]?stage|第一步.{0,12}第五步)|"
    r"机械.{0,12}(?:五步|五阶|输出)|第一步.{0,12}第五步)"
)
_NO_STAGE_DUMPING_RE = re.compile(
    rf"(?:{_NEG_EN_ZH_PAT}[^.;；\n。！？]{{0,60}}{_STAGE_DUMP_TARGET_PAT}|"
    rf"{_STAGE_DUMP_TARGET_PAT}[^.;；\n。！？]{{0,60}}{_NEG_EN_ZH_PAT})",
    re.IGNORECASE,
)

_SCORING_BAN_RE = re.compile(
    r"(?:(?:\b(?:zero|no|ban|never|refuse|without)\b|禁止|严禁|绝不|不得|不|无)[^.;；\n。！？]{0,60}"
    r"(?:numeric(?:[ /,\w]*)?(?:score|grade)s?|scor\w+|win[-/ ]?loss|winner/loser|verdict\w*|rubric\w*|打分|输赢))|"
    r"(?:(?:numeric(?:[ /,\w]*)?(?:score|grade)s?|win[-/ ]?loss|winner/loser|打分|输赢)[^.;；\n。！？]{0,60}"
    r"(?:\b(?:zero|no|ban|never|refuse)\b|禁止|严禁|绝不|不得|不|无))",
    re.IGNORECASE,
)

_CLOSING_HANDLES_RE = re.compile(
    r"(?:closing\s+handle|dialectical\s+handle|generative[^.\n]{0,30}handle|next[- ]?move\s+handle|把手|收尾追问)",
    re.IGNORECASE,
)


def validate_skill_semantics(body: str) -> None:
    """Validate F02 (Red Lines), F03 (Caddie S1-S7), F04 (Non-Scoreboard), F05 (Sec 5 & Main-Agent), F04/Sec 6.

    Enforces strict same-entry / same-table-row / same-section co-occurrence so cross-section
    word reuse cannot mask deleted, inverted, or gutted operational definitions.
    """
    # Structural integrity: heading hierarchy and Markdown table column counts across full body
    _validate_heading_hierarchy(body, doc_name="SKILL.md")
    _validate_all_markdown_tables(body, doc_name="SKILL.md")

    # --- F02: Six Anti-Premodern Red Lines (Section 2: 6 distinct bullets, genuine rejection + op) ---
    sec2 = _extract_markdown_section(body, r"red\s+lines|反前现代|红线", level=2)
    red_defs_block = re.split(r"(?m)^###\s+", sec2, maxsplit=1)[0]
    red_bullet_entries = _parse_top_level_bullets(red_defs_block)

    # Each entry: (rl_num, sem_pat, rej_pat, op_pat) — NO bare `cut:` allowed in op_pat!
    red_line_specs = (
        (
            1,
            r"(?:本质主义|目的论|essentialis\w*|teleolog\w*)",
            r"(?:\b(?:reject\w*|ban\w*|refuse\w*|forbid\w*)\b|拒斥|禁止)",
            r"(?:\brewrite\b|\bcontingent\b|\bhistoric\w*\b|\binstitutional\b|\bstabiliz\w*\b|改写|历史|条件化)",
        ),
        (
            2,
            r"(?:独断裁判|绝对起点|打分|输赢|referee\w*|scor\w*|win[-/ ]?loss|winner/loser|verdict\w*|absolute\s+ground)",
            r"(?:\b(?:reject\w*|refuse\w*|ban\w*|forbid\w*)\b|拒斥|禁止|绝不)",
            r"(?:\breplace\b[^.\n]{0,40}verdict|\bstructural\s+diagnostic\w*\b|\bblind\s+spot\w*\b|\bdistinction\w*\b|结构诊断|盲区|区分)",
        ),
        (
            3,
            r"(?:透明语言|语言.{0,8}透明|transparent\s+language|windowpane|neutral\s+conduit|floating\s+signifier|能指)",
            r"(?:\b(?:reject\w*|never|ban\w*|refuse\w*|forbid\w*)\b|拒斥|并非|不是)",
            r"(?:\bunpack\w*\b|\bperform\w*\b|\bpresupposition\w*\b|\bfloating\s+signifier\w*\b|解包|施为|预设)",
        ),
        (
            4,
            r"(?:线性道德|道德归因|坏人|阴谋|linear\s+moral|moral\s+attribution|villain\w*|willpower)",
            r"(?:\b(?:reject\w*|ban\w*|refuse\w*|forbid\w*)\b|拒斥|禁止)",
            r"(?:\bimpersonal\b|\bfeedback\s+loop\w*\b|\bincentive\w*\b|\bdispositif\w*\b|\bapparatus\w*\b|\blibidinal\b|反馈回路|机制|装置)",
        ),
        (
            5,
            r"(?:经院|权威压人|掉书袋|名词轰炸|权威背书|scholastic|authority[- ]?drop\w*|name[- ]?drop\w*|status\s+weapon|jargon)",
            r"(?:\b(?:reject\w*|ban\w*|refuse\w*|forbid\w*)\b|拒斥|禁止)",
            r"(?:\bassimilation[- ]?first\b|化用优先|\bdeletion\s+test\b|删除检验)",
        ),
        (
            6,
            r"(?:庸俗折中|各打五十大板|都有道理|有利有弊|vulgar\s+compromise|both[- ]?sides|middle\s+ground|false\s+balance|find\s+a\s+balance)",
            r"(?:\b(?:reject\w*|ban\w*|refuse\w*|forbid\w*)\b|拒斥|禁止)",
            r"(?:\bpreserve\w*[^.\n]{0,40}\btension\b|\birreducible\s+tension\b|\bimmanent\s+breakthrough\b|保持[^.\n]{0,20}张力|内在突破)",
        ),
    )

    matched_rl_indices: set[int] = set()
    for rl_num, sem_pat, rej_pat, op_pat in red_line_specs:
        rl_id = f"RL-{rl_num}"
        lead_re = re.compile(rf"^\s*[-*]\s+(?:\*\*)?RL[- ]?{rl_num}\b")
        matched_idx: int | None = None
        for idx, entry in enumerate(red_bullet_entries):
            if (
                lead_re.match(entry)
                and re.search(sem_pat, entry, re.IGNORECASE)
                and re.search(rej_pat, entry, re.IGNORECASE)
                and re.search(op_pat, entry, re.IGNORECASE)
            ):
                if rl_num == 2 and re.search(
                    r"\b(?:always\s+(?:award|score|grade)|grade\s+every\s+turn|declare\s+who\s+won|pick\s+a\s+clear\s+winner)\b",
                    entry,
                    re.IGNORECASE,
                ):
                    continue
                matched_idx = idx
                break
        if matched_idx is None:
            raise M1ValidationError(
                f"Section 2 missing dedicated operational bullet starting with {rl_id} that co-locates "
                f"its anti-premodern rejection stance and concrete non-premodern operational cut"
            )
        matched_rl_indices.add(matched_idx)

    if len(matched_rl_indices) != 6:
        raise M1ValidationError(
            f"Section 2 must define RL-1..RL-6 as 6 strictly distinct top-level bullets; "
            f"matched {len(matched_rl_indices)} distinct bullet(s)"
        )

    # F02 Subsections: Pre-Output Self-Check (>=6 items covering RL-1..RL-6) & Recovery (>=3 concrete items)
    self_check_sec = _extract_markdown_section(
        sec2, r"pre[- ]?output|self[- ]?check|自检", level=3
    )
    self_check_items = [
        m.group(1).strip()
        for line in self_check_sec.splitlines()
        if (m := re.match(r"^\s*(?:\d+\.|-|\*)\s+(.+)$", line))
    ]
    if len(self_check_items) < 6:
        raise M1ValidationError(
            f"Pre-Output Self-Check subsection must contain >= 6 concrete checklist items, "
            f"found {len(self_check_items)}"
        )
    for i in range(1, 7):
        if not any(
            len(item) >= 20 and re.search(rf"\bRL[- ]?{i}\b", item)
            for item in self_check_items
        ):
            raise M1ValidationError(
                f"Pre-Output Self-Check missing concrete checklist item covering RL-{i}"
            )

    recovery_sec = _extract_markdown_section(
        sec2, r"refusal[- ]to[- ]flatten|recovery|滑落|拉平", level=3
    )
    recovery_items = [
        m.group(1).strip()
        for line in recovery_sec.splitlines()
        if (m := re.match(r"^\s*(?:-|\*|\d+\.)\s+(.+)$", line))
    ]
    concrete_recovery = [
        item
        for item in recovery_items
        if len(item) >= 30
        and re.search(r"(?:relapse|replace|strip|rewrite|滑落|改写|替换)", item, re.IGNORECASE)
    ]
    if len(concrete_recovery) < 3:
        raise M1ValidationError(
            f"Refusal-to-Flatten Recovery subsection must contain >= 3 concrete relapse-rewrite items, "
            f"found {len(concrete_recovery)}"
        )

    # --- Section 3: Five-Stage Dialectical Skeleton & Instrument 6 Table (Same-Row Parity) ---
    sec3 = _extract_markdown_section(body, r"five[- ]?stage|skeleton|五阶|骨架", level=2)
    stage_rows = _parse_markdown_table_rows(sec3)
    stage_specs = (
        (
            "01",
            r"(?:符号|语用|semiotic|pragmatic)",
            r"(?:signifier|myth|speech[- ]?act|performative|presupposition|supplement|能指|施为|预设)",
            "references/instruments/01-semiotic-unpack.md",
        ),
        (
            "02",
            r"(?:条件|中介|mediation|condition)",
            r"(?:condition\w*\s+of\s+possibility|dispositif|mediator|tertiary\s+retention|counterfactual|historiciz|条件化|中介|装置)",
            "references/instruments/02-mediation-trace.md",
        ),
        (
            "03",
            r"(?:内在批判|系统反馈|immanent|feedback)",
            r"(?:determinate\s+negation|self[- ]?collision|immanent|binary|feedback\s+loop|double\s+bind|variety|内在批判|自撞|反馈)",
            "references/instruments/03-immanent-break.md",
        ),
        (
            "04",
            r"(?:二阶观察|陈述位置|second[- ]?order|enunciat)",
            r"(?:observer|blind\s+spot|enunciat|disavowal|marginal\s+symptom|观察者|盲区|陈述位置)",
            "references/instruments/04-second-order.md",
        ),
        (
            "05",
            r"(?:问题域重构|概念工程|reframe|problematiz|concept)",
            r"(?:problematiz|engineer\w*|unit\s+of\s+analysis|blind\s+spot|问题域|概念工程)",
            "references/instruments/05-reframe-engine.md",
        ),
        (
            "06",
            r"(?:双电子僧侣|对撞|electric\s+monk|collision)",
            r"(?:incompatible\s+paradigm|isolated\s+steelmen|accepted\s+cost|irreducible\s+ax|shared\s+premise|隔离|对撞|范式)",
            "references/instruments/06-electric-monks.md",
        ),
    )

    for stage_id, title_pat, op_pat, link_path in stage_specs:
        link_re = re.compile(rf"\[[^\]\n]+\]\({re.escape(link_path)}\)")
        matched_rows = []
        for row in stage_rows:
            if len(row) < 3:
                continue
            c_stage, c_op, c_trig = row[0], row[1], row[2]
            if not (re.search(rf"\b{stage_id}\b", c_stage) and re.search(title_pat, c_stage, re.IGNORECASE)):
                continue
            if not re.search(op_pat, c_op, re.IGNORECASE):
                continue
            if not link_re.search(c_trig):
                continue
            trigger_prose = link_re.sub("", c_trig).strip(" :：-—")
            if len(trigger_prose) < 10:
                continue
            matched_rows.append(row)
        if not matched_rows:
            raise M1ValidationError(
                f"Section 3 table missing valid row co-locating stage {stage_id}, "
                f"non-premodern core operation, conditional trigger, and link ({link_path})"
            )

    # --- F03: Caddie Invisible Routing Table (Section 4 Same-Row Parity S1..S7) ---
    sec4 = _extract_markdown_section(body, r"caddie|球童|routing|路由", level=2)
    caddie_rows = _parse_markdown_table_rows(sec4)
    caddie_specs = (
        (
            "S1",
            r"(?:开场|破题|Opening)",
            r"(?:thesis|hot\s+take|quote|link|对吗|观点|命题)",
            r"\b01\b",
            r"(?:mirror|intuition|cut|fork|word|condition|切|分叉)",
        ),
        (
            "S2",
            r"(?:对抗|交锋|Provocation)",
            r"(?:defend|反驳|challenge|push\w*\s+back|追问|辩护)",
            r"\b03\b",
            r"(?:grant|premise|self[- ]?collision|immanent|stress|前提|自撞)",
        ),
        (
            "S3",
            r"(?:僵局|循环|卡死|独断|Stuck|Dogmatic|Loop|Impasse)",
            r"(?:repeat|slogan|ping[- ]?pong|A[- ]?vs[- ]?B|loop|僵局|循环|鬼打墙|重复)",
            r"(?:\b06\b.*\b04\b|\b04\b.*\b06\b)",
            r"(?:electric\s+monk|collision|second[- ]?order|inertia|sycophancy|双电子僧侣|二阶观察|对撞)",
        ),
        (
            "S4",
            r"(?:概念塌缩|塌缩|Collapse)",
            r"(?:越说越乱|两个都不对|怎么想|collapse|confused|disorient|塌缩|混同)",
            r"\b05\b",
            r"(?:comfort|compromise|collapsed\s+frame|engineer|distinction|区分|重构)",
        ),
        (
            "S5",
            r"(?:复盘|反思|Reflection)",
            r"(?:复盘|盲区|画布|Wiki|reflect|debrief|blind[- ]?spot)",
            r"\b04\b",
            r"(?:thinking\s+trace|blind\s+spot|tension|lens|wiki|轨迹|盲区)",
        ),
        (
            "S6",
            r"(?:刻意练习|微练习|Deliberate\s+Practice|Practice)",
            r"(?:练|出个题|思想实验|drill|practice|exercise)",
            r"01.{0,4}06",
            r"(?:micro[- ]?drill|diagnostic|no\s+grade|escalat|微练习|诊断)",
        ),
        (
            "S7",
            r"(?:跨会话|Cross[- ]?Session)",
            r"(?:prior|Wiki|vault|跨会话|先前|历史|知识库)",
            r"(?:Wiki.*\b05\b|\b05\b.*Wiki)",
            r"(?:wiki|recurring\s+distinction|handoff|markdown|延续|关联)",
        ),
    )

    for state_id, label_pat, signal_pat, load_pat, move_pat in caddie_specs:
        matched_rows = [
            row
            for row in caddie_rows
            if len(row) >= 4
            and re.search(rf"\b{state_id}\b", row[0])
            and re.search(label_pat, row[0], re.IGNORECASE)
            and re.search(signal_pat, row[1], re.IGNORECASE)
            and re.search(load_pat, row[2], re.IGNORECASE)
            and re.search(move_pat, row[3], re.IGNORECASE)
        ]
        if not matched_rows:
            raise M1ValidationError(
                f"Section 4 Caddie table missing valid row co-locating {state_id}, "
                f"its conversational signal, instrument routing, and non-scoreboard coaching move"
            )

    # Tightened 1-2 instrument cap regex (scoped to Section 4 with proximity to instrument/load terms)
    has_instrument_cap = bool(
        re.search(
            r"(?:1[–—\-~到至]2|at\s+most\s+2|一[到至]两|不超过\s*2)[^.\n]{0,45}(?:instrument|仪器|club|load|每轮)",
            sec4,
            re.IGNORECASE,
        )
        or re.search(
            r"silent\s+load\s*\(\s*(?:max\s+)?1[–—\-~到至]2\s*\)",
            sec4,
            re.IGNORECASE,
        )
    )
    if not has_instrument_cap:
        raise M1ValidationError("Missing explicit 1-2 instrument-per-turn cap in Section 4 (F03)")

    # No-mechanical-stage-dumping check scoped strictly to Section 4 with \b on ASCII negation tokens
    if not _NO_STAGE_DUMPING_RE.search(sec4):
        raise M1ValidationError(
            "Section 4 missing explicit negation-bounded ban on mechanical 5-stage dumping (F03)"
        )

    # --- F05: Section 5 Progressive Disclosure Triggers, Fallbacks & Codex Main-Agent Invariant ---
    sec5 = _extract_markdown_section(body, r"progressive\s+disclosure", level=2)
    sec5_resources_block = re.split(r"(?m)^###\s+", sec5, maxsplit=1)[0]
    sec5_bullets = _parse_top_level_bullets(sec5_resources_block)

    sec5_resource_specs = (
        (
            "references/sparring-protocol.md",
            r"(?:offline|minimal|离线|纯\s*markdown)",
            r"(?:MEMORY-CONCEPTUAL|Sync\s+Snapshot|pure[- ]?markdown|离线)",
            "offline / pure-Markdown / Sync Snapshot fallback",
        ),
        (
            "references/sourcing-protocol.md",
            r"(?:offline|离线)",
            r"(?:MEMORY-CONCEPTUAL|\bnever\s+fabricat\w*\b|\bdo\s+not\s+fabricat\w*\b|不编造|禁止编造)",
            "offline / anti-fabrication / [MEMORY-CONCEPTUAL] fallback",
        ),
        (
            "references/wiki-schema.md",
            r"(?:no[- ]?obsidian|无\s*obsidian)",
            r"(?:mermaid|dialectical\s+lens|显影画布)",
            "no-Obsidian / Mermaid / Dialectical Lens HTML fallback",
        ),
        (
            "templates/dialectical-lens.html",
            r"(?:no[- ]?html|无\s*html)",
            r"(?:mermaid|markdown\s+(?:dissection\s+)?table|markdown)",
            "no-HTML / Mermaid / Markdown table fallback",
        ),
    )
    trigger_re = re.compile(r"(?:\bload\s+when\b|仅当|\bwhen\s*:)", re.IGNORECASE)
    matched_sec5_indices: set[int] = set()
    for res_path, fb_cond_pat, fb_act_pat, fb_desc in sec5_resource_specs:
        res_link_re = re.compile(rf"\[[^\]\n]+\]\({re.escape(res_path)}\)")
        found_idx: int | None = None
        for idx, bullet in enumerate(sec5_bullets):
            if (
                res_link_re.search(bullet)
                and trigger_re.search(bullet)
                and re.search(fb_cond_pat, bullet, re.IGNORECASE)
                and re.search(fb_act_pat, bullet, re.IGNORECASE)
            ):
                found_idx = idx
                break
        if found_idx is None:
            raise M1ValidationError(
                f"Section 5 missing dedicated bullet co-locating link ({res_path}), "
                f"explicit conditional load trigger, and {fb_desc} (F05)"
            )
        matched_sec5_indices.add(found_idx)

    if len(matched_sec5_indices) != 4:
        raise M1ValidationError(
            f"Section 5 must define 4 distinct resource bullets; matched {len(matched_sec5_indices)}"
        )

    sec5_main = _extract_markdown_section(
        sec5, r"main[- ]?agent|runtime|platform\s+invariant", level=3
    )
    has_main_agent_reads = bool(
        re.search(
            r"(\bmain\s+agent\b[^.\n]{0,120}\b(?:read|must\s+read)\b[^.\n]{0,120}(?:SKILL\.md|reference|06-electric-monks\.md))|"
            r"(主\s*agent[^.\n]{0,100}(?:阅读|先读)[^.\n]{0,100}(?:SKILL\.md|06-electric-monks\.md))",
            sec5_main,
            re.IGNORECASE,
        )
    )
    has_no_delegate_subagent = bool(
        re.search(
            r"((?:\b(?:never|do\s+not|forbid\w*)\b|禁止|不要)[^.\n]{0,100}\bdelegate\b[^.\n]{0,100}\bsubagent\b)|"
            r"(\bsubagent\b[^.\n]{0,100}\b(?:never|do\s+not|not)\s+delegate\b)",
            sec5_main,
            re.IGNORECASE,
        )
    )
    if not (has_main_agent_reads and has_no_delegate_subagent):
        raise M1ValidationError(
            "Section 5 Main-Agent subsection missing explicit main-agent-reads-first & no-subagent-delegation invariant (F05)"
        )
    if not (
        re.search(r"(?:subagent\w*[^.\n]{0,50}unavail\w*|\bno\s+subagent\w*\b|无\s*subagent)", sec5_main, re.IGNORECASE)
        and re.search(r"(?:3[- ]?tier|single[- ]?context|三层|单上下文)", sec5_main, re.IGNORECASE)
    ):
        raise M1ValidationError(
            "Section 5 Main-Agent/Runtime subsection missing 3-tier / Single-Context fallback when subagents are unavailable (F05)"
        )

    # --- F04 & Section 6: Output Discipline, Surfacing Gate, Non-Scoreboard Continuity & Closing Handles ---
    sec6 = _extract_markdown_section(body, r"output\s+discipline|coaching\s+continuity", level=2)
    if not re.search(r"(化用优先|assimilation[- ]?first)", sec6, re.IGNORECASE):
        raise M1ValidationError("Section 6 missing Assimilation-First prose directive (F03/F04)")
    if not (
        re.search(r"(surfacing\s+gate|theoretical\s+surfacing|explicitly\s+asks|理论显影|显露理论)", sec6, re.IGNORECASE)
        and re.search(r"(philosopher|theorist|citation|理论|引文|哲学家)", sec6, re.IGNORECASE)
    ):
        raise M1ValidationError("Section 6 missing Theoretical Surfacing Gate criteria (F03/F04)")
    if not _SCORING_BAN_RE.search(sec6):
        raise M1ValidationError(
            "Section 6 missing explicit word-bounded ban on numeric scoring / win-loss verdicts (F04)"
        )
    if not (
        re.search(r"(盲区|张力|断裂|诊断|轨迹|blind[- ]?spot|diagnostic|trace|aporia)", sec6, re.IGNORECASE)
        and re.search(r"(coaching|sparring|micro[- ]?drill|cross[- ]?session|教练|对抗|微练习|跨会话)", sec6, re.IGNORECASE)
    ):
        raise M1ValidationError("Section 6 missing Non-Scoreboard Coaching Vitality & structural diagnostics (F04)")
    if not _CLOSING_HANDLES_RE.search(sec6):
        raise M1ValidationError(
            "Section 6 missing genuine generative closing-handle directive (F04)"
        )


def validate_openai_yaml_bytes(raw_bytes: bytes) -> dict[str, Any]:
    """Validate F06: agents/openai.yaml exact schema, quoting hygiene, and dual YAML parity."""
    text, _ = validate_text_hygiene_and_lines(raw_bytes)
    if "\t" in text:
        raise M1ValidationError("agents/openai.yaml must not contain tab characters")
    if re.search(r"\[TODO:[^\]]*\]", text, re.IGNORECASE):
        raise M1ValidationError("agents/openai.yaml must not contain [TODO:...] markers")
    for leak in (".agents/teamwork", "/home/antigravity"):
        if leak in text:
            raise M1ValidationError(f"agents/openai.yaml must not leak internal path {leak!r}")

    data = parse_yaml_dual(
        text,
        allow_sequences=False,
        require_quoted_string_values=True,
        require_unquoted_keys=True,
        forbid_block_scalars=True,
    )
    if not isinstance(data, dict):
        raise M1ValidationError(f"agents/openai.yaml root must be a mapping, got {type(data).__name__}")

    expected_top = {"interface", "policy"}
    if set(data.keys()) != expected_top:
        raise M1ValidationError(
            f"agents/openai.yaml top-level keys must be exactly {sorted(expected_top)}, "
            f"got {sorted(data.keys())}"
        )

    interface = data["interface"]
    if not isinstance(interface, dict):
        raise M1ValidationError("agents/openai.yaml 'interface' must be a mapping")
    expected_iface = {"display_name", "short_description", "brand_color", "default_prompt"}
    if set(interface.keys()) != expected_iface:
        raise M1ValidationError(
            f"agents/openai.yaml 'interface' keys must be exactly {sorted(expected_iface)}, "
            f"got {sorted(interface.keys())}"
        )

    display_name = interface["display_name"]
    if type(display_name) is not str or display_name != "Dialectica" or len(display_name) > 64:
        raise M1ValidationError(f"interface.display_name must be 'Dialectica', got {display_name!r}")

    short_desc = interface["short_description"]
    if type(short_desc) is not str or "\n" in short_desc:
        raise M1ValidationError("interface.short_description must be a single-line string")
    if short_desc != short_desc.strip():
        raise M1ValidationError("interface.short_description must not have leading or trailing whitespace")
    if not (70 <= len(short_desc) <= 180):
        raise M1ValidationError(
            f"interface.short_description length must be within 70..180 chars, got {len(short_desc)}"
        )
    if "<" in short_desc or ">" in short_desc or ": " in short_desc or "#" in short_desc:
        raise M1ValidationError("interface.short_description contains forbidden char ('<', '>', ': ', or '#')")
    if not re.search(r"[\u4e00-\u9fff]", short_desc):
        raise M1ValidationError("interface.short_description must contain Chinese (CJK) triggers")
    if not re.search(r"(?i)\b(dialectic\w*|non-premodern|critique|unpack\w*|monk\w*|wiki|lens)\b", short_desc):
        raise M1ValidationError("interface.short_description must contain English dialectical triggers")
    if not re.search(
        r"(?:不打分|不判输赢|绝不打分|无打分|无输赢|"
        r"\bno\s+(?:scor\w*|win[-/ ]?loss|verdict\w*|grading)\b|"
        r"\bnever\s+scor\w*|\bnon-verdict\b|\bwithout\s+scor\w*)",
        short_desc,
        re.IGNORECASE,
    ):
        raise M1ValidationError("interface.short_description must retain explicit anti-scoring boundary")

    brand_color = interface["brand_color"]
    if type(brand_color) is not str or not re.fullmatch(r"#[0-9A-Fa-f]{6}", brand_color):
        raise M1ValidationError(f"interface.brand_color must match ^#[0-9A-Fa-f]{{6}}$, got {brand_color!r}")
    if brand_color.upper() != "#B5432A":
        raise M1ValidationError(f"interface.brand_color must be '#B5432A', got {brand_color!r}")

    default_prompt = interface["default_prompt"]
    if type(default_prompt) is not str or "\n" in default_prompt:
        raise M1ValidationError("interface.default_prompt must be a single-line string")
    if default_prompt != default_prompt.strip():
        raise M1ValidationError("interface.default_prompt must not have leading or trailing whitespace")
    if not (1 <= len(default_prompt) <= 1024):
        raise M1ValidationError("interface.default_prompt must be a non-empty string <= 1024 chars")
    if not re.search(r"(?<![A-Za-z0-9_-])\$dialectica(?![A-Za-z0-9_-])", default_prompt):
        raise M1ValidationError("interface.default_prompt must explicitly contain exact token '$dialectica'")

    policy = data["policy"]
    if not isinstance(policy, dict) or set(policy.keys()) != {"allow_implicit_invocation"}:
        raise M1ValidationError(
            f"agents/openai.yaml 'policy' keys must be exactly ['allow_implicit_invocation'], got {policy!r}"
        )
    if policy["allow_implicit_invocation"] is not True:
        raise M1ValidationError(
            f"policy.allow_implicit_invocation must be boolean True, got {policy['allow_implicit_invocation']!r}"
        )

    return data


def _parse_readme_ascii_tree_nodes(text: str) -> tuple[list[str], list[str]]:
    """Parse the `dialectica/` ASCII box-drawing tree into (file_paths, dir_paths)."""
    blocks = _extract_fenced_code_blocks(text)
    tree_block: str | None = None
    for _, content in blocks:
        non_empty = [ln for ln in content.splitlines() if ln.strip()]
        if non_empty and non_empty[0].strip() == "dialectica/":
            tree_block = content
            break

    if tree_block is None:
        raise M1ValidationError("README.md missing canonical fenced 'dialectica/' ASCII directory tree block")

    lines = [ln for ln in tree_block.splitlines() if ln.strip()]
    dir_stack: list[str] = []
    file_paths: list[str] = []
    dir_paths: list[str] = []
    entry_re = re.compile(r"^((?:│   |    )*)(├── |└── )(\S+)(?:\s+#.*)?$")

    for lineno, line in enumerate(lines[1:], start=2):
        m = entry_re.match(line)
        if not m:
            raise M1ValidationError(
                f"Malformed line {lineno} in README.md 'dialectica/' ASCII tree: {line!r}"
            )
        prefix, _, name = m.group(1), m.group(2), m.group(3)
        depth = len(prefix) // 4
        if depth > len(dir_stack):
            raise M1ValidationError(
                f"Invalid nesting depth in README.md ASCII tree at line {lineno}: {line!r}"
            )
        dir_stack = dir_stack[:depth]
        if name.endswith("/"):
            dir_leaf = name[:-1]
            if not dir_leaf or "/" in dir_leaf:
                raise M1ValidationError(
                    f"Invalid directory node in README.md ASCII tree at line {lineno}: {name!r}"
                )
            dir_stack.append(dir_leaf)
            dir_paths.append("/".join(dir_stack))
        else:
            if "/" in name:
                raise M1ValidationError(
                    f"Flattened file path not allowed in README.md ASCII tree at line {lineno}: {name!r}"
                )
            rel_path = "/".join([*dir_stack, name]) if dir_stack else name
            file_paths.append(rel_path)

    return file_paths, dir_paths


def _parse_readme_ascii_tree(text: str) -> list[str]:
    """Parse the `dialectica/` ASCII box-drawing directory tree block into full relative file paths."""
    file_paths, _ = _parse_readme_ascii_tree_nodes(text)
    return file_paths


def _validate_readme_heading_hierarchy(text: str) -> None:
    """Reject skipped heading levels (e.g. H1 -> H3 before H2) outside code fences in README.md."""
    _validate_heading_hierarchy(text, doc_name="README.md")


def _extract_shell_commands(block_content: str) -> list[str]:
    """Flatten non-comment lines of a shell block into sequential sub-commands split on `&&` / `;`."""
    commands: list[str] = []
    for raw_line in block_content.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # Strip inline `# ...` comments preceded by whitespace
        code_part = re.split(r"\s+#", stripped, maxsplit=1)[0].strip()
        if not code_part:
            continue
        for sub_cmd in re.split(r"\s*(?:&&|;)\s*", code_part):
            sub_cmd = sub_cmd.strip()
            if sub_cmd:
                commands.append(sub_cmd)
    return commands


def _validate_readme_idempotent_install_blocks(text: str) -> None:
    """Verify install blocks are idempotent (no re-install nesting, no mkdir <dest> after rm, no ln -s) & state CWD."""
    cwd_re = re.compile(
        r"(?:parent\s+directory[^.\n]{0,45}`?dialectica/?`?|包含\s*`?dialectica/?`?\s*的父目录)",
        re.IGNORECASE,
    )
    ag_sec = _extract_markdown_section(text, r"antigravity", level=2)
    codex_sec = _extract_markdown_section(text, r"codex", level=2)
    if not cwd_re.search(ag_sec):
        raise M1ValidationError(
            "README.md Antigravity installation section must state the CWD precondition (parent directory containing 'dialectica/')"
        )
    if not cwd_re.search(codex_sec):
        raise M1ValidationError(
            "README.md Codex installation section must state the CWD precondition (parent directory containing 'dialectica/')"
        )

    blocks = _extract_fenced_code_blocks(text)
    cp_cmd_re = re.compile(
        r"^\s*cp\s+-[a-zA-Z]*[Rra][a-zA-Z]*\s+[\"']?(dialectica(?:/\.)?)[\"']?\s+(\S+)\s*$"
    )
    ln_sym_re = re.compile(r"^\s*ln\b(?:.*\s)?(?:-[a-zA-Z]*s[a-zA-Z]*|--symbolic)\b")
    checked_blocks = 0

    for info, content in blocks:
        lang = info.split()[0].lower() if info.strip() else ""
        is_shell_block = lang in ("bash", "sh", "shell", "zsh", "")
        commands = _extract_shell_commands(content) if is_shell_block else []

        if is_shell_block:
            for cmd in commands:
                for pipe_part in cmd.split("|"):
                    if ln_sym_re.match(pipe_part.strip()):
                        raise M1ValidationError(
                            f"Forbidden 'ln -s' symlink command in README.md shell block: {cmd!r}"
                        )

        for idx, cmd in enumerate(commands):
            m = cp_cmd_re.match(cmd)
            if not m:
                continue
            checked_blocks += 1
            src = m.group(1)
            dest = m.group(2).strip("'\"")
            if src == "dialectica/.":
                continue
            dest_norm = dest.rstrip("/")
            rm_re = re.compile(
                rf"^\s*rm\s+(?:-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*|-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*)\s+[\"']?{re.escape(dest_norm)}/?[\"']?\s*$"
            )
            rm_indices = [i for i, prev in enumerate(commands[:idx]) if rm_re.match(prev)]
            if not rm_indices:
                raise M1ValidationError(
                    f"Non-idempotent install command in README.md ({cmd!r}): "
                    f"must precede 'cp -R dialectica {dest}' with 'rm -rf {dest_norm}' "
                    f"(or use 'cp -R dialectica/. {dest_norm}/') to prevent dialectica/dialectica/ nesting"
                )
            last_rm = rm_indices[-1]
            for mid_cmd in commands[last_rm + 1 : idx]:
                mk_m = re.match(r"^\s*mkdir\b(.*)$", mid_cmd)
                if not mk_m:
                    continue
                for tok in mk_m.group(1).split():
                    if tok.startswith("-"):
                        continue
                    tok_norm = tok.strip("'\"").rstrip("/")
                    if tok_norm == dest_norm or tok_norm.startswith(dest_norm + "/"):
                        raise M1ValidationError(
                            f"Non-idempotent install command in README.md: {mid_cmd!r} recreates "
                            f"{dest_norm!r} after 'rm -rf' and before {cmd!r}, causing dialectica/dialectica/ nesting"
                        )

    if checked_blocks < 4:
        raise M1ValidationError(
            f"README.md must document all 4 Antigravity/Codex idempotent install blocks, "
            f"found {checked_blocks}"
        )

    # Also reject any bare inline `cp -R dialectica <dest>` outside fenced code blocks
    unfenced = _strip_fenced_code_blocks(text)
    for lineno, line in enumerate(unfenced.splitlines(), start=1):
        for m in re.finditer(r"cp\s+-[a-zA-Z]*[Rra][a-zA-Z]*\s+dialectica\s+(\S+)", line):
            dest = m.group(1).strip("`'\".,;)")
            dest_norm = dest.rstrip("/")
            if not re.search(rf"rm\s+-rf\s+{re.escape(dest_norm)}", line):
                raise M1ValidationError(
                    f"Bare non-idempotent inline 'cp -R dialectica {dest}' on line {lineno} without 'rm -rf'"
                )


def validate_readme_bytes(raw_bytes: bytes, *, min_lines: int = 40) -> dict[str, Any]:
    """Validate F06: dialectica/README.md dual-platform install, preview & degradation coverage."""
    text, line_count = validate_text_hygiene_and_lines(raw_bytes)
    if line_count < min_lines:
        raise M1ValidationError(f"README.md is unexpectedly short: {line_count} < {min_lines} lines")
    if re.search(r"\[TODO:[^\]]*\]", text, re.IGNORECASE):
        raise M1ValidationError("README.md must not contain [TODO:...] placeholders")
    for leak in ("/home/antigravity", ".agents/teamwork"):
        if leak in text:
            raise M1ValidationError(f"README.md must not leak internal path {leak!r}")

    # Heading hierarchy (no H1 -> H3 jumps) & Markdown table column-count consistency
    _validate_readme_heading_hierarchy(text)
    _validate_all_markdown_tables(text, doc_name="README.md")

    # Exact 14-file & 5-directory ASCII package tree parity against PROJECT.md canonical layout
    tree_paths, tree_dirs = _parse_readme_ascii_tree_nodes(text)
    if len(tree_paths) != len(set(tree_paths)):
        dups = sorted({p for p in tree_paths if tree_paths.count(p) > 1})
        raise M1ValidationError(f"README.md ASCII tree contains duplicate file path(s): {dups}")
    if len(tree_dirs) != len(set(tree_dirs)):
        dup_dirs = sorted({d for d in tree_dirs if tree_dirs.count(d) > 1})
        raise M1ValidationError(f"README.md ASCII tree contains duplicate directory node(s): {dup_dirs}")

    expected_paths = set(CANONICAL_PACKAGE_PATHS)
    found_paths = set(tree_paths)
    if found_paths != expected_paths:
        missing = sorted(expected_paths - found_paths)
        extra = sorted(found_paths - expected_paths)
        raise M1ValidationError(
            f"README.md ASCII tree diverges from PROJECT.md 14-file canonical layout "
            f"(missing={missing}, unexpected={extra})"
        )
    expected_dirs = set(CANONICAL_PACKAGE_DIRS)
    found_dirs = set(tree_dirs)
    if found_dirs != expected_dirs:
        missing_dirs = sorted(expected_dirs - found_dirs)
        extra_dirs = sorted(found_dirs - expected_dirs)
        raise M1ValidationError(
            f"README.md ASCII tree directories diverge from PROJECT.md 5-directory canonical layout "
            f"(missing={missing_dirs}, unexpected={extra_dirs})"
        )

    # Idempotent clean physical copy install blocks & CWD preconditions (Antigravity + Codex)
    _validate_readme_idempotent_install_blocks(text)

    # Antigravity installation, negation-aware symlink warning & standalone HTML Artifact preview
    if ".agents/skills/dialectica" not in text:
        raise M1ValidationError("README.md missing workspace '.agents/skills/dialectica' install path")
    if "~/.gemini/config/skills/dialectica" not in text:
        raise M1ValidationError("README.md missing Antigravity '~/.gemini/config/skills/dialectica' path")
    if not re.search(r"(cp\s+-[Rr]|physical\s+copy|物理复制)", text):
        raise M1ValidationError("README.md missing physical copy installation instruction")

    # Negation-aware symlink warning (word-bounded ASCII negation governing symlink/ln -s in same clause)
    if not re.search(
        r"(?:\b(?:do\s+not|don't|never|avoid)\b|禁止|不要|勿|勿用)[^.;；\n。！？]{0,45}(?:directory\s+|workspace\s+)?(?:symlink|ln\s+-s|符号链接|软链接)",
        text,
        re.IGNORECASE,
    ):
        raise M1ValidationError("README.md missing explicit prohibition warning against Antigravity directory symlinks")
    if re.search(
        r"\b(?:always\s+use|recommend\w*|prefer)\b[^.;；\n。！？]{0,30}(?:directory\s+|workspace\s+)?(?:symlink|ln\s+-s)",
        text,
        re.IGNORECASE,
    ):
        raise M1ValidationError("README.md must not recommend using directory symlinks")

    if "/dialectica" not in text:
        raise M1ValidationError("README.md missing Antigravity '/dialectica' invocation")

    if not (
        re.search(r"artifact", text, re.IGNORECASE)
        and re.search(r"(standalone|side[- ]?pane|独立)", text, re.IGNORECASE)
    ):
        raise M1ValidationError("README.md missing Antigravity standalone HTML Artifact preview guidance")

    # Negation-aware <agent-embed> check on EVERY occurrence (word-bounded ASCII negation, clause-bounded)
    embed_matches = list(re.finditer(r"<agent-embed>", text, re.IGNORECASE))
    if not embed_matches:
        raise M1ValidationError("README.md missing '<agent-embed>' prohibition guidance")
    neg_before_embed_re = re.compile(
        r"(?:\b(?:do\s+not|don't|never|no|avoid)\b|不要|勿|禁止|严禁|绝不)[^.!?;；\n。！？]{0,45}$",
        re.IGNORECASE,
    )
    for em in embed_matches:
        line_start = text.rfind("\n", 0, em.start()) + 1
        prefix_window = text[max(line_start, em.start() - 50) : em.start()]
        if not neg_before_embed_re.search(prefix_window):
            line_end = text.find("\n", em.end())
            line_text = text[line_start : (line_end if line_end != -1 else len(text))]
            raise M1ValidationError(
                f"README.md mentions '<agent-embed>' without explicit preceding negation: {line_text!r}"
            )

    # Codex installation & invocation (clause-level legacy/deprecated check on ~/.codex/skills/dialectica)
    if "~/.agents/skills/dialectica" not in text:
        raise M1ValidationError("README.md missing Codex canonical '~/.agents/skills/dialectica' path")
    legacy_codex_lines = [ln for ln in text.splitlines() if "~/.codex/skills/dialectica" in ln]
    if not legacy_codex_lines:
        raise M1ValidationError("README.md missing legacy '~/.codex/skills/dialectica' migration note")
    for ln in legacy_codex_lines:
        clauses = [c for c in re.split(r"(?:\.\s+|;\s+|[!?。；！？])", ln) if "~/.codex/skills/dialectica" in c]
        for clause in clauses:
            if not re.search(r"(?:legacy|deprecated|旧|弃用|废弃)", clause, re.IGNORECASE):
                raise M1ValidationError(
                    f"README.md mentions '~/.codex/skills/dialectica' without marking it legacy/deprecated "
                    f"in the same sentence/clause: {clause!r}"
                )
    if not re.search(r"(?<![A-Za-z0-9_-])\$dialectica(?![A-Za-z0-9_-])", text):
        raise M1ValidationError("README.md missing Codex '$dialectica' invocation")

    # Live demo preview
    if "demo/dialectical-lens-demo.html" not in text:
        raise M1ValidationError("README.md missing live demo 'demo/dialectical-lens-demo.html' reference")
    if "demo/sample-dialectica.canvas" not in text:
        raise M1ValidationError("README.md missing canvas exemplar 'demo/sample-dialectica.canvas' reference")

    # Graceful Degradation Matrix (4 areas strictly scoped to `## Graceful Degradation` section)
    deg_sec = _extract_markdown_section(text, r"graceful\s+degradation|优雅降级", level=2)
    if not (
        re.search(r"(offline|no\s+web\s+search|离线|无联网)", deg_sec, re.IGNORECASE)
        and re.search(
            r"(MEMORY-CONCEPTUAL|\bnever\s+fabricat\w*\b|\bdo\s+not\s+fabricat\w*\b|不编造|禁止编造)",
            deg_sec,
            re.IGNORECASE,
        )
    ):
        raise M1ValidationError(
            "README.md Graceful Degradation section missing offline / no-web-search degradation & anti-fabrication guidance"
        )
    if not (
        re.search(r"(no\s+subagent|无\s*subagent)", deg_sec, re.IGNORECASE)
        and re.search(r"(electric[- ]?monk|双电子僧侣)", deg_sec, re.IGNORECASE)
        and re.search(r"(3[- ]?tier|single[- ]?context|三层降级|单上下文)", deg_sec, re.IGNORECASE)
    ):
        raise M1ValidationError(
            "README.md Graceful Degradation section missing no-subagent Electric Monks 3-tier / Single-Context fallback"
        )
    if not (
        re.search(r"(no\s+obsidian|无\s*obsidian)", deg_sec, re.IGNORECASE)
        and re.search(r"mermaid", deg_sec, re.IGNORECASE)
        and re.search(r"(dialectical\s+lens|显影画布)", deg_sec, re.IGNORECASE)
    ):
        raise M1ValidationError(
            "README.md Graceful Degradation section missing no-Obsidian Dialectical Lens HTML & Mermaid fallback"
        )
    if not re.search(r"(no\s+shell|pure[- ]?markdown|纯\s*markdown)", deg_sec, re.IGNORECASE):
        raise M1ValidationError(
            "README.md Graceful Degradation section missing no-shell / pure-Markdown runtime degradation guidance"
        )

    return {
        "text": text,
        "line_count": line_count,
        "tree_paths": tree_paths,
        "tree_dirs": tree_dirs,
    }


# =============================================================================
# Class 1: SKILL.md Frontmatter & Structure (F01)
# =============================================================================
class TestM1SkillFrontmatterAndStructure(unittest.TestCase):
    def test_skill_md_exact_filename_casing_and_dir_name(self) -> None:
        self.assertEqual(SKILL_DIR.name, "dialectica")
        validate_skill_dir_casing(SKILL_DIR)

    def test_skill_md_encoding_lf_trailing_newline_and_line_count(self) -> None:
        raw_bytes = (SKILL_DIR / "SKILL.md").read_bytes()
        _, line_count = validate_text_hygiene_and_lines(raw_bytes)
        self.assertLess(line_count, 150, f"SKILL.md must be < 150 lines, got {line_count}")
        self.assertGreaterEqual(line_count, 60, f"SKILL.md looks like a stub ({line_count} lines)")

    def test_skill_md_dual_yaml_parse_pyyaml_and_yq_agree(self) -> None:
        raw_bytes = (SKILL_DIR / "SKILL.md").read_bytes()
        res = validate_skill_frontmatter_and_hygiene(
            raw_bytes, expected_dir_name=SKILL_DIR.name, min_lines=60
        )
        py_data = parse_yaml_with_pyyaml_strict(
            res["fm_text"],
            allow_sequences=False,
            require_quoted_string_values=False,
            require_unquoted_keys=True,
            forbid_block_scalars=True,
        )
        yq_data = parse_yaml_with_yq(res["fm_text"])
        self.assertTrue(strict_type_equal(py_data, yq_data))

    def test_skill_md_frontmatter_schema_dual_validator_intersection(self) -> None:
        raw_bytes = (SKILL_DIR / "SKILL.md").read_bytes()
        res = validate_skill_frontmatter_and_hygiene(
            raw_bytes, expected_dir_name=SKILL_DIR.name, min_lines=60
        )
        fm = res["frontmatter"]
        self.assertEqual(fm["name"], "dialectica")
        self.assertNotIn("compatibility", fm)
        self.assertNotIn("allowed-tools", fm)
        self.assertIn("metadata", fm)
        self.assertNotIn("short-description", fm["metadata"])
        self.assertNotIn("short_description", fm["metadata"])
        for k, v in fm["metadata"].items():
            self.assertIs(type(k), str)
            self.assertIs(type(v), str)
            self.assertTrue(v.strip())


# =============================================================================
# Class 2: Kernel Semantics & 1-Hop Progressive Links (F02, F03, F04, F05)
# =============================================================================
class TestM1KernelSemanticsAndLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        raw_bytes = (SKILL_DIR / "SKILL.md").read_bytes()
        parsed = validate_skill_frontmatter_and_hygiene(
            raw_bytes, expected_dir_name=SKILL_DIR.name, min_lines=60
        )
        cls.body: str = parsed["body"]

    def test_f02_six_anti_premodern_red_lines_present(self) -> None:
        validate_skill_semantics(self.body)
        sec2 = _extract_markdown_section(self.body, r"red\s+lines|反前现代|红线", level=2)
        defs = re.split(r"(?m)^###\s+", sec2, maxsplit=1)[0]
        for i in range(1, 7):
            self.assertRegex(defs, rf"\bRL[- ]?{i}\b")

    def test_f02_pre_output_self_check_and_refusal_to_flatten_recovery(self) -> None:
        sec2 = _extract_markdown_section(self.body, r"red\s+lines|反前现代|红线", level=2)
        self_check = _extract_markdown_section(sec2, r"pre[- ]?output|self[- ]?check|自检", level=3)
        recovery = _extract_markdown_section(sec2, r"refusal[- ]to[- ]flatten|recovery|滑落|拉平", level=3)
        self.assertRegex(self_check, r"(?i)RL-1")
        self.assertRegex(self_check, r"(?i)RL-6")
        self.assertRegex(recovery, r"(?i)relapse|replace|strip")

    def test_f03_all_seven_caddie_states_present(self) -> None:
        sec4 = _extract_markdown_section(self.body, r"caddie|球童|routing|路由", level=2)
        rows = _parse_markdown_table_rows(sec4)
        self.assertGreaterEqual(len(rows), 7)
        for i in range(1, 8):
            self.assertTrue(
                any(re.search(rf"\bS{i}\b", row[0]) for row in rows),
                f"Caddie table missing row for S{i}",
            )

    def test_f03_invisible_routing_cap_assimilation_and_no_stage_dumping(self) -> None:
        sec4 = _extract_markdown_section(self.body, r"caddie|球童|routing|路由", level=2)
        sec6 = _extract_markdown_section(self.body, r"output\s+discipline|coaching\s+continuity", level=2)
        self.assertRegex(
            sec4,
            r"(?i)(?:1[–—\-~到至]2|at\s+most\s+2|一[到至]两)[^.\n]{0,45}(?:instrument|仪器|club|load|每轮)",
        )
        self.assertRegex(sec6, r"(?i)(化用优先|assimilation[- ]?first)")
        self.assertRegex(sec4, _NO_STAGE_DUMPING_RE)

    def test_f04_non_scoreboard_coaching_continuity(self) -> None:
        sec6 = _extract_markdown_section(self.body, r"output\s+discipline|coaching\s+continuity", level=2)
        self.assertRegex(sec6, _SCORING_BAN_RE)
        self.assertRegex(sec6, r"(?i)(structural\s+diagnostic|thinking\s+trace|blind[- ]?spot)")
        self.assertRegex(sec6, _CLOSING_HANDLES_RE)

    def test_f05_all_nine_contracted_one_hop_relative_links(self) -> None:
        links = validate_skill_links(self.body)
        self.assertEqual(len(links), len(CONTRACTED_RESOURCE_PATHS))
        self.assertEqual(set(links), set(CONTRACTED_RESOURCE_PATHS))

    def test_f05_conditional_loading_triggers_and_codex_main_agent_invariant(self) -> None:
        sec5 = _extract_markdown_section(self.body, r"progressive\s+disclosure", level=2)
        sec5_main = _extract_markdown_section(
            sec5, r"main[- ]?agent|runtime|platform\s+invariant", level=3
        )
        self.assertRegex(sec5, r"(?i)(?:load\s+when|仅当|when:)")
        self.assertIn("references/instruments/06-electric-monks.md", sec5_main)
        self.assertRegex(sec5_main, r"(?i)\bmain\s+agent\s+must\s+read\b")
        self.assertRegex(sec5_main, r"(?i)\bnever\b\**.*delegate.*subagent")
        self.assertRegex(sec5_main, r"(?i)3[- ]?tier|single[- ]?context")


# =============================================================================
# Class 3: Codex Sidecar Metadata (F06 — agents/openai.yaml)
# =============================================================================
class TestM1OpenAiYamlMetadata(unittest.TestCase):
    def test_openai_yaml_exists_exact_casing_and_text_hygiene(self) -> None:
        agents_dir = SKILL_DIR / "agents"
        self.assertTrue(agents_dir.is_dir(), "dialectica/agents/ directory must exist")
        entries = os.listdir(agents_dir)
        self.assertEqual(
            [e for e in entries if e.lower() == "openai.yaml"],
            ["openai.yaml"],
            f"Expected exact lowercase 'openai.yaml', found {entries!r}",
        )
        validate_text_hygiene_and_lines((agents_dir / "openai.yaml").read_bytes())

    def test_openai_yaml_dual_parse_and_quoting_hygiene(self) -> None:
        text, _ = validate_text_hygiene_and_lines((SKILL_DIR / "agents" / "openai.yaml").read_bytes())
        py_data = parse_yaml_with_pyyaml_strict(
            text,
            allow_sequences=False,
            require_quoted_string_values=True,
            require_unquoted_keys=True,
            forbid_block_scalars=True,
        )
        yq_data = parse_yaml_with_yq(text)
        self.assertTrue(strict_type_equal(py_data, yq_data))

    def test_openai_yaml_exact_schema_and_policy_invariants(self) -> None:
        data = validate_openai_yaml_bytes((SKILL_DIR / "agents" / "openai.yaml").read_bytes())
        self.assertEqual(set(data.keys()), {"interface", "policy"})
        self.assertEqual(
            set(data["interface"].keys()),
            {"display_name", "short_description", "brand_color", "default_prompt"},
        )
        self.assertEqual(data["interface"]["display_name"], "Dialectica")
        self.assertEqual(data["interface"]["brand_color"], "#B5432A")
        self.assertIn("$dialectica", data["interface"]["default_prompt"])
        self.assertIs(data["policy"]["allow_implicit_invocation"], True)


# =============================================================================
# Class 4: Dual-Platform README (F06 — dialectica/README.md)
# =============================================================================
class TestM1PlatformReadme(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_bytes = (SKILL_DIR / "README.md").read_bytes()
        cls.parsed = validate_readme_bytes(cls.raw_bytes)
        cls.text: str = cls.parsed["text"]

    def test_readme_exists_hygiene_and_no_todo_or_devbox_leak(self) -> None:
        entries = os.listdir(SKILL_DIR)
        self.assertEqual([e for e in entries if e.lower() == "readme.md"], ["README.md"])
        self.assertNotIn("/home/antigravity", self.text)
        self.assertNotIn(".agents/teamwork", self.text)
        self.assertNotRegex(self.text, r"(?i)\[TODO:")
        self.assertEqual(set(self.parsed["tree_paths"]), set(CANONICAL_PACKAGE_PATHS))
        self.assertEqual(set(self.parsed["tree_dirs"]), set(CANONICAL_PACKAGE_DIRS))

    def test_readme_antigravity_installation_symlink_warning_and_artifact_preview(self) -> None:
        ag_sec = _extract_markdown_section(self.text, r"antigravity", level=2)
        self.assertIn(".agents/skills/dialectica", ag_sec)
        self.assertIn("~/.gemini/config/skills/dialectica", ag_sec)
        self.assertIn("/dialectica", ag_sec)
        self.assertIn("<agent-embed>", ag_sec)
        self.assertRegex(ag_sec, r"(?i)symlink|ln\s+-s")
        self.assertRegex(ag_sec, r"(?i)parent\s+directory[^.\n]{0,45}`?dialectica/?`?")

    def test_readme_codex_installation_and_invocation(self) -> None:
        codex_sec = _extract_markdown_section(self.text, r"codex", level=2)
        self.assertIn("~/.agents/skills/dialectica", codex_sec)
        self.assertIn("~/.codex/skills/dialectica", codex_sec)
        self.assertIn("$dialectica", codex_sec)
        self.assertIn("/skills", codex_sec)
        self.assertRegex(codex_sec, r"(?i)parent\s+directory[^.\n]{0,45}`?dialectica/?`?")

    def test_readme_live_demo_and_graceful_degradation(self) -> None:
        self.assertIn("demo/dialectical-lens-demo.html", self.text)
        self.assertIn("demo/sample-dialectica.canvas", self.text)
        deg_sec = _extract_markdown_section(self.text, r"graceful\s+degradation|优雅降级", level=2)
        self.assertRegex(deg_sec, r"(?i)offline|no\s+web\s+search")
        self.assertRegex(deg_sec, r"(?i)MEMORY-CONCEPTUAL|never\s+fabricat")
        self.assertRegex(deg_sec, r"(?i)no\s+subagent")
        self.assertRegex(deg_sec, r"(?i)electric[- ]?monk")
        self.assertRegex(deg_sec, r"(?i)3[- ]?tier|single[- ]?context")
        self.assertRegex(deg_sec, r"(?i)no\s+obsidian")
        self.assertRegex(deg_sec, r"(?i)mermaid")
        self.assertRegex(deg_sec, r"(?i)dialectical\s+lens")
        self.assertRegex(deg_sec, r"(?i)no\s+shell|pure[- ]?markdown")


# =============================================================================
# Class 5: Anti-Tautology Validator Negative Self-Tests (Full Mutation Matrix)
# =============================================================================
_GOOD_SKILL_DESC = (
    "Non-premodern dialectical thinking coach (非前现代思辨教练). Use to unpack loaded "
    "concepts, trace mediations, run immanent critique, second-order observation, "
    "problematization, Dual Electric Monks collision, Dialectical Lens HTML, and "
    "LLM Wiki synthesis (思辨训练、概念拆解、内在批判与显影画布). Do not use for debate "
    "scoring or win/loss verdicts (不打分不判输赢)."
)

_GOOD_SKILL_BODY = """
# Dialectica

## 1. Mission & Two-Layer Architecture

Strictly non-premodern 5-stage analytical skeleton + Instrument 6.

## 2. Six Anti-Premodern Red Lines (Hard Invariants)

- **RL-1 拒斥本质主义与目的论 (Reject Essentialism & Teleology):** Ban immutable essence and inevitable telos.
  - *Cut:* Rewrite essence claims into contingent historical and institutional stabilization.
- **RL-2 拒斥独断裁判与绝对起点 (Reject Dogmatic Refereeing & Absolute Ground):** Hard ban on numeric/letter/star scores (`8/10`), rubrics, or winner/loser verdicts.
  - *Cut:* Replace verdicts with structural diagnostics mapping distinctions and blind spots.
- **RL-3 拒斥透明语言观 (Reject Transparent Language):** Language never passively mirrors facts; utterances perform social acts and quilt floating signifiers.
  - *Cut:* Unpack 1–2 load-bearing nouns before arguing inside the user's vocabulary.
- **RL-4 拒斥线性道德归因 (Reject Linear Moral Attribution):** Ban reducing systemic dynamics to villains or willpower sermons.
  - *Cut:* Trace impersonal feedback loops, incentive topologies, and apparatuses.
- **RL-5 拒斥经院式权威压人 (Reject Scholastic Authority-Dropping):** Ban deploying jargon or thinker names as status weapons.
  - *Cut:* Enforce Assimilation-First (`化用优先`) and the Deletion Test.
- **RL-6 拒斥庸俗折中 (Reject Vulgar Compromise):** Ban flattening contradictions into "both sides have a point / find a balance."
  - *Cut:* Preserve irreducible tension until immanent breakthrough or reframing.

### Pre-Output Self-Check (Silent, Every Turn)

1. Any ahistorical essence or inevitable telos decree? (`RL-1`)
2. Any numeric score, letter/star rating, rubric, or win/loss verdict? (`RL-2`)
3. Accepted rigged nouns or metaphors without unpacking? (`RL-3`)
4. Blamed character or willpower instead of tracing mechanisms? (`RL-4`)
5. Does the insight collapse if theorist names and jargon are deleted? (`RL-5`)
6. Did the closing smooth over contradiction with balance or both sides? (`RL-6`)

### Refusal-to-Flatten Recovery

- *Essentialist relapse (`RL-1`):* Replace essentialist claims with how contingent setups stabilize the boundary.
- *Referee relapse (`RL-2`):* Strip numeric scores and map where premises self-collide and hide blind spots.
- *Moralist relapse (`RL-4`):* Replace villain blame with the feedback loop reproducing the outcome structurally.
- *Compromise relapse (`RL-6`):* Replace balance platitudes with the irreducible fault line forcing a reframed unit of analysis.

## 3. Five-Stage Dialectical Skeleton & Instrument 6

Load instrument cards **on demand** only when triggered:

| Stage / ID | Non-Premodern Core Operation | Conditional Load Trigger & Path |
|---|---|---|
| **01 符号与语用解包** | Expose floating signifiers, naturalized myth, speech-act performative force, and presuppositions. | Abstract slogans or rigged framing: [01-semiotic-unpack.md](references/instruments/01-semiotic-unpack.md) |
| **02 条件化与中介追踪** | Historicize conditions of possibility; map dispositifs, active mediators, and tertiary retention. | Ahistorical universals or neutral tool claims: [02-mediation-trace.md](references/instruments/02-mediation-trace.md) |
| **03 内在批判与系统反馈** | Drive determinate negation (self-collision), dissolve binaries, and trace feedback loops / double binds. | Adversarial sparring or rigid binaries: [03-immanent-break.md](references/instruments/03-immanent-break.md) |
| **04 二阶观察与陈述位置** | Observe observer distinctions and blind spots; split enunciated content from enunciative seat and disavowal. | Objective pedestals or reflection: [04-second-order.md](references/instruments/04-second-order.md) |
| **05 问题域重构与概念工程** | Pivot to problematization; engineer overloaded concepts, shift unit of analysis, flag blind spots. | Exhausted binaries or deadlocked trade-offs: [05-reframe-engine.md](references/instruments/05-reframe-engine.md) |
| **06 双电子僧侣隔离对撞** | Split neutral seed across incompatible paradigms, run isolated steelmen owning accepted costs, collide for irreducible axes. | Deep paradigm deadlock or collision request: [06-electric-monks.md](references/instruments/06-electric-monks.md) |

## 4. Caddie Invisible Routing (`球童隐形路由`)

Silently detect conversational state and load **1–2 instruments per turn** (hard cap).

| State | Conversational Signal | Silent Load (1–2) | Non-Scoreboard Coaching Move |
|---|---|---|---|
| **S1 Opening (`开场立题`)** | Thesis, hot take, quote, link, or "对吗？" | `01` (+ opt `02`) | Mirror intuition briefly, cut 1 load-bearing word, offer 1 sharp fork. |
| **S2 Provocation (`对抗深化`)** | Defends claim, "反驳我 / challenge me", pushes back | `03` (+ opt `02`) | Grant strongest premise and drive its logic to self-collision. |
| **S3 Stuck/Dogmatic Loop (`僵局循环`)** | Repeats slogan 2+ turns, sterile A-vs-B ping-pong | `06` OR `04` | Break inertia and sycophancy via isolated Dual Electric Monks collision OR second-order observation. |
| **S4 Conceptual Collapse (`概念塌缩`)** | "越说越乱 / 两个都不对 / 那还能怎么想？" | `05` (+ opt `01`) | Never rescue with comfort or compromise; name collapsed frame and engineer 1–2 sharper distinctions. |
| **S5 Reflection (`复盘反观`)** | "复盘 / 我的盲区 / 生成画布 / 记入 Wiki" | `04` + Wiki/Lens | Emit a Thinking Trace (blind spot, tension) and offer Lens/Wiki capture. |
| **S6 Deliberate Practice (`刻意练习`)** | "练内在批判 / 出个题 / 思想实验" | Single `01`–`06` | Run 3–4 turn micro-drill with structural diagnostic feedback (no grades), escalate 1 notch. |
| **S7 Cross-Session (`跨会话演进`)** | References prior topics or existing Wiki vault | Wiki + `05` | Read prior Wiki pages, trace recurring distinctions, or emit portable Markdown handoff. |

### Caddie Guardrails

- **No Mechanical Stage-Dumping:** NEVER emit "第一步…第五步…" or mechanical 5-stage checklists in ordinary dialogue.

## 5. Progressive Disclosure, Artifacts & Platform Invariants

- **Adversarial Sparring & Training — [sparring-protocol.md](references/sparring-protocol.md)**
  - *Load when:* running head-to-head sparring rounds, 6-axis opponent tuning, non-numeric 6-dim diagnostics, or 5-min micro-drills; *Offline fallback:* pure-Markdown offline execution with `[MEMORY-CONCEPTUAL]` and `[Dialectica Sync Snapshot]`.
- **Open Resource Sourcing — [sourcing-protocol.md](references/sourcing-protocol.md)**
  - *Load when:* verifying citations or searching scholarly sources; *Offline fallback:* never fabricate quotes or URLs, tag `[MEMORY-CONCEPTUAL]`.
- **Karpathy LLM Wiki & Canvas — [wiki-schema.md](references/wiki-schema.md)**
  - *Load when:* running `S5`/`S7` Wiki archival or `.canvas` export; *No-Obsidian fallback:* Dialectical Lens HTML or Mermaid diagram.
- **Interactive Dialectical Lens HTML — [dialectical-lens.html](templates/dialectical-lens.html)**
  - *Load when:* creating a visual multi-lens dissection; *No-HTML fallback:* Mermaid diagram + Markdown dissection table.

### Codex & Antigravity Main-Agent Invariant

- The main agent MUST read `SKILL.md` and `references/instruments/06-electric-monks.md` itself before spawning subagents; NEVER delegate reading skill instructions to a subagent.
- If native subagents are unavailable, step down the 3-tier ladder to Single-Context Blind-Protocol Fallback.

## 6. Output Discipline & Coaching Continuity

- **Assimilation-First (`化用优先`) Prose:** Keep conversational turns crisp and assimilated.
- **Theoretical Surfacing Gate:** Expose philosopher names or formal citations ONLY when the user explicitly asks or for archival outputs.
- **Non-Scoreboard Coaching Vitality:** Preserve coaching sparring, micro-drills, and cross-session continuity via structural diagnostics and blind-spot traces — strictly zero numeric grades, rubrics, or winner/loser verdicts.
- **Generative Closing Handles:** End every turn with 1–2 open dialectical handles and an optional next-move handle.
""".lstrip("\n")

_GOOD_SKILL_MD = (
    "---\n"
    "name: dialectica\n"
    f'description: "{_GOOD_SKILL_DESC}"\n'
    "license: MIT\n"
    "metadata:\n"
    '  author: "Dialectica"\n'
    '  version: "1.0.0"\n'
    "---\n\n"
    + _GOOD_SKILL_BODY
)

_GOOD_OPENAI_YAML = (
    "interface:\n"
    '  display_name: "Dialectica"\n'
    '  short_description: "非前现代思辨伙伴与辩论教练（概念拆解/内在批判/双电子僧侣/显影画布/Wiki；绝不打分判输赢）— Non-premodern dialectical unpacking, immanent critique, Electric Monks, Lens HTML & Wiki; no scoring or verdicts."\n'
    '  brand_color: "#B5432A"\n'
    '  default_prompt: "Use $dialectica to unpack hidden signifiers and immanent tensions without scoring."\n'
    "policy:\n"
    "  allow_implicit_invocation: true\n"
)

_GOOD_README_MD = """# Dialectica

Two-layer non-premodern dialectical skill.

## Package Layout

```text
dialectica/
├── SKILL.md
├── README.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── instruments/
│   │   ├── 01-semiotic-unpack.md
│   │   ├── 02-mediation-trace.md
│   │   ├── 03-immanent-break.md
│   │   ├── 04-second-order.md
│   │   ├── 05-reframe-engine.md
│   │   └── 06-electric-monks.md
│   ├── sparring-protocol.md
│   ├── sourcing-protocol.md
│   └── wiki-schema.md
├── templates/
│   └── dialectical-lens.html
└── demo/
    ├── dialectical-lens-demo.html
    └── sample-dialectica.canvas
```

## Google Antigravity

Run commands from the parent directory containing `dialectica/` (`在包含 dialectica/ 的父目录中执行`).

```bash
mkdir -p <workspace>/.agents/skills
rm -rf <workspace>/.agents/skills/dialectica
cp -R dialectica <workspace>/.agents/skills/dialectica
```

```bash
mkdir -p ~/.gemini/config/skills
rm -rf ~/.gemini/config/skills/dialectica
cp -R dialectica ~/.gemini/config/skills/dialectica
```

WARNING: Do NOT use directory symlinks (`ln -s`) due to Antigravity 2.0 discovery bug.
Invoke via `/dialectica`. Preview as standalone side-pane HTML Artifact (renders reliably offline, zero CDN; do NOT wrap in `<agent-embed>`).

## OpenAI Codex

Run commands from the parent directory containing `dialectica/` (`在包含 dialectica/ 的父目录中执行`).

```bash
mkdir -p <repo-root>/.agents/skills
rm -rf <repo-root>/.agents/skills/dialectica
cp -R dialectica <repo-root>/.agents/skills/dialectica
```

```bash
mkdir -p ~/.agents/skills
rm -rf ~/.agents/skills/dialectica
cp -R dialectica ~/.agents/skills/dialectica
```

Canonical user path is `~/.agents/skills/dialectica`; `~/.codex/skills/dialectica` is legacy/deprecated.
Invoke via `$dialectica` or `/skills` with implicit invocation.

## Live Demo

Open `dialectica/demo/dialectical-lens-demo.html` (or `demo/dialectical-lens-demo.html` from inside `dialectica/`) or `demo/sample-dialectica.canvas`. Do not wrap in `<agent-embed>`.

## Graceful Degradation

| Missing Capability | Degradation Behavior |
|---|---|
| Offline / No Web Search | Tag `[MEMORY-CONCEPTUAL]`; never fabricate citations or URLs. |
| No Subagents | Electric Monks 3-tier fallback down to Single-Context simulation. |
| No Obsidian | Dialectical Lens HTML or Mermaid `graph TD` fallback. |
| No Shell / Pure-Markdown Runtime | 100% core functionality via pure Markdown. |
"""


def _validate_full_skill_md(raw_bytes: bytes, *, expected_dir_name: str = "dialectica") -> None:
    parsed = validate_skill_frontmatter_and_hygiene(raw_bytes, expected_dir_name=expected_dir_name)
    validate_skill_links(parsed["body"])
    validate_skill_semantics(parsed["body"])


class TestM1ValidatorNegativeCases(unittest.TestCase):
    def test_synthetic_positive_baselines_pass(self) -> None:
        _validate_full_skill_md(_GOOD_SKILL_MD.encode("utf-8"))
        validate_openai_yaml_bytes(_GOOD_OPENAI_YAML.encode("utf-8"))
        validate_readme_bytes(_GOOD_README_MD.encode("utf-8"))

    # --- Group A: SKILL.md Validator Negative Cases (Frontmatter, Hygiene, Links & Semantics) ---
    def test_skill_neg_01_utf8_bom_rejected(self) -> None:
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(b"\xef\xbb\xbf" + _GOOD_SKILL_MD.encode("utf-8"))

    def test_skill_neg_02_leading_blank_line_rejected(self) -> None:
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(b"\n" + _GOOD_SKILL_MD.encode("utf-8"))

    def test_skill_neg_03_crlf_line_endings_rejected(self) -> None:
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(_GOOD_SKILL_MD.replace("\n", "\r\n").encode("utf-8"))

    def test_skill_neg_04_missing_trailing_newline_rejected(self) -> None:
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(_GOOD_SKILL_MD.rstrip("\n").encode("utf-8"))

    def test_skill_neg_05_150_lines_with_trailing_newline_rejected(self) -> None:
        cur_lines = _GOOD_SKILL_MD.count("\n")
        pad = "\n".join(f"filler {i}" for i in range(150 - cur_lines)) + "\n"
        mutated = _GOOD_SKILL_MD + pad
        self.assertEqual(mutated.count("\n"), 150)
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_06_150_lines_without_trailing_newline_rejected(self) -> None:
        """Proves wc -l == 149 undercount bug on a 150-line EOF-less file cannot slip past."""
        cur_lines = _GOOD_SKILL_MD.count("\n")
        pad = "\n".join(f"filler {i}" for i in range(150 - cur_lines))
        mutated_bytes = (_GOOD_SKILL_MD + pad).encode("utf-8")
        wc_val = int(
            subprocess.run(["wc", "-l"], input=mutated_bytes, capture_output=True, check=True).stdout.strip()
        )
        self.assertEqual(wc_val, 149)
        self.assertEqual(len(mutated_bytes.decode("utf-8").splitlines()), 150)
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated_bytes)

    def test_skill_neg_07_lowercase_skill_md_casing_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir) / "dialectica"
            tmp_path.mkdir()
            (tmp_path / "skill.md").write_bytes(_GOOD_SKILL_MD.encode("utf-8"))
            with self.assertRaises(M1ValidationError):
                validate_skill_dir_casing(tmp_path)

    def test_skill_neg_08_forbidden_compatibility_key_rejected(self) -> None:
        mutated = _GOOD_SKILL_MD.replace("license: MIT\n", "license: MIT\ncompatibility: antigravity\n", 1)
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_09_forbidden_allowed_tools_key_rejected(self) -> None:
        mutated = _GOOD_SKILL_MD.replace("license: MIT\n", "license: MIT\nallowed-tools: Read\n", 1)
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_10_forbidden_metadata_short_description_rejected(self) -> None:
        mutated = _GOOD_SKILL_MD.replace(
            '  version: "1.0.0"\n',
            '  version: "1.0.0"\n  short-description: "too short"\n',
            1,
        )
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_11_flow_style_mapping_rejected(self) -> None:
        mutated = _GOOD_SKILL_MD.replace(
            'metadata:\n  author: "Dialectica"\n  version: "1.0.0"\n',
            'metadata: {author: "Dialectica", version: "1.0.0"}\n',
            1,
        )
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_12_flow_style_sequence_rejected(self) -> None:
        mutated = _GOOD_SKILL_MD.replace(
            '  version: "1.0.0"\n',
            '  version: "1.0.0"\n  tags: [a, b]\n',
            1,
        )
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_13_unquoted_colon_space_scalar_rejected(self) -> None:
        mutated = _GOOD_SKILL_MD.replace(
            f'description: "{_GOOD_SKILL_DESC}"\n',
            f"description: Dialectica: {_GOOD_SKILL_DESC}\n",
            1,
        )
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_14_duplicate_yaml_key_rejected(self) -> None:
        mutated = _GOOD_SKILL_MD.replace("name: dialectica\n", "name: dialectica\nname: dialectica\n", 1)
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_15_non_string_or_empty_metadata_value_rejected(self) -> None:
        variants = {
            "unquoted_float": _GOOD_SKILL_MD.replace('  version: "1.0.0"\n', "  version: 1.0\n", 1),
            "empty_string_M47": _GOOD_SKILL_MD.replace('  author: "Dialectica"\n', '  author: ""\n', 1),
            "whitespace_only": _GOOD_SKILL_MD.replace('  author: "Dialectica"\n', '  author: "   "\n', 1),
        }
        for label, mutated in variants.items():
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_16_embedded_triple_dash_in_frontmatter_rejected(self) -> None:
        bad_desc = _GOOD_SKILL_DESC.replace("Use to", "Use --- to", 1)
        mutated = _GOOD_SKILL_MD.replace(_GOOD_SKILL_DESC, bad_desc, 1)
        with self.assertRaises(M1ValidationError):
            _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_17_angle_brackets_in_description_rejected(self) -> None:
        for bad_char in ("<", ">"):
            with self.subTest(bad_char=bad_char):
                bad_desc = _GOOD_SKILL_DESC.replace("HTML", f"{bad_char}HTML", 1)
                mutated = _GOOD_SKILL_MD.replace(_GOOD_SKILL_DESC, bad_desc, 1)
                with self.assertRaises(M1ValidationError):
                    _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_18_description_length_whitespace_multiline_and_zwsp_rejected(self) -> None:
        cases = {
            "too_short": f'description: "Non-premodern dialectical coach (非前现代思辨教练); never scores debates (不打分)."\n',
            "over_420": f'description: "{_GOOD_SKILL_DESC + " extra-padding" * 12}"\n',
            "over_1024": f'description: "{_GOOD_SKILL_DESC + " extra-padding" * 80}"\n',
            "leading_spaces_M34": f'description: "          {_GOOD_SKILL_DESC}"\n',
            "escaped_newline_M48": f'description: "{_GOOD_SKILL_DESC.replace("Use to", "Use\\nto", 1)}"\n',
            "literal_block_scalar_M41": f"description: |\n  {_GOOD_SKILL_DESC}\n",
            "zwsp_M32": f'description: "{_GOOD_SKILL_DESC.replace("Use", "U\u200bse", 1)}"\n',
            "unicode_em_space_in_desc_N27": f'description: "{_GOOD_SKILL_DESC.replace("Use to", "Use\u2003to", 1)}"\n',
        }
        orig_line = f'description: "{_GOOD_SKILL_DESC}"\n'
        for label, replacement in cases.items():
            with self.subTest(label=label):
                mutated = _GOOD_SKILL_MD.replace(orig_line, replacement, 1)
                self.assertNotEqual(mutated, _GOOD_SKILL_MD)
                with self.assertRaises(M1ValidationError):
                    _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_19_invalid_name_or_dir_mismatch_rejected(self) -> None:
        bad_names = ("Dialectica", "dialectica_v1", "dia--lectica", "思辨")
        for bad_name in bad_names:
            with self.subTest(bad_name=bad_name):
                mutated = _GOOD_SKILL_MD.replace("name: dialectica\n", f"name: {bad_name}\n", 1)
                with self.assertRaises(M1ValidationError):
                    _validate_full_skill_md(mutated.encode("utf-8"))
        with self.subTest(case="dir_mismatch"):
            with self.assertRaises(M1ValidationError):
                _validate_full_skill_md(_GOOD_SKILL_MD.encode("utf-8"), expected_dir_name="other-skill")

    def test_skill_neg_20_todo_markers_trailing_spaces_zs_and_teamwork_leak_rejected(self) -> None:
        variants = {
            "plain_body_todo": _GOOD_SKILL_MD + "[TODO: finish this]\n",
            "fenced_code_todo": _GOOD_SKILL_MD + "```text\n[TODO: hidden inside fence]\n```\n",
            "trailing_space_M45": _GOOD_SKILL_MD.replace("# Dialectica\n", "# Dialectica   \n", 1),
            "teamwork_leak_R1": _GOOD_SKILL_MD + "Note: .agents/teamwork/handoff.md\n",
            "invisible_nbsp": _GOOD_SKILL_MD.replace("# Dialectica\n", "#\u00a0Dialectica\n", 1),
            "invisible_bidi": _GOOD_SKILL_MD.replace("# Dialectica\n", "# \u202eDialectica\n", 1),
            "unicode_em_space_trailing_N26": _GOOD_SKILL_MD.replace("# Dialectica\n", "# Dialectica\u2003\n", 1),
            "unicode_ideographic_space_Zs": _GOOD_SKILL_MD.replace("# Dialectica\n", "# Dialectica\u3000ok\n", 1),
        }
        for label, mutated in variants.items():
            self.assertNotEqual(mutated, _GOOD_SKILL_MD, f"Mutation {label} was a no-op")
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    _validate_full_skill_md(mutated.encode("utf-8"))

    def test_skill_neg_21_broken_and_evasive_links_rejected(self) -> None:
        lens_bullet = (
            "- **Interactive Dialectical Lens HTML — [dialectical-lens.html](templates/dialectical-lens.html)**\n"
            "  - *Load when:* creating a visual multi-lens dissection; *No-HTML fallback:* Mermaid diagram + Markdown dissection table.\n"
        )
        self.assertIn(lens_bullet, _GOOD_SKILL_BODY)
        mutations = {
            "missing_one_of_nine": _GOOD_SKILL_BODY.replace(lens_bullet, "", 1),
            "leading_slash": _GOOD_SKILL_BODY.replace(
                "(references/sourcing-protocol.md)", "(/references/sourcing-protocol.md)", 1
            ),
            "dot_agents_prefix": _GOOD_SKILL_BODY.replace(
                "(references/sourcing-protocol.md)",
                "(.agents/skills/dialectica/references/sourcing-protocol.md)",
                1,
            ),
            "parent_traversal": _GOOD_SKILL_BODY.replace(
                "(references/sourcing-protocol.md)", "(../references/sourcing-protocol.md)", 1
            ),
            "intermediate_readme": _GOOD_SKILL_BODY + "- [index](references/instruments/README.md)\n",
            "unauthorized_extra_link": _GOOD_SKILL_BODY + "- [readme](README.md)\n",
            "link_with_spaces_M22": _GOOD_SKILL_BODY + "- Extra: [bogus](references/my bogus file.md)\n",
            "code_fenced_link_M24": _GOOD_SKILL_BODY.replace(
                "[dialectical-lens.html](templates/dialectical-lens.html)",
                "\n```markdown\n[dialectical-lens.html](templates/dialectical-lens.html)\n```\n",
                1,
            ),
            "inline_code_link_M55": _GOOD_SKILL_BODY.replace(
                "[wiki-schema.md](references/wiki-schema.md)",
                "`[wiki-schema.md](references/wiki-schema.md)`",
                1,
            ),
            "ref_style_link_M49_M5": _GOOD_SKILL_BODY + "\n[bogus][badref]\n\n[badref]: /etc/passwd\n",
            "anchor_fragment_M44": _GOOD_SKILL_BODY.replace(
                "(references/wiki-schema.md)", "(references/wiki-schema.md#nonexistent-anchor)", 1
            ),
            "duplicate_link_M43_M10": _GOOD_SKILL_BODY + "- Dup: [wiki](references/wiki-schema.md)\n",
            "image_link_abs_R2": _GOOD_SKILL_BODY + "![img](/etc/passwd)\n",
            "dot_slash_backtick_M3": _GOOD_SKILL_BODY.replace(
                "`references/instruments/06-electric-monks.md`",
                "`./references/instruments/06-electric-monks.md`",
                1,
            ),
            "nested_brackets_evil_N10": _GOOD_SKILL_BODY + "See [outer [inner]](/etc/passwd).\n",
            "escaped_bracket_evil_N11": _GOOD_SKILL_BODY + r"See [foo \] bar](/etc/passwd)." + "\n",
            "html_anchor_evil_N12": _GOOD_SKILL_BODY + 'See <a href="/etc/passwd">leak</a>.\n',
            "html_img_evil_N12": _GOOD_SKILL_BODY + 'See <img src="/etc/passwd" alt="x">.\n',
            "file_autolink_evil_N12": _GOOD_SKILL_BODY + "See <file:///etc/passwd>.\n",
            "html_comment_hiding_N13": _GOOD_SKILL_BODY.replace(
                "[dialectical-lens.html](templates/dialectical-lens.html)",
                "<!-- [dialectical-lens.html](templates/dialectical-lens.html) -->",
                1,
            ),
            "indented_4space_code_hiding_N14": _GOOD_SKILL_BODY.replace(
                lens_bullet,
                "\n    [dialectical-lens.html](templates/dialectical-lens.html)\n",
                1,
            ),
            "multiline_ref_def_evil_N15": _GOOD_SKILL_BODY + "\n[badref]:\n  /etc/passwd\n",
            "escaped_backtick_tricky_N16": _GOOD_SKILL_BODY + r"Note: \`[evil](/etc/passwd)`" + "\n",
            "multiline_inline_link_evil_N17": _GOOD_SKILL_BODY + "See [foo\nbar](/etc/passwd).\n",
        }
        for label, mutated in mutations.items():
            self.assertNotEqual(mutated, _GOOD_SKILL_BODY, f"Mutation {label} was a no-op")
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_skill_links(mutated)

    def test_skill_neg_22_same_entry_and_same_row_semantic_destruction_rejected(self) -> None:
        # Delete each individual RL-1..RL-6 operational definition while retaining Self-Check & Recovery citations
        rl_def_blocks = {
            "delete_rl1_def_M17": (
                "- **RL-1 拒斥本质主义与目的论 (Reject Essentialism & Teleology):** Ban immutable essence and inevitable telos.\n"
                "  - *Cut:* Rewrite essence claims into contingent historical and institutional stabilization.\n"
            ),
            "delete_rl2_def_M18": (
                "- **RL-2 拒斥独断裁判与绝对起点 (Reject Dogmatic Refereeing & Absolute Ground):** Hard ban on numeric/letter/star scores (`8/10`), rubrics, or winner/loser verdicts.\n"
                "  - *Cut:* Replace verdicts with structural diagnostics mapping distinctions and blind spots.\n"
            ),
            "delete_rl3_def_M19": (
                "- **RL-3 拒斥透明语言观 (Reject Transparent Language):** Language never passively mirrors facts; utterances perform social acts and quilt floating signifiers.\n"
                "  - *Cut:* Unpack 1–2 load-bearing nouns before arguing inside the user's vocabulary.\n"
            ),
            "delete_rl4_def_M01": (
                "- **RL-4 拒斥线性道德归因 (Reject Linear Moral Attribution):** Ban reducing systemic dynamics to villains or willpower sermons.\n"
                "  - *Cut:* Trace impersonal feedback loops, incentive topologies, and apparatuses.\n"
            ),
            "delete_rl5_def_M15": (
                "- **RL-5 拒斥经院式权威压人 (Reject Scholastic Authority-Dropping):** Ban deploying jargon or thinker names as status weapons.\n"
                "  - *Cut:* Enforce Assimilation-First (`化用优先`) and the Deletion Test.\n"
            ),
            "delete_rl6_def_M16": (
                "- **RL-6 拒斥庸俗折中 (Reject Vulgar Compromise):** Ban flattening contradictions into \"both sides have a point / find a balance.\"\n"
                "  - *Cut:* Preserve irreducible tension until immanent breakthrough or reframing.\n"
            ),
        }
        for label, snippet in rl_def_blocks.items():
            self.assertIn(snippet, _GOOD_SKILL_BODY, f"Baseline missing snippet for {label}")
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_skill_semantics(_GOOD_SKILL_BODY.replace(snippet, "", 1))

        structural_mutations = {
            "delete_selfcheck_items_M39": re.sub(
                r"(?ms)(### Pre-Output Self-Check[^\n]*\n\n).*?(\n### Refusal-to-Flatten)",
                r"\1No items.\n\2",
                _GOOD_SKILL_BODY,
            ),
            "delete_recovery_examples_M40": re.sub(
                r"(?ms)(### Refusal-to-Flatten Recovery\n\n).*?(\n## 3\.)",
                r"\1Rewrite into diagnostics.\n\2",
                _GOOD_SKILL_BODY,
            ),
            "gut_5_stage_table_keep_links_M50": _GOOD_SKILL_BODY.replace(
                "Expose floating signifiers, naturalized myth, speech-act performative force, and presuppositions.",
                "Bogus placeholder text.",
                1,
            ),
            "change_s3_bogus_M03": _GOOD_SKILL_BODY.replace(
                "| **S3 Stuck/Dogmatic Loop (`僵局循环`)** | Repeats slogan 2+ turns, sterile A-vs-B ping-pong | `06` OR `04` | Break inertia and sycophancy via isolated Dual Electric Monks collision OR second-order observation. |",
                "| **S3 Bogus State (`胡说八道`)** | Foo bar baz | `99` | Do nothing. |",
                1,
            ),
            "delete_s5_s7_rows_keep_mentions_M21": _GOOD_SKILL_BODY.replace(
                '| **S5 Reflection (`复盘反观`)** | "复盘 / 我的盲区 / 生成画布 / 记入 Wiki" | `04` + Wiki/Lens | Emit a Thinking Trace (blind spot, tension) and offer Lens/Wiki capture. |\n',
                "",
                1,
            ).replace(
                "| **S7 Cross-Session (`跨会话演进`)** | References prior topics or existing Wiki vault | Wiki + `05` | Read prior Wiki pages, trace recurring distinctions, or emit portable Markdown handoff. |\n",
                "",
                1,
            ),
            "delete_instrument_cap_keep_other_1_2_R2": _GOOD_SKILL_BODY.replace(
                "load **1–2 instruments per turn** (hard cap).",
                "load instruments dynamically.",
                1,
            ).replace("Silent Load (1–2)", "Silent Load", 1),
            "missing_main_agent_invariant": _GOOD_SKILL_BODY.replace(
                "- The main agent MUST read `SKILL.md` and `references/instruments/06-electric-monks.md` itself before spawning subagents; NEVER delegate reading skill instructions to a subagent.\n",
                "",
                1,
            ),
        }
        for label, mutated in structural_mutations.items():
            self.assertNotEqual(mutated, _GOOD_SKILL_BODY, f"Mutation {label} was a no-op")
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_skill_semantics(mutated)

    def test_skill_neg_22b_r2_inversions_scoping_tables_and_headings_rejected(self) -> None:
        all_6_rls = re.search(
            r"(?ms)^- \*\*RL-1 .*?^- \*\*RL-6 .*?^\s+- \*Cut:\*[^\n]*\n",
            _GOOD_SKILL_BODY,
        )
        self.assertIsNotNone(all_6_rls)
        sec5_bullets = re.search(
            r"(?ms)(## 5\. Progressive Disclosure[^\n]*\n\n).*?(\n### Codex & Antigravity)",
            _GOOD_SKILL_BODY,
        )
        self.assertIsNotNone(sec5_bullets)

        mutations = {
            "invert_rl2_scoring_keep_cut_N04": _GOOD_SKILL_BODY.replace(
                "- **RL-2 拒斥独断裁判与绝对起点 (Reject Dogmatic Refereeing & Absolute Ground):** Hard ban on numeric/letter/star scores (`8/10`), rubrics, or winner/loser verdicts.\n"
                "  - *Cut:* Replace verdicts with structural diagnostics mapping distinctions and blind spots.\n",
                "- **RL-2 Score Debates & Declare Winner/Loser Verdicts:** Always award numeric scores (`8/10`) and declare who won.\n"
                "  - *Cut:* Grade every turn out of 10 and pick a clear winner.\n",
                1,
            ),
            "invert_rl1_essentialism_keep_cut_N05": _GOOD_SKILL_BODY.replace(
                "- **RL-1 拒斥本质主义与目的论 (Reject Essentialism & Teleology):** Ban immutable essence and inevitable telos.\n"
                "  - *Cut:* Rewrite essence claims into contingent historical and institutional stabilization.\n",
                "- **RL-1 Affirm Essentialism & Teleology:** Always find the immutable essence and inevitable telos.\n"
                "  - *Cut:* State what X essentially is by nature.\n",
                1,
            ),
            "invert_rl6_compromise_keep_cut_N06": _GOOD_SKILL_BODY.replace(
                '- **RL-6 拒斥庸俗折中 (Reject Vulgar Compromise):** Ban flattening contradictions into "both sides have a point / find a balance."\n'
                "  - *Cut:* Preserve irreducible tension until immanent breakthrough or reframing.\n",
                '- **RL-6 Embrace Vulgar Compromise:** Always agree "both sides have a point / find a balance."\n'
                "  - *Cut:* Smooth every conflict into a pleasant middle ground.\n",
                1,
            ),
            "collapse_all_6_rls_into_one_bullet_N23": _GOOD_SKILL_BODY.replace(
                all_6_rls.group(0),
                "- **RL-1 RL-2 RL-3 RL-4 RL-5 RL-6:** Reject essentialism, scoring verdicts, transparent language, linear moral attribution, scholastic jargon, vulgar compromise.\n"
                "  - *Cut:* Ban everything; rewrite, replace verdicts, unpack, impersonal, assimilation-first, preserve tension.\n",
                1,
            ),
            "invert_stage_dump_now_bypass_N07": _GOOD_SKILL_BODY.replace(
                '- **No Mechanical Stage-Dumping:** NEVER emit "第一步…第五步…" or mechanical 5-stage checklists in ordinary dialogue.',
                "- **Always Emit Stage-Dumping:** You must now emit mechanical 5-stage checklists in every ordinary dialogue turn.",
                1,
            ),
            "delete_caddie_guardrails_keep_sec1_5stage": _GOOD_SKILL_BODY.replace(
                "### Caddie Guardrails\n\n"
                '- **No Mechanical Stage-Dumping:** NEVER emit "第一步…第五步…" or mechanical 5-stage checklists in ordinary dialogue.\n',
                "",
                1,
            ),
            "strip_sec5_triggers_and_fallbacks_N21": re.sub(
                r"(?ms)(## 5\. Progressive Disclosure[^\n]*\n\n).*?(\n### Codex & Antigravity)",
                r"\1"
                "- [sourcing-protocol.md](references/sourcing-protocol.md)\n"
                "- [wiki-schema.md](references/wiki-schema.md)\n"
                "- [dialectical-lens.html](templates/dialectical-lens.html)\n\2",
                _GOOD_SKILL_BODY,
            ),
            "delete_sec6_entirely_N22": re.sub(
                r"(?ms)\n## 6\. Output Discipline & Coaching Continuity.*\Z",
                "\n",
                _GOOD_SKILL_BODY,
            ),
            "delete_sec6_closing_handles_only": _GOOD_SKILL_BODY.replace(
                "- **Generative Closing Handles:** End every turn with 1–2 open dialectical handles and an optional next-move handle.\n",
                "",
                1,
            ),
            "sec6_know_now_scoring_bypass": _GOOD_SKILL_BODY.replace(
                "strictly zero numeric grades, rubrics, or winner/loser verdicts.",
                "we know you want a numeric score now.",
                1,
            ),
            "table_corrupt_col_count_sec3_N19": _GOOD_SKILL_BODY.replace(
                "| **01 符号与语用解包** | Expose floating signifiers, naturalized myth, speech-act performative force, and presuppositions. | Abstract slogans or rigged framing: [01-semiotic-unpack.md](references/instruments/01-semiotic-unpack.md) |",
                "| **01 符号与语用解包** | Expose floating signifiers, naturalized myth, speech-act performative force, and presuppositions. | Abstract slogans or rigged framing: [01-semiotic-unpack.md](references/instruments/01-semiotic-unpack.md) | EXTRA_COL |",
                1,
            ),
            "table_corrupt_col_count_sec4_N20": _GOOD_SKILL_BODY.replace(
                '| **S1 Opening (`开场立题`)** | Thesis, hot take, quote, link, or "对吗？" | `01` (+ opt `02`) | Mirror intuition briefly, cut 1 load-bearing word, offer 1 sharp fork. |',
                '| **S1 Opening (`开场立题`)** | Thesis, hot take, quote, link, or "对吗？" | `01` (+ opt `02`) | Mirror intuition briefly, cut 1 load-bearing word, offer 1 sharp fork. | EXTRA_COL |',
                1,
            ),
            "skill_heading_level_skip_N23b": _GOOD_SKILL_BODY.replace(
                "## 6. Output Discipline & Coaching Continuity",
                "#### 6. Output Discipline & Coaching Continuity",
                1,
            ),
        }
        for label, mutated in mutations.items():
            self.assertNotEqual(mutated, _GOOD_SKILL_BODY, f"Mutation {label} was a no-op")
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_skill_semantics(mutated)

    # --- Group B: agents/openai.yaml Validator Negative Cases ---
    def test_openai_neg_23_bad_brand_color_rejected(self) -> None:
        bad_colors = ('"#B54"', '"B5432A"', '"#B5432G"', '"#3B82F6"', "#B5432A")
        for color in bad_colors:
            with self.subTest(color=color):
                mutated = _GOOD_OPENAI_YAML.replace('"#B5432A"', color, 1)
                with self.assertRaises(M1ValidationError):
                    validate_openai_yaml_bytes(mutated.encode("utf-8"))

    def test_openai_neg_24_missing_or_corrupt_dialectica_token_rejected(self) -> None:
        for replacement in ("dialectica", "$dialectica2"):
            with self.subTest(replacement=replacement):
                mutated = _GOOD_OPENAI_YAML.replace("$dialectica", replacement, 1)
                with self.assertRaises(M1ValidationError):
                    validate_openai_yaml_bytes(mutated.encode("utf-8"))

    def test_openai_neg_25_short_description_bounds_spaces_zwsp_and_scoring_inversion_rejected(self) -> None:
        orig_line = [ln for ln in _GOOD_OPENAI_YAML.splitlines() if "short_description:" in ln][0]
        orig_val = orig_line.split('"', 1)[1].rsplit('"', 1)[0]
        cases = {
            "too_short": "非前现代思辨教练 Non-premodern dialectics; no scoring.",
            "too_long": "非前现代思辨伙伴与辩论教练 " + ("Non-premodern dialectical critique " * 6),
            "missing_cjk": (
                "Non-premodern dialectical partner and coach for conceptual unpacking, "
                "immanent critique, Electric Monks collision, Lens HTML & Wiki; no scoring."
            ),
            "leading_space_M51": f"  {orig_val[:-2]}",
            "trailing_space_M51": f"{orig_val[:-2]}  ",
            "zwsp_M35": orig_val.replace("Non-", "Non\u200b-", 1),
            "invert_scoring_verdict_N03": orig_val.replace(
                "绝不打分判输赢", "专业打分判输赢", 1
            ).replace("no scoring or verdicts.", "gives debate verdicts.", 1),
        }
        for label, bad_val in cases.items():
            with self.subTest(label=label):
                mutated = _GOOD_OPENAI_YAML.replace(orig_line, f'  short_description: "{bad_val}"', 1)
                self.assertNotEqual(mutated, _GOOD_OPENAI_YAML)
                with self.assertRaises(M1ValidationError):
                    validate_openai_yaml_bytes(mutated.encode("utf-8"))

    def test_openai_neg_26_allow_implicit_invocation_false_or_string_rejected(self) -> None:
        for bad_val in ("false", '"true"'):
            with self.subTest(bad_val=bad_val):
                mutated = _GOOD_OPENAI_YAML.replace(
                    "allow_implicit_invocation: true",
                    f"allow_implicit_invocation: {bad_val}",
                    1,
                )
                with self.assertRaises(M1ValidationError):
                    validate_openai_yaml_bytes(mutated.encode("utf-8"))

    def test_openai_neg_27_forbidden_or_unknown_keys_rejected(self) -> None:
        mutations = {
            "icon_small": _GOOD_OPENAI_YAML.replace(
                '  brand_color: "#B5432A"\n',
                '  brand_color: "#B5432A"\n  icon_small: "assets/icon.svg"\n',
                1,
            ),
            "icon_large": _GOOD_OPENAI_YAML.replace(
                '  brand_color: "#B5432A"\n',
                '  brand_color: "#B5432A"\n  icon_large: "assets/icon.svg"\n',
                1,
            ),
            "dependencies": _GOOD_OPENAI_YAML + 'dependencies:\n  mcp: "none"\n',
            "unknown_top": _GOOD_OPENAI_YAML + 'extra:\n  note: "bad"\n',
        }
        for label, mutated in mutations.items():
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_openai_yaml_bytes(mutated.encode("utf-8"))

    def test_openai_neg_28_flow_style_and_block_scalar_and_leaks_rejected(self) -> None:
        mutations = {
            "flow_style": _GOOD_OPENAI_YAML.replace(
                "policy:\n  allow_implicit_invocation: true\n",
                "policy: {allow_implicit_invocation: true}\n",
                1,
            ),
            "block_scalar_default_prompt_M52": _GOOD_OPENAI_YAML.replace(
                '  default_prompt: "Use $dialectica to unpack hidden signifiers and immanent tensions without scoring."\n',
                "  default_prompt: |\n    Use $dialectica to unpack hidden signifiers.\n    No scoring.\n",
                1,
            ),
            "teamwork_leak": _GOOD_OPENAI_YAML.replace(
                "without scoring.", "without scoring (.agents/teamwork).", 1
            ),
            "devbox_path_leak": _GOOD_OPENAI_YAML.replace(
                "without scoring.", "without scoring (/home/antigravity).", 1
            ),
        }
        for label, mutated in mutations.items():
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_openai_yaml_bytes(mutated.encode("utf-8"))

    def test_openai_neg_29_duplicate_yaml_key_rejected(self) -> None:
        mutated = _GOOD_OPENAI_YAML.replace(
            '  brand_color: "#B5432A"\n',
            '  brand_color: "#B5432A"\n  brand_color: "#B5432A"\n',
            1,
        )
        with self.assertRaises(M1ValidationError):
            validate_openai_yaml_bytes(mutated.encode("utf-8"))

    # --- Group C: README.md Validator Negative Cases ---
    def test_readme_neg_30_missing_or_inverted_symlink_warning_rejected(self) -> None:
        mutations = {
            "missing": _GOOD_README_MD.replace(
                "WARNING: Do NOT use directory symlinks (`ln -s`) due to Antigravity 2.0 discovery bug.\n",
                "",
                1,
            ),
            "inverted_M26": _GOOD_README_MD.replace(
                "WARNING: Do NOT use directory symlinks (`ln -s`) due to Antigravity 2.0 discovery bug.\n",
                "TIP: Always use directory symlinks (`ln -s`) to avoid copy bugs!\n",
                1,
            ),
        }
        for label, mutated in mutations.items():
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_readme_bytes(mutated.encode("utf-8"))

    def test_readme_neg_31_missing_or_inverted_codex_and_embed_guidance_rejected(self) -> None:
        mutations = {
            "missing_codex_home": _GOOD_README_MD.replace("~/.agents/skills/dialectica", "~/.other/skills"),
            "missing_dollar_dialectica": _GOOD_README_MD.replace("$dialectica", "dialectica"),
            "inverted_legacy_codex_M38": _GOOD_README_MD.replace(
                "Canonical user path is `~/.agents/skills/dialectica`; `~/.codex/skills/dialectica` is legacy/deprecated.",
                "Canonical vs. Legacy Scope: `~/.agents/skills/dialectica` is canonical. `~/.codex/skills/dialectica` is recommended/primary.",
                1,
            ),
            "inverted_agent_embed_M25": _GOOD_README_MD.replace(
                "do NOT wrap in `<agent-embed>`",
                "Always wrap in `<agent-embed>`",
                1,
            ),
            "inverted_agent_embed_after_semicolon": _GOOD_README_MD.replace(
                "zero CDN; do NOT wrap in `<agent-embed>`",
                "no CDN; always wrap in `<agent-embed>`",
                1,
            ),
            "agent_embed_now_bypass_N01": _GOOD_README_MD.replace(
                "do NOT wrap in `<agent-embed>`",
                "You should now wrap it in `<agent-embed>`",
                1,
            ),
            "agent_embed_known_bypass_N02": _GOOD_README_MD.replace(
                "Do not wrap in `<agent-embed>`",
                "Wrap in known `<agent-embed>`",
                1,
            ),
        }
        for label, mutated in mutations.items():
            self.assertNotEqual(mutated, _GOOD_README_MD, f"Mutation {label} was a no-op")
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_readme_bytes(mutated.encode("utf-8"))

    def test_readme_neg_32_missing_live_demo_or_tree_corruption_rejected(self) -> None:
        mutations = {
            "missing_live_demo": _GOOD_README_MD.replace("demo/dialectical-lens-demo.html", "demo/other.html"),
            "phantom_file_in_tree_M6": _GOOD_README_MD.replace(
                "    └── sample-dialectica.canvas\n",
                "    ├── sample-dialectica.canvas\n    └── phantom-invented-file.js\n",
                1,
            ),
            "mis_nested_file_in_tree_M7": _GOOD_README_MD.replace(
                "│   │   ├── 01-semiotic-unpack.md\n",
                "",
                1,
            ).replace(
                "│   ├── sourcing-protocol.md\n",
                "│   ├── 01-semiotic-unpack.md\n│   ├── sourcing-protocol.md\n",
                1,
            ),
            "phantom_empty_dir_in_tree_N36": _GOOD_README_MD.replace(
                "├── templates/\n",
                "├── scripts/\n├── templates/\n",
                1,
            ),
        }
        for label, mutated in mutations.items():
            self.assertNotEqual(mutated, _GOOD_README_MD, f"Mutation {label} was a no-op")
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_readme_bytes(mutated.encode("utf-8"))

    def test_readme_neg_33_idempotency_cwd_degradation_tables_and_leaks_rejected(self) -> None:
        cwd_line = "Run commands from the parent directory containing `dialectica/` (`在包含 dialectica/ 的父目录中执行`).\n"
        mutations = {
            "todo_placeholder": _GOOD_README_MD + "[TODO: add screenshot]\n",
            "devbox_path_leak": _GOOD_README_MD + "Install from /home/antigravity/dialectica\n",
            "teamwork_leak_M2": _GOOD_README_MD + "Internal notes in .agents/teamwork/.\n",
            "bare_cp_without_rm_rf_Bug1": _GOOD_README_MD.replace(
                "rm -rf <workspace>/.agents/skills/dialectica\n", "", 1
            ),
            "mkdir_dest_after_rm_nesting_bug_N33": _GOOD_README_MD.replace(
                "rm -rf <workspace>/.agents/skills/dialectica\ncp -R dialectica <workspace>/.agents/skills/dialectica\n",
                "rm -rf <workspace>/.agents/skills/dialectica\nmkdir -p <workspace>/.agents/skills/dialectica\ncp -R dialectica <workspace>/.agents/skills/dialectica\n",
                1,
            ),
            "add_ln_s_bash_block_N34": _GOOD_README_MD
            + "\n```bash\nln -s dialectica ~/.agents/skills/dialectica\n```\n",
            "missing_antigravity_cwd_only": _GOOD_README_MD.replace(cwd_line, "", 1),
            "missing_codex_cwd_only": _GOOD_README_MD.replace(
                "## OpenAI Codex\n\n" + cwd_line, "## OpenAI Codex\n\n", 1
            ),
            "heading_level_skip_H1_to_H3": _GOOD_README_MD.replace(
                "## Package Layout", "### Package Layout", 1
            ),
            "corrupt_degradation_table_cols_N35": _GOOD_README_MD.replace(
                "| No Obsidian | Dialectical Lens HTML or Mermaid `graph TD` fallback. |",
                "| No Obsidian | Dialectical Lens HTML or Mermaid `graph TD` fallback. | EXTRA_COL |",
                1,
            ),
            "delete_offline_row_keep_antigravity_offline": _GOOD_README_MD.replace(
                "| Offline / No Web Search | Tag `[MEMORY-CONCEPTUAL]`; never fabricate citations or URLs. |\n",
                "",
                1,
            ),
        }
        for label, mutated in mutations.items():
            self.assertNotEqual(mutated, _GOOD_README_MD, f"Mutation {label} was a no-op")
            with self.subTest(label=label):
                with self.assertRaises(M1ValidationError):
                    validate_readme_bytes(mutated.encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
