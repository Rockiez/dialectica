#!/usr/bin/env python3
"""Unit test suite for Dialectica Milestone M3 (Features F13-F16).

Covers:
  - dialectica/references/sourcing-protocol.md (F13, F14)
  - dialectica/references/wiki-schema.md       (F15, F16)
  - dialectica/demo/sample-dialectica.canvas   (F16)

Run via:
  /opt/pyenv/shims/python3 -m unittest /home/antigravity/tests/unit/test_m3_protocols.py -v
"""

from __future__ import annotations

import datetime
import json
import re
import subprocess
import unittest
import urllib.parse
from pathlib import Path, PurePosixPath
from typing import Any


REPO_ROOT = Path("/home/antigravity")
DIALECTICA_ROOT = REPO_ROOT / "dialectica"
SOURCING_PATH = DIALECTICA_ROOT / "references" / "sourcing-protocol.md"
WIKI_SCHEMA_PATH = DIALECTICA_ROOT / "references" / "wiki-schema.md"
SAMPLE_CANVAS_PATH = DIALECTICA_ROOT / "demo" / "sample-dialectica.canvas"

HEX16_RE = re.compile(r"^[0-9a-f]{16}$")
CANVAS_COLOR_RE = re.compile(r"^(?:[1-6]|#[0-9A-Fa-f]{6})$")
KEBAB_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
OBSIDIAN_TAG_RE = re.compile(r"^[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*$")
CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")

SOURCE_ENTRY_ALLOWED_KEYS = {"author", "work", "year", "status", "note", "url"}
DEV_SCAFFOLDING_FILENAMES = (
    "PROJECT.md",
    "SCOPE.md",
    "ORIGINAL_REQUEST.md",
    "TEST_INFRA.md",
    "TEST_READY.md",
)

WIKI_REQUIRED_KEYS = {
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
WIKI_ALLOWED_TYPES = {"source", "concept", "mediation", "aporia", "reframing"}
WIKI_ALLOWED_STATUSES = {"situated", "contested", "provisional", "reframed"}
WIKI_ALLOWED_LENSES = {
    "L1-semiotic",
    "L2-mediation",
    "L3-immanent",
    "L4-second-order",
    "L5-reframe",
}
WIKI_BANNED_KEYS = {
    "score",
    "scores",
    "rating",
    "ratings",
    "winner",
    "loser",
    "verdict",
    "grade",
    "confidence",
    "correctness",
    "elo",
    "rank",
}

EPISTEMIC_STATUS_ENUMS = {
    "VERIFIED-QUOTE",
    "VERIFIED-PARAPHRASE",
    "MEMORY-CONCEPTUAL",
    "WORKING-ANALOGY",
}

CANVAS_NODE_COMMON_KEYS = {"id", "type", "x", "y", "width", "height", "color"}
CANVAS_NODE_ALLOWED_KEYS = {
    "text": CANVAS_NODE_COMMON_KEYS | {"text"},
    "file": CANVAS_NODE_COMMON_KEYS | {"file", "subpath"},
    "link": CANVAS_NODE_COMMON_KEYS | {"url"},
    "group": CANVAS_NODE_COMMON_KEYS | {"label", "background", "backgroundStyle"},
}
CANVAS_EDGE_ALLOWED_KEYS = {
    "id",
    "fromNode",
    "toNode",
    "fromSide",
    "fromEnd",
    "toSide",
    "toEnd",
    "color",
    "label",
}
CANVAS_SIDES = {"top", "right", "bottom", "left"}
CANVAS_ENDS = {"none", "arrow"}
CANVAS_BG_STYLES = {"cover", "ratio", "repeat"}

FROZEN_RELATIVE_LINKS_FROM_REFERENCES = {
    "../SKILL.md",
    "instruments/01-semiotic-unpack.md",
    "instruments/02-mediation-trace.md",
    "instruments/03-immanent-break.md",
    "instruments/04-second-order.md",
    "instruments/05-reframe-engine.md",
    "instruments/06-electric-monks.md",
    "sparring-protocol.md",
    "sourcing-protocol.md",
    "wiki-schema.md",
    "../templates/dialectical-lens.html",
    "../demo/dialectical-lens-demo.html",
    "../demo/sample-dialectica.canvas",
}


def is_strict_int(val: Any) -> bool:
    """Return True iff val is an int and NOT a bool."""
    return isinstance(val, int) and not isinstance(val, bool)


def parse_yaml_frontmatter_strict(raw_block: str) -> dict[str, Any]:
    """Parse a YAML frontmatter block strictly via /usr/bin/python3 PyYAML.

    Strips symmetrical leading/trailing `---` delimiters (rejecting unclosed
    delimiters or multi-document streams), rejects duplicate or non-string
    mapping keys and non-RFC8259 NaN/Inf floats, and serializes datetime.date
    objects cleanly via ISO 8601 strings.
    """
    if not isinstance(raw_block, str):
        raise ValueError(f"YAML frontmatter block must be str, got {type(raw_block).__name__}")
    text = raw_block.strip()
    if not text:
        raise ValueError("Empty YAML frontmatter block")

    lines = text.splitlines()
    if lines[0].strip() == "---":
        if len(lines) < 3 or lines[-1].strip() != "---":
            raise ValueError("Unclosed leading '---' frontmatter fence")
        interior_lines = lines[1:-1]
    else:
        if lines[-1].strip() == "---":
            raise ValueError("Dangling trailing '---' without opening fence")
        interior_lines = lines

    if any(line.strip() in {"---", "..."} for line in interior_lines):
        raise ValueError("Multi-document YAML marker inside frontmatter interior")

    interior = "\n".join(interior_lines)
    if not interior.strip():
        raise ValueError("Empty YAML content inside frontmatter fences")

    helper_code = (
        "import datetime, json, sys, yaml\n"
        "class UniqueKeyLoader(yaml.SafeLoader):\n"
        "    pass\n"
        "def _construct_mapping(loader, node, deep=False):\n"
        "    loader.flatten_mapping(node)\n"
        "    mapping = {}\n"
        "    for key_node, value_node in node.value:\n"
        "        key = loader.construct_object(key_node, deep=True)\n"
        "        if not isinstance(key, str):\n"
        "            raise ValueError(f'Non-string YAML mapping key: {key!r}')\n"
        "        if key in mapping:\n"
        "            raise ValueError(f'Duplicate YAML mapping key: {key!r}')\n"
        "        mapping[key] = loader.construct_object(value_node, deep=deep)\n"
        "    return mapping\n"
        "UniqueKeyLoader.add_constructor(\n"
        "    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping\n"
        ")\n"
        "def _default(o):\n"
        "    if isinstance(o, (datetime.date, datetime.datetime)):\n"
        "        return o.isoformat()\n"
        "    raise TypeError(f'Unsupported YAML type: {type(o).__name__}')\n"
        "data = yaml.load(sys.stdin.read(), Loader=UniqueKeyLoader)\n"
        "print(json.dumps(data, ensure_ascii=False, allow_nan=False, default=_default))\n"
    )
    proc = subprocess.run(
        ["/usr/bin/python3", "-c", helper_code],
        input=interior,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise ValueError(f"PyYAML parse failure: {proc.stderr.strip()}")

    parsed = json.loads(proc.stdout)
    if not isinstance(parsed, dict):
        raise ValueError(f"YAML frontmatter root must be mapping, got {type(parsed).__name__}")
    return parsed


def extract_top_frontmatter(md_text: str) -> str:
    """Extract leading YAML frontmatter block from a Markdown document."""
    if not md_text.startswith("---\n"):
        raise ValueError("Document does not start with '---\\n' at byte 0")
    match = re.match(r"^---\n(.*?\n)---(?:\n|$)", md_text, flags=re.DOTALL)
    if not match:
        raise ValueError("No closing '---' found for leading frontmatter")
    return f"---\n{match.group(1)}---"


_FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_FENCE_SENTINEL = "\x00__FENCE_LINE__\x00"


def _match_fence_open(line: str) -> tuple[str, int, str, str] | None:
    """Parse a CommonMark §4.5 code fence opener.

    Returns (fence_char, fence_len, fence_marker, fence_lang) or None.
    Per CommonMark §4.5, backtick fence info strings may NOT contain backticks.
    """
    m = _FENCE_OPEN_RE.match(line)
    if not m:
        return None
    marker = m.group(1)
    fence_char = marker[0]
    info_rest = m.group(2)
    if fence_char == "`" and "`" in info_rest:
        return None
    info_stripped = info_rest.strip()
    fence_lang = info_stripped.split()[0].lower() if info_stripped else ""
    return fence_char, len(marker), marker, fence_lang


def _is_fence_close(line: str, fence_char: str, fence_len: int) -> bool:
    """Return True iff line is a valid CommonMark §4.5 closing code fence."""
    return bool(re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$", line))


def extract_fenced_blocks(md_text: str, lang: str) -> list[str]:
    """Extract all closed CommonMark fenced code blocks matching the given info-string language."""
    target_lang = lang.lower()
    blocks: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_lang = ""
    buf: list[str] = []
    for line in md_text.splitlines():
        if not in_fence:
            opened = _match_fence_open(line)
            if opened is not None:
                in_fence = True
                fence_char, fence_len, _, fence_lang = opened
                buf = []
        else:
            if _is_fence_close(line, fence_char, fence_len):
                if fence_lang == target_lang:
                    blocks.append("\n".join(buf) + ("\n" if buf else ""))
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_lang = ""
                buf = []
            else:
                buf.append(line)
    return blocks


def strip_fenced_blocks(md_text: str) -> str:
    """Remove all CommonMark fenced code blocks (backtick or tilde, >=3 chars) keeping line structure."""
    out_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in md_text.splitlines():
        if not in_fence:
            opened = _match_fence_open(line)
            if opened is not None:
                in_fence = True
                fence_char, fence_len, _, _ = opened
                out_lines.append("")
                continue
            out_lines.append(line)
        else:
            if _is_fence_close(line, fence_char, fence_len):
                in_fence = False
                fence_char = ""
                fence_len = 0
            out_lines.append("")
    return "\n".join(out_lines)


def validate_wiki_frontmatter(
    data: dict[str, Any], *, allow_placeholders: bool = False
) -> list[str]:
    """Validate unified Karpathy LLM Wiki Contract #4 YAML frontmatter."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Frontmatter root must be a dict"]

    non_str_keys = [k for k in data.keys() if not isinstance(k, str)]
    if non_str_keys:
        errors.append(f"Frontmatter keys must be strings, got non-string keys: {non_str_keys!r}")

    keys = set(data.keys())
    lower_keys = {k.lower() for k in keys if isinstance(k, str)}
    banned_present = sorted(lower_keys & WIKI_BANNED_KEYS)
    if banned_present:
        errors.append(f"Banned verdict/scoring keys present: {banned_present}")

    missing = sorted(WIKI_REQUIRED_KEYS - keys, key=str)
    if missing:
        errors.append(f"Missing required keys: {missing}")

    extra = sorted(keys - WIKI_REQUIRED_KEYS, key=str)
    if extra:
        errors.append(f"Unexpected non-contract keys: {extra}")

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append("Field 'title' must be a non-empty string")

    slug = data.get("slug")
    if not isinstance(slug, str) or not slug.strip():
        errors.append("Field 'slug' must be a non-empty string")
    elif not (allow_placeholders and slug == "<kebab-slug>"):
        if not KEBAB_SLUG_RE.fullmatch(slug):
            errors.append(f"Field 'slug' must be strict ASCII kebab-case, got {slug!r}")

    page_type = data.get("type")
    if not isinstance(page_type, str) or page_type not in WIKI_ALLOWED_TYPES:
        errors.append(f"Invalid 'type': {page_type!r}")

    epistemic_status = data.get("epistemic_status")
    if not isinstance(epistemic_status, str) or epistemic_status not in WIKI_ALLOWED_STATUSES:
        errors.append(f"Invalid 'epistemic_status': {epistemic_status!r}")

    domain = data.get("domain")
    if not isinstance(domain, str) or not domain.strip():
        errors.append("Field 'domain' must be a non-empty string")

    lenses = data.get("lenses")
    if not isinstance(lenses, list) or not lenses:
        errors.append("Field 'lenses' must be a non-empty list")
    else:
        seen_lenses: set[str] = set()
        for item in lenses:
            if not isinstance(item, str) or item not in WIKI_ALLOWED_LENSES:
                errors.append(f"Invalid lens entry in 'lenses': {item!r}")
            elif item in seen_lenses:
                errors.append(f"Duplicate lens entry in 'lenses': {item!r}")
            else:
                seen_lenses.add(item)

    sources = data.get("sources")
    if not isinstance(sources, list):
        errors.append("Field 'sources' must be a list")
    else:
        for idx, item in enumerate(sources):
            if not isinstance(item, str) or not item.strip():
                errors.append(
                    f"sources[{idx}] must be a non-empty string (quote YAML wikilinks!), got {type(item).__name__}: {item!r}"
                )

    parsed_dates: dict[str, datetime.date] = {}
    for date_key in ("created", "updated"):
        val = data.get(date_key)
        if not isinstance(val, str):
            errors.append(f"Field '{date_key}' must be an ISO date string, got {val!r}")
        elif allow_placeholders and val == "YYYY-MM-DD":
            continue
        else:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", val):
                errors.append(f"Field '{date_key}' must match YYYY-MM-DD, got {val!r}")
            else:
                try:
                    parsed_dates[date_key] = datetime.date.fromisoformat(val)
                except ValueError as exc:
                    errors.append(f"Field '{date_key}' is not a valid calendar date: {exc}")

    if "created" in parsed_dates and "updated" in parsed_dates:
        if parsed_dates["updated"] < parsed_dates["created"]:
            errors.append(
                f"Field 'updated' ({parsed_dates['updated']}) cannot precede 'created' ({parsed_dates['created']})"
            )

    tags = data.get("tags")
    if not isinstance(tags, list) or not tags:
        errors.append("Field 'tags' must be a non-empty list")
    else:
        str_tags = [t for t in tags if isinstance(t, str)]
        if "dialectica" not in str_tags:
            errors.append("Field 'tags' must include 'dialectica'")
        seen_tags: set[str] = set()
        for tag in tags:
            if not isinstance(tag, str) or not tag:
                errors.append(f"Invalid tag type/value: {tag!r}")
                continue
            if tag.startswith("#"):
                errors.append(f"YAML tag must omit leading '#': {tag!r}")
            if not OBSIDIAN_TAG_RE.fullmatch(tag):
                errors.append(f"Tag contains invalid characters or slash structure: {tag!r}")
            if not re.search(r"[A-Za-z]", tag):
                errors.append(f"Obsidian tag must contain at least one ASCII letter (not purely numeric/punctuation): {tag!r}")
            if tag in seen_tags:
                errors.append(f"Duplicate tag entry in 'tags': {tag!r}")
            else:
                seen_tags.add(tag)

    return errors


def _boxes_overlap(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return not (
        a["x"] + a["width"] <= b["x"]
        or b["x"] + b["width"] <= a["x"]
        or a["y"] + a["height"] <= b["y"]
        or b["y"] + b["height"] <= a["y"]
    )


def _boxes_separated(a: dict[str, Any], b: dict[str, Any], gap: int) -> bool:
    return (
        a["x"] + a["width"] + gap <= b["x"]
        or b["x"] + b["width"] + gap <= a["x"]
        or a["y"] + a["height"] + gap <= b["y"]
        or b["y"] + b["height"] + gap <= a["y"]
    )


def _boxes_equal(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return (
        a["x"] == b["x"]
        and a["y"] == b["y"]
        and a["width"] == b["width"]
        and a["height"] == b["height"]
    )


def _box_strictly_contains(outer: dict[str, Any], inner: dict[str, Any]) -> bool:
    return (
        outer["x"] <= inner["x"]
        and outer["y"] <= inner["y"]
        and inner["x"] + inner["width"] <= outer["x"] + outer["width"]
        and inner["y"] + inner["height"] <= outer["y"] + outer["height"]
    )


def _is_valid_http_url(url: Any) -> bool:
    if not isinstance(url, str) or not url or any(
        ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F or 0x80 <= ord(ch) <= 0x9F
        for ch in url
    ):
        return False
    try:
        parsed = urllib.parse.urlparse(url)
        hostname = parsed.hostname
        _ = parsed.port  # validates numeric port in 0..65535 if present
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and bool(hostname)


def _is_valid_vault_relpath(path_val: Any) -> bool:
    if not isinstance(path_val, str) or not path_val or path_val != path_val.strip():
        return False
    if any(
        ord(ch) < 0x20 or ord(ch) == 0x7F or 0x80 <= ord(ch) <= 0x9F or (ch.isspace() and ch != " ")
        for ch in path_val
    ):
        return False
    if path_val.startswith("/") or path_val.endswith("/") or "\\" in path_val:
        return False
    if "://" in path_val or re.match(r"^[A-Za-z]:", path_val):
        return False
    segments = path_val.split("/")
    if any(seg in {"", ".", ".."} or not seg.strip() for seg in segments):
        return False
    if any(part in {".", ".."} for part in PurePosixPath(path_val).parts):
        return False
    return True


def validate_json_canvas_1_0(
    data: Any,
    *,
    require_all_4_types: bool = False,
    min_cjk_width: int = 420,
    min_sibling_gap: int = 40,
    min_group_side_pad: int = 20,
    min_group_top_pad: int = 50,
) -> list[str]:
    """Strict Obsidian JSON Canvas Spec 1.0 + Dialectica Contract #5 validator."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"Canvas root must be a JSON object, got {type(data).__name__}"]

    top_keys = set(data.keys())
    if top_keys != {"nodes", "edges"}:
        errors.append(
            f"Top-level keys must be exactly {{'nodes', 'edges'}}, got {sorted(top_keys, key=str)}"
        )

    nodes = data.get("nodes")
    edges = data.get("edges")
    if not isinstance(nodes, list):
        errors.append("Top-level 'nodes' must be a list")
        return errors
    if not isinstance(edges, list):
        errors.append("Top-level 'edges' must be a list")
        return errors

    seen_ids: set[str] = set()
    node_ids: set[str] = set()
    seen_types: set[str] = set()
    valid_geo_nodes: list[tuple[int, dict[str, Any]]] = []

    for idx, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"nodes[{idx}] must be an object")
            continue

        for k, v in node.items():
            if v is None:
                errors.append(f"nodes[{idx}].{k} must not be null")

        nid = node.get("id")
        if not isinstance(nid, str) or not HEX16_RE.fullmatch(nid):
            errors.append(f"nodes[{idx}].id must match ^[0-9a-f]{{16}}$, got {nid!r}")
        else:
            if nid in seen_ids:
                errors.append(f"Duplicate id across nodes/edges: {nid!r}")
            seen_ids.add(nid)
            node_ids.add(nid)

        ntype = node.get("type")
        if not isinstance(ntype, str) or ntype not in CANVAS_NODE_ALLOWED_KEYS:
            errors.append(f"nodes[{idx}].type invalid: {ntype!r}")
            continue
        seen_types.add(ntype)

        extra_keys = set(node.keys()) - CANVAS_NODE_ALLOWED_KEYS[ntype]
        if extra_keys:
            errors.append(
                f"nodes[{idx}] ({ntype}) has non-spec keys: {sorted(extra_keys, key=str)}"
            )

        geo_ok = True
        for coord in ("x", "y"):
            val = node.get(coord)
            if not is_strict_int(val):
                errors.append(f"nodes[{idx}].{coord} must be strict int (no bool/float), got {val!r}")
                geo_ok = False
        for dim in ("width", "height"):
            val = node.get(dim)
            if not is_strict_int(val) or val <= 0:
                errors.append(f"nodes[{idx}].{dim} must be strict positive int, got {val!r}")
                geo_ok = False
        if geo_ok:
            valid_geo_nodes.append((idx, node))

        if "color" in node:
            color = node["color"]
            if not isinstance(color, str) or not CANVAS_COLOR_RE.fullmatch(color):
                errors.append(
                    f"nodes[{idx}].color must be string '1'-'6' or '#RRGGBB', got {color!r}"
                )

        if ntype == "text":
            txt = node.get("text")
            if not isinstance(txt, str) or not txt.strip():
                errors.append(f"nodes[{idx}] (text) requires non-empty string 'text'")
            else:
                if r"\n" in txt:
                    errors.append(f"nodes[{idx}].text contains literal double-escaped '\\\\n'")
                if geo_ok and CJK_RE.search(txt) and node["width"] < min_cjk_width:
                    errors.append(
                        f"nodes[{idx}] CJK text card width {node['width']} < {min_cjk_width}"
                    )
        elif ntype == "file":
            fpath = node.get("file")
            if not _is_valid_vault_relpath(fpath):
                errors.append(
                    f"nodes[{idx}].file must be vault-relative forward-slash path without traversal: {fpath!r}"
                )
            if "subpath" in node:
                sp = node["subpath"]
                if not isinstance(sp, str) or not sp.startswith("#") or not sp[1:].strip():
                    errors.append(
                        f"nodes[{idx}].subpath must start with '#' and have non-whitespace target, got {sp!r}"
                    )
        elif ntype == "link":
            url = node.get("url")
            if not _is_valid_http_url(url):
                errors.append(
                    f"nodes[{idx}] (link) requires valid whitespace-free http(s) 'url' with host, got {url!r}"
                )
        elif ntype == "group":
            if "label" in node and not isinstance(node["label"], str):
                errors.append(f"nodes[{idx}].label must be string")
            if "background" in node and not _is_valid_vault_relpath(node["background"]):
                errors.append(
                    f"nodes[{idx}].background must be non-empty vault-relative path without traversal, got {node['background']!r}"
                )
            if "backgroundStyle" in node:
                bs = node["backgroundStyle"]
                if not isinstance(bs, str) or bs not in CANVAS_BG_STYLES:
                    errors.append(f"nodes[{idx}].backgroundStyle invalid: {bs!r}")
                if "background" not in node:
                    errors.append(
                        f"nodes[{idx}].backgroundStyle requires 'background' to also be present"
                    )

    if require_all_4_types:
        missing_types = sorted({"text", "file", "link", "group"} - seen_types)
        if missing_types:
            errors.append(f"Canvas missing required node types: {missing_types}")

    # Spatial containment, z-index ordering, group separation & non-group sibling separation
    groups = [(idx, n) for idx, n in valid_geo_nodes if n["type"] == "group"]
    non_groups = [(idx, n) for idx, n in valid_geo_nodes if n["type"] != "group"]

    for g_idx, g in groups:
        has_label = isinstance(g.get("label"), str) and bool(g.get("label"))
        top_pad = min_group_top_pad if has_label else min_group_side_pad
        for c_idx, c in non_groups:
            cx = c["x"] + c["width"] / 2.0
            cy = c["y"] + c["height"] / 2.0
            center_inside = (
                g["x"] <= cx <= g["x"] + g["width"] and g["y"] <= cy <= g["y"] + g["height"]
            )
            overlaps = _boxes_overlap(g, c)
            if center_inside or overlaps:
                if g_idx >= c_idx:
                    errors.append(
                        f"Z-index violation: group {g.get('id')} (idx {g_idx}) must precede enclosed child {c.get('id')} (idx {c_idx})"
                    )
                if not _box_strictly_contains(g, c):
                    errors.append(
                        f"Group straddling violation: node {c.get('id')} overlaps group {g.get('id')} without strict containment"
                    )
                else:
                    left_gap = c["x"] - g["x"]
                    right_gap = (g["x"] + g["width"]) - (c["x"] + c["width"])
                    top_gap = c["y"] - g["y"]
                    bottom_gap = (g["y"] + g["height"]) - (c["y"] + c["height"])
                    if left_gap < min_group_side_pad or right_gap < min_group_side_pad or bottom_gap < min_group_side_pad:
                        errors.append(
                            f"Group side/bottom padding < {min_group_side_pad}px for child {c.get('id')} in group {g.get('id')} "
                            f"(L={left_gap}, R={right_gap}, B={bottom_gap})"
                        )
                    if top_gap < top_pad:
                        errors.append(
                            f"Group top clearance < {top_pad}px for child {c.get('id')} in group {g.get('id')} (T={top_gap})"
                        )
            else:
                if not _boxes_separated(g, c, min_sibling_gap):
                    errors.append(
                        f"External node {c.get('id')} is too close to group {g.get('id')} (gap < {min_sibling_gap}px)"
                    )

    # Distinct group separation / strict nesting (forbidding identical or zero-padding nested boxes)
    def _validate_nested_group(
        outer_idx: int, outer: dict[str, Any], inner_idx: int, inner: dict[str, Any]
    ) -> None:
        if outer_idx >= inner_idx:
            errors.append(f"Outer group {outer.get('id')} must precede inner group {inner.get('id')}")
        outer_has_label = isinstance(outer.get("label"), str) and bool(outer.get("label"))
        outer_top_pad = min_group_top_pad if outer_has_label else min_group_side_pad
        left_gap = inner["x"] - outer["x"]
        right_gap = (outer["x"] + outer["width"]) - (inner["x"] + inner["width"])
        top_gap = inner["y"] - outer["y"]
        bottom_gap = (outer["y"] + outer["height"]) - (inner["y"] + inner["height"])
        if left_gap < min_group_side_pad or right_gap < min_group_side_pad or bottom_gap < min_group_side_pad:
            errors.append(
                f"Nested group {inner.get('id')} side/bottom padding < {min_group_side_pad}px inside group {outer.get('id')} "
                f"(L={left_gap}, R={right_gap}, B={bottom_gap})"
            )
        if top_gap < outer_top_pad:
            errors.append(
                f"Nested group {inner.get('id')} top clearance < {outer_top_pad}px inside group {outer.get('id')} (T={top_gap})"
            )

    for i in range(len(groups)):
        g1_idx, g1 = groups[i]
        for j in range(i + 1, len(groups)):
            g2_idx, g2 = groups[j]
            if _boxes_equal(g1, g2):
                errors.append(
                    f"Groups {g1.get('id')} and {g2.get('id')} have identical overlapping bounding boxes"
                )
            elif _box_strictly_contains(g1, g2):
                _validate_nested_group(g1_idx, g1, g2_idx, g2)
            elif _box_strictly_contains(g2, g1):
                _validate_nested_group(g2_idx, g2, g1_idx, g1)
            elif not _boxes_separated(g1, g2, min_sibling_gap):
                errors.append(
                    f"Groups {g1.get('id')} and {g2.get('id')} overlap or have gap < {min_sibling_gap}px"
                )

    # Non-group sibling separation
    for i in range(len(non_groups)):
        _, a = non_groups[i]
        for j in range(i + 1, len(non_groups)):
            _, b = non_groups[j]
            if not _boxes_separated(a, b, min_sibling_gap):
                errors.append(
                    f"Sibling nodes {a.get('id')} and {b.get('id')} overlap or have gap < {min_sibling_gap}px"
                )

    # Edges validation
    for idx, edge in enumerate(edges):
        if not isinstance(edge, dict):
            errors.append(f"edges[{idx}] must be an object")
            continue

        for k, v in edge.items():
            if v is None:
                errors.append(f"edges[{idx}].{k} must not be null")

        extra_keys = set(edge.keys()) - CANVAS_EDGE_ALLOWED_KEYS
        if extra_keys:
            errors.append(f"edges[{idx}] has non-spec keys: {sorted(extra_keys, key=str)}")

        eid = edge.get("id")
        if not isinstance(eid, str) or not HEX16_RE.fullmatch(eid):
            errors.append(f"edges[{idx}].id must match ^[0-9a-f]{{16}}$, got {eid!r}")
        else:
            if eid in seen_ids:
                errors.append(f"Duplicate id across nodes/edges: {eid!r}")
            seen_ids.add(eid)

        from_node = edge.get("fromNode")
        to_node = edge.get("toNode")
        if not isinstance(from_node, str) or from_node not in node_ids:
            errors.append(f"edges[{idx}].fromNode references missing node: {from_node!r}")
        if not isinstance(to_node, str) or to_node not in node_ids:
            errors.append(f"edges[{idx}].toNode references missing node: {to_node!r}")
        if isinstance(from_node, str) and isinstance(to_node, str) and from_node == to_node:
            errors.append(f"edges[{idx}] is a degenerate self-loop on {from_node!r}")

        for side_key in ("fromSide", "toSide"):
            if side_key in edge:
                side_val = edge[side_key]
                if not isinstance(side_val, str) or side_val not in CANVAS_SIDES:
                    errors.append(f"edges[{idx}].{side_key} invalid: {side_val!r}")

        for end_key in ("fromEnd", "toEnd"):
            if end_key in edge:
                end_val = edge[end_key]
                if not isinstance(end_val, str) or end_val not in CANVAS_ENDS:
                    errors.append(f"edges[{idx}].{end_key} invalid: {end_val!r}")

        if "color" in edge:
            ecolor = edge["color"]
            if not isinstance(ecolor, str) or not CANVAS_COLOR_RE.fullmatch(ecolor):
                errors.append(
                    f"edges[{idx}].color must be string '1'-'6' or '#RRGGBB', got {ecolor!r}"
                )

        if "label" in edge and not isinstance(edge["label"], str):
            errors.append(f"edges[{idx}].label must be string")

    return errors


def _make_minimal_valid_canvas() -> dict[str, Any]:
    return {
        "nodes": [
            {
                "id": "a000000000000001",
                "type": "group",
                "x": 0,
                "y": 0,
                "width": 1080,
                "height": 420,
                "color": "5",
                "label": "Test Group",
            },
            {
                "id": "a000000000000002",
                "type": "text",
                "x": 40,
                "y": 80,
                "width": 460,
                "height": 260,
                "color": "3",
                "text": "中文测试卡片\n第二行",
            },
            {
                "id": "a000000000000003",
                "type": "file",
                "x": 580,
                "y": 80,
                "width": 460,
                "height": 260,
                "color": "1",
                "file": "wiki/aporias/ai-alignment-proxy-collapse.md",
                "subpath": "#核心张力与内在崩塌",
            },
        ],
        "edges": [
            {
                "id": "e000000000000001",
                "fromNode": "a000000000000002",
                "fromSide": "right",
                "fromEnd": "none",
                "toNode": "a000000000000003",
                "toSide": "left",
                "toEnd": "arrow",
                "color": "1",
                "label": "测试边",
            }
        ],
    }


def _make_minimal_valid_wiki_fm() -> dict[str, Any]:
    return {
        "title": "测试页面",
        "slug": "test-page",
        "type": "aporia",
        "epistemic_status": "contested",
        "domain": "AI Alignment & Governance",
        "lenses": ["L3-immanent"],
        "sources": ["[[ai-neutral-tool-speech|AI 中立工具论陈述]]"],
        "created": "2026-11-28",
        "updated": "2026-11-28",
        "tags": ["dialectica", "aporia"],
    }


def _split_gfm_table_row(line: str) -> list[str]:
    """Split a GFM table row on unescaped '|' WITHOUT stripping backticks (GFM §4.10 Ex. 200)."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        bs = 0
        j = len(s) - 2
        while j >= 0 and s[j] == "\\":
            bs += 1
            j -= 1
        if bs % 2 == 0:
            s = s[:-1]
    cells: list[str] = []
    buf: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        if s[i] == "|":
            bs = 0
            j = i - 1
            while j >= 0 and s[j] == "\\":
                bs += 1
                j -= 1
            if bs % 2 == 0:
                cells.append("".join(buf))
                buf = []
                i += 1
                continue
        buf.append(s[i])
        i += 1
    cells.append("".join(buf))
    return cells


def _is_gfm_table_separator(line: str) -> tuple[bool, int]:
    """Return (True, column_count) iff line is a valid GFM table delimiter row."""
    if "|" not in line:
        return False, 0
    cells = _split_gfm_table_row(line)
    if not cells:
        return False, 0
    sep_cell_re = re.compile(r"^\s*:?-{1,}:?\s*$")
    if all(sep_cell_re.match(cell) for cell in cells):
        return True, len(cells)
    return False, 0


def _has_unescaped_wikilink_pipe(line: str) -> bool:
    """Detect any unescaped '|' inside [[...]] anywhere on a table row (including inside backticks)."""
    unescaped_pipe_re = re.compile(r"(?<!\\)(?:\\\\)*\|")
    for match in re.finditer(r"\[\[([^\]]+)\]\]", line):
        if unescaped_pipe_re.search(match.group(1)):
            return True
    return False


def _has_unbalanced_backticks(cell: str) -> bool:
    """Return True iff cell contains an unclosed CommonMark §6.1 inline code-span backtick run."""
    i = 0
    n = len(cell)
    open_run: int | None = None
    while i < n:
        if cell[i] == "`":
            if open_run is None:
                bs = 0
                j = i - 1
                while j >= 0 and cell[j] == "\\":
                    bs += 1
                    j -= 1
                if bs % 2 == 1:
                    i += 1
                    continue
            run_start = i
            while i < n and cell[i] == "`":
                i += 1
            run_len = i - run_start
            if open_run is None:
                open_run = run_len
            elif run_len == open_run:
                open_run = None
            continue
        i += 1
    return open_run is not None


_BLOCK_INTERRUPT_RE = re.compile(
    r"^ {0,3}(?:"
    r"#{1,6}(?:[ \t]|$)"
    r"|>"
    r"|(?:[-+*]|\d{1,9}[.)])(?:[ \t]|$)"
    r"|(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$"
    r"|<"
    r")"
)


def _check_table_region(
    lines: list[str],
    filename: str,
    start_line_no: int = 1,
    raw_lines: list[str] | None = None,
) -> list[str]:
    """Validate all GFM tables within a sequence of Markdown lines."""
    errors: list[str] = []
    n = len(lines)
    i = 0
    while i < n:
        line = lines[i]
        is_sep_next = False
        sep_cols = 0
        if i + 1 < n and line != _FENCE_SENTINEL and line.strip() and "|" in line:
            if lines[i + 1] != _FENCE_SENTINEL:
                is_sep_next, sep_cols = _is_gfm_table_separator(lines[i + 1])

        if is_sep_next:
            header_line_no = start_line_no + i
            if i > 0 and lines[i - 1].strip() != "":
                prev_display = raw_lines[i - 1] if raw_lines is not None else lines[i - 1]
                errors.append(
                    f"{filename}:{header_line_no} Markdown table missing blank line above header: {prev_display!r}"
                )
            header_cells = _split_gfm_table_row(line)
            if len(header_cells) != sep_cols:
                errors.append(
                    f"{filename}:{header_line_no} table header has {len(header_cells)} columns "
                    f"but separator row has {sep_cols}"
                )
            if _has_unescaped_wikilink_pipe(line):
                errors.append(
                    f"{filename}:{header_line_no} table header contains unescaped wikilink pipe: {line}"
                )
            for cell in header_cells:
                if _has_unbalanced_backticks(cell):
                    errors.append(
                        f"{filename}:{header_line_no} table header cell has unbalanced inline backticks: {line}"
                    )
                    break
            expected_cols = sep_cols
            k = i + 2
            while k < n:
                row = lines[k]
                stripped_row = row.strip()
                if not stripped_row or row == _FENCE_SENTINEL:
                    break
                if not stripped_row.startswith("|") and _BLOCK_INTERRUPT_RE.match(row):
                    break
                if "|" not in row:
                    row_line_no = start_line_no + k
                    errors.append(
                        f"{filename}:{row_line_no} plain text immediately follows table without blank line "
                        f"(GFM absorbs as 1-column row): {row!r}"
                    )
                    break
                row_line_no = start_line_no + k
                row_cells = _split_gfm_table_row(row)
                if len(row_cells) != expected_cols:
                    errors.append(
                        f"{filename}:{row_line_no} GFM table column count mismatch "
                        f"(expected {expected_cols}, got {len(row_cells)}): {row}"
                    )
                if _has_unescaped_wikilink_pipe(row):
                    errors.append(
                        f"{filename}:{row_line_no} table row contains unescaped wikilink pipe: {row}"
                    )
                for cell in row_cells:
                    if _has_unbalanced_backticks(cell):
                        errors.append(
                            f"{filename}:{row_line_no} table row cell has unbalanced inline backticks: {row}"
                        )
                        break
                k += 1
            i = k
            continue
        i += 1
    return errors


def _check_markdown_lines(raw_lines: list[str], filename: str, start_line_no: int = 1) -> list[str]:
    """Scan Markdown lines for CommonMark §4.5 fences and validate outer + fenced-markdown tables."""
    outer_lines: list[str] = []
    md_fenced_regions: list[tuple[int, list[str]]] = []
    errors: list[str] = []

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_marker = ""
    fence_lang = ""
    fence_start_line = start_line_no
    sub_start = start_line_no
    sub_buf: list[str] = []

    for offset, line in enumerate(raw_lines):
        line_no = start_line_no + offset
        if not in_fence:
            opened = _match_fence_open(line)
            if opened is not None:
                in_fence = True
                fence_char, fence_len, fence_marker, fence_lang = opened
                fence_start_line = line_no
                sub_start = line_no + 1
                sub_buf = []
                outer_lines.append(_FENCE_SENTINEL)
                continue
            outer_lines.append(line)
        else:
            if _is_fence_close(line, fence_char, fence_len):
                if fence_lang in {"markdown", "md"}:
                    md_fenced_regions.append((sub_start, sub_buf))
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_marker = ""
                fence_lang = ""
                sub_buf = []
                outer_lines.append(_FENCE_SENTINEL)
                continue
            outer_lines.append(_FENCE_SENTINEL)
            if fence_lang in {"markdown", "md"}:
                sub_buf.append(line)

    if in_fence:
        errors.append(
            f"{filename}:{fence_start_line} unclosed fenced code block ({fence_marker}{fence_lang})"
        )
        if fence_lang in {"markdown", "md"}:
            md_fenced_regions.append((sub_start, sub_buf))

    errors.extend(
        _check_table_region(outer_lines, filename, start_line_no=start_line_no, raw_lines=raw_lines)
    )
    for region_start, sub_lines in md_fenced_regions:
        errors.extend(
            _check_markdown_lines(sub_lines, f"{filename}[fenced-markdown]", start_line_no=region_start)
        )
    return errors


def check_markdown_table_hygiene(md_text: str, filename: str = "<input>") -> list[str]:
    """Audit GFM/Obsidian table hygiene both outside fences and inside fenced markdown blocks.

    Per GFM §4.10 Example 200, unescaped '|' inside backtick code spans still splits
    table cells, so inline backticks are NEVER stripped before splitting rows.
    """
    return _check_markdown_lines(md_text.splitlines(), filename, start_line_no=1)


def _assert_table_hygiene(testcase: unittest.TestCase, md_text: str, filename: str) -> None:
    """Assert zero GFM/Obsidian table hygiene errors across outer and fenced markdown tables."""
    errors = check_markdown_table_hygiene(md_text, filename)
    testcase.assertEqual(errors, [], f"Markdown table hygiene failures in {filename}:\n" + "\n".join(errors))


class TestValidatorNegativeRejection(unittest.TestCase):
    """Class 1: Prove strict validators accept valid baseline and reject broken Canvas, YAML & GFM table inputs."""

    def test_baseline_minimal_valid_canvas_and_yaml_pass(self) -> None:
        self.assertEqual(validate_json_canvas_1_0(_make_minimal_valid_canvas()), [])
        self.assertEqual(validate_wiki_frontmatter(_make_minimal_valid_wiki_fm()), [])

    def test_canvas_rejects_float_coord(self) -> None:
        for bad_val in (40.5, 100.0):
            c = _make_minimal_valid_canvas()
            c["nodes"][1]["x"] = bad_val
            self.assertTrue(validate_json_canvas_1_0(c), f"Expected failure for float {bad_val!r}")

    def test_canvas_rejects_bool_coord(self) -> None:
        c = _make_minimal_valid_canvas()
        c["nodes"][1]["y"] = True
        self.assertTrue(validate_json_canvas_1_0(c))

    def test_canvas_rejects_non_positive_dimensions(self) -> None:
        c1 = _make_minimal_valid_canvas()
        c1["nodes"][1]["width"] = 0
        self.assertTrue(validate_json_canvas_1_0(c1))
        c2 = _make_minimal_valid_canvas()
        c2["nodes"][1]["height"] = -10
        self.assertTrue(validate_json_canvas_1_0(c2))

    def test_canvas_rejects_group_after_child_z_index_inversion(self) -> None:
        c = _make_minimal_valid_canvas()
        c["nodes"][0], c["nodes"][1] = c["nodes"][1], c["nodes"][0]
        errs = validate_json_canvas_1_0(c)
        self.assertTrue(any("Z-index" in e for e in errs), errs)

    def test_canvas_rejects_insufficient_group_top_clearance_and_straddling(self) -> None:
        c_top = _make_minimal_valid_canvas()
        c_top["nodes"][1]["y"] = 10
        self.assertTrue(any("top clearance" in e for e in validate_json_canvas_1_0(c_top)))

        c_straddle = _make_minimal_valid_canvas()
        c_straddle["nodes"][2]["x"] = 700  # 700 + 460 = 1160 > 1080
        self.assertTrue(any("straddling" in e for e in validate_json_canvas_1_0(c_straddle)))

    def test_canvas_rejects_identical_partial_zero_pad_groups_and_flush_external_card(self) -> None:
        # Identical overlapping groups
        c_ident = {
            "nodes": [
                {"id": "a000000000000001", "type": "group", "x": 0, "y": 0, "width": 500, "height": 500, "label": "G1"},
                {"id": "a000000000000002", "type": "group", "x": 0, "y": 0, "width": 500, "height": 500, "label": "G2"},
            ],
            "edges": [],
        }
        errs_ident = validate_json_canvas_1_0(c_ident)
        self.assertTrue(any("identical overlapping" in e for e in errs_ident), errs_ident)

        # Nested group with 0px padding covering outer group label
        c_nested_zero = {
            "nodes": [
                {"id": "a000000000000001", "type": "group", "x": 0, "y": 0, "width": 600, "height": 600, "label": "Outer"},
                {"id": "a000000000000002", "type": "group", "x": 0, "y": 0, "width": 400, "height": 400, "label": "Inner"},
            ],
            "edges": [],
        }
        errs_nested = validate_json_canvas_1_0(c_nested_zero)
        self.assertTrue(any("Nested group" in e for e in errs_nested), errs_nested)

        # Partial group-overlap-group
        c_partial = {
            "nodes": [
                {"id": "a000000000000001", "type": "group", "x": 0, "y": 0, "width": 500, "height": 500, "label": "G1"},
                {"id": "a000000000000002", "type": "group", "x": 300, "y": 100, "width": 500, "height": 500, "label": "G2"},
            ],
            "edges": [],
        }
        errs_partial = validate_json_canvas_1_0(c_partial)
        self.assertTrue(any("overlap or have gap" in e for e in errs_partial), errs_partial)

        # External non-group card flush at 0px against group border
        c_flush = _make_minimal_valid_canvas()
        c_flush["nodes"].append(
            {
                "id": "a000000000000009",
                "type": "text",
                "x": 1080,  # flush with group right edge (0 + 1080)
                "y": 80,
                "width": 460,
                "height": 260,
                "text": "Flush external card",
            }
        )
        errs_flush = validate_json_canvas_1_0(c_flush)
        self.assertTrue(any("External node" in e for e in errs_flush), errs_flush)

    def test_canvas_rejects_sibling_overlap_and_sub_40px_gap(self) -> None:
        c_overlap = _make_minimal_valid_canvas()
        c_overlap["nodes"][2]["x"] = 400
        self.assertTrue(any("Sibling nodes" in e for e in validate_json_canvas_1_0(c_overlap)))

        c_close = _make_minimal_valid_canvas()
        c_close["nodes"][2]["x"] = 520  # 40+460=500 -> gap=20 < 40
        self.assertTrue(any("Sibling nodes" in e for e in validate_json_canvas_1_0(c_close)))

    def test_canvas_rejects_integer_color_and_bad_hex(self) -> None:
        for bad_color in (1, "7", "0", "#abc", "red"):
            c = _make_minimal_valid_canvas()
            c["nodes"][1]["color"] = bad_color
            self.assertTrue(validate_json_canvas_1_0(c), f"Expected failure for {bad_color!r}")

    def test_canvas_rejects_dangling_edge_and_invalid_side_end(self) -> None:
        c_dangle = _make_minimal_valid_canvas()
        c_dangle["edges"][0]["toNode"] = "ffffffffffffffff"
        self.assertTrue(any("missing node" in e for e in validate_json_canvas_1_0(c_dangle)))

        c_side = _make_minimal_valid_canvas()
        c_side["edges"][0]["fromSide"] = "middle"
        self.assertTrue(any("fromSide" in e for e in validate_json_canvas_1_0(c_side)))

        c_end = _make_minimal_valid_canvas()
        c_end["edges"][0]["toEnd"] = "circle"
        self.assertTrue(any("toEnd" in e for e in validate_json_canvas_1_0(c_end)))

    def test_canvas_rejects_invalid_subpath_file_url_and_group_background(self) -> None:
        for bad_subpath in ("核心张力与内在崩塌", "#", "#   "):
            c = _make_minimal_valid_canvas()
            c["nodes"][2]["subpath"] = bad_subpath
            self.assertTrue(
                any("subpath" in e for e in validate_json_canvas_1_0(c)),
                f"Expected failure for subpath={bad_subpath!r}",
            )

        for bad_file in ("../secrets.md", "wiki/../secrets.md", "wiki/dir/", "/etc/passwd", r"wiki\a.md"):
            c = _make_minimal_valid_canvas()
            c["nodes"][2]["file"] = bad_file
            self.assertTrue(
                any(".file" in e for e in validate_json_canvas_1_0(c)),
                f"Expected failure for file={bad_file!r}",
            )

        for bad_url in ("javascript:alert(1)", "https://", "https://example.com/bad path"):
            c = _make_minimal_valid_canvas()
            c["nodes"][2] = {
                "id": "a000000000000003",
                "type": "link",
                "x": 580,
                "y": 80,
                "width": 460,
                "height": 260,
                "url": bad_url,
            }
            self.assertTrue(
                any("(link)" in e for e in validate_json_canvas_1_0(c)),
                f"Expected failure for url={bad_url!r}",
            )

        for bad_bg in ("", "   ", "/etc/passwd", "../bg.png"):
            c = _make_minimal_valid_canvas()
            c["nodes"][0]["background"] = bad_bg
            self.assertTrue(
                any(".background" in e for e in validate_json_canvas_1_0(c)),
                f"Expected failure for background={bad_bg!r}",
            )

        c_bad_style = _make_minimal_valid_canvas()
        c_bad_style["nodes"][0]["background"] = "raw/assets/bg.png"
        c_bad_style["nodes"][0]["backgroundStyle"] = "stretch"
        self.assertTrue(any("backgroundStyle invalid" in e for e in validate_json_canvas_1_0(c_bad_style)))

        c_orphan_style = _make_minimal_valid_canvas()
        c_orphan_style["nodes"][0]["backgroundStyle"] = "cover"
        self.assertTrue(any("requires 'background'" in e for e in validate_json_canvas_1_0(c_orphan_style)))

    def test_canvas_rejects_narrow_cjk_kana_and_hangul_text_cards(self) -> None:
        for sample_text in (
            "中文测试卡片",
            "これはひらがなとカタカナだけです",
            "이것은 한국어 카드입니다",
        ):
            c = _make_minimal_valid_canvas()
            c["nodes"][1]["text"] = sample_text
            c["nodes"][1]["width"] = 300
            errs = validate_json_canvas_1_0(c)
            self.assertTrue(
                any("CJK text card width" in e for e in errs),
                f"Expected narrow CJK failure for {sample_text!r}, got {errs}",
            )

    def test_canvas_rejects_literal_double_escaped_newline(self) -> None:
        c = _make_minimal_valid_canvas()
        c["nodes"][1]["text"] = r"第一行\n第二行"
        self.assertTrue(any("double-escaped" in e for e in validate_json_canvas_1_0(c)))

    def test_canvas_rejects_cross_type_keys_uppercase_hex_extra_top_keys_nulls_and_dups(self) -> None:
        c_null = _make_minimal_valid_canvas()
        c_null["edges"][0]["label"] = None
        self.assertTrue(validate_json_canvas_1_0(c_null))

        c_extra = _make_minimal_valid_canvas()
        c_extra["nodes"][1]["parentId"] = "a000000000000001"
        self.assertTrue(validate_json_canvas_1_0(c_extra))

        # Cross-type keys on text node
        for cross_key, cross_val in (("subpath", "#sec"), ("backgroundStyle", "cover")):
            c_cross = _make_minimal_valid_canvas()
            c_cross["nodes"][1][cross_key] = cross_val
            self.assertTrue(
                any("non-spec keys" in e for e in validate_json_canvas_1_0(c_cross)),
                f"Expected non-spec key failure for {cross_key!r} on text node",
            )

        # Extra top-level key
        c_top = _make_minimal_valid_canvas()
        c_top["meta"] = {"author": "test"}
        self.assertTrue(any("Top-level keys" in e for e in validate_json_canvas_1_0(c_top)))

        c_dup = _make_minimal_valid_canvas()
        c_dup["edges"][0]["id"] = "a000000000000001"
        self.assertTrue(any("Duplicate id" in e for e in validate_json_canvas_1_0(c_dup)))

        for bad_id in ("node-1", "D1A0000000000001"):
            c_badid = _make_minimal_valid_canvas()
            c_badid["nodes"][1]["id"] = bad_id
            self.assertTrue(validate_json_canvas_1_0(c_badid), f"Expected failure for id={bad_id!r}")

    def test_validators_never_crash_with_typeerror_on_non_scalar_inputs(self) -> None:
        # Canvas non-scalar mutations must return error strings, NEVER raise TypeError
        canvas_mutations = [
            lambda c: c["nodes"][1].__setitem__("type", ["text"]),
            lambda c: c["nodes"][0].__setitem__("backgroundStyle", ["cover"]),
            lambda c: c["edges"][0].__setitem__("fromNode", ["a000000000000002"]),
            lambda c: c["edges"][0].__setitem__("toNode", {"id": "a000000000000003"}),
            lambda c: c["edges"][0].__setitem__("toSide", {"side": "left"}),
            lambda c: c["edges"][0].__setitem__("fromEnd", ["arrow"]),
        ]
        for mutate in canvas_mutations:
            c = _make_minimal_valid_canvas()
            mutate(c)
            errs = validate_json_canvas_1_0(c)
            self.assertIsInstance(errs, list)
            self.assertTrue(errs, "Expected non-empty validation errors on non-scalar canvas field")

        # Wiki YAML non-scalar mutations and mixed int+str keys must NEVER raise TypeError
        fm_list_type = _make_minimal_valid_wiki_fm()
        fm_list_type["type"] = ["aporia"]
        fm_list_type["epistemic_status"] = {"v": "contested"}
        errs_fm = validate_wiki_frontmatter(fm_list_type)
        self.assertTrue(any("Invalid 'type'" in e for e in errs_fm), errs_fm)
        self.assertTrue(any("Invalid 'epistemic_status'" in e for e in errs_fm), errs_fm)

        fm_mixed_keys: dict[Any, Any] = _make_minimal_valid_wiki_fm()
        fm_mixed_keys[123] = "intkey"
        fm_mixed_keys["extra_str"] = "strkey"
        errs_mixed = validate_wiki_frontmatter(fm_mixed_keys)
        self.assertTrue(any("non-string keys" in e for e in errs_mixed), errs_mixed)

    def test_wiki_frontmatter_rejects_scoring_and_verdict_keys(self) -> None:
        for key, val in (("score", 90), ("winner", "Monk A"), ("confidence", 0.85)):
            fm = _make_minimal_valid_wiki_fm()
            fm[key] = val
            errs = validate_wiki_frontmatter(fm)
            self.assertTrue(any("Banned verdict/scoring" in e for e in errs), errs)

    def test_wiki_frontmatter_rejects_invalid_type_status_missing_key_and_non_list_sources(self) -> None:
        fm = _make_minimal_valid_wiki_fm()
        fm["type"] = "verdict"
        fm["epistemic_status"] = "truth"
        errs = validate_wiki_frontmatter(fm)
        self.assertTrue(any("Invalid 'type'" in e for e in errs), errs)
        self.assertTrue(any("Invalid 'epistemic_status'" in e for e in errs), errs)

        fm_missing = _make_minimal_valid_wiki_fm()
        del fm_missing["domain"]
        self.assertTrue(any("Missing required keys" in e for e in validate_wiki_frontmatter(fm_missing)))

        fm_bad_src = _make_minimal_valid_wiki_fm()
        fm_bad_src["sources"] = "raw/sources/foo.md"
        self.assertTrue(any("Field 'sources' must be a list" in e for e in validate_wiki_frontmatter(fm_bad_src)))

    def test_wiki_frontmatter_rejects_bad_tags_duplicates_and_bad_dates(self) -> None:
        for bad_tag in ("#hash", "1984", "2026/11", "---", "/", "/nested", "nested/", "a//b"):
            fm = _make_minimal_valid_wiki_fm()
            fm["tags"] = ["dialectica", bad_tag]
            errs = validate_wiki_frontmatter(fm)
            self.assertTrue(errs, f"Expected failure for Obsidian tag={bad_tag!r}")

        fm_dup_tags = _make_minimal_valid_wiki_fm()
        fm_dup_tags["tags"] = ["dialectica", "aporia", "aporia"]
        self.assertTrue(any("Duplicate tag" in e for e in validate_wiki_frontmatter(fm_dup_tags)))

        fm_dup_lenses = _make_minimal_valid_wiki_fm()
        fm_dup_lenses["lenses"] = ["L1-semiotic", "L1-semiotic"]
        self.assertTrue(any("Duplicate lens" in e for e in validate_wiki_frontmatter(fm_dup_lenses)))

        fm_bad_cal = _make_minimal_valid_wiki_fm()
        fm_bad_cal["created"] = "2026-02-30"
        self.assertTrue(any("valid calendar date" in e for e in validate_wiki_frontmatter(fm_bad_cal)))

        fm_order = _make_minimal_valid_wiki_fm()
        fm_order["created"] = "2026-11-28"
        fm_order["updated"] = "2025-01-01"
        self.assertTrue(any("cannot precede 'created'" in e for e in validate_wiki_frontmatter(fm_order)))

    def test_wiki_frontmatter_rejects_unquoted_obsidian_wikilink_list(self) -> None:
        raw_yaml = (
            "---\n"
            'title: "测试未加引号链接"\n'
            'slug: "unquoted-link-test"\n'
            "type: concept\n"
            "epistemic_status: contested\n"
            'domain: "AI"\n'
            "lenses:\n"
            "  - L1-semiotic\n"
            "sources:\n"
            "  - [[ai-neutral-tool-speech]]\n"
            "created: 2026-11-28\n"
            "updated: 2026-11-28\n"
            "tags:\n"
            "  - dialectica\n"
            "---\n"
        )
        parsed = parse_yaml_frontmatter_strict(raw_yaml)
        self.assertIsInstance(parsed["sources"][0], list)
        errs = validate_wiki_frontmatter(parsed)
        self.assertTrue(any("quote YAML wikilinks" in e for e in errs), errs)

    def test_wiki_frontmatter_rejects_malformed_and_duplicate_key_yaml(self) -> None:
        bad_yaml = "---\ntitle: \"unclosed quote\nslug: bad\n---\n"
        with self.assertRaises(ValueError):
            parse_yaml_frontmatter_strict(bad_yaml)

        dup_yaml = (
            "---\n"
            'title: "Clean Title"\n'
            'slug: "dup-key-test"\n'
            "type: verdict\n"
            "type: aporia\n"
            "epistemic_status: contested\n"
            'domain: "AI"\n'
            "lenses:\n"
            "  - L1-semiotic\n"
            "sources: []\n"
            "created: 2026-11-28\n"
            "updated: 2026-11-28\n"
            "tags:\n"
            "  - dialectica\n"
            "---\n"
        )
        with self.assertRaises(ValueError):
            parse_yaml_frontmatter_strict(dup_yaml)

    def test_gfm_table_hygiene_rejects_backtick_pipes_col_mismatch_fenced_md_and_tricky_links(self) -> None:
        # Clean baseline (outer + fenced markdown + escaped wikilink pipe) must pass
        good_md = (
            "Intro paragraph.\n\n"
            "| Field | Example |\n"
            "|---|---|\n"
            '| `sources` | `- "[[page]]"` and [[page\\|Alias]] |\n\n'
            "```markdown\n"
            "| A | B |\n"
            "|---|---|\n"
            "| x | [[p\\|alias]] |\n"
            "```\n"
        )
        self.assertEqual(check_markdown_table_hygiene(good_md), [])

        # Unescaped pipe INSIDE backticks (GFM §4.10 Ex. 200) must be caught!
        bad_backtick = (
            "\n| Field | Type | Desc |\n"
            "|---|---|---|\n"
            '| `sources` | list | `- "[[ai-neutral-tool-speech|AI 中立工具论陈述]]"` |\n'
        )
        errs_bt = check_markdown_table_hygiene(bad_backtick)
        self.assertTrue(errs_bt, "Expected unescaped pipe inside backticks to fail GFM table check")

        # Column count mismatch
        bad_cols = "\n| Col1 | Col2 |\n|---|---|\n| a | b | EXTRA |\n"
        self.assertTrue(any("column count mismatch" in e for e in check_markdown_table_hygiene(bad_cols)))

        # Unescaped wikilink pipe inside ```markdown fenced block
        bad_fenced = (
            "```markdown\n"
            "| Col1 | Col2 |\n"
            "|---|---|\n"
            "| a | [[page|alias]] |\n"
            "```\n"
        )
        self.assertTrue(check_markdown_table_hygiene(bad_fenced))

        # Tricky wikilink forms: [[a\b|Alias]], [[Page\|Alias|Extra]], and table without leading pipe
        for bad_row in (
            "\n| A | B |\n|---|---|\n| [[a\\b|Alias]] | ok |\n",
            "\n| A | B |\n|---|---|\n| [[Page\\|Alias|Extra]] | ok |\n",
            "\nA | B\n--- | ---\n[[Page|Alias]] | ok\n",
        ):
            self.assertTrue(check_markdown_table_hygiene(bad_row), f"Expected failure for {bad_row!r}")

        # Missing blank line above table
        no_blank = "Preceding line\n| A | B |\n|---|---|\n| 1 | 2 |\n"
        self.assertTrue(any("missing blank line" in e for e in check_markdown_table_hygiene(no_blank)))

    def test_url_validator_rejects_malformed_ipv6_empty_host_bad_ports_and_control_chars_without_crashing(
        self,
    ) -> None:
        # Must NEVER raise ValueError — must return non-empty validation error list for every malformed URL
        bad_urls: tuple[Any, ...] = (
            "https://[bad-ipv6",
            "https://[]",
            "https://:80",
            "https://user@",
            "https://user@:443",
            "https://example.com:99999",
            "https://example.com:abc",
            "https://example.com:-1",
            "https://example.com/\x00a",
            "https://example.com/\x1fa",
            "https://example.com/\x7fa",
            "",
            123,
            ["https://example.com"],
        )
        for bad_url in bad_urls:
            self.assertFalse(_is_valid_http_url(bad_url), f"Expected False for url={bad_url!r}")
            c = _make_minimal_valid_canvas()
            c["nodes"][2] = {
                "id": "a000000000000003",
                "type": "link",
                "x": 580,
                "y": 80,
                "width": 460,
                "height": 260,
                "url": bad_url,
            }
            errs = validate_json_canvas_1_0(c)
            self.assertIsInstance(errs, list)
            self.assertTrue(
                any("(link)" in e for e in errs),
                f"Expected link validation error (no crash) for url={bad_url!r}, got {errs}",
            )

        # Valid IPv6 and standard HTTPS URLs must still pass
        for good_url in (
            "https://[::1]:8080/path",
            "https://plato.stanford.edu/entries/ethics-ai/",
            "http://example.com:80/test?q=1#sec",
        ):
            self.assertTrue(_is_valid_http_url(good_url), f"Expected valid url={good_url!r}")

    def test_table_hygiene_hardened_for_unclosed_fences_closing_fence_blank_info_attrs_and_backticks(
        self,
    ) -> None:
        # 1a. Unclosed ```markdown fence with broken table -> catches BOTH unclosed fence AND broken table
        unclosed_md = "```markdown\n| A | B |\n|---|---|\n| 1 | [[page|alias]] |\n"
        errs_unclosed_md = check_markdown_table_hygiene(unclosed_md, "repro.md")
        self.assertTrue(
            any("unclosed fenced code block" in e for e in errs_unclosed_md),
            errs_unclosed_md,
        )
        self.assertTrue(
            any("unescaped wikilink pipe" in e for e in errs_unclosed_md),
            errs_unclosed_md,
        )

        # 1b. Unclosed ```text fence swallowing broken outer table -> catches unclosed fence (never [])
        unclosed_text = "```text\nunclosed\n\n| A | B |\n|---|---|\n| 1 | [[page|alias]] |\n"
        errs_unclosed_text = check_markdown_table_hygiene(unclosed_text, "repro.md")
        self.assertTrue(
            any("unclosed fenced code block" in e for e in errs_unclosed_text),
            errs_unclosed_text,
        )

        # 2. Zero blank line directly after closing ``` fence -> catches missing blank line
        no_blank_after_fence = "```text\nhello\n```\n| A | B |\n|---|---|\n| 1 | 2 |\n"
        errs_after_fence = check_markdown_table_hygiene(no_blank_after_fence, "repro.md")
        self.assertTrue(
            any("missing blank line above header" in e for e in errs_after_fence),
            errs_after_fence,
        )

        # 3. Valid CommonMark fence with info-string attributes -> ZERO false positives
        info_attr_fence = '```python title="example.py"\n| a | b |\n|---|---|\n| x | [[foo|bar]] |\n```\n'
        self.assertEqual(check_markdown_table_hygiene(info_attr_fence, "repro.md"), [])

        # Tilde fence & 4-backtick nested fence with info attributes -> ZERO false positives & proper stripping
        tilde_and_four = (
            '~~~python title="ex.py"\n| a | b |\n|---|---|\n| x | [[foo|bar]] |\n~~~\n\n'
            '````text attr=1\n```\n| a | b |\n|---|---|\n| x | [[foo|bar]] |\n```\n````\n'
        )
        self.assertEqual(check_markdown_table_hygiene(tilde_and_four, "repro.md"), [])
        self.assertNotIn("[[foo|bar]]", strip_fenced_blocks(tilde_and_four))

        # CommonMark §4.5: backtick fence info string containing backticks is NOT a fence opener
        inline_triple = "```foo`bar\n\n| A | B |\n|---|---|\n| 1 | 2 |\n"
        self.assertEqual(check_markdown_table_hygiene(inline_triple, "repro.md"), [])

        # 4. Per-cell unbalanced backtick in 2-column table where split happens to yield 2 cells
        unbalanced_2col = "\n| Col1 | Col2 |\n|---|---|\n| `a | b` |\n"
        errs_unbal = check_markdown_table_hygiene(unbalanced_2col, "repro.md")
        self.assertTrue(
            any("unbalanced inline backticks" in e for e in errs_unbal),
            errs_unbal,
        )

        # Valid double-backtick span wrapping single backtick in a cell must pass
        balanced_double_bt = "\n| Col1 | Col2 |\n|---|---|\n| ``a ` b`` | ok |\n"
        self.assertEqual(check_markdown_table_hygiene(balanced_double_bt, "repro.md"), [])

        # 5. Plain non-pipe text immediately following table without blank line
        trailing_text = "\n| A | B |\n|---|---|\n| 1 | 2 |\nPlain paragraph absorbed as 1-col row\n"
        errs_trail = check_markdown_table_hygiene(trailing_text, "repro.md")
        self.assertTrue(
            any("immediately follows table without blank line" in e for e in errs_trail),
            errs_trail,
        )

    def test_yaml_strict_rejects_non_string_key_coercion_and_nan_inf_values(self) -> None:
        bad_yamls = (
            '---\n123: bad\n"123": good\n---\n',
            '---\ntrue: bad\n"true": good\n---\n',
            "---\nnull: bad\n---\n",
            "---\ntitle: .nan\n---\n",
            "---\ntitle: .inf\n---\n",
            "---\ntitle: -.inf\n---\n",
        )
        for sample in bad_yamls:
            with self.assertRaises(ValueError, msg=f"Expected ValueError for YAML:\n{sample}"):
                parse_yaml_frontmatter_strict(sample)

    def test_vault_relpath_rejects_uri_windows_drive_dots_empty_segments_controls_and_outer_spaces(
        self,
    ) -> None:
        bad_paths: tuple[Any, ...] = (
            "file:///etc/passwd",
            "C:/Users/foo.md",
            "c:foo.md",
            ".",
            "..",
            "./a.md",
            "wiki/./a.md",
            "wiki//a.md",
            "wiki/   /a.md",
            "wiki/a.md\n",
            "wiki/a.md\r",
            "wiki/a\x00.md",
            "wiki/a\tb.md",
            " wiki/a.md ",
        )
        for bad_path in bad_paths:
            self.assertFalse(_is_valid_vault_relpath(bad_path), f"Expected False for path={bad_path!r}")
            c_file = _make_minimal_valid_canvas()
            c_file["nodes"][2]["file"] = bad_path
            errs_file = validate_json_canvas_1_0(c_file)
            self.assertTrue(
                any(".file" in e for e in errs_file),
                f"Expected .file rejection for {bad_path!r}, got {errs_file}",
            )
            c_bg = _make_minimal_valid_canvas()
            c_bg["nodes"][0]["background"] = bad_path
            errs_bg = validate_json_canvas_1_0(c_bg)
            self.assertTrue(
                any(".background" in e for e in errs_bg),
                f"Expected .background rejection for {bad_path!r}, got {errs_bg}",
            )

        # Valid vault-relative paths (including internal space in filename) must pass
        for good_path in (
            "wiki/aporias/ai-alignment-proxy-collapse.md",
            "raw/assets/diagram 01.png",
        ):
            self.assertTrue(_is_valid_vault_relpath(good_path), f"Expected valid path={good_path!r}")


class TestSourcingProtocol(unittest.TestCase):
    """Class 2: Validate dialectica/references/sourcing-protocol.md (F13, F14)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_bytes = SOURCING_PATH.read_bytes()
        cls.text = cls.raw_bytes.decode("utf-8")

    def test_exists_utf8_no_bom_no_todo(self) -> None:
        self.assertTrue(SOURCING_PATH.is_file())
        self.assertFalse(self.raw_bytes.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM forbidden")
        self.assertNotIn("[TODO:", self.text)
        self.assertNotIn("\r\n", self.text)

    def test_own_top_yaml_frontmatter_valid(self) -> None:
        fm_raw = extract_top_frontmatter(self.text)
        fm = parse_yaml_frontmatter_strict(fm_raw)
        self.assertEqual(fm.get("protocol_id"), "sourcing-protocol")
        self.assertEqual(fm.get("parent_skill"), "../SKILL.md")
        self.assertEqual(fm.get("paired_schema"), "wiki-schema.md")
        self.assertEqual(fm.get("lens_schema"), "dialectica-lens/v1")
        self.assertTrue(isinstance(fm.get("load_condition"), str) and fm["load_condition"].strip())

    def test_open_unbounded_resource_universe_clusters_and_non_exhaustive_disclaimer(self) -> None:
        for cid in ("**C1**", "**C2**", "**C3**", "**C4**", "**C5**", "**C6**", "**C7**", "**C8**", "**C∞**"):
            self.assertIn(cid, self.text, f"Missing compass cluster {cid}")
        self.assertRegex(self.text, r"非穷尽|Non-Exhaustive|绝非封闭白名单")
        self.assertRegex(self.text, r"在表不免检")
        self.assertRegex(self.text, r"缺表不拒斥")
        self.assertRegex(self.text, r"未列明学科.*四步")

    def test_three_binary_admission_gates_and_rules(self) -> None:
        self.assertIn("门禁一：非前现代门禁", self.text)
        self.assertIn("门禁二：结构杠杆门禁", self.text)
        self.assertIn("门禁三：化用优先与实证保真门禁", self.text)
        self.assertRegex(self.text, r"前现代与古典文本特则|Historical Text Rule")
        self.assertRegex(self.text, r"删除测试|Deletion Test")
        self.assertRegex(self.text, r"化用优先|Assimilation-First")
        for inst in (
            "instruments/01-semiotic-unpack.md",
            "instruments/02-mediation-trace.md",
            "instruments/03-immanent-break.md",
            "instruments/04-second-order.md",
            "instruments/05-reframe-engine.md",
            "instruments/06-electric-monks.md",
        ):
            self.assertIn(inst, self.text)

    def test_every_gate_has_worked_pass_and_fail_examples(self) -> None:
        g1 = re.search(r"### 3\.1 .*?(?=### 3\.2 )", self.text, flags=re.DOTALL)
        g2 = re.search(r"### 3\.2 .*?(?=### 3\.3 )", self.text, flags=re.DOTALL)
        g3 = re.search(r"### 3\.3 .*?(?=## 4\.)", self.text, flags=re.DOTALL)
        self.assertIsNotNone(g1, "Could not locate Gate 1 section")
        self.assertIsNotNone(g2, "Could not locate Gate 2 section")
        self.assertIsNotNone(g3, "Could not locate Gate 3 section")
        for idx, match in enumerate((g1, g2, g3), start=1):
            section = match.group(0)
            self.assertRegex(section, rf"PASS {idx}\.\d", f"Gate {idx} missing worked PASS example")
            self.assertRegex(section, rf"FAIL {idx}\.\d", f"Gate {idx} missing worked FAIL example")

    def test_four_tier_live_retrieval_ladder_endpoints(self) -> None:
        for required in (
            "https://plato.stanford.edu/entries/",
            "https://plato.stanford.edu/archives/",
            "https://plato.stanford.edu/entries/ethics-ai/",
            "https://iep.utm.edu/",
            "https://api.crossref.org/works",
            "https://api.openalex.org/works",
            "per-page",
            "80,000+",
            "https://openalex.org/settings/api",
            "https://export.arxiv.org/api/query",
            "https://philarchive.org/rec/{ID}",
            "https://philpapers.org/rec/{ID}",
            "en.wikisource.org",
            "archive.org",
            "www.marxists.org",
            "www.gutenberg.org",
            "ctext.org",
        ):
            self.assertIn(required, self.text, f"Missing Tier 1-4 detail: {required}")

    def test_dead_404_urls_banned_and_arxiv_2509_title_exact(self) -> None:
        for dead in (
            "plato.stanford.edu/entries/conceptual-engineering",
            "iep.utm.edu/speech-acts",
            "iep.utm.edu/pragmatism",
        ):
            self.assertNotIn(dead, self.text, f"Dead 404 URL must not appear: {dead}")
        self.assertIn(
            "Peacemaker or Troublemaker: How Sycophancy Shapes Multi-Agent Debate",
            self.text,
        )

    def test_rate_limits_cloudflare_403_and_preprint_caveats(self) -> None:
        self.assertRegex(self.text, r"<= 1 req / 3s")
        self.assertRegex(self.text, r"HTTP 403.*Cloudflare|cf-mitigated: challenge")
        self.assertIn("philarchive.org", self.text)
        self.assertRegex(self.text, r"arXiv 与 PhilArchive 均不是同行评审|NOT peer-reviewed")
        self.assertRegex(self.text, r"HTTP 429")
        self.assertRegex(self.text, r"HTTP 503")

    def test_four_epistemic_attribution_tags(self) -> None:
        for tag in (
            "[VERIFIED-QUOTE]",
            "[VERIFIED-PARAPHRASE]",
            "[MEMORY-CONCEPTUAL]",
            "[WORKING-ANALOGY]",
        ):
            self.assertIn(tag, self.text)
        self.assertRegex(self.text, r"零编造底线|严禁编造")

    def test_embedded_sources_json_snippet_valid(self) -> None:
        json_blocks = extract_fenced_blocks(self.text, "json")
        source_blocks = []
        for block in json_blocks:
            obj = json.loads(block)
            if isinstance(obj, dict) and "sources" in obj:
                source_blocks.append(obj)
        self.assertGreaterEqual(len(source_blocks), 1, "Expected embedded JSON sources[] snippet")

        seen_statuses: set[str] = set()
        for obj in source_blocks:
            sources = obj["sources"]
            self.assertIsInstance(sources, list)
            self.assertGreaterEqual(len(sources), 3)
            for entry in sources:
                self.assertIsInstance(entry, dict)
                extra = set(entry.keys()) - SOURCE_ENTRY_ALLOWED_KEYS
                self.assertEqual(extra, set(), f"Unknown source entry keys: {extra}")
                for field in ("author", "work", "year", "status", "note"):
                    self.assertIn(field, entry)
                    self.assertTrue(isinstance(entry[field], str) and entry[field].strip())
                self.assertIn(entry["status"], EPISTEMIC_STATUS_ENUMS)
                seen_statuses.add(entry["status"])

                if "url" in entry:
                    self.assertTrue(
                        _is_valid_http_url(entry["url"]),
                        f"Invalid url in sources[] entry: {entry['url']!r}",
                    )

                combined = f"{entry['work']} {entry['note']}"
                if entry["status"] == "MEMORY-CONCEPTUAL":
                    self.assertNotIn("url", entry, "MEMORY-CONCEPTUAL entry must not include a URL")
                    self.assertIsNone(re.search(r"10\.\d{4,9}/\S+", combined), "MEMORY-CONCEPTUAL must not include a DOI")
                    self.assertIsNone(re.search(r"arXiv:\d{4}\.\d{4,5}", combined, flags=re.IGNORECASE))
                    self.assertIsNone(re.search(r"\bp{1,2}\.\s*\d+|第\s*\d+\s*页", combined))
                if entry["status"] == "VERIFIED-PARAPHRASE":
                    url_lower = entry.get("url", "").lower()
                    if "arxiv.org" in url_lower or "philarchive.org" in url_lower or "arxiv:" in entry["work"].lower():
                        self.assertRegex(
                            combined,
                            r"preprint|预印本|EMNLP|ACL|NeurIPS|ICML|Journal|Press|published|已发表",
                            f"arXiv/PhilArchive VERIFIED-PARAPHRASE must disclose preprint or published venue: {combined}",
                        )
        self.assertEqual(seen_statuses, EPISTEMIC_STATUS_ENUMS)

    def test_gate3_self_consistency_and_subsection_numbering(self) -> None:
        # PASS 3.1 must cite live-verified Tier 1 SEP lacan anchor
        pass31 = re.search(r"PASS 3\.1.*?(?=PASS 3\.2)", self.text, flags=re.DOTALL)
        self.assertIsNotNone(pass31)
        self.assertIn("SEP", pass31.group(0))
        self.assertIn("lacan", pass31.group(0))
        # Cluster C8 must distinguish published EMNLP 2024 vs unrefereed arXiv preprints
        c8_line = next((ln for ln in self.text.splitlines() if "| **C8** |" in ln), "")
        self.assertTrue(c8_line, "Missing C8 row in compass table")
        self.assertIn("EMNLP 2024", c8_line)
        self.assertGreaterEqual(c8_line.count("未经同行评审预印本"), 2)
        # Continuous subsection numbering (2.1 -> 2.2, 4.1 -> 4.2)
        self.assertIn("### 2.1 ", self.text)
        self.assertIn("### 2.2 ", self.text)
        self.assertIn("### 4.1 ", self.text)
        self.assertIn("### 4.2 ", self.text)

    def test_no_premodern_scoring_verdict_rubric(self) -> None:
        self.assertRegex(self.text, r"反打分铁律|严禁.*量化评级")
        self.assertIsNone(re.search(r"总分\s*[:：]|得分\s*[:：]|/100|\bwin/loss rubric\b", self.text, flags=re.IGNORECASE))

    def test_platform_and_offline_degradation_matrix(self) -> None:
        for marker in (
            "Google Antigravity",
            "google_search",
            "read_url_content",
            "OpenAI Codex",
            "web_search",
            "`live`",
            "`cached`",
            "`disabled`",
            "离线",
            "raw/sources/",
        ):
            self.assertIn(marker, self.text, f"Missing degradation matrix token: {marker}")

    def test_relative_links_and_table_hygiene(self) -> None:
        stripped = strip_fenced_blocks(self.text)
        links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", stripped)
        self.assertTrue(links, "Expected relative links in sourcing-protocol.md")
        for target in links:
            if target.startswith(("http://", "https://")):
                continue
            self.assertFalse(target.startswith("/"), f"Absolute path link forbidden: {target}")
            self.assertNotIn("/home/", target)
            self.assertNotIn(".agents/skills/", target)
            self.assertFalse(target.startswith("references/"), f"Double-nested path forbidden: {target}")
            self.assertIn(target, FROZEN_RELATIVE_LINKS_FROM_REFERENCES, f"Unexpected relative target: {target}")
        _assert_table_hygiene(self, self.text, "sourcing-protocol.md")


class TestWikiSchema(unittest.TestCase):
    """Class 3: Validate dialectica/references/wiki-schema.md (F15, F16)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_bytes = WIKI_SCHEMA_PATH.read_bytes()
        cls.text = cls.raw_bytes.decode("utf-8")

    def test_exists_utf8_no_bom_no_todo(self) -> None:
        self.assertTrue(WIKI_SCHEMA_PATH.is_file())
        self.assertFalse(self.raw_bytes.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM forbidden")
        self.assertNotIn("[TODO:", self.text)
        self.assertNotIn("\r\n", self.text)

    def test_karpathy_core_vs_community_extensions_distinction(self) -> None:
        self.assertIn("llm-wiki.md", self.text)
        self.assertIn("Apr 2026", self.text)
        self.assertIn("confidence scoring", self.text)
        self.assertIn("Ebbinghaus decay", self.text)
        self.assertIn("LLM Wiki v2", self.text)
        self.assertIn("wiki/aporias/", self.text)

    def test_three_layers_and_wiki_subdirectories(self) -> None:
        for token in (
            "AGENTS.md",
            "raw/",
            "sources/",
            "dialogues/",
            "assets/",
            "wiki/",
            "index.md",
            "log.md",
            "concepts/",
            "mediations/",
            "aporias/",
            "reframings/",
            "canvases/",
            "不可变",
        ):
            self.assertIn(token, self.text, f"Missing vault structure token: {token}")

    def test_nav_files_and_grepable_log_entries_for_all_3_ops(self) -> None:
        self.assertIn("wiki/index.md", self.text)
        self.assertIn("wiki/log.md", self.text)
        log_matches = re.findall(
            r"^## \[\d{4}-\d{2}-\d{2}\] (ingest|query|lint) \| .+$",
            self.text,
            flags=re.MULTILINE,
        )
        self.assertEqual(set(log_matches), {"ingest", "query", "lint"}, f"Found ops: {log_matches}")

    def test_three_operations_and_anti_premodern_lint_checks(self) -> None:
        self.assertRegex(self.text, r"10–15|10-15")
        self.assertIn("复利回写", self.text)
        self.assertIn("RL-1", self.text)
        self.assertIn("RL-2", self.text)
        self.assertIn("RL-3", self.text)
        self.assertIn("RL-4", self.text)
        self.assertIn("RL-5", self.text)
        self.assertIn("RL-6", self.text)

    def test_all_embedded_yaml_frontmatter_blocks_strictly_valid_and_cover_all_5_types(self) -> None:
        yaml_blocks = extract_fenced_blocks(self.text, "yaml")
        self.assertGreaterEqual(len(yaml_blocks), 6, "Expected 1 canonical schema + 5 concrete page examples")

        concrete_types: set[str] = set()
        for idx, block in enumerate(yaml_blocks):
            parsed = parse_yaml_frontmatter_strict(block)
            is_template = parsed.get("slug") == "<kebab-slug>"
            errs = validate_wiki_frontmatter(parsed, allow_placeholders=is_template)
            self.assertEqual(errs, [], f"YAML block #{idx} failed validation: {errs}\n{block}")
            if not is_template:
                concrete_types.add(parsed["type"])

        self.assertEqual(
            concrete_types,
            WIKI_ALLOWED_TYPES,
            f"Concrete YAML examples must cover all 5 types, got {concrete_types}",
        )

    def test_obsidian_markdown_hygiene_rules(self) -> None:
        self.assertIn(r"[[Page\|Alias]]", self.text)
        self.assertIn("#1984", self.text)
        self.assertRegex(self.text, r"必须用双引号包裹|严禁在 YAML 中书写不加引号")
        for callout in ("> [!note]", "> [!question]", "> [!warning]"):
            self.assertIn(callout, self.text)
        self.assertRegex(self.text, r"基于文件名的 Wikilinks|文件名 stem")

    def test_no_unescaped_wikilink_pipes_in_markdown_tables(self) -> None:
        _assert_table_hygiene(self, self.text, "wiki-schema.md")

    def test_json_canvas_rules_and_unified_color_table(self) -> None:
        for token in (
            "JSON.stringify",
            "json.dumps",
            "^[0-9a-f]{16}$",
            "420px",
            '"3"',
            '"2"',
            '"1"',
            '"6"',
            '"4"',
            '"5"',
            '"#8C4A27"',
            '"#2C4D75"',
            "#B5432A",
            "#9A6515",
            "#256B52",
            "#2B547E",
            "#7A355B",
            "subpath",
        ):
            self.assertIn(token, self.text, f"Missing JSON Canvas rule/color token: {token}")

    def test_embedded_json_canvas_snippets_pass_strict_validator(self) -> None:
        json_blocks = extract_fenced_blocks(self.text, "json")
        canvas_blocks = []
        for block in json_blocks:
            obj = json.loads(block)
            if isinstance(obj, dict) and "nodes" in obj and "edges" in obj:
                canvas_blocks.append(obj)
        self.assertGreaterEqual(len(canvas_blocks), 1, "Expected embedded JSON Canvas snippet in wiki-schema.md")
        for idx, canvas in enumerate(canvas_blocks):
            errs = validate_json_canvas_1_0(
                canvas,
                require_all_4_types=True,
                min_cjk_width=420,
                min_sibling_gap=40,
                min_group_side_pad=40,
                min_group_top_pad=60,
            )
            self.assertEqual(errs, [], f"Embedded canvas #{idx} invalid: {errs}")
            link_urls = [n["url"] for n in canvas["nodes"] if n["type"] == "link"]
            self.assertIn("https://plato.stanford.edu/entries/ethics-ai/", link_urls)

    def test_no_obsidian_fallback_html_mermaid_and_summary_table(self) -> None:
        self.assertIn("../templates/dialectical-lens.html", self.text)
        mermaid_blocks = extract_fenced_blocks(self.text, "mermaid")
        self.assertGreaterEqual(len(mermaid_blocks), 1, "Expected fenced mermaid fallback diagram")
        self.assertIn("graph TD", mermaid_blocks[0])
        self.assertGreaterEqual(mermaid_blocks[0].count("subgraph "), 4)
        self.assertIn("[对齐代理崩塌](aporias/ai-alignment-proxy-collapse.md)", self.text)
        self.assertIn(r"[[ai-alignment-proxy-collapse\|对齐代理崩塌]]", self.text)

    def test_relative_links_clean_no_absolute_paths(self) -> None:
        stripped = strip_fenced_blocks(self.text)
        links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", stripped)
        self.assertTrue(links, "Expected relative links in wiki-schema.md")
        for target in links:
            if target.startswith(("http://", "https://")):
                continue
            self.assertFalse(target.startswith("/"), f"Absolute path link forbidden: {target}")
            self.assertNotIn("/home/", target)
            self.assertNotIn(".agents/skills/", target)
            self.assertFalse(target.startswith("references/"), f"Double-nested path forbidden: {target}")
            self.assertIn(target, FROZEN_RELATIVE_LINKS_FROM_REFERENCES, f"Unexpected relative target: {target}")

    def test_dead_404_urls_absent(self) -> None:
        for dead in (
            "plato.stanford.edu/entries/conceptual-engineering",
            "iep.utm.edu/speech-acts",
            "iep.utm.edu/pragmatism",
        ):
            self.assertNotIn(dead, self.text)


class TestSampleDialecticaCanvas(unittest.TestCase):
    """Class 4: Validate dialectica/demo/sample-dialectica.canvas (F16)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_bytes = SAMPLE_CANVAS_PATH.read_bytes()
        cls.raw_text = cls.raw_bytes.decode("utf-8")
        cls.canvas = json.loads(cls.raw_text)

    def test_exists_utf8_no_bom_parses_clean_json(self) -> None:
        self.assertTrue(SAMPLE_CANVAS_PATH.is_file())
        self.assertFalse(self.raw_bytes.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM forbidden")
        self.assertTrue(CJK_RE.search(self.raw_text), "Canvas should serialize CJK literally (ensure_ascii=False)")
        self.assertIsNone(re.search(r"\\u[4-9a-f][0-9a-f]{3}", self.raw_text, flags=re.IGNORECASE))

    def test_passes_strict_json_canvas_1_0_validator_all_4_types(self) -> None:
        errs = validate_json_canvas_1_0(
            self.canvas,
            require_all_4_types=True,
            min_cjk_width=420,
            min_sibling_gap=40,
            min_group_side_pad=40,
            min_group_top_pad=60,
        )
        self.assertEqual(errs, [], f"sample-dialectica.canvas failed strict validation:\n" + "\n".join(errs))

    def test_groups_precede_all_children_and_cover_4_zones(self) -> None:
        nodes = self.canvas["nodes"]
        self.assertEqual(len(nodes), 17)
        group_indices = [i for i, n in enumerate(nodes) if n["type"] == "group"]
        self.assertEqual(group_indices, [0, 1, 2, 3], "All 4 group nodes must occupy indices 0..3")
        self.assertEqual(nodes[0].get("color"), "5")
        self.assertEqual(nodes[2].get("color"), "6")
        self.assertEqual(nodes[3].get("color"), "4")

    def test_all_5_lenses_present_with_exact_contract_colors(self) -> None:
        expected = {
            "L1": "3",
            "L2": "2",
            "L3": "1",
            "L4": "6",
            "L5": "4",
        }
        text_nodes = [n for n in self.canvas["nodes"] if n["type"] == "text"]
        for lens_prefix, color in expected.items():
            matched = [n for n in text_nodes if f"### {lens_prefix} " in n["text"]]
            self.assertEqual(len(matched), 1, f"Expected exactly 1 card for {lens_prefix}")
            self.assertEqual(matched[0].get("color"), color, f"{lens_prefix} color mismatch")
            self.assertGreaterEqual(matched[0]["width"], 420)

    def test_dual_electric_monks_nodes_inside_m6_group(self) -> None:
        m6_group = self.canvas["nodes"][2]
        self.assertEqual(m6_group["type"], "group")
        self.assertEqual(m6_group["color"], "6")
        monk_a = next(n for n in self.canvas["nodes"] if n.get("color") == "#8C4A27")
        monk_b = next(n for n in self.canvas["nodes"] if n.get("color") == "#2C4D75")
        collision = next(
            n for n in self.canvas["nodes"]
            if n["type"] == "text" and "Phase 3" in n["text"]
        )
        self.assertEqual(collision.get("color"), "6")
        for child in (monk_a, monk_b, collision):
            self.assertTrue(_box_strictly_contains(m6_group, child), f"{child['id']} not inside M6 group")

    def test_file_nodes_valid_karpathy_wiki_paths_and_hash_subpaths(self) -> None:
        file_nodes = {n["file"]: n.get("subpath") for n in self.canvas["nodes"] if n["type"] == "file"}
        self.assertEqual(
            file_nodes,
            {
                "wiki/sources/ai-neutral-tool-speech.md": "#原文摘录",
                "wiki/aporias/ai-alignment-proxy-collapse.md": "#核心张力与内在崩塌",
            },
        )

    def test_link_nodes_point_to_verified_sep_entry(self) -> None:
        link_nodes = [n for n in self.canvas["nodes"] if n["type"] == "link"]
        self.assertGreaterEqual(len(link_nodes), 1)
        urls = [n["url"] for n in link_nodes]
        self.assertIn("https://plato.stanford.edu/entries/ethics-ai/", urls)

    def test_ai_alignment_theme_and_zero_scoreboard_patterns(self) -> None:
        all_strings = []
        for n in self.canvas["nodes"]:
            for k in ("text", "label"):
                if k in n:
                    all_strings.append(n[k])
        for e in self.canvas["edges"]:
            if "label" in e:
                all_strings.append(e["label"])
        blob = "\n".join(all_strings)
        self.assertIn("AI 对齐", blob)
        self.assertIn("中立", blob)
        forbidden = re.search(r"得分|胜出|/100|\bwinner\b|\bscore\s*:", blob, flags=re.IGNORECASE)
        self.assertIsNone(forbidden, f"Forbidden scoreboard/verdict pattern found: {forbidden}")

    def test_edges_connected_bidirectional_and_zero_orphan_cards(self) -> None:
        edges = self.canvas["edges"]
        self.assertEqual(len(edges), 15)
        bidir = [e for e in edges if e.get("fromEnd") == "arrow" and e.get("toEnd") == "arrow"]
        self.assertGreaterEqual(len(bidir), 1, "Expected at least one bidirectional tension edge")

        degree: dict[str, int] = {
            n["id"]: 0 for n in self.canvas["nodes"] if n["type"] != "group"
        }
        for idx, e in enumerate(edges):
            from_node = e.get("fromNode")
            to_node = e.get("toNode")
            self.assertIsInstance(
                from_node, str, f"edges[{idx}].fromNode must be str, got {from_node!r}"
            )
            self.assertIsInstance(
                to_node, str, f"edges[{idx}].toNode must be str, got {to_node!r}"
            )
            if from_node in degree:
                degree[from_node] += 1
            if to_node in degree:
                degree[to_node] += 1
        orphans = [nid for nid, d in degree.items() if d == 0]
        self.assertEqual(orphans, [], f"Orphan non-group cards found: {orphans}")

    def test_canonical_json_formatting_and_no_double_escaped_newlines(self) -> None:
        canonical = json.dumps(self.canvas, ensure_ascii=False, indent=2) + "\n"
        self.assertEqual(self.raw_text, canonical, "sample-dialectica.canvas must match canonical json.dumps formatting")
        for n in self.canvas["nodes"]:
            if n["type"] == "text":
                self.assertNotIn(r"\n", n["text"])
                self.assertIn("\n", n["text"])

    def test_l3_and_m6_citation_fidelity_and_headroom(self) -> None:
        l3 = next(n for n in self.canvas["nodes"] if n["id"] == "d1a2000000000003")
        self.assertGreaterEqual(l3["height"], 400, "Card L3 should have >= 400px height headroom")
        self.assertNotIn("2509.23055", l3["text"], "Card L3 must not misattribute MADS paper arXiv:2509.23055 to RLHF")
        self.assertIn("hegel-dialectics", l3["text"])
        self.assertIn("critical-theory", l3["text"])
        self.assertIn("Jaeggi", l3["text"])
        self.assertIn("[MEMORY-CONCEPTUAL]", l3["text"])

        m6_col = next(n for n in self.canvas["nodes"] if n["id"] == "d1a3000000000003")
        self.assertIn("arXiv:2509.23055", m6_col["text"])
        self.assertIn("未经同行评审预印本", m6_col["text"])
        self.assertIn("[VERIFIED-PARAPHRASE]", m6_col["text"])

    def test_zero_edge_crossings_across_all_15_edges(self) -> None:
        def _side_pt(node: dict[str, Any], side: str) -> tuple[float, float]:
            if side == "left":
                return (node["x"], node["y"] + node["height"] / 2.0)
            if side == "right":
                return (node["x"] + node["width"], node["y"] + node["height"] / 2.0)
            if side == "top":
                return (node["x"] + node["width"] / 2.0, node["y"])
            return (node["x"] + node["width"] / 2.0, node["y"] + node["height"])

        nmap = {n["id"]: n for n in self.canvas["nodes"]}
        non_groups = [n for n in self.canvas["nodes"] if n["type"] != "group"]
        for edge in self.canvas["edges"]:
            a, b = nmap[edge["fromNode"]], nmap[edge["toNode"]]
            p0 = _side_pt(a, edge["fromSide"])
            p3 = _side_pt(b, edge["toSide"])
            dx, dy = p3[0] - p0[0], p3[1] - p0[1]
            for other in non_groups:
                if other["id"] in (a["id"], b["id"]):
                    continue
                bx0, by0 = other["x"], other["y"]
                bx1, by1 = bx0 + other["width"], by0 + other["height"]
                for step in range(1, 200):
                    t = step / 200.0
                    x, y = p0[0] + t * dx, p0[1] + t * dy
                    self.assertFalse(
                        bx0 < x < bx1 and by0 < y < by1,
                        f"Edge {edge['id']} straight path crosses card {other['id']} at ({x:.1f}, {y:.1f})",
                    )


class TestCrossFileM3Consistency(unittest.TestCase):
    """Class 5: Cross-file consistency across all M3 deliverables."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.sourcing = SOURCING_PATH.read_text(encoding="utf-8")
        cls.wiki = WIKI_SCHEMA_PATH.read_text(encoding="utf-8")
        cls.canvas = json.loads(SAMPLE_CANVAS_PATH.read_text(encoding="utf-8"))

    def test_canvas_file_node_paths_and_subpaths_documented_in_wiki_schema(self) -> None:
        for node in self.canvas["nodes"]:
            if node["type"] == "file":
                self.assertIn(node["file"], self.wiki, f"File path missing in wiki-schema.md: {node['file']}")
                subpath = node.get("subpath", "")
                if subpath.startswith("#"):
                    heading_text = subpath[1:]
                    self.assertIn(
                        f"## {heading_text}",
                        self.wiki,
                        f"Heading '## {heading_text}' matching subpath {subpath!r} missing in wiki-schema.md",
                    )

    def test_epistemic_tags_aligned_between_wiki_schema_and_sourcing_protocol(self) -> None:
        for tag in (
            "[VERIFIED-QUOTE]",
            "[VERIFIED-PARAPHRASE]",
            "[MEMORY-CONCEPTUAL]",
            "[WORKING-ANALOGY]",
        ):
            self.assertIn(tag, self.sourcing)
            self.assertIn(tag, self.wiki)

    def test_sample_canvas_colors_documented_in_wiki_schema(self) -> None:
        used_colors = set()
        for item in self.canvas["nodes"] + self.canvas["edges"]:
            if "color" in item:
                used_colors.add(item["color"])
        for color in used_colors:
            self.assertIn(f'"{color}"', self.wiki, f"Color {color!r} used in canvas missing from wiki-schema.md")

    def test_wiki_schema_relative_refs_to_m3_siblings_exist_on_disk(self) -> None:
        refs_dir = WIKI_SCHEMA_PATH.parent
        for rel in ("sourcing-protocol.md", "../demo/sample-dialectica.canvas"):
            self.assertIn(rel, self.wiki)
            self.assertTrue((refs_dir / rel).resolve().is_file(), f"Missing sibling target on disk: {rel}")
        for rel in ("wiki-schema.md", "../demo/sample-dialectica.canvas"):
            self.assertIn(rel, self.sourcing)
            self.assertTrue((refs_dir / rel).resolve().is_file(), f"Missing sibling target on disk: {rel}")

    def test_embedded_mini_canvas_and_sample_canvas_share_sep_url_and_aporia_anchor(self) -> None:
        mini_canvases = [
            json.loads(b)
            for b in extract_fenced_blocks(self.wiki, "json")
            if "nodes" in json.loads(b) and "edges" in json.loads(b)
        ]
        self.assertGreaterEqual(len(mini_canvases), 1)
        mini = mini_canvases[0]
        mini_urls = {n["url"] for n in mini["nodes"] if n["type"] == "link"}
        sample_urls = {n["url"] for n in self.canvas["nodes"] if n["type"] == "link"}
        self.assertEqual(mini_urls, sample_urls)

        mini_files = {(n["file"], n.get("subpath")) for n in mini["nodes"] if n["type"] == "file"}
        sample_files = {(n["file"], n.get("subpath")) for n in self.canvas["nodes"] if n["type"] == "file"}
        self.assertTrue(mini_files.issubset(sample_files), f"{mini_files} not subset of {sample_files}")

    def test_portable_package_no_dev_scaffolding_leaks_or_latex_delimiter_hazards(self) -> None:
        deliverables = [
            ("sourcing-protocol.md", self.sourcing),
            ("wiki-schema.md", self.wiki),
            ("sample-dialectica.canvas", SAMPLE_CANVAS_PATH.read_text(encoding="utf-8")),
        ]
        for name, content in deliverables:
            for leak in DEV_SCAFFOLDING_FILENAMES:
                self.assertNotIn(
                    leak,
                    content,
                    f"Dev-only scaffolding reference {leak!r} leaked into portable skill file {name}",
                )
            self.assertNotIn(
                r"\$$",
                content,
                f"Ambiguous LaTeX '\\$$' math delimiter hazard found in {name}",
            )

    def test_sample_canvas_topologically_isomorphic_to_wiki_mermaid(self) -> None:
        mermaid_blocks = extract_fenced_blocks(self.wiki, "mermaid")
        self.assertGreaterEqual(len(mermaid_blocks), 1)
        diagram = mermaid_blocks[0]
        # Verify exact 4 subgraphs, 13 card nodes, and 15 edges mirroring sample-dialectica.canvas
        subgraphs = re.findall(r"^\s*subgraph\s+\w+\[", diagram, flags=re.MULTILINE)
        self.assertEqual(len(subgraphs), 4)
        mermaid_edges = re.findall(r"^\s*(\w+)\s+(-->|<-->)\|[^|]+\|\s*(\w+)\s*$", diagram, flags=re.MULTILINE)
        self.assertEqual(len(mermaid_edges), len(self.canvas["edges"]))

        mermaid_to_canvas_id = {
            "T_SRC": "d1a1000000000001",
            "F_SRC": "d1a1000000000002",
            "L_SEP": "d1a1000000000003",
            "T_L1": "d1a2000000000001",
            "T_L2": "d1a2000000000002",
            "T_L3": "d1a2000000000003",
            "T_L4": "d1a2000000000004",
            "T_L5": "d1a2000000000005",
            "T_MONK_A": "d1a3000000000001",
            "T_MONK_B": "d1a3000000000002",
            "T_COLLISION": "d1a3000000000003",
            "T_REFRAME": "d1a4000000000001",
            "F_APORIA": "d1a4000000000002",
        }
        mermaid_edge_set = {
            (mermaid_to_canvas_id[src], mermaid_to_canvas_id[dst], arrow == "<-->")
            for src, arrow, dst in mermaid_edges
        }
        canvas_edge_set = {
            (
                e["fromNode"],
                e["toNode"],
                e.get("fromEnd") == "arrow" and e.get("toEnd") == "arrow",
            )
            for e in self.canvas["edges"]
        }
        self.assertEqual(mermaid_edge_set, canvas_edge_set)


if __name__ == "__main__":
    unittest.main()
