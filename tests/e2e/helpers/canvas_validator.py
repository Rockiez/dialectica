"""Strict Obsidian JSON Canvas Spec 1.0 validator.

Shared verbatim between static tests on demo/sample-dialectica.canvas and live
Playwright tests on the HTML Dialectical Lens .canvas exporter.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from typing import Any

HEX16_RE = re.compile(r"^[0-9a-f]{16}$")
CANVAS_COLOR_RE = re.compile(r"^([1-6]|#[0-9A-Fa-f]{6})$")
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
CM_FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CM_FENCE_CLOSE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")
INLINE_CODE_STRIP_RE = re.compile(r"(?<!`)(`+)(?!`)(?:[^\n]*?)(?<!`)\1(?!`)")
WIN_PATH_CAND_RE = re.compile(
    r"(?<![A-Za-z0-9_])[A-Za-z]:\\[^\s\\/:*?\"<>|。，；：！？、「」『』（）]+"
    r"(?:(?:\\[^\s\\/:*?\"<>|。，；：！？、「」『』（）]+)+|\.[A-Za-z0-9]{1,8})"
)
LATEX_N_CMD_RE = re.compile(
    r"(?<![A-Za-z0-9_\\])\\(?:"
    r"nabla|napprox|natural|ncong|nearrow|negmedspace|negthickspace|negthinspace|neg|neq|ne|"
    r"newline|newcommand|newenvironment|newpage|newtheorem|nexists|ngeqslant|ngeq|ngtr|ni|"
    r"nleqslant|nleq|nless|nmid|nobreakspace|nobreak|noindent|nolimits|nonumber|normalfont|"
    r"normalsize|norm|notag|notin|not|nparallel|npreceq|nprec|nrightarrow|nRightarrow|"
    r"nleftarrow|nLeftarrow|nleftrightarrow|nLeftrightarrow|nshortmid|nshortparallel|nsim|"
    r"nsubseteqq|nsubseteq|nsucceq|nsucc|nsupseteqq|nsupseteq|ntrianglelefteq|ntriangleleft|"
    r"ntrianglerighteq|ntriangleright|nu|nvdash|nVdash|nvDash|nVDash|nwarrow"
    r")(?![A-Za-z])"
)

VALID_NODE_TYPES = frozenset({"text", "file", "link", "group"})
VALID_BG_STYLES = frozenset({"cover", "ratio", "repeat"})
VALID_SIDES = frozenset({"top", "right", "bottom", "left"})
VALID_ENDS = frozenset({"none", "arrow"})

COMMON_NODE_KEYS = frozenset({"id", "type", "x", "y", "width", "height", "color"})
ALLOWED_NODE_KEYS_BY_TYPE: dict[str, frozenset[str]] = {
    "text": COMMON_NODE_KEYS | {"text"},
    "file": COMMON_NODE_KEYS | {"file", "subpath"},
    "link": COMMON_NODE_KEYS | {"url"},
    "group": COMMON_NODE_KEYS | {"label", "background", "backgroundStyle"},
}
ALLOWED_EDGE_KEYS = frozenset(
    {
        "id",
        "fromNode",
        "toNode",
        "fromSide",
        "toSide",
        "fromEnd",
        "toEnd",
        "color",
        "label",
    }
)


def _is_strict_int(val: Any) -> bool:
    return type(val) is int


def _validate_color(val: Any, context: str, errors: list[str]) -> None:
    if not isinstance(val, str):
        errors.append(
            f"{context}.color must be a string ('1'-'6' or '#RRGGBB'), got {type(val).__name__}: {val!r}"
        )
        return
    if not CANVAS_COLOR_RE.fullmatch(val):
        errors.append(
            f"{context}.color must match '1'-'6' or '#RRGGBB', got {val!r}"
        )


def _no_duplicate_keys_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON object key {k!r}")
        obj[k] = v
    return obj


def _reject_json_constant(const: str) -> Any:
    raise ValueError(f"Non-standard JSON constant {const!r} is forbidden")


def _strip_cm_fenced_blocks(text: str) -> str:
    """Replace CommonMark §4.5 fenced code blocks (0..3 spaces, no ` in backtick info, >= len close) with empty lines."""
    out: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        if not in_fence:
            m = CM_FENCE_OPEN_RE.match(line)
            if m and (m.group(1)[0] == "~" or "`" not in m.group(2)):
                in_fence = True
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                out.append("")
                continue
            out.append(line)
        else:
            cm = CM_FENCE_CLOSE_RE.match(line)
            if cm and cm.group(1)[0] == fence_char and len(cm.group(1)) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            out.append("")
    return "\n".join(out)


def _strip_legit_win_paths(text: str) -> str:
    """Strip legitimate Windows paths while preserving label:\\n... newline-corruption patterns."""

    def _repl(m: re.Match[str]) -> str:
        tok = m.group(0)
        segs = tok[3:].split("\\")
        if any(len(seg) >= 2 and seg[0] == "n" and CJK_CHAR_RE.match(seg[1]) for seg in segs):
            return tok
        if any(seg.endswith(".") for seg in segs):
            return tok
        if (
            len(segs) >= 2
            and all(seg.startswith("n") for seg in segs)
            and not re.search(r"\.[A-Za-z0-9]{1,8}$", segs[-1])
        ):
            return tok
        return ""

    return WIN_PATH_CAND_RE.sub(_repl, text)


def has_double_escaped_newline(text: str) -> bool:
    """Detect literal double-escaped '\\n' newline corruption while allowing Windows paths, LaTeX macros, and inline code."""
    if "\\n" not in text:
        return False
    cleaned = _strip_cm_fenced_blocks(text)
    cleaned = INLINE_CODE_STRIP_RE.sub("", cleaned)
    cleaned = _strip_legit_win_paths(cleaned)
    cleaned = LATEX_N_CMD_RE.sub("", cleaned)
    return "\\n" in cleaned


def _validate_vault_relative_path(val: str, field_desc: str, errors: list[str]) -> None:
    if not val.strip() or val != val.strip():
        errors.append(f"{field_desc} must be a trimmed non-empty vault-relative path, got {val!r}")
        return
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in val):
        errors.append(f"{field_desc} must not contain control characters, got {val!r}")
        return
    if val.startswith("/") or "\\" in val or "://" in val or re.match(r"^[A-Za-z]:", val):
        errors.append(f"{field_desc} must be a clean forward-slash vault-relative path, got {val!r}")
        return
    parts = val.split("/")
    if any(p in ("", ".", "..") for p in parts):
        errors.append(f"{field_desc} must not contain empty segments or '.'/'..' path traversal, got {val!r}")


def validate_json_canvas_1_0(
    raw: bytes | str,
    *,
    require_cjk_width: bool = True,
    min_margin_px: int = 40,
    min_group_side_pad: int = 20,
    min_group_top_pad: int = 50,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate an Obsidian JSON Canvas 1.0 document strictly."""
    errors: list[str] = []
    parsed: dict[str, Any] = {}

    if isinstance(raw, bytes):
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append("Canvas JSON must not start with UTF-8 BOM")
            return False, errors, parsed
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"Canvas JSON is not valid UTF-8: {exc}")
            return False, errors, parsed
    else:
        if raw.startswith("\ufeff"):
            errors.append("Canvas JSON must not start with UTF-8 BOM")
            return False, errors, parsed
        text = raw

    try:
        data = json.loads(
            text,
            object_pairs_hook=_no_duplicate_keys_hook,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        errors.append(f"Invalid JSON syntax/structure: {exc}")
        return False, errors, parsed

    if not isinstance(data, dict):
        errors.append(f"Top-level JSON must be an object, got {type(data).__name__}")
        return False, errors, parsed

    parsed = data
    top_keys = set(data.keys())
    extra_top = sorted(top_keys - {"nodes", "edges"})
    if extra_top:
        errors.append(f"Unexpected top-level keys in canvas JSON: {extra_top}")
    if "nodes" not in data or not isinstance(data["nodes"], list):
        errors.append("Top-level 'nodes' must be present and be a JSON array")
    if "edges" not in data or not isinstance(data["edges"], list):
        errors.append("Top-level 'edges' must be present and be a JSON array")

    if errors:
        return False, errors, parsed

    nodes: list[Any] = data["nodes"]
    edges: list[Any] = data["edges"]

    seen_ids: set[str] = set()
    node_ids: set[str] = set()
    valid_nodes: list[tuple[int, dict[str, Any]]] = []

    for idx, node in enumerate(nodes):
        ctx = f"nodes[{idx}]"
        if not isinstance(node, dict):
            errors.append(f"{ctx} must be an object, got {type(node).__name__}")
            continue

        # Reject any explicit null values
        for k, v in node.items():
            if v is None:
                errors.append(f"{ctx}.{k} must not be null (omit optional keys instead)")

        nid = node.get("id")
        if not isinstance(nid, str) or not HEX16_RE.fullmatch(nid):
            errors.append(f"{ctx}.id must be a 16-char lowercase hex string, got {nid!r}")
        else:
            if nid in seen_ids:
                errors.append(f"{ctx}.id {nid!r} is duplicated across nodes/edges")
            seen_ids.add(nid)
            node_ids.add(nid)

        ntype = node.get("type")
        if not isinstance(ntype, str) or ntype not in VALID_NODE_TYPES:
            errors.append(f"{ctx}.type must be one of {sorted(VALID_NODE_TYPES)}, got {ntype!r}")
            continue

        allowed_keys = ALLOWED_NODE_KEYS_BY_TYPE[ntype]
        extra_keys = sorted(set(node.keys()) - allowed_keys)
        if extra_keys:
            errors.append(f"{ctx} ({ntype}) contains non-spec keys: {extra_keys}")

        geom_ok = True
        for gk in ("x", "y", "width", "height"):
            if gk not in node:
                errors.append(f"{ctx}.{gk} is required")
                geom_ok = False
            else:
                gv = node[gk]
                if not _is_strict_int(gv):
                    errors.append(
                        f"{ctx}.{gk} must be a strict integer (not float/bool/str), "
                        f"got {type(gv).__name__}: {gv!r}"
                    )
                    geom_ok = False
                elif gk in ("width", "height") and gv <= 0:
                    errors.append(f"{ctx}.{gk} must be > 0, got {gv}")
                    geom_ok = False

        if "color" in node and node["color"] is not None:
            _validate_color(node["color"], ctx, errors)

        if ntype == "text":
            tval = node.get("text")
            if not isinstance(tval, str) or not tval.strip():
                errors.append(f"{ctx}.text is required and must be a non-empty string")
            else:
                if has_double_escaped_newline(tval):
                    errors.append(
                        f"{ctx}.text contains literal double-escaped '\\\\n' instead of real newline"
                    )
                if require_cjk_width and geom_ok:
                    cjk_count = len(CJK_CHAR_RE.findall(tval))
                    if cjk_count >= 1 and node["width"] < 420:
                        errors.append(
                            f"{ctx} has {cjk_count} CJK char(s) requiring width >= 420px, "
                            f"got {node['width']}"
                        )
        elif ntype == "file":
            fval = node.get("file")
            if not isinstance(fval, str):
                errors.append(f"{ctx}.file is required and must be a non-empty string")
            else:
                _validate_vault_relative_path(fval, f"{ctx}.file", errors)
            if "subpath" in node and node["subpath"] is not None:
                sp = node["subpath"]
                if not isinstance(sp, str) or not sp.startswith("#") or not sp[1:].strip():
                    errors.append(
                        f"{ctx}.subpath must be a string starting with '#' followed by a non-whitespace target, got {sp!r}"
                    )
        elif ntype == "link":
            uval = node.get("url")
            if not isinstance(uval, str) or not uval.strip():
                errors.append(f"{ctx}.url is required and must be a non-empty string")
            elif any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in uval):
                errors.append(f"{ctx}.url must not contain whitespace or control chars: {uval!r}")
            else:
                try:
                    pu = urllib.parse.urlparse(uval)
                    hostname = pu.hostname
                    port = pu.port
                except ValueError as exc:
                    errors.append(
                        f"{ctx}.url contains invalid URL/port ({exc}): {uval!r}"
                    )
                else:
                    if pu.scheme.lower() not in ("http", "https") or not hostname:
                        errors.append(
                            f"{ctx}.url must be a valid http(s) URL with non-empty hostname, got {uval!r}"
                        )
                    elif port is not None and port == 0:
                        errors.append(
                            f"{ctx}.url contains invalid port 0: {uval!r}"
                        )
        elif ntype == "group":
            if "label" in node and node["label"] is not None:
                if not isinstance(node["label"], str):
                    errors.append(f"{ctx}.label must be a string")
                elif has_double_escaped_newline(node["label"]):
                    errors.append(
                        f"{ctx}.label contains literal double-escaped '\\\\n' instead of real newline"
                    )
            has_bg = False
            if "background" in node and node["background"] is not None:
                if not isinstance(node["background"], str):
                    errors.append(f"{ctx}.background must be a string")
                else:
                    _validate_vault_relative_path(node["background"], f"{ctx}.background", errors)
                    has_bg = bool(node["background"].strip())
            if "backgroundStyle" in node and node["backgroundStyle"] is not None:
                bs = node["backgroundStyle"]
                if not isinstance(bs, str) or bs not in VALID_BG_STYLES:
                    errors.append(
                        f"{ctx}.backgroundStyle must be one of {sorted(VALID_BG_STYLES)}, got {bs!r}"
                    )
                if not has_bg:
                    errors.append(
                        f"{ctx}.backgroundStyle requires a valid non-empty 'background' path"
                    )

        if geom_ok:
            valid_nodes.append((idx, node))

    group_entries = [(idx, n) for idx, n in valid_nodes if n["type"] == "group"]
    non_groups = [(idx, n) for idx, n in valid_nodes if n["type"] != "group"]

    # Group vs non-group geometry: strict containment, z-index, padding, and external margin
    for g_idx, g in group_entries:
        gx1, gy1 = g["x"], g["y"]
        gx2, gy2 = gx1 + g["width"], gy1 + g["height"]
        req_top_pad = min_group_top_pad if (isinstance(g.get("label"), str) and g["label"].strip()) else min_group_side_pad
        for c_idx, c in non_groups:
            cx1, cy1 = c["x"], c["y"]
            cx2, cy2 = cx1 + c["width"], cy1 + c["height"]
            intersects = not (cx2 <= gx1 or gx2 <= cx1 or cy2 <= gy1 or gy2 <= cy1)
            if intersects:
                fully_inside = gx1 <= cx1 and gy1 <= cy1 and cx2 <= gx2 and cy2 <= gy2
                if g_idx > c_idx:
                    errors.append(
                        f"Z-index violation: group {g.get('id')} at nodes[{g_idx}] appears AFTER "
                        f"enclosed/intersecting child {c.get('id')} at nodes[{c_idx}]"
                    )
                if not fully_inside:
                    errors.append(
                        f"Group boundary straddling/overflow: child {c.get('id')} at nodes[{c_idx}] "
                        f"partially overflows group {g.get('id')} at nodes[{g_idx}]"
                    )
                else:
                    if cx1 - gx1 < min_group_side_pad:
                        errors.append(
                            f"Insufficient group left padding ({cx1 - gx1}px < {min_group_side_pad}px) "
                            f"for child {c.get('id')} inside group {g.get('id')}"
                        )
                    if gx2 - cx2 < min_group_side_pad:
                        errors.append(
                            f"Insufficient group right padding ({gx2 - cx2}px < {min_group_side_pad}px) "
                            f"for child {c.get('id')} inside group {g.get('id')}"
                        )
                    if cy1 - gy1 < req_top_pad:
                        errors.append(
                            f"Insufficient group top padding ({cy1 - gy1}px < {req_top_pad}px) "
                            f"for child {c.get('id')} inside group {g.get('id')}"
                        )
                    if gy2 - cy2 < min_group_side_pad:
                        errors.append(
                            f"Insufficient group bottom padding ({gy2 - cy2}px < {min_group_side_pad}px) "
                            f"for child {c.get('id')} inside group {g.get('id')}"
                        )
            else:
                dx = max(0, max(cx1 - gx2, gx1 - cx2))
                dy = max(0, max(cy1 - gy2, gy1 - cy2))
                sep = max(dx, dy)
                if min_margin_px > 0 and sep < min_margin_px:
                    errors.append(
                        f"Insufficient margin ({sep}px < {min_margin_px}px) between external node "
                        f"nodes[{c_idx}] ({c.get('id')}) and group nodes[{g_idx}] ({g.get('id')})"
                    )

    # Group vs group geometry: disallow identical/partial overlap, enforce z-index for nested groups, enforce sibling gap
    for i in range(len(group_entries)):
        g1_idx, g1 = group_entries[i]
        g1x1, g1y1 = g1["x"], g1["y"]
        g1x2, g1y2 = g1x1 + g1["width"], g1y1 + g1["height"]
        for j in range(i + 1, len(group_entries)):
            g2_idx, g2 = group_entries[j]
            g2x1, g2y1 = g2["x"], g2["y"]
            g2x2, g2y2 = g2x1 + g2["width"], g2y1 + g2["height"]
            if (g1x1, g1y1, g1x2, g1y2) == (g2x1, g2y1, g2x2, g2y2):
                errors.append(
                    f"Identical overlapping groups: nodes[{g1_idx}] ({g1.get('id')}) and "
                    f"nodes[{g2_idx}] ({g2.get('id')})"
                )
                continue
            g1_encloses_g2 = g1x1 <= g2x1 and g1y1 <= g2y1 and g2x2 <= g1x2 and g2y2 <= g1y2
            g2_encloses_g1 = g2x1 <= g1x1 and g2y1 <= g1y1 and g1x2 <= g2x2 and g1y2 <= g2y2
            if g1_encloses_g2:
                if g1_idx > g2_idx:
                    errors.append(
                        f"Z-index violation: outer group {g1.get('id')} at nodes[{g1_idx}] appears AFTER "
                        f"inner group {g2.get('id')} at nodes[{g2_idx}]"
                    )
            elif g2_encloses_g1:
                if g2_idx > g1_idx:
                    errors.append(
                        f"Z-index violation: outer group {g2.get('id')} at nodes[{g2_idx}] appears AFTER "
                        f"inner group {g1.get('id')} at nodes[{g1_idx}]"
                    )
            else:
                dx = max(0, max(g2x1 - g1x2, g1x1 - g2x2))
                dy = max(0, max(g2y1 - g1y2, g1y1 - g2y2))
                sep = max(dx, dy)
                if dx == 0 and dy == 0:
                    errors.append(
                        f"Partially overlapping sibling groups: nodes[{g1_idx}] ({g1.get('id')}) and "
                        f"nodes[{g2_idx}] ({g2.get('id')})"
                    )
                elif min_margin_px > 0 and sep < min_margin_px:
                    errors.append(
                        f"Insufficient margin ({sep}px < {min_margin_px}px) between sibling groups "
                        f"nodes[{g1_idx}] ({g1.get('id')}) and nodes[{g2_idx}] ({g2.get('id')})"
                    )

    # Zero sibling overlap with >= min_margin_px gap between all non-group nodes.
    for i in range(len(non_groups)):
        idx_a, a = non_groups[i]
        ax1, ay1 = a["x"], a["y"]
        ax2, ay2 = ax1 + a["width"], ay1 + a["height"]
        for j in range(i + 1, len(non_groups)):
            idx_b, b = non_groups[j]
            bx1, by1 = b["x"], b["y"]
            bx2, by2 = bx1 + b["width"], by1 + b["height"]
            dx = max(0, max(bx1 - ax2, ax1 - bx2))
            dy = max(0, max(by1 - ay2, ay1 - by2))
            sep = max(dx, dy)
            if dx == 0 and dy == 0:
                errors.append(
                    f"Sibling node overlap between nodes[{idx_a}] ({a.get('id')}) and "
                    f"nodes[{idx_b}] ({b.get('id')})"
                )
            elif min_margin_px > 0 and sep < min_margin_px:
                errors.append(
                    f"Insufficient sibling margin ({sep}px < {min_margin_px}px) between "
                    f"nodes[{idx_a}] ({a.get('id')}) and nodes[{idx_b}] ({b.get('id')})"
                )

    # Edge validation
    for idx, edge in enumerate(edges):
        ctx = f"edges[{idx}]"
        if not isinstance(edge, dict):
            errors.append(f"{ctx} must be an object, got {type(edge).__name__}")
            continue

        for k, v in edge.items():
            if v is None:
                errors.append(f"{ctx}.{k} must not be null (omit optional keys instead)")

        extra_keys = sorted(set(edge.keys()) - ALLOWED_EDGE_KEYS)
        if extra_keys:
            errors.append(f"{ctx} contains non-spec keys: {extra_keys}")

        eid = edge.get("id")
        if not isinstance(eid, str) or not HEX16_RE.fullmatch(eid):
            errors.append(f"{ctx}.id must be a 16-char lowercase hex string, got {eid!r}")
        else:
            if eid in seen_ids:
                errors.append(f"{ctx}.id {eid!r} collides with an existing node/edge ID")
            seen_ids.add(eid)

        from_node = edge.get("fromNode")
        to_node = edge.get("toNode")
        if not isinstance(from_node, str) or from_node not in node_ids:
            errors.append(f"{ctx}.fromNode references unknown node ID: {from_node!r}")
        if not isinstance(to_node, str) or to_node not in node_ids:
            errors.append(f"{ctx}.toNode references unknown node ID: {to_node!r}")
        if isinstance(from_node, str) and isinstance(to_node, str) and from_node == to_node:
            errors.append(f"{ctx} is a forbidden self-loop edge (fromNode == toNode == {from_node!r})")

        for sk in ("fromSide", "toSide"):
            if sk in edge and edge[sk] is not None:
                sv = edge[sk]
                if not isinstance(sv, str) or sv not in VALID_SIDES:
                    errors.append(f"{ctx}.{sk} must be one of {sorted(VALID_SIDES)}, got {sv!r}")

        for ek in ("fromEnd", "toEnd"):
            if ek in edge and edge[ek] is not None:
                ev = edge[ek]
                if not isinstance(ev, str) or ev not in VALID_ENDS:
                    errors.append(f"{ctx}.{ek} must be one of {sorted(VALID_ENDS)}, got {ev!r}")

        if "color" in edge and edge["color"] is not None:
            _validate_color(edge["color"], ctx, errors)

        if "label" in edge and edge["label"] is not None:
            if not isinstance(edge["label"], str):
                errors.append(f"{ctx}.label must be a string")
            elif has_double_escaped_newline(edge["label"]):
                errors.append(
                    f"{ctx}.label contains literal double-escaped '\\\\n' instead of real newline"
                )

    return len(errors) == 0, errors, parsed
