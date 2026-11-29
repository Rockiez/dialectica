"""Pure-Python strict YAML validator + batched PyYAML cross-check.

Enforces the exact intersection of agentskills/skills-ref (strictyaml),
OpenAI Codex quick_validate.py / interface.rs, and Dialectica PROJECT.md Contracts #2-#4:
- Rejects UTF-8 BOM, tab indentation, duplicate keys at every mapping level,
  YAML flow syntax (when strict_no_flow=True), and unquoted ': ' inside plain scalars.
- Supports single-call batched /usr/bin/python3 PyYAML cross-validation (~58ms).
"""

from __future__ import annotations

import datetime
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from .paths import (
    EXACT_INSTRUMENT_HEADINGS,
    INSTRUMENT_SPECS,
    UNIFIED_EPISTEMIC_STATUSES,
    UNIFIED_LENS_TAGS,
    UNIFIED_WIKI_TYPES,
    InstrumentSpec,
)

SKILL_NAME_RE = re.compile(r"^[a-z0-9-]+$")
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KEBAB_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
EN_WORD_RE = re.compile(r"[A-Za-z]{3,}")
INT_RE = re.compile(r"^-?(?:0|[1-9]\d*)$")
FLOAT_RE = re.compile(r"^-?\d+\.\d+$")
KEY_LINE_RE = re.compile(r"^([A-Za-z0-9_.-]+) *:( .*|)$")
NON_FENCED_TODO_RE = re.compile(r"\[TODO:[^\]]*\]", re.IGNORECASE)

ALLOWED_SKILL_KEYS = frozenset({"name", "description", "license", "metadata"})
ALLOWED_OPENAI_TOP_KEYS = frozenset({"interface", "policy"})
ALLOWED_OPENAI_INTERFACE_KEYS = frozenset(
    {"display_name", "short_description", "brand_color", "default_prompt"}
)
ALLOWED_OPENAI_POLICY_KEYS = frozenset({"allow_implicit_invocation"})
FORBIDDEN_WIKI_KEYS = frozenset(
    {
        "score",
        "scores",
        "winner",
        "loser",
        "verdict",
        "elo",
        "rating",
        "ratings",
        "grade",
        "points",
        "rank",
        "confidence",
        "correctness",
    }
)
YAML11_NON_STR_SCALAR_RE = re.compile(
    r"^(?:yes|no|on|off|y|n|true|false|null|~|[+-]?\.inf|\.nan|"
    r"\d{4}-\d{1,2}-\d{1,2}(?:(?:[tT]|[ \t]+)\d{1,2}:\d{1,2}:\d{1,2}(?:\.\d*)?(?:[ \t]*(?:[zZ]|[+-]\d{1,2}(?::\d{2})?))?)?|"
    r"[+-]?0[0-7_]+|[+-]?0[oOxXbB][0-9a-fA-F_]+|"
    r"[+-]?\d[\d_]*(?::[0-5]?\d)+(?:\.[\d_]*)?|"
    r"[+-]?\d[\d_]*\.[\d_]*(?:[eE][+-]?\d+)?|"
    r"[+-]?\.\d[\d_]*(?:[eE][+-]?\d+)?|"
    r"[+-]?\d[\d_]*[eE][+-]?\d+|"
    r"\+\d[\d_]*|-?\d+_\d[\d_]*)$",
    re.IGNORECASE,
)
CM_FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CM_FENCE_CLOSE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")


class StrictYamlError(ValueError):
    """Raised when strict YAML parsing encounters a syntax or policy violation."""


def _parse_cm_fence_open(line: str) -> tuple[str, int] | None:
    """CommonMark §4.5 opening fence: 0..3 leading spaces, >=3 ` or ~, no ` in backtick info string."""
    m = CM_FENCE_OPEN_RE.match(line)
    if not m:
        return None
    marker, info = m.group(1), m.group(2)
    ch = marker[0]
    if ch == "`" and "`" in info:
        return None
    return ch, len(marker)


def _is_cm_fence_close(line: str, fence_char: str, fence_len: int) -> bool:
    """CommonMark §4.5 closing fence: 0..3 leading spaces, >= fence_len matching chars, optional spaces/tabs."""
    m = CM_FENCE_CLOSE_RE.match(line)
    return bool(m and m.group(1)[0] == fence_char and len(m.group(1)) >= fence_len)


def strip_fenced_blocks(text: str) -> str:
    """Replace CommonMark §4.5 fenced code blocks (``` or ~~~) with empty lines."""
    out: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        if not in_fence:
            opened = _parse_cm_fence_open(line)
            if opened is not None:
                in_fence = True
                fence_char, fence_len = opened
                out.append("")
                continue
            out.append(line)
        else:
            if _is_cm_fence_close(line, fence_char, fence_len):
                in_fence = False
                fence_char = ""
                fence_len = 0
            out.append("")
    return "\n".join(out)


def _reject_unquoted_tabs(raw: str, line_no: int) -> None:
    """Reject unquoted literal tabs outside quoted strings and `#` comments (PyYAML ScannerError parity)."""
    if "\t" not in raw:
        return
    in_single = False
    in_double = False
    escaped = False
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if in_double:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                if i + 1 < n and raw[i + 1] == "'":
                    i += 2
                    continue
                in_single = False
        else:
            if ch == '"' and (i == 0 or raw[i - 1] in (" ", "[", ",")):
                in_double = True
            elif ch == "'" and (i == 0 or raw[i - 1] in (" ", "[", ",")):
                in_single = True
            elif ch == "#" and (i == 0 or raw[i - 1] == " "):
                return
            elif ch == "\t":
                raise StrictYamlError(
                    f"Line {line_no}: unquoted tab character is forbidden in YAML"
                )
        i += 1


def _strip_unquoted_comment(raw: str) -> str:
    """Strip `# ...` comment outside quotes when preceded by whitespace or at index 0."""
    in_single = False
    in_double = False
    escaped = False
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if in_double:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                if i + 1 < n and raw[i + 1] == "'":
                    i += 2
                    continue
                in_single = False
        else:
            if ch == '"' and (i == 0 or raw[i - 1] in (" ", "\t", "[", ",")):
                in_double = True
            elif ch == "'" and (i == 0 or raw[i - 1] in (" ", "\t", "[", ",")):
                in_single = True
            elif ch == "#" and (i == 0 or raw[i - 1] in (" ", "\t")):
                return raw[:i].rstrip()
        i += 1
    return raw.rstrip()


def _parse_double_quoted(s: str, line_no: int) -> str:
    if len(s) < 2 or not s.startswith('"') or not s.endswith('"'):
        raise StrictYamlError(f"Line {line_no}: unterminated double-quoted string")
    inner = s[1:-1]
    out: list[str] = []
    i = 0
    n = len(inner)
    while i < n:
        ch = inner[i]
        if ch == "\\":
            if i + 1 >= n:
                raise StrictYamlError(f"Line {line_no}: trailing backslash in double-quoted string")
            nxt = inner[i + 1]
            if nxt == '"':
                out.append('"')
                i += 2
            elif nxt == "\\":
                out.append("\\")
                i += 2
            elif nxt == "n":
                out.append("\n")
                i += 2
            elif nxt == "t":
                out.append("\t")
                i += 2
            elif nxt == "r":
                out.append("\r")
                i += 2
            elif nxt == "b":
                out.append("\b")
                i += 2
            elif nxt == "f":
                out.append("\f")
                i += 2
            elif nxt == "0":
                out.append("\x00")
                i += 2
            elif nxt == "a":
                out.append("\a")
                i += 2
            elif nxt == "v":
                out.append("\v")
                i += 2
            elif nxt == "e":
                out.append("\x1b")
                i += 2
            elif nxt == "/":
                out.append("/")
                i += 2
            elif nxt == "u" and i + 6 <= n:
                hex_part = inner[i + 2 : i + 6]
                try:
                    out.append(chr(int(hex_part, 16)))
                except ValueError as exc:
                    raise StrictYamlError(
                        f"Line {line_no}: invalid unicode escape \\u{hex_part}"
                    ) from exc
                i += 6
            else:
                raise StrictYamlError(f"Line {line_no}: unsupported escape \\{nxt}")
        elif ch == '"':
            raise StrictYamlError(f"Line {line_no}: unescaped quote inside double-quoted string")
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _parse_single_quoted(s: str, line_no: int) -> str:
    if len(s) < 2 or not s.startswith("'") or not s.endswith("'"):
        raise StrictYamlError(f"Line {line_no}: unterminated single-quoted string")
    inner = s[1:-1]
    # Validate single quotes inside are doubled ''
    out: list[str] = []
    i = 0
    n = len(inner)
    while i < n:
        if inner[i] == "'":
            if i + 1 < n and inner[i + 1] == "'":
                out.append("'")
                i += 2
            else:
                raise StrictYamlError(f"Line {line_no}: unescaped single quote inside single-quoted string")
        else:
            out.append(inner[i])
            i += 1
    return "".join(out)


def _split_flow_items(inner: str, line_no: int) -> list[str]:
    items: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    escaped = False
    for ch in inner:
        if in_double:
            buf.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
                buf.append(ch)
            elif ch == "'":
                in_single = True
                buf.append(ch)
            elif ch == ",":
                items.append("".join(buf).strip())
                buf = []
            elif ch in ("[", "]", "{", "}"):
                raise StrictYamlError(f"Line {line_no}: nested flow syntax is forbidden")
            else:
                buf.append(ch)
    if in_single or in_double:
        raise StrictYamlError(f"Line {line_no}: unterminated quote in flow sequence")
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def _parse_scalar(raw_val: str, line_no: int, *, strict_no_flow: bool) -> Any:
    val = _strip_unquoted_comment(raw_val).strip()
    if not val:
        return ""

    if val.startswith('"'):
        return _parse_double_quoted(val, line_no)
    if val.startswith("'"):
        return _parse_single_quoted(val, line_no)

    # Flow syntax checks (only leading '{'/'[' start YAML flow collections;
    # plain scalars such as `Stage 1 [Semiotic]` ending in ']'/'}' are valid YAML)
    if val.startswith("{"):
        raise StrictYamlError(
            f"Line {line_no}: YAML flow mapping syntax '{{...}}' is forbidden"
        )
    if val.startswith("["):
        if strict_no_flow:
            raise StrictYamlError(
                f"Line {line_no}: YAML flow sequence syntax '[...]' is forbidden (strict_no_flow=True)"
            )
        if not val.endswith("]"):
            raise StrictYamlError(f"Line {line_no}: malformed flow sequence {val!r}")
        inner = val[1:-1].strip()
        if not inner:
            return []
        parts = _split_flow_items(inner, line_no)
        return [_parse_scalar(p, line_no, strict_no_flow=True) for p in parts]

    if val[0] in ("@", "`", "&", "*", "!"):
        raise StrictYamlError(f"Line {line_no}: unsupported leading YAML indicator in {val!r}")

    # Plain scalar colon-space / colon-newline guard (breaks strictyaml & PyYAML!)
    if ": " in val or ":\t" in val or ":\n" in val or val.endswith(":"):
        raise StrictYamlError(
            f"Line {line_no}: unquoted ': ' (or trailing ':' before newline) inside plain scalar value {val!r} — must be quoted"
        )

    if val in ("true", "True", "TRUE"):
        return True
    if val in ("false", "False", "FALSE"):
        return False
    if val in ("null", "Null", "NULL", "~"):
        return None
    if INT_RE.fullmatch(val):
        return int(val)
    if FLOAT_RE.fullmatch(val):
        return float(val)
    return val


def _consume_block_scalar(
    lines: list[str], start_idx: int, parent_indent: int, indicator: str
) -> tuple[str, int]:
    style = indicator[0]  # '|' or '>'
    chomp = indicator[1:]  # '', '-', '+'
    if chomp not in ("", "-", "+"):
        raise StrictYamlError(f"Line {start_idx}: unsupported block scalar header {indicator!r}")

    collected: list[str] = []
    block_indent: int | None = None
    idx = start_idx
    n = len(lines)

    while idx < n:
        raw_line = lines[idx]
        if "\t" in raw_line[: len(raw_line) - len(raw_line.lstrip(" \t"))]:
            raise StrictYamlError(f"Line {idx + 1}: tab indentation is forbidden in YAML")
        if not raw_line.strip():
            collected.append("")
            idx += 1
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if indent <= parent_indent:
            break
        if block_indent is None:
            block_indent = indent
        if indent < block_indent:
            raise StrictYamlError(f"Line {idx + 1}: inconsistent indentation inside block scalar")
        collected.append(raw_line[block_indent:])
        idx += 1

    # Strip trailing blank lines before applying chomping
    trailing_blanks = 0
    while collected and collected[-1] == "":
        collected.pop()
        trailing_blanks += 1

    if style == "|":
        body = "\n".join(collected)
    else:
        # Folded '>'
        folded_parts: list[str] = []
        i = 0
        while i < len(collected):
            line = collected[i]
            if line == "":
                folded_parts.append("\n")
                i += 1
            else:
                if folded_parts and not folded_parts[-1].endswith("\n"):
                    folded_parts.append(" ")
                folded_parts.append(line)
                i += 1
        body = "".join(folded_parts)

    if chomp == "-":
        return body, idx
    if chomp == "+":
        return body + ("\n" * (trailing_blanks + (1 if collected else 0))), idx
    # Default clip chomp: single trailing newline if non-empty, wait: strip trailing \n for scalar comparisons?
    # Standard YAML clip adds a single trailing '\n' if non-empty.
    return (body + "\n") if body else "", idx


def _consume_multiline_plain_scalar(
    lines: list[str],
    start_idx: int,
    parent_indent: int,
    *,
    first_part: str | None = None,
    first_line_no: int | None = None,
    strict_no_flow: bool,
) -> tuple[Any, int]:
    """Parse a plain scalar that may continue onto subsequent indented lines."""
    parts: list[str] = []
    if first_part is not None:
        parts.append(first_part)
    line_no = first_line_no if first_line_no is not None else (start_idx + 1)
    idx = start_idx
    n = len(lines)
    pending_blanks = 0

    while idx < n:
        raw = lines[idx]
        if not raw.strip():
            _reject_unquoted_tabs(raw, idx + 1)
            pending_blanks += 1
            idx += 1
            continue
        lead = raw[: len(raw) - len(raw.lstrip(" \t"))]
        if "\t" in lead:
            raise StrictYamlError(f"Line {idx + 1}: tab indentation is forbidden in YAML")
        indent = len(lead)
        if indent <= parent_indent:
            break
        content = raw[indent:]
        if content.startswith("#"):
            break
        if content.startswith("- ") or content == "-":
            break
        _reject_unquoted_tabs(raw, idx + 1)
        cleaned = _strip_unquoted_comment(content).strip()
        had_comment = len(cleaned) < len(content.rstrip())
        if parts:
            if pending_blanks > 0:
                parts.append("\n" * pending_blanks)
            else:
                parts.append(" ")
        parts.append(cleaned)
        pending_blanks = 0
        idx += 1
        if had_comment:
            break

    folded = "".join(parts)
    return _parse_scalar(folded, line_no, strict_no_flow=strict_no_flow), idx


def _parse_block(
    lines: list[str],
    start_idx: int,
    expected_indent: int,
    *,
    parent_indent: int | None = None,
    strict_no_flow: bool,
) -> tuple[Any, int]:
    """Parse a block mapping, block sequence, or indented multiline plain scalar."""
    n = len(lines)
    idx = start_idx

    # Advance to first non-empty non-comment line
    while idx < n:
        raw = lines[idx]
        if not raw.strip() or raw.lstrip().startswith("#"):
            _reject_unquoted_tabs(raw, idx + 1)
            idx += 1
            continue
        break

    if idx >= n:
        return {}, idx

    first_raw = lines[idx]
    first_indent = len(first_raw) - len(first_raw.lstrip(" "))
    content = first_raw[first_indent:]
    if content.startswith("- ") or content.strip() == "-":
        return _parse_sequence(lines, idx, first_indent, strict_no_flow=strict_no_flow)
    if KEY_LINE_RE.match(content):
        return _parse_mapping(lines, idx, first_indent, strict_no_flow=strict_no_flow)
    p_indent = parent_indent if parent_indent is not None else max(-1, expected_indent - 1)
    return _consume_multiline_plain_scalar(
        lines,
        idx,
        p_indent,
        first_part=None,
        first_line_no=idx + 1,
        strict_no_flow=strict_no_flow,
    )


def _parse_sequence(
    lines: list[str],
    start_idx: int,
    seq_indent: int,
    *,
    strict_no_flow: bool,
) -> tuple[list[Any], int]:
    items: list[Any] = []
    idx = start_idx
    n = len(lines)

    while idx < n:
        raw = lines[idx]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            _reject_unquoted_tabs(raw, idx + 1)
            idx += 1
            continue
        lead = raw[: len(raw) - len(raw.lstrip(" \t"))]
        if "\t" in lead:
            raise StrictYamlError(f"Line {idx + 1}: tab indentation is forbidden in YAML")
        indent = len(lead)
        if indent < seq_indent:
            break
        if indent > seq_indent:
            raise StrictYamlError(f"Line {idx + 1}: unexpected extra indentation in sequence")

        _reject_unquoted_tabs(raw, idx + 1)
        content = raw[indent:]
        if not (content.startswith("- ") or content == "-"):
            break

        rest = content[1:].strip()
        if not rest or rest.startswith("#"):
            # Nested block under sequence item
            child_idx = idx + 1
            while child_idx < n and (
                not lines[child_idx].strip() or lines[child_idx].lstrip().startswith("#")
            ):
                _reject_unquoted_tabs(lines[child_idx], child_idx + 1)
                child_idx += 1
            if child_idx >= n:
                items.append(None)
                idx = child_idx
                break
            c_raw = lines[child_idx]
            c_lead = c_raw[: len(c_raw) - len(c_raw.lstrip(" \t"))]
            if "\t" in c_lead:
                raise StrictYamlError(f"Line {child_idx + 1}: tab indentation is forbidden in YAML")
            child_indent = len(c_lead)
            if child_indent <= seq_indent:
                items.append(None)
                idx = child_idx
            else:
                val, idx = _parse_block(
                    lines,
                    child_idx,
                    child_indent,
                    parent_indent=seq_indent,
                    strict_no_flow=strict_no_flow,
                )
                items.append(val)
        elif rest in ("|", "|-", "|+", ">", ">-", ">+"):
            val, idx = _consume_block_scalar(lines, idx + 1, seq_indent, rest)
            items.append(val)
        elif KEY_LINE_RE.match(rest):
            after_dash = content[1:]
            dash_ws = after_dash[: len(after_dash) - len(after_dash.lstrip(" \t"))]
            if "\t" in dash_ws:
                raise StrictYamlError(f"Line {idx + 1}: tab indentation is forbidden in YAML")
            item_map_indent = seq_indent + 1 + len(dash_ws)
            patched_lines = list(lines)
            patched_lines[idx] = (" " * item_map_indent) + rest
            val, idx = _parse_mapping(
                patched_lines, idx, item_map_indent, strict_no_flow=strict_no_flow
            )
            items.append(val)
        else:
            items.append(_parse_scalar(rest, idx + 1, strict_no_flow=strict_no_flow))
            idx += 1

    return items, idx


def _parse_mapping(
    lines: list[str],
    start_idx: int,
    map_indent: int,
    *,
    strict_no_flow: bool,
) -> tuple[dict[str, Any], int]:
    result: dict[str, Any] = {}
    idx = start_idx
    n = len(lines)

    while idx < n:
        raw = lines[idx]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            _reject_unquoted_tabs(raw, idx + 1)
            idx += 1
            continue
        lead = raw[: len(raw) - len(raw.lstrip(" \t"))]
        if "\t" in lead:
            raise StrictYamlError(f"Line {idx + 1}: tab indentation is forbidden in YAML")
        indent = len(lead)
        if indent < map_indent:
            break
        if indent > map_indent:
            raise StrictYamlError(
                f"Line {idx + 1}: unexpected indentation {indent} (expected {map_indent})"
            )

        _reject_unquoted_tabs(raw, idx + 1)
        content = raw[indent:]
        if content.startswith("- "):
            raise StrictYamlError(f"Line {idx + 1}: unexpected sequence item inside mapping")

        m = KEY_LINE_RE.match(content)
        if not m:
            raise StrictYamlError(f"Line {idx + 1}: expected 'key: value' mapping entry, got {content!r}")

        key = m.group(1)
        if key in result:
            raise StrictYamlError(f"Line {idx + 1}: duplicate YAML key {key!r}")

        rest_raw = m.group(2)
        rest_nocomment = _strip_unquoted_comment(rest_raw).strip()

        if rest_nocomment in ("|", "|-", "|+", ">", ">-", ">+"):
            val, idx = _consume_block_scalar(lines, idx + 1, map_indent, rest_nocomment)
            result[key] = val
        elif rest_nocomment == "":
            # Look ahead for nested mapping/sequence
            child_idx = idx + 1
            while child_idx < n and (
                not lines[child_idx].strip() or lines[child_idx].lstrip().startswith("#")
            ):
                _reject_unquoted_tabs(lines[child_idx], child_idx + 1)
                child_idx += 1
            if child_idx >= n:
                result[key] = ""
                idx = child_idx
            else:
                c_raw = lines[child_idx]
                c_lead = c_raw[: len(c_raw) - len(c_raw.lstrip(" \t"))]
                if "\t" in c_lead:
                    raise StrictYamlError(f"Line {child_idx + 1}: tab indentation is forbidden in YAML")
                c_indent = len(c_lead)
                if c_indent > map_indent:
                    val, idx = _parse_block(
                        lines,
                        child_idx,
                        c_indent,
                        parent_indent=map_indent,
                        strict_no_flow=strict_no_flow,
                    )
                    result[key] = val
                elif c_indent == map_indent and (
                    c_raw[c_indent:].startswith("- ") or c_raw[c_indent:].strip() == "-"
                ):
                    # YAML allows sequence items indented at same level as parent key!
                    val, idx = _parse_sequence(lines, child_idx, c_indent, strict_no_flow=strict_no_flow)
                    result[key] = val
                else:
                    result[key] = ""
                    idx = child_idx
        elif rest_nocomment[0] in ('"', "'", "[", "{"):
            result[key] = _parse_scalar(rest_raw, idx + 1, strict_no_flow=strict_no_flow)
            idx += 1
        else:
            had_inline_comment = len(rest_nocomment) < len(rest_raw.strip())
            if had_inline_comment:
                result[key] = _parse_scalar(rest_raw, idx + 1, strict_no_flow=strict_no_flow)
                idx += 1
            else:
                val, idx = _consume_multiline_plain_scalar(
                    lines,
                    idx + 1,
                    map_indent,
                    first_part=rest_nocomment,
                    first_line_no=idx + 1,
                    strict_no_flow=strict_no_flow,
                )
                result[key] = val

    return result, idx


def parse_yaml_mapping(text: str, *, strict_no_flow: bool = True) -> dict[str, Any]:
    """Strictly parse a YAML mapping document in pure Python."""
    if text.startswith("\ufeff"):
        raise StrictYamlError("YAML document must not start with UTF-8 BOM")
    lines = text.splitlines()
    # Find first non-empty non-comment line
    idx = 0
    while idx < len(lines):
        raw = lines[idx]
        if not raw.strip() or raw.lstrip().startswith("#"):
            _reject_unquoted_tabs(raw, idx + 1)
            idx += 1
            continue
        break
    if idx >= len(lines):
        raise StrictYamlError("YAML document is empty")

    lead = lines[idx][: len(lines[idx]) - len(lines[idx].lstrip(" \t"))]
    if "\t" in lead:
        raise StrictYamlError(f"Line {idx + 1}: tab indentation is forbidden in YAML")
    base_indent = len(lead)
    parsed, end_idx = _parse_mapping(lines, idx, base_indent, strict_no_flow=strict_no_flow)
    # Ensure no trailing garbage or unquoted tabs
    while end_idx < len(lines):
        _reject_unquoted_tabs(lines[end_idx], end_idx + 1)
        rem = lines[end_idx].strip()
        if rem and not rem.startswith("#"):
            raise StrictYamlError(f"Line {end_idx + 1}: unexpected trailing YAML content {rem!r}")
        end_idx += 1
    if not isinstance(parsed, dict):
        raise StrictYamlError("YAML root must be a mapping")
    return parsed


def extract_frontmatter(
    raw_bytes: bytes,
    *,
    reject_interior_triple_dash: bool = True,
) -> tuple[str, str]:
    """Extract (frontmatter_yaml, body_markdown) enforcing byte-0 `---` and no BOM."""
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        raise StrictYamlError("File must not start with UTF-8 BOM")
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StrictYamlError(f"File is not valid UTF-8: {exc}") from exc

    if not (text.startswith("---\n") or text.startswith("---\r\n")):
        raise StrictYamlError("File must start at byte 0 with '---\\n' YAML frontmatter delimiter")

    lines = text.splitlines()
    close_idx: int | None = None
    for i in range(1, len(lines)):
        if re.fullmatch(r"---\s*", lines[i]):
            close_idx = i
            break
    if close_idx is None:
        raise StrictYamlError("YAML frontmatter is missing closing '---' delimiter")

    fm_lines = lines[1:close_idx]
    fm_text = "\n".join(fm_lines)
    if reject_interior_triple_dash and "---" in fm_text:
        raise StrictYamlError(
            "YAML frontmatter contains interior '---' token which breaks skills-ref split('---', 2)"
        )
    body = "\n".join(lines[close_idx + 1 :])
    return fm_text, body


def _pyyaml_crosscheck_raw(
    docs: dict[str, str],
) -> tuple[bool, list[str], dict[str, Any], dict[str, Any]]:
    """Run a single batched /usr/bin/python3 UniqueKeySafeLoader cross-check returning normalized data and raw Python types."""
    script = (
        "import json, sys, datetime, yaml\n"
        "class UniqueKeySafeLoader(yaml.SafeLoader):\n"
        "    pass\n"
        "def _construct_unique_mapping(loader, node, deep=False):\n"
        "    mapping = {}\n"
        "    for key_node, value_node in node.value:\n"
        "        key = loader.construct_object(key_node, deep=deep)\n"
        "        if not isinstance(key, str):\n"
        "            raise yaml.constructor.ConstructorError(\n"
        "                'while constructing a mapping', node.start_mark,\n"
        "                f'non-string YAML key {key!r} ({type(key).__name__})', key_node.start_mark\n"
        "            )\n"
        "        if key in mapping:\n"
        "            raise yaml.constructor.ConstructorError(\n"
        "                'while constructing a mapping', node.start_mark,\n"
        "                f'duplicate YAML key {key!r}', key_node.start_mark\n"
        "            )\n"
        "        mapping[key] = loader.construct_object(value_node, deep=deep)\n"
        "    return mapping\n"
        "UniqueKeySafeLoader.add_constructor(\n"
        "    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping\n"
        ")\n"
        "def norm(v):\n"
        "    if isinstance(v, (datetime.date, datetime.datetime)):\n"
        "        return v.isoformat()\n"
        "    if isinstance(v, dict):\n"
        "        return {str(k): norm(val) for k, val in v.items()}\n"
        "    if isinstance(v, list):\n"
        "        return [norm(x) for x in v]\n"
        "    return v\n"
        "def type_tree(v):\n"
        "    if isinstance(v, dict):\n"
        "        return {str(k): type_tree(val) for k, val in v.items()}\n"
        "    if isinstance(v, list):\n"
        "        return [type_tree(x) for x in v]\n"
        "    return type(v).__name__\n"
        "payload = json.loads(sys.stdin.read())\n"
        "out = {}\n"
        "types = {}\n"
        "errs = {}\n"
        "for label, text in payload.items():\n"
        "    try:\n"
        "        loaded = yaml.load(text, Loader=UniqueKeySafeLoader)\n"
        "        out[label] = norm(loaded)\n"
        "        types[label] = type_tree(loaded)\n"
        "    except Exception as e:\n"
        "        errs[label] = str(e)\n"
        "print(json.dumps({'parsed': out, 'types': types, 'errors': errs}, ensure_ascii=False))\n"
    )
    proc = subprocess.run(
        ["/usr/bin/python3", "-c", script],
        input=json.dumps(docs, ensure_ascii=False),
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        return False, [f"/usr/bin/python3 PyYAML subprocess failed: {proc.stderr.strip()}"], {}, {}
    resp = json.loads(proc.stdout)
    errors = [f"PyYAML failed on {lbl}: {msg}" for lbl, msg in resp.get("errors", {}).items()]
    return len(errors) == 0, errors, resp.get("parsed", {}), resp.get("types", {})


def pyyaml_crosscheck(docs: dict[str, str]) -> tuple[bool, list[str], dict[str, Any]]:
    """Run a single batched /usr/bin/python3 PyYAML UniqueKeySafeLoader cross-check."""
    ok, errors, parsed, _types = _pyyaml_crosscheck_raw(docs)
    return ok, errors, parsed


def _first_yaml_indent(lines: list[str]) -> int:
    """Return leading-space indentation of the first non-empty non-comment line."""
    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        return len(raw) - len(raw.lstrip(" "))
    return 0


def _next_indented_line_is_quoted(lines: list[str], line_idx: int, parent_indent: int) -> bool:
    """Return True if the next non-empty non-comment line at indent > parent_indent starts with a quote."""
    j = line_idx + 1
    while j < len(lines):
        nxt = lines[j]
        if not nxt.strip() or nxt.lstrip().startswith("#"):
            j += 1
            continue
        nxt_indent = len(nxt) - len(nxt.lstrip(" "))
        if nxt_indent <= parent_indent:
            return False
        nxt_content = nxt[nxt_indent:]
        return nxt_content.startswith('"') or nxt_content.startswith("'")
    return False


def _check_top_level_raw_yaml11_scalars(
    fm_raw: str, fm: dict[str, Any], keys: tuple[str, ...]
) -> list[str]:
    """Reject unquoted YAML 1.1 non-string scalars on top-level SKILL.md string fields (e.g. license: no)."""
    errs: list[str] = []
    target_set = set(keys)
    lines = fm_raw.splitlines()
    base_indent = _first_yaml_indent(lines)
    for idx, raw in enumerate(lines):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent != base_indent:
            continue
        m = KEY_LINE_RE.match(raw[indent:])
        if not m:
            continue
        k = m.group(1)
        if k not in target_set:
            continue
        val_raw = _strip_unquoted_comment(m.group(2)).strip()
        if val_raw:
            if val_raw[0] in ('"', "'", "|", ">"):
                continue
        else:
            if _next_indented_line_is_quoted(lines, idx, base_indent):
                continue
        parsed_val = fm.get(k)
        if isinstance(parsed_val, str) and parsed_val.strip():
            if YAML11_NON_STR_SCALAR_RE.fullmatch(parsed_val.strip()):
                errs.append(
                    f"SKILL.md '{k}' uses unquoted YAML 1.1 non-string scalar {parsed_val.strip()!r} "
                    f"(must be quoted as a string)"
                )
    return errs


def _check_metadata_raw_yaml11_scalars(fm_raw: str, fm: dict[str, Any]) -> list[str]:
    """Reject empty/null or unquoted YAML 1.1 non-string scalars under SKILL.md `metadata:`."""
    errs: list[str] = []
    meta = fm.get("metadata")
    if not isinstance(meta, dict):
        return errs
    lines = fm_raw.splitlines()
    base_indent = _first_yaml_indent(lines)
    in_meta = False
    meta_child_indent: int | None = None
    for idx, raw in enumerate(lines):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if not in_meta:
            if indent == base_indent and re.match(r"^metadata *:(?: *(?:#.*)?)?$", raw[indent:]):
                in_meta = True
            continue
        if indent <= base_indent:
            break
        if meta_child_indent is None:
            meta_child_indent = indent
        elif indent > meta_child_indent:
            # Inside a block scalar body or next-line scalar continuation under metadata
            continue
        content = raw[indent:]
        m = KEY_LINE_RE.match(content)
        if not m:
            continue
        mk = m.group(1)
        val_raw = _strip_unquoted_comment(m.group(2)).strip()
        if val_raw:
            if val_raw[0] in ('"', "'", "|", ">"):
                continue
        else:
            if _next_indented_line_is_quoted(lines, idx, meta_child_indent):
                continue
        parsed_val = meta.get(mk)
        if val_raw == "" and parsed_val == "":
            errs.append(
                f"SKILL.md 'metadata.{mk}' has empty/null value "
                f"(must be a quoted non-null string for map<string, string>)"
            )
            continue
        if isinstance(parsed_val, str) and parsed_val.strip():
            if YAML11_NON_STR_SCALAR_RE.fullmatch(parsed_val.strip()):
                errs.append(
                    f"SKILL.md 'metadata.{mk}' uses unquoted YAML 1.1 non-string scalar {parsed_val.strip()!r} "
                    f"(must be quoted as a string for map<string, string>)"
                )
    return errs


def validate_skill_md(
    raw_bytes: bytes,
    folder_name: str = "dialectica",
    *,
    run_pyyaml: bool = False,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate SKILL.md against skills-ref strictyaml + Codex quick_validate.py + Contract #2."""
    errors: list[str] = []
    parsed: dict[str, Any] = {"frontmatter": {}, "body": "", "line_count": 0}

    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        errors.append("SKILL.md must not contain UTF-8 BOM")
        return False, errors, parsed

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        errors.append(f"SKILL.md is not valid UTF-8: {exc}")
        return False, errors, parsed

    newline_count = raw_bytes.count(b"\n")
    split_count = len(text.splitlines())
    effective_lines = max(newline_count, split_count)
    parsed["line_count"] = effective_lines
    if effective_lines >= 150:
        errors.append(
            f"SKILL.md exceeds <150 line budget: newline_count={newline_count}, "
            f"splitlines={split_count} (must be <= 149)"
        )

    try:
        fm_raw, body = extract_frontmatter(raw_bytes)
    except StrictYamlError as exc:
        errors.append(str(exc))
        return False, errors, parsed

    parsed["body"] = body
    parsed["frontmatter_raw"] = fm_raw

    try:
        fm = parse_yaml_mapping(fm_raw, strict_no_flow=True)
    except StrictYamlError as exc:
        errors.append(f"Frontmatter strict YAML error: {exc}")
        return False, errors, parsed

    parsed["frontmatter"] = fm

    # Allowed top-level keys whitelist (Codex quick_validate.py + Contract #2)
    extra_keys = sorted(set(fm.keys()) - ALLOWED_SKILL_KEYS)
    if extra_keys:
        errors.append(
            f"SKILL.md frontmatter contains forbidden/unexpected keys: {extra_keys} "
            f"(allowed ONLY {sorted(ALLOWED_SKILL_KEYS)})"
        )

    # name validation
    name = fm.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("SKILL.md frontmatter requires non-empty string 'name'")
    else:
        if len(name) > 64:
            errors.append(f"SKILL.md 'name' exceeds 64 chars: len={len(name)}")
        if not SKILL_NAME_RE.fullmatch(name):
            errors.append(f"SKILL.md 'name' must match ^[a-z0-9-]+$, got {name!r}")
        if name.startswith("-") or name.endswith("-") or "--" in name:
            errors.append(
                f"SKILL.md 'name' must not start/end with '-' or contain '--', got {name!r}"
            )
        if name != folder_name:
            errors.append(
                f"SKILL.md 'name' ({name!r}) must match parent folder name ({folder_name!r})"
            )

    # description validation
    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append("SKILL.md frontmatter requires non-empty string 'description'")
    else:
        desc_clean = desc.strip()
        if len(desc_clean) > 1024:
            errors.append(f"SKILL.md 'description' exceeds 1024 chars: len={len(desc_clean)}")
        if "<" in desc_clean or ">" in desc_clean:
            errors.append("SKILL.md 'description' must not contain '<' or '>' (Codex quick_validate)")
        if desc_clean.upper().startswith("[TODO:"):
            errors.append("SKILL.md 'description' must not start with '[TODO:'")

    # Optional license
    if "license" in fm:
        lic = fm["license"]
        if not isinstance(lic, str) or not lic.strip():
            errors.append("SKILL.md 'license' must be a non-empty string when provided")

    # Reject unquoted YAML 1.1 non-string scalars on top-level string fields (pure-Python parity with PyYAML)
    errors.extend(_check_top_level_raw_yaml11_scalars(fm_raw, fm, ("name", "description", "license")))

    # Optional metadata: flat block-style map<string, string>
    if "metadata" in fm:
        meta = fm["metadata"]
        if not isinstance(meta, dict):
            errors.append(
                f"SKILL.md 'metadata' must be a flat block-style mapping, got {type(meta).__name__}"
            )
        else:
            for mk, mv in meta.items():
                if not isinstance(mv, str):
                    errors.append(
                        f"SKILL.md 'metadata.{mk}' must be a string (map<string, string>), "
                        f"got {type(mv).__name__}: {mv!r}"
                    )
            errors.extend(_check_metadata_raw_yaml11_scalars(fm_raw, fm))

    # Non-fenced [TODO:...] check in body
    body_no_fences = strip_fenced_blocks(body)
    todos = NON_FENCED_TODO_RE.findall(body_no_fences)
    if todos:
        errors.append(f"SKILL.md body contains unfinished non-fenced TODO markers: {todos}")

    if run_pyyaml and not errors:
        ok_py, errs_py, py_parsed, py_types = _pyyaml_crosscheck_raw({"SKILL.md": fm_raw})
        if not ok_py:
            errors.extend(errs_py)
        elif not isinstance(py_parsed.get("SKILL.md"), dict):
            errors.append("PyYAML cross-check did not parse SKILL.md frontmatter as a mapping")
        else:
            skill_types = py_types.get("SKILL.md") or {}
            if isinstance(skill_types, dict):
                for top_k in ("name", "description", "license"):
                    if top_k in skill_types and skill_types[top_k] != "str":
                        errors.append(
                            f"PyYAML parsed SKILL.md '{top_k}' as non-str ({skill_types[top_k]}) — must be quoted string"
                        )
                meta_types = skill_types.get("metadata")
                if isinstance(meta_types, dict):
                    for mk, tname in meta_types.items():
                        if tname != "str":
                            errors.append(
                                f"PyYAML parsed SKILL.md 'metadata.{mk}' as non-str ({tname}) — must be quoted string"
                            )

    return len(errors) == 0, errors, parsed


def validate_openai_yaml(
    raw: bytes | str,
    expected_name: str = "dialectica",
    *,
    require_bilingual: bool = True,
    skill_root: Path | None = None,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate agents/openai.yaml against Codex interface.rs/render.rs + Contract #2."""
    errors: list[str] = []
    parsed: dict[str, Any] = {}

    if isinstance(raw, bytes):
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append("agents/openai.yaml must not start with UTF-8 BOM")
            return False, errors, parsed
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"agents/openai.yaml is not valid UTF-8: {exc}")
            return False, errors, parsed
    else:
        if raw.startswith("\ufeff"):
            errors.append("agents/openai.yaml must not start with UTF-8 BOM")
            return False, errors, parsed
        text = raw

    try:
        data = parse_yaml_mapping(text, strict_no_flow=False)
    except StrictYamlError as exc:
        errors.append(f"agents/openai.yaml strict YAML error: {exc}")
        return False, errors, parsed

    parsed = data

    # Forbidden top-level dependencies & exact top-level key whitelist per Contract #2
    if "dependencies" in data:
        errors.append("agents/openai.yaml must omit top-level 'dependencies' per Contract #2")
    extra_top = sorted(set(data.keys()) - ALLOWED_OPENAI_TOP_KEYS - {"dependencies"})
    if extra_top:
        errors.append(
            f"agents/openai.yaml contains unexpected top-level keys: {extra_top} "
            f"(allowed ONLY {sorted(ALLOWED_OPENAI_TOP_KEYS)})"
        )

    interface = data.get("interface")
    if not isinstance(interface, dict):
        errors.append("agents/openai.yaml must define 'interface' mapping")
    else:
        display_name = interface.get("display_name")
        if not isinstance(display_name, str) or display_name != "Dialectica":
            errors.append(
                f"interface.display_name must be 'Dialectica', got {display_name!r}"
            )
        elif len(display_name) > 64:
            errors.append(f"interface.display_name exceeds 64 chars: len={len(display_name)}")

        short_desc = interface.get("short_description")
        if not isinstance(short_desc, str) or not short_desc.strip():
            errors.append("interface.short_description must be a non-empty string")
        else:
            sd = short_desc.strip()
            if not (70 <= len(sd) <= 180):
                errors.append(
                    f"interface.short_description length must be 70..180 chars for Codex DiscoveryV2 "
                    f"recall, got {len(sd)} chars"
                )
            if require_bilingual:
                if not CJK_RE.search(sd) or not EN_WORD_RE.search(sd):
                    errors.append(
                        "interface.short_description must contain BOTH Chinese and English trigger terms"
                    )

        brand = interface.get("brand_color")
        if not isinstance(brand, str) or not HEX_COLOR_RE.fullmatch(brand):
            errors.append(
                f"interface.brand_color must be a 7-char #RRGGBB hex string, got {brand!r}"
            )
        elif brand.upper() != "#B5432A":
            errors.append(f"interface.brand_color must be '#B5432A', got {brand!r}")

        prompt = interface.get("default_prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            errors.append("interface.default_prompt must be a non-empty string")
        else:
            if len(prompt.strip()) > 1024:
                errors.append(f"interface.default_prompt exceeds 1024 chars: len={len(prompt.strip())}")
            if f"${expected_name}" not in prompt:
                errors.append(
                    f"interface.default_prompt must explicitly contain '${expected_name}'"
                )

        # Contract #2 forbids icon_small / icon_large and any unknown interface keys
        for icon_key in ("icon_small", "icon_large"):
            if icon_key in interface:
                errors.append(
                    f"agents/openai.yaml must omit interface.{icon_key} per Contract #2"
                )
        extra_iface = sorted(
            set(interface.keys()) - ALLOWED_OPENAI_INTERFACE_KEYS - {"icon_small", "icon_large"}
        )
        if extra_iface:
            errors.append(
                f"agents/openai.yaml 'interface' contains unexpected keys: {extra_iface} "
                f"(allowed ONLY {sorted(ALLOWED_OPENAI_INTERFACE_KEYS)})"
            )

    policy = data.get("policy")
    if not isinstance(policy, dict):
        errors.append("agents/openai.yaml must define 'policy' mapping")
    else:
        allow_imp = policy.get("allow_implicit_invocation")
        if type(allow_imp) is not bool or allow_imp is not True:
            errors.append(
                f"policy.allow_implicit_invocation must be strict boolean true, "
                f"got {type(allow_imp).__name__}: {allow_imp!r}"
            )
        extra_pol = sorted(set(policy.keys()) - ALLOWED_OPENAI_POLICY_KEYS)
        if extra_pol:
            errors.append(
                f"agents/openai.yaml 'policy' contains unexpected keys: {extra_pol} "
                f"(allowed ONLY {sorted(ALLOWED_OPENAI_POLICY_KEYS)})"
            )

    return len(errors) == 0, errors, parsed


def _extract_instrument_metadata(text: str) -> tuple[str | None, str]:
    """Extract metadata YAML from either leading frontmatter OR first fenced ```yaml block."""
    if text.startswith("---\n") or text.startswith("---\r\n"):
        lines = text.splitlines()
        for i in range(1, len(lines)):
            if re.fullmatch(r"---\s*", lines[i]):
                return "\n".join(lines[1:i]), "\n".join(lines[i + 1 :])
    # Fallback: first fenced yaml block near start of file (stripping optional --- / ...)
    m = re.search(r"```ya?ml\s*\n(.*?)\n```", text, flags=re.DOTALL | re.IGNORECASE)
    if m:
        block_lines = m.group(1).splitlines()
        while block_lines and not block_lines[0].strip():
            block_lines.pop(0)
        while block_lines and not block_lines[-1].strip():
            block_lines.pop()
        if block_lines and re.fullmatch(r"---\s*", block_lines[0]):
            block_lines = block_lines[1:]
        if block_lines and re.fullmatch(r"(?:---|\.\.\.)\s*", block_lines[-1]):
            block_lines = block_lines[:-1]
        return "\n".join(block_lines).strip(), text
    return None, text


def extract_h2_sections(text: str) -> list[tuple[str, str]]:
    """Extract ordered (heading_line, section_body) for all level-2 headings outside code fences."""
    sections: list[tuple[str, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    current_heading: str | None = None
    buf: list[str] = []

    for line in text.splitlines():
        if not in_fence:
            opened = _parse_cm_fence_open(line)
            if opened is not None:
                in_fence = True
                fence_char, fence_len = opened
                if current_heading is not None:
                    buf.append(line)
                continue
            if line.startswith("## ") and not line.startswith("### "):
                if current_heading is not None:
                    sections.append((current_heading, "\n".join(buf).strip()))
                current_heading = line.strip()
                buf = []
                continue
            if current_heading is not None:
                buf.append(line)
        else:
            if _is_cm_fence_close(line, fence_char, fence_len):
                in_fence = False
                fence_char = ""
                fence_len = 0
            if current_heading is not None:
                buf.append(line)

    if current_heading is not None:
        sections.append((current_heading, "\n".join(buf).strip()))
    return sections


def validate_instrument_card(
    raw: bytes | str,
    spec: InstrumentSpec,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate an instrument card 01..06 against PROJECT.md Contract #3."""
    errors: list[str] = []
    parsed: dict[str, Any] = {"meta": {}, "sections": {}, "meta_raw": ""}

    if isinstance(raw, bytes):
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{spec.filename} must not start with UTF-8 BOM")
            return False, errors, parsed
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{spec.filename} is not valid UTF-8: {exc}")
            return False, errors, parsed
    else:
        if raw.startswith("\ufeff"):
            errors.append(f"{spec.filename} must not start with UTF-8 BOM")
            return False, errors, parsed
        text = raw

    meta_raw, body_for_sections = _extract_instrument_metadata(text)
    if meta_raw is None:
        errors.append(
            f"{spec.filename} must start with YAML frontmatter or a fenced ```yaml metadata block"
        )
        return False, errors, parsed

    parsed["meta_raw"] = meta_raw
    try:
        meta = parse_yaml_mapping(meta_raw, strict_no_flow=False)
    except StrictYamlError as exc:
        errors.append(f"{spec.filename} metadata YAML error: {exc}")
        return False, errors, parsed

    parsed["meta"] = meta

    required_keys = (
        "instrument_id",
        "slug",
        "stage_label",
        "lens_id",
        "lens_color_hex",
        "canvas_color",
        "primary_operation",
        "load_condition",
    )
    for rk in required_keys:
        if rk not in meta or meta[rk] is None or str(meta[rk]).strip() == "":
            errors.append(f"{spec.filename} metadata missing required non-empty key {rk!r}")

    if "instrument_id" in meta and str(meta["instrument_id"]).strip() != spec.instrument_id:
        errors.append(
            f"{spec.filename} instrument_id must be {spec.instrument_id!r}, got {meta['instrument_id']!r}"
        )

    if "slug" in meta and spec.core_slug not in str(meta["slug"]):
        errors.append(
            f"{spec.filename} slug must contain {spec.core_slug!r}, got {meta['slug']!r}"
        )

    if "lens_id" in meta:
        lid = meta["lens_id"]
        if str(lid).strip().lower() != str(spec.lens_id).lower():
            errors.append(
                f"{spec.filename} lens_id must be {spec.lens_id!r}, got {lid!r}"
            )

    if "canvas_color" in meta:
        cc = meta["canvas_color"]
        if type(cc) is not str or cc != spec.canvas_color:
            errors.append(
                f"{spec.filename} canvas_color must be strict string {spec.canvas_color!r} "
                f"(NEVER int), got {type(cc).__name__}: {cc!r}"
            )

    if "lens_color_hex" in meta:
        lhex = str(meta["lens_color_hex"]).strip()
        found_hexes = [h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", lhex)]
        allowed_upper = {h.upper() for h in spec.allowed_hexes}
        if spec.instrument_id != "I06":
            if lhex.upper() != spec.lens_color_hex.upper():
                errors.append(
                    f"{spec.filename} lens_color_hex must be {spec.lens_color_hex!r}, got {lhex!r}"
                )
        else:
            if not found_hexes or not set(found_hexes).issubset(allowed_upper):
                errors.append(
                    f"{spec.filename} lens_color_hex must contain valid Monk/M6 hex(es) "
                    f"from {sorted(allowed_upper)}, got {lhex!r}"
                )

    # Exact 8 ## headings in exact order
    h2_list = extract_h2_sections(body_for_sections)
    h2_titles = [t for t, _ in h2_list]
    h2_map = {t: b for t, b in h2_list}

    last_pos = -1
    for idx, expected_h in enumerate(EXACT_INSTRUMENT_HEADINGS, start=1):
        if expected_h not in h2_titles:
            errors.append(f"{spec.filename} missing exact required heading: {expected_h!r}")
        else:
            pos = h2_titles.index(expected_h)
            if pos < last_pos:
                errors.append(
                    f"{spec.filename} heading out of order: {expected_h!r} appeared before previous section"
                )
            last_pos = pos
            body_sec = h2_map[expected_h]
            parsed["sections"][idx] = body_sec
            if not body_sec.strip():
                errors.append(f"{spec.filename} section {idx} ({expected_h}) has empty body")

    # Section 6 checks: non-exhaustive disclaimer + link to sourcing-protocol.md
    sec6 = parsed["sections"].get(6, "")
    if sec6:
        if not re.search(
            r"非穷尽|非封闭|不穷尽|开放|无上限|non-exhaustive|not\s+(?:a\s+)?closed|open\s+resource",
            sec6,
            flags=re.IGNORECASE,
        ):
            errors.append(
                f"{spec.filename} Section 6 missing explicit non-exhaustive resource disclaimer"
            )
        if not re.search(r"(?:references/|\.\./)sourcing-protocol\.md", sec6):
            errors.append(
                f"{spec.filename} Section 6 missing link to references/sourcing-protocol.md or ../sourcing-protocol.md"
            )

    # Zero non-fenced [TODO:...]
    todos = NON_FENCED_TODO_RE.findall(strip_fenced_blocks(text))
    if todos:
        errors.append(f"{spec.filename} contains non-fenced TODO markers: {todos}")

    return len(errors) == 0, errors, parsed


def validate_wiki_frontmatter(
    raw: bytes | str,
    *,
    allow_placeholders: bool = False,
    require_dialectica_tag: bool = False,
    check_date_order: bool = False,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate Karpathy LLM Wiki YAML frontmatter (Contract #4)."""
    errors: list[str] = []
    parsed: dict[str, Any] = {}

    if isinstance(raw, bytes):
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append("Wiki Markdown must not start with UTF-8 BOM")
            return False, errors, parsed
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"Wiki Markdown is not valid UTF-8: {exc}")
            return False, errors, parsed
    else:
        if raw.startswith("\ufeff"):
            errors.append("Wiki Markdown must not start with UTF-8 BOM")
            return False, errors, parsed
        text = raw

    if text.startswith("---\n") or text.startswith("---\r\n"):
        try:
            fm_raw, _ = extract_frontmatter(
                text.encode("utf-8"), reject_interior_triple_dash=False
            )
        except StrictYamlError as exc:
            errors.append(f"Wiki frontmatter framing error: {exc}")
            return False, errors, parsed
    else:
        fm_raw = text

    try:
        fm = parse_yaml_mapping(fm_raw, strict_no_flow=False)
    except StrictYamlError as exc:
        errors.append(f"Wiki frontmatter strict YAML error: {exc}")
        return False, errors, parsed

    parsed = fm

    # Forbidden verdict/scoreboard keys (case-insensitive)
    for k in sorted(fm.keys()):
        if k.lower() in FORBIDDEN_WIKI_KEYS:
            errors.append(f"Wiki frontmatter contains forbidden verdict/scoreboard key: {k!r}")

    required_keys = (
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
    )
    for rk in required_keys:
        if rk not in fm:
            errors.append(f"Wiki frontmatter missing required key {rk!r}")

    title = fm.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append("Wiki frontmatter 'title' must be a non-empty string")

    slug = fm.get("slug")
    if not isinstance(slug, str) or not slug.strip():
        errors.append("Wiki frontmatter 'slug' must be a non-empty string")
    elif not allow_placeholders and not KEBAB_SLUG_RE.fullmatch(slug):
        errors.append(f"Wiki frontmatter 'slug' must be kebab-case ^[a-z0-9-]+$, got {slug!r}")

    wtype = fm.get("type")
    if not isinstance(wtype, str) or wtype not in UNIFIED_WIKI_TYPES:
        errors.append(
            f"Wiki frontmatter 'type' must be one of {sorted(UNIFIED_WIKI_TYPES)}, got {wtype!r}"
        )

    estatus = fm.get("epistemic_status")
    if not isinstance(estatus, str) or estatus not in UNIFIED_EPISTEMIC_STATUSES:
        errors.append(
            f"Wiki frontmatter 'epistemic_status' must be one of {sorted(UNIFIED_EPISTEMIC_STATUSES)} "
            f"(non-verdict only), got {estatus!r}"
        )

    domain = fm.get("domain")
    if not isinstance(domain, str) or not domain.strip():
        errors.append("Wiki frontmatter 'domain' must be a non-empty string")

    lenses = fm.get("lenses")
    if not isinstance(lenses, list):
        errors.append(f"Wiki frontmatter 'lenses' must be a list, got {type(lenses).__name__}")
    elif len(lenses) == 0:
        errors.append("Wiki frontmatter 'lenses' must be a non-empty list (>= 1 lens)")
    else:
        allowed_lenses = set(UNIFIED_LENS_TAGS)
        bad_lenses = [x for x in lenses if not isinstance(x, str) or x not in allowed_lenses]
        if bad_lenses:
            errors.append(
                f"Wiki frontmatter 'lenses' contains invalid values {bad_lenses} "
                f"(allowed {sorted(allowed_lenses)})"
            )
        if not bad_lenses and len(set(lenses)) != len(lenses):
            errors.append(f"Wiki frontmatter 'lenses' contains duplicate entries: {lenses}")

    sources = fm.get("sources")
    if not isinstance(sources, list):
        errors.append(f"Wiki frontmatter 'sources' must be a list, got {type(sources).__name__}")
    else:
        for s_idx, src_item in enumerate(sources):
            if type(src_item) is not str or not src_item.strip():
                errors.append(
                    f"Wiki frontmatter 'sources[{s_idx}]' must be a non-empty string, "
                    f"got {type(src_item).__name__}: {src_item!r}"
                )

    parsed_dates: dict[str, datetime.date] = {}
    for dk in ("created", "updated"):
        dv = fm.get(dk)
        dstr = str(dv).strip() if dv is not None else ""
        if allow_placeholders and dstr == "YYYY-MM-DD":
            continue
        if not ISO_DATE_RE.fullmatch(dstr):
            errors.append(f"Wiki frontmatter '{dk}' must match YYYY-MM-DD, got {dv!r}")
        else:
            try:
                parsed_dates[dk] = datetime.date.fromisoformat(dstr)
            except ValueError:
                errors.append(
                    f"Wiki frontmatter '{dk}' is not a valid calendar date: {dstr!r}"
                )

    if check_date_order and "created" in parsed_dates and "updated" in parsed_dates:
        if parsed_dates["updated"] < parsed_dates["created"]:
            errors.append(
                f"Wiki frontmatter 'updated' ({parsed_dates['updated'].isoformat()}) "
                f"must not precede 'created' ({parsed_dates['created'].isoformat()})"
            )

    tags = fm.get("tags")
    if not isinstance(tags, list) or len(tags) == 0:
        errors.append("Wiki frontmatter 'tags' must be a non-empty list")
    else:
        seen_tags: set[str] = set()
        for t in tags:
            if type(t) is not str:
                errors.append(
                    f"Wiki frontmatter 'tags' must contain strings only, got {type(t).__name__}: {t!r}"
                )
                continue
            ts = t.strip()
            if not ts:
                errors.append("Wiki frontmatter 'tags' contains empty tag")
            elif ts.startswith("#"):
                errors.append(f"Wiki frontmatter 'tags' must not include leading '#': {ts!r}")
            elif re.search(r"\s", ts):
                errors.append(f"Wiki frontmatter 'tags' must not contain whitespace: {ts!r}")
            elif re.fullmatch(r"\d+", ts):
                errors.append(f"Obsidian forbids all-numeric tag {ts!r} in YAML 'tags'")
            elif ts in seen_tags:
                errors.append(f"Wiki frontmatter 'tags' contains duplicate tag {ts!r}")
            seen_tags.add(ts)
        if require_dialectica_tag and "dialectica" not in seen_tags:
            errors.append("Exported Wiki frontmatter 'tags' must include 'dialectica'")

    return len(errors) == 0, errors, parsed


def extract_wiki_frontmatter_template(wiki_schema_text: str) -> str | None:
    """Extract the fenced YAML/Markdown frontmatter template block from references/wiki-schema.md."""
    for m in re.finditer(r"```ya?ml\s*\n(.*?)\n```", wiki_schema_text, flags=re.DOTALL | re.IGNORECASE):
        block = m.group(1)
        if "epistemic_status" in block and "lenses:" in block:
            lines = block.splitlines()
            while lines and not lines[0].strip():
                lines.pop(0)
            while lines and not lines[-1].strip():
                lines.pop()
            if lines and re.fullmatch(r"---\s*", lines[0]):
                lines = lines[1:]
            if lines and re.fullmatch(r"(?:---|\.\.\.)\s*", lines[-1]):
                lines = lines[:-1]
            return "\n".join(lines).strip()

    for m in re.finditer(
        r"```(?:markdown|md)\s*\n(.*?)\n```", wiki_schema_text, flags=re.DOTALL | re.IGNORECASE
    ):
        lines = m.group(1).splitlines()
        start = 0
        while start < len(lines) and not lines[start].strip():
            start += 1
        if start < len(lines) and re.fullmatch(r"---\s*", lines[start]):
            for end in range(start + 1, len(lines)):
                if re.fullmatch(r"(?:---|\.\.\.)\s*", lines[end]):
                    candidate = "\n".join(lines[start + 1 : end]).strip()
                    if "epistemic_status" in candidate and "lenses:" in candidate:
                        return candidate
                    break
    return None
