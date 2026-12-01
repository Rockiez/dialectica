#!/usr/bin/env python3
"""Comprehensive static & headless Playwright E2E unit tests for Milestone M4.

Covers Features F17–F24 and Interface Contracts #4, #5, #6 from PROJECT.md:
  - /home/antigravity/dialectica/templates/dialectical-lens.html
  - /home/antigravity/dialectica/demo/dialectical-lens-demo.html

Run with:
  /opt/pyenv/shims/python3 -m unittest -v /home/antigravity/tests/unit/test_m4_lens_ui.py
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import threading
import unittest
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

WORKSPACE = Path("/home/antigravity")
TEMPLATE_PATH = WORKSPACE / "dialectica" / "templates" / "dialectical-lens.html"
DEMO_PATH = WORKSPACE / "dialectica" / "demo" / "dialectical-lens-demo.html"

REQUIRED_41_TESTIDS = [
    "case-selector",
    "tab-lens",
    "tab-map",
    "tab-monks",
    "tab-studio",
    "lens-toggle-1",
    "lens-toggle-2",
    "lens-toggle-3",
    "lens-toggle-4",
    "lens-toggle-5",
    "lens-toggle-all",
    "lens-clear-all",
    "source-passage",
    "inspector-panel",
    "inspector-prev",
    "inspector-next",
    "tension-map-svg",
    "map-zoom-in",
    "map-zoom-out",
    "map-zoom-reset",
    "map-node-detail",
    "electric-monks-panel",
    "studio-panel",
    "studio-json-input",
    "studio-import-btn",
    "studio-error",
    "studio-copy-json-btn",
    "studio-title-input",
    "studio-text-input",
    "studio-quote-input",
    "studio-lens-select",
    "studio-summary-input",
    "studio-create-btn",
    "export-wiki-btn",
    "export-canvas-btn",
    "export-modal",
    "export-textarea",
    "export-copy-btn",
    "export-download-btn",
    "export-close-btn",
    "theme-toggle",
]

ALLOWED_XML_NS = {
    "http://www.w3.org/2000/svg",
    "http://www.w3.org/1999/xlink",
}

CANONICAL_WIKI_LENSES = {
    "L1-semiotic",
    "L2-mediation",
    "L3-immanent",
    "L4-second-order",
    "L5-reframe",
}

VALID_EPISTEMIC_STATUS = {"situated", "contested", "provisional", "reframed"}
VALID_WIKI_TYPES = {"source", "concept", "mediation", "aporia", "reframing"}
VALID_CITATION_STATUS = {
    "VERIFIED-QUOTE",
    "VERIFIED-PARAPHRASE",
    "MEMORY-CONCEPTUAL",
    "WORKING-ANALOGY",
}
VALID_CATEGORIES = {"signifier", "mediator", "tension", "observer", "reframe"}
VALID_POLARITIES = {"mediates", "tension", "undermines", "blindspot", "reframes"}

ANTI_PREMODERN_FORBIDDEN_RE = re.compile(
    r"(\b\d+\s*/\s*10\b|\b\d+\s*分(?!钟)|打分|评分|得分|胜出|获胜方|败北|"
    r"双方都有道理|各打五十大板|取长补短|各有利弊|\bWinner\b|\bScorecard\b)"
)

HEX16_RE = re.compile(r"^[0-9a-f]{16}$")
CANVAS_COLOR_RE = re.compile(r"^(?:[1-6]|#[0-9A-Fa-f]{6})$")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ASCII_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class _DocumentPartsParser(HTMLParser):
    """Stdlib HTMLParser extracting titles, styles, scripts, and tag attributes."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.titles: list[str] = []
        self.style_blocks: list[str] = []
        self.json_blocks: list[tuple[dict[str, str | None], str]] = []
        self.exec_scripts: list[tuple[dict[str, str | None], str]] = []
        self.tags_with_attrs: list[tuple[str, dict[str, str | None]]] = []
        self._capture_tag: str | None = None
        self._capture_attrs: dict[str, str | None] = {}
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        self.tags_with_attrs.append((t, attr_map))
        if t in ("title", "style", "script"):
            self._capture_tag = t
            self._capture_attrs = attr_map
            self._buf = []

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        self.tags_with_attrs.append((t, attr_map))

    def handle_data(self, data: str) -> None:
        if self._capture_tag is not None:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self._capture_tag == t:
            content = "".join(self._buf)
            if t == "title":
                self.titles.append(content)
            elif t == "style":
                self.style_blocks.append(content)
            elif t == "script":
                stype = (self._capture_attrs.get("type") or "").strip().lower()
                if stype == "application/json":
                    self.json_blocks.append((self._capture_attrs, content))
                else:
                    self.exec_scripts.append((self._capture_attrs, content))
            self._capture_tag = None
            self._capture_attrs = {}
            self._buf = []


def extract_html_parts(html_text: str) -> _DocumentPartsParser:
    parser = _DocumentPartsParser()
    parser.feed(html_text)
    parser.close()
    return parser


def check_interval_overlaps_across_lenses(case_obj: dict[str, Any]) -> int:
    """Resolve annotation ranges per paragraph and count distinct multi-lens overlap runs."""
    para_map = {p["id"]: p["text"] for p in case_obj["sourcePassage"]["paragraphs"]}
    overlaps = 0
    for pid, text in para_map.items():
        resolved: list[tuple[int, int, int]] = []
        for ann in case_obj.get("annotations", []):
            if ann.get("paragraphId") != pid:
                continue
            quote = ann.get("quote", "")
            if not quote:
                continue
            s = ann.get("startOffset")
            e = ann.get("endOffset")
            if isinstance(s, int) and isinstance(e, int) and 0 <= s < e <= len(text) and text[s:e] == quote:
                resolved.append((s, e, int(ann["lens"])))
            else:
                idx = text.find(quote)
                if idx != -1:
                    resolved.append((idx, idx + len(quote), int(ann["lens"])))
        if not resolved:
            continue
        bounds = sorted({0, len(text)} | {pt for s, e, _ in resolved for pt in (s, e)})
        for i in range(len(bounds) - 1):
            b0, b1 = bounds[i], bounds[i + 1]
            if b1 <= b0:
                continue
            lenses = {lv for s, e, lv in resolved if s <= b0 and e >= b1}
            if len(lenses) >= 2:
                overlaps += 1
    return overlaps


def parse_yaml_frontmatter(md_text: str) -> tuple[dict[str, Any], dict[str, Any], str]:
    """Extract byte-0 YAML frontmatter, parse via /usr/bin/python3 PyYAML and cross-verify via /usr/bin/yq."""
    if not md_text.startswith("---\n"):
        raise AssertionError("Wiki markdown must start at byte 0 with '---\\n'")
    end_idx = md_text.find("\n---\n", 4)
    if end_idx == -1:
        raise AssertionError("Wiki markdown missing closing '\\n---\\n' frontmatter delimiter")
    fm_raw = md_text[4:end_idx]
    body = md_text[end_idx + 5 :]

    py_probe = (
        "import json, sys, yaml\n"
        "raw = sys.stdin.read()\n"
        "data = yaml.safe_load(raw)\n"
        "if not isinstance(data, dict):\n"
        "    raise SystemExit('Frontmatter did not parse as dict')\n"
        "types = {}\n"
        "for k, v in data.items():\n"
        "    if isinstance(v, list):\n"
        "        types[k] = ['list', [type(x).__name__ for x in v]]\n"
        "    else:\n"
        "        types[k] = type(v).__name__\n"
        "print(json.dumps({'data': data, 'types': types}, ensure_ascii=False, default=str))\n"
    )
    proc = subprocess.run(
        ["/usr/bin/python3", "-c", py_probe],
        input=fm_raw,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"PyYAML failed to parse frontmatter: {proc.stderr}\nRAW:\n{fm_raw}")
    parsed_bundle = json.loads(proc.stdout)

    yq_proc = subprocess.run(
        ["/usr/bin/yq", "."],
        input=fm_raw,
        text=True,
        capture_output=True,
        check=False,
    )
    if yq_proc.returncode != 0:
        raise AssertionError(f"yq failed to parse frontmatter: {yq_proc.stderr}\nRAW:\n{fm_raw}")
    yq_data = json.loads(yq_proc.stdout)
    if not isinstance(yq_data, dict):
        raise AssertionError(f"yq did not parse frontmatter as dict:\nRAW:\n{fm_raw}")
    if isinstance(yq_data.get("tags"), list):
        for yq_tag in yq_data["tags"]:
            if type(yq_tag) is not str:
                raise AssertionError(
                    f"yq parsed frontmatter tag {yq_tag!r} as non-str ({type(yq_tag).__name__})\nRAW:\n{fm_raw}"
                )

    return parsed_bundle["data"], parsed_bundle["types"], body


def _parse_css_rgba(color_str: str) -> tuple[float, float, float, float]:
    s = color_str.strip()
    fpat = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"

    def _c255(tok: str) -> float:
        return max(0.0, min(255.0, float(tok[:-1]) / 100.0 * 255.0)) if tok.endswith("%") else max(0.0, min(255.0, float(tok)))

    def _cunit(tok: str) -> float:
        return max(0.0, min(1.0, float(tok[:-1]) / 100.0)) if tok.endswith("%") else max(0.0, min(1.0, float(tok)))

    def _alp(tok: str | None) -> float:
        if tok is None:
            return 1.0
        return max(0.0, min(1.0, float(tok[:-1]) / 100.0 if tok.endswith("%") else float(tok)))

    m = re.match(
        rf"rgba?\(\s*({fpat}%?)\s*[,\s]\s*({fpat}%?)\s*[,\s]\s*({fpat}%?)(?:\s*[,/]\s*({fpat}%?))?\s*\)",
        s,
        re.I,
    )
    if m:
        return (_c255(m.group(1)), _c255(m.group(2)), _c255(m.group(3)), _alp(m.group(4)))

    ms = re.match(
        rf"color\(\s*srgb\s+({fpat}%?)\s+({fpat}%?)\s+({fpat}%?)(?:\s*/\s*({fpat}%?))?\s*\)",
        s,
        re.I,
    )
    if ms:
        return (_cunit(ms.group(1)) * 255.0, _cunit(ms.group(2)) * 255.0, _cunit(ms.group(3)) * 255.0, _alp(ms.group(4)))

    raise AssertionError(f"Unexpected CSS color format: {color_str!r}")


def _composite_rgba(
    fg: tuple[float, float, float, float],
    bg: tuple[float, float, float],
) -> tuple[float, float, float]:
    r, g, b, a = fg
    br, bg_c, bb = bg
    return (r * a + br * (1.0 - a), g * a + bg_c * (1.0 - a), b * a + bb * (1.0 - a))


def _relative_luminance(rgb: tuple[float, float, float]) -> float:
    def _lin(ch: float) -> float:
        s = max(0.0, min(255.0, ch)) / 255.0
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _wcag_contrast(fg_rgb: tuple[float, float, float], bg_rgb: tuple[float, float, float]) -> float:
    l1 = _relative_luminance(fg_rgb)
    l2 = _relative_luminance(bg_rgb)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def measure_live_element_contrast(page: Any, selector: str) -> dict[str, Any]:
    """Resolve live alpha-composited foreground/background contrast, font size, font family & opacity."""
    raw = page.evaluate(
        """(sel) => {
            const el = document.querySelector(sel);
            if (!el) return null;
            const cs = getComputedStyle(el);
            const layers = [];
            let cur = el;
            let effOpacity = 1.0;
            while (cur && cur.nodeType === 1) {
                const s = getComputedStyle(cur);
                layers.push({ bg: s.backgroundColor, opacity: parseFloat(s.opacity || '1') });
                effOpacity *= parseFloat(s.opacity || '1');
                cur = cur.parentElement;
            }
            return {
                color: cs.color,
                opacity: parseFloat(cs.opacity || '1'),
                effOpacity,
                fontSize: parseFloat(cs.fontSize),
                fontFamily: cs.fontFamily,
                borderTopStyle: cs.borderTopStyle,
                layers: layers.reverse(),
            };
        }""",
        selector,
    )
    if raw is None:
        raise AssertionError(f"Element not found for contrast check: {selector}")

    # Composite backgrounds from root (white canvas base) down to element
    bg_rgb: tuple[float, float, float] = (255.0, 255.0, 255.0)
    for layer in raw["layers"]:
        r, g, b, a = _parse_css_rgba(layer["bg"])
        eff_a = a * float(layer["opacity"])
        if eff_a > 0.0:
            bg_rgb = _composite_rgba((r, g, b, eff_a), bg_rgb)

    fr, fg, fb, fa = _parse_css_rgba(raw["color"])
    eff_fg_alpha = fa * float(raw["effOpacity"])
    fg_rgb = _composite_rgba((fr, fg, fb, eff_fg_alpha), bg_rgb)
    ratio = _wcag_contrast(fg_rgb, bg_rgb)
    return {
        "ratio": ratio,
        "fg_rgb": fg_rgb,
        "bg_rgb": bg_rgb,
        "color": raw["color"],
        "opacity": raw["opacity"],
        "fontSize": raw["fontSize"],
        "fontFamily": raw["fontFamily"],
        "borderTopStyle": raw["borderTopStyle"],
    }


def _make_static_files_handler(routes: dict[str, bytes]) -> type[BaseHTTPRequestHandler]:
    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            payload = routes.get(path)
            if payload is None:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    return _Handler


def validate_wiki_markdown(
    tc: unittest.TestCase,
    md_text: str,
    expected_title: str,
    expect_full_5_lenses: bool = True,
    expect_monks: bool = True,
) -> None:
    """Enforce all PROJECT.md #4 Karpathy LLM Wiki Markdown invariants."""
    data, types, body = parse_yaml_frontmatter(md_text)

    required_keys = {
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
    tc.assertTrue(required_keys.issubset(set(data.keys())), f"Missing frontmatter keys: {required_keys - set(data.keys())}")

    forbidden_keys = {"lenses_applied", "score", "winner", "rating", "grade", "verdict"}
    tc.assertEqual(set(data.keys()) & forbidden_keys, set(), f"Forbidden frontmatter keys present: {set(data.keys()) & forbidden_keys}")

    tc.assertEqual(data["title"], expected_title)
    tc.assertEqual(types["title"], "str")
    tc.assertRegex(data["slug"], ASCII_SLUG_RE)
    tc.assertEqual(data["type"], "reframing")
    tc.assertIn(data["type"], VALID_WIKI_TYPES)
    tc.assertIn(data["epistemic_status"], VALID_EPISTEMIC_STATUS)
    tc.assertIsInstance(data["domain"], str)
    tc.assertTrue(len(data["domain"].strip()) > 0)

    tc.assertIsInstance(data["lenses"], list)
    tc.assertTrue(len(data["lenses"]) >= 1)
    for lv in data["lenses"]:
        tc.assertIn(lv, CANONICAL_WIKI_LENSES)
    if expect_full_5_lenses:
        tc.assertEqual(set(data["lenses"]), CANONICAL_WIKI_LENSES)

    tc.assertIsInstance(data["sources"], list)
    tc.assertRegex(str(data["created"]), ISO_DATE_RE)
    tc.assertRegex(str(data["updated"]), ISO_DATE_RE)

    tc.assertIsInstance(data["tags"], list)
    tc.assertIn("dialectica", data["tags"])
    tc.assertEqual(types["tags"][0], "list")
    for raw_tag, raw_type in zip(data["tags"], types["tags"][1]):
        tc.assertEqual(raw_type, "str", f"Tag {raw_tag!r} parsed as non-str YAML type {raw_type}")
        tc.assertFalse(raw_tag.startswith("#"), f"Tag should not start with #: {raw_tag}")
        tc.assertIsNotNone(re.search(r"[^\d]", raw_tag), f"Obsidian numeric-only tag forbidden: {raw_tag}")
        tc.assertNotRegex(raw_tag, r"\s", f"Tag cannot contain whitespace: {raw_tag}")

    # Body structural assertions
    tc.assertIn(f"# {expected_title}", body)
    for code in ("### L1", "### L2", "### L3", "### L4", "### L5"):
        tc.assertIn(code, body)
    tc.assertIn("[[", body)
    tc.assertIn("]]", body)
    if expect_monks:
        tc.assertIn("## 双电子僧侣隔离对撞", body)
        tc.assertIn("第三阶段", body)
    tc.assertRegex(body, r"## \[\d{4}-\d{2}-\d{2}\] (?:ingest|query|lint) \| ")

    # Table hygiene: blank line before tables & escaped aliased wikilinks inside table rows
    body_lines = body.splitlines()
    for idx, line in enumerate(body_lines):
        if line.startswith("|"):
            tc.assertIsNone(
                re.search(r"\[\[[^\[\]|\\]+\|[^\[\]]+\]\]", line),
                f"Unescaped wikilink alias pipe inside Markdown table row: {line}",
            )
            if idx > 0 and not body_lines[idx - 1].startswith("|"):
                tc.assertEqual(
                    body_lines[idx - 1].strip(),
                    "",
                    f"Missing blank line before Markdown table header at line {idx + 1}: {line}",
                )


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
        if any(len(seg) >= 2 and seg[0] == "n" and CJK_RE.match(seg[1]) for seg in segs):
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


def validate_json_canvas(
    tc: unittest.TestCase,
    raw_json_str: str,
    expect_full_preset_colors: bool = True,
) -> dict[str, Any]:
    """Enforce ALL 10 Obsidian JSON Canvas 1.0 mathematical invariants (PROJECT.md #5)."""
    data = json.loads(raw_json_str)
    tc.assertIsInstance(data, dict)
    tc.assertEqual(set(data.keys()), {"nodes", "edges"})
    nodes = data["nodes"]
    edges = data["edges"]
    tc.assertIsInstance(nodes, list)
    tc.assertIsInstance(edges, list)
    tc.assertTrue(len(nodes) >= 2, "Canvas must contain at least 2 nodes")

    generic_node_keys = {"id", "type", "x", "y", "width", "height", "color"}
    type_extra_keys = {
        "text": {"text"},
        "file": {"file", "subpath"},
        "link": {"url"},
        "group": {"label", "background", "backgroundStyle"},
    }
    allowed_edge_keys = {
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
    valid_sides = {"top", "right", "bottom", "left"}
    valid_ends = {"none", "arrow"}
    valid_bg_styles = {"cover", "ratio", "repeat"}

    all_ids: list[str] = []
    node_ids: set[str] = set()
    groups: list[tuple[int, dict[str, Any]]] = []
    cards: list[tuple[int, dict[str, Any]]] = []

    for idx, n in enumerate(nodes):
        tc.assertIsInstance(n, dict)
        for k, v in n.items():
            tc.assertIsNotNone(v, f"Null value forbidden on node[{idx}].{k}")

        nid = n.get("id")
        tc.assertIs(type(nid), str)
        tc.assertRegex(nid, HEX16_RE)
        all_ids.append(nid)
        node_ids.add(nid)

        ntype = n.get("type")
        tc.assertIn(ntype, type_extra_keys)
        allowed = generic_node_keys | type_extra_keys[ntype]
        extra = set(n.keys()) - allowed
        tc.assertEqual(extra, set(), f"Non-spec keys on node {nid}: {extra}")

        for geom_key in ("x", "y", "width", "height"):
            gv = n.get(geom_key)
            tc.assertIs(type(gv), int, f"node[{idx}].{geom_key} must be strict int, got {type(gv).__name__}")
        tc.assertGreater(n["width"], 0)
        tc.assertGreater(n["height"], 0)

        if "color" in n:
            col = n["color"]
            tc.assertIs(type(col), str, f"node[{idx}].color must be string, got {type(col).__name__}")
            tc.assertRegex(col, CANVAS_COLOR_RE)

        if ntype == "text":
            txt = n.get("text")
            tc.assertIs(type(txt), str)
            tc.assertFalse(
                has_double_escaped_newline(txt),
                f"Double-escaped literal \\\\n found in text node {nid}",
            )
            if CJK_RE.search(txt):
                tc.assertGreaterEqual(n["width"], 420, f"CJK card {nid} width {n['width']} < 420px")
            cards.append((idx, n))
        elif ntype == "file":
            tc.assertIs(type(n.get("file")), str)
            if "subpath" in n:
                tc.assertIs(type(n["subpath"]), str)
                tc.assertTrue(n["subpath"].startswith("#"))
            cards.append((idx, n))
        elif ntype == "link":
            tc.assertIs(type(n.get("url")), str)
            cards.append((idx, n))
        elif ntype == "group":
            if "label" in n:
                tc.assertIs(type(n["label"]), str)
                tc.assertFalse(
                    has_double_escaped_newline(n["label"]),
                    f"Double-escaped literal \\\\n found in group {nid}.label",
                )
            if "backgroundStyle" in n:
                tc.assertIn(n["backgroundStyle"], valid_bg_styles)
            groups.append((idx, n))

    # Z-index & group enclosure with padding
    for gi, g in groups:
        for ci, c in cards:
            intersects = not (
                c["x"] + c["width"] <= g["x"]
                or g["x"] + g["width"] <= c["x"]
                or c["y"] + c["height"] <= g["y"]
                or g["y"] + g["height"] <= c["y"]
            )
            if intersects:
                tc.assertLess(gi, ci, f"Group {g['id']} (idx {gi}) must precede child {c['id']} (idx {ci})")
                tc.assertGreaterEqual(c["x"], g["x"] + 20, f"Left padding < 20 on {c['id']} inside {g['id']}")
                tc.assertLessEqual(c["x"] + c["width"], g["x"] + g["width"] - 20, f"Right padding < 20 on {c['id']}")
                tc.assertGreaterEqual(c["y"], g["y"] + 50, f"Top label clearance < 50 on {c['id']} inside {g['id']}")
                tc.assertLessEqual(c["y"] + c["height"], g["y"] + g["height"] - 20, f"Bottom padding < 20 on {c['id']}")

    # Group-vs-group disjointness >= 40px
    for i in range(len(groups)):
        _, a = groups[i]
        for j in range(i + 1, len(groups)):
            _, b = groups[j]
            gap_x = max(b["x"] - (a["x"] + a["width"]), a["x"] - (b["x"] + b["width"]))
            gap_y = max(b["y"] - (a["y"] + a["height"]), a["y"] - (b["y"] + b["height"]))
            tc.assertGreaterEqual(max(gap_x, gap_y), 40, f"Groups {a['id']} and {b['id']} overlap or margin < 40px")

    # Non-group sibling AABB disjointness >= 40px
    for i in range(len(cards)):
        _, a = cards[i]
        for j in range(i + 1, len(cards)):
            _, b = cards[j]
            gap_x = max(b["x"] - (a["x"] + a["width"]), a["x"] - (b["x"] + b["width"]))
            gap_y = max(b["y"] - (a["y"] + a["height"]), a["y"] - (b["y"] + b["height"]))
            tc.assertGreaterEqual(
                max(gap_x, gap_y),
                40,
                f"Cards {a['id']} and {b['id']} overlap or margin < 40px (gap_x={gap_x}, gap_y={gap_y})",
            )

    # Edge invariants
    for ei, e in enumerate(edges):
        tc.assertIsInstance(e, dict)
        for k, v in e.items():
            tc.assertIsNotNone(v, f"Null value forbidden on edge[{ei}].{k}")
        extra_e = set(e.keys()) - allowed_edge_keys
        tc.assertEqual(extra_e, set(), f"Non-spec keys on edge[{ei}]: {extra_e}")
        eid = e.get("id")
        tc.assertIs(type(eid), str)
        tc.assertRegex(eid, HEX16_RE)
        all_ids.append(eid)
        tc.assertIn(e.get("fromNode"), node_ids, f"Dangling fromNode on edge {eid}")
        tc.assertIn(e.get("toNode"), node_ids, f"Dangling toNode on edge {eid}")
        tc.assertNotEqual(e["fromNode"], e["toNode"], f"Self-loop edge {eid}")
        if "fromSide" in e:
            tc.assertIn(e["fromSide"], valid_sides)
        if "toSide" in e:
            tc.assertIn(e["toSide"], valid_sides)
        if "fromEnd" in e:
            tc.assertIn(e["fromEnd"], valid_ends)
        if "toEnd" in e:
            tc.assertIn(e["toEnd"], valid_ends)
        if "color" in e:
            tc.assertIs(type(e["color"]), str)
            tc.assertRegex(e["color"], CANVAS_COLOR_RE)
        if "label" in e:
            tc.assertIs(type(e["label"]), str)
            tc.assertFalse(
                has_double_escaped_newline(e["label"]),
                f"Double-escaped literal \\\\n found in edge {eid}.label",
            )

    # Global uniqueness across nodes U edges
    tc.assertEqual(len(all_ids), len(set(all_ids)), "Duplicate 16-char hex IDs found across nodes U edges")

    # PROJECT.md #5 reconciled color mapping check on full presets
    if expect_full_preset_colors:
        text_nodes = [n for _, n in cards if n["type"] == "text"]
        def find_color_by_prefix(marker: str) -> str | None:
            for tn in text_nodes:
                if marker in tn["text"]:
                    return tn.get("color")
            return None

        tc.assertEqual(find_color_by_prefix("## 原文材料"), "5")
        tc.assertEqual(find_color_by_prefix("### L1 ·"), "3")
        tc.assertEqual(find_color_by_prefix("### L2 ·"), "2")
        tc.assertEqual(find_color_by_prefix("### L3 ·"), "1")
        tc.assertEqual(find_color_by_prefix("### L4 ·"), "6")
        tc.assertEqual(find_color_by_prefix("### L5 ·"), "4")
        tc.assertEqual(find_color_by_prefix("电子僧侣甲"), "#8C4A27")
        tc.assertEqual(find_color_by_prefix("电子僧侣乙"), "#2C4D75")
        tc.assertEqual(find_color_by_prefix("### 第三阶段"), "6")
        monk_groups = [g for _, g in groups if "双电子僧侣" in g.get("label", "")]
        tc.assertEqual(len(monk_groups), 1)
        tc.assertEqual(monk_groups[0].get("color"), "6")

    return data


class TestM4StaticContracts(unittest.TestCase):
    """Fast static invariants: UTF-8, zero-CDN, node --check, engine parity, schema & presets."""

    def test_01_files_exist_utf8_no_bom_and_doctype(self) -> None:
        for path in (TEMPLATE_PATH, DEMO_PATH):
            self.assertTrue(path.is_file(), f"Missing deliverable: {path}")
            raw = path.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM forbidden in {path}")
            text = raw.decode("utf-8")
            self.assertTrue(text.startswith("<!DOCTYPE html>"), f"Missing DOCTYPE in {path}")
            self.assertIn('<meta charset="UTF-8">', text)
            self.assertIn('<meta name="viewport"', text)

            parts = extract_html_parts(text)
            self.assertEqual(len(parts.titles), 1)
            self.assertEqual(len(parts.style_blocks), 1)
            self.assertEqual(len(parts.json_blocks), 1)
            self.assertEqual(len(parts.exec_scripts), 1)

            # Verify all 41 required data-testid hooks exist and are unique in HTML markup
            testids = [attrs["data-testid"] for _, attrs in parts.tags_with_attrs if attrs.get("data-testid")]
            self.assertEqual(len(testids), len(set(testids)), f"Duplicate data-testid in {path}")
            missing = [tid for tid in REQUIRED_41_TESTIDS if tid not in testids]
            self.assertEqual(missing, [], f"Missing required data-testid in {path}: {missing}")

    def test_02_zero_external_cdn_assets_and_no_root_override(self) -> None:
        remote_url_re = re.compile(r"https?://[^\s'\"`)]+", re.I)
        css_remote_re = re.compile(r"url\s*\(\s*['\"]?\s*(?:https?:)?//", re.I)
        forbidden_js_apis = re.compile(
            r"\b(fetch|XMLHttpRequest|importScripts|EventSource|WebSocket|sendBeacon|"
            r"innerHTML|outerHTML|insertAdjacentHTML|localStorage|sessionStorage)\b|"
            r"document\.write\b|crypto\.randomUUID\b|document\.cookie\b|"
            r"history\.(?:pushState|replaceState)\b|new\s+Image\b|\bimport\s*\("
        )

        for path in (TEMPLATE_PATH, DEMO_PATH):
            text = path.read_text(encoding="utf-8")
            parts = extract_html_parts(text)

            # Pass 1: HTML tag/attribute audit
            for tag, attrs in parts.tags_with_attrs:
                if tag == "script":
                    self.assertNotIn("src", attrs, f"External <script src> forbidden in {path}")
                if tag == "link":
                    self.assertNotIn("href", attrs, f"<link href> forbidden in {path}")
                self.assertNotIn(tag, {"base", "iframe", "object", "embed"})
                if tag == "meta":
                    self.assertNotEqual((attrs.get("http-equiv") or "").lower(), "refresh")
                if tag in {"img", "audio", "video", "source", "image", "feimage"}:
                    for attr_name in ("src", "href", "xlink:href"):
                        val = attrs.get(attr_name) or ""
                        self.assertNotRegex(val, r"^(?:https?:)?//", f"Remote media asset forbidden: {val}")
                style_attr = attrs.get("style") or ""
                self.assertNotRegex(style_attr, css_remote_re)

            # Pass 2: <style> audit
            for css in parts.style_blocks:
                self.assertNotRegex(css, re.compile(r"@import\b", re.I))
                self.assertNotRegex(css, css_remote_re)
                self.assertNotRegex(css, re.compile(r":root\b"), f":root selector forbidden in {path}")
                self.assertNotRegex(css, re.compile(r"\b100vh\b", re.I), f"100vh trap forbidden in {path}")

            # Pass 3: Executable <script> audit
            for _, js in parts.exec_scripts:
                self.assertIsNone(
                    forbidden_js_apis.search(js),
                    f"Forbidden API/sink found in {path}: {forbidden_js_apis.findall(js)}",
                )
                for url_match in remote_url_re.findall(js):
                    self.assertIn(
                        url_match,
                        ALLOWED_XML_NS,
                        f"Disallowed remote URL in executable JS ({path}): {url_match}",
                    )
                self.assertNotIn("console.error", js, f"console.error should not be called in {path}")

    def test_03_inline_js_node_syntax_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            for path in (TEMPLATE_PATH, DEMO_PATH):
                parts = extract_html_parts(path.read_text(encoding="utf-8"))
                self.assertEqual(len(parts.exec_scripts), 1)
                js_file = Path(tmpdir) / f"{path.stem}.js"
                js_file.write_text(parts.exec_scripts[0][1], encoding="utf-8")
                res = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True, check=False)
                self.assertEqual(res.returncode, 0, f"node --check failed for {path}: {res.stderr}")

    def test_04_byte_identical_engine_parity(self) -> None:
        tpl_text = TEMPLATE_PATH.read_text(encoding="utf-8")
        demo_text = DEMO_PATH.read_text(encoding="utf-8")

        def normalize_engine_only(html_str: str) -> str:
            out = re.sub(r"<title>.*?</title>", "<title>__TITLE__</title>", html_str, count=1, flags=re.S)
            out = re.sub(
                r'<script type="application/json" id="dialectica-data">.*?</script>',
                '<script type="application/json" id="dialectica-data">__DATA__</script>',
                out,
                count=1,
                flags=re.S,
            )
            return out

        self.assertEqual(
            normalize_engine_only(tpl_text),
            normalize_engine_only(demo_text),
            "Template and Demo must be 100% byte-identical outside <title> and <script id='dialectica-data'>",
        )

        tpl_parts = extract_html_parts(tpl_text)
        demo_parts = extract_html_parts(demo_text)
        self.assertEqual(tpl_parts.style_blocks, demo_parts.style_blocks)
        self.assertEqual(tpl_parts.exec_scripts, demo_parts.exec_scripts)
        self.assertNotEqual(tpl_parts.titles, demo_parts.titles)

    def test_05_embedded_json_schema_presets_and_anti_premodern(self) -> None:
        tpl_parts = extract_html_parts(TEMPLATE_PATH.read_text(encoding="utf-8"))
        demo_parts = extract_html_parts(DEMO_PATH.read_text(encoding="utf-8"))

        tpl_raw_json = tpl_parts.json_blocks[0][1]
        demo_raw_json = demo_parts.json_blocks[0][1]
        self.assertNotIn("</script", tpl_raw_json.lower())
        self.assertNotIn("</script", demo_raw_json.lower())

        tpl_data = json.loads(tpl_raw_json)
        demo_data = json.loads(demo_raw_json)

        self.assertEqual(tpl_data["schemaVersion"], "dialectica-lens/v1")
        self.assertEqual(demo_data["schemaVersion"], "dialectica-lens/v1")
        self.assertEqual(len(tpl_data["cases"]), 1)
        self.assertEqual(len(demo_data["cases"]), 3)
        self.assertEqual(
            [c["id"] for c in demo_data["cases"]],
            ["ai-alignment-tool", "meritocracy-fairness", "attention-free-choice"],
        )

        # Validate Template starter case
        st = tpl_data["cases"][0]
        self.assertEqual({a["lens"] for a in st["annotations"]}, {1, 2, 3, 4, 5})
        self.assertGreaterEqual(check_interval_overlaps_across_lenses(st), 1)
        self.assertGreaterEqual(len(st["tensionMap"]["nodes"]), 5)
        self.assertGreaterEqual(len(st["tensionMap"]["edges"]), 5)
        self.assertIsNotNone(st["electricMonks"])
        self.assertGreaterEqual(len(st["reframePrompts"]), 3)

        # Validate all 3 Demo presets strictly against F18
        for c in demo_data["cases"]:
            paras = c["sourcePassage"]["paragraphs"]
            self.assertEqual(len(paras), 3, f"Preset {c['id']} must have 3 paragraphs")
            pmap = {p["id"]: p["text"] for p in paras}
            for p in paras:
                self.assertRegex(p["text"], CJK_RE)

            anns = c["annotations"]
            self.assertGreaterEqual(len(anns), 10, f"Preset {c['id']} needs >= 10 annotations")
            counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
            for a in anns:
                self.assertIn(a["lens"], counts)
                counts[a["lens"]] += 1
                p_text = pmap[a["paragraphId"]]
                self.assertEqual(p_text[a["startOffset"] : a["endOffset"]], a["quote"])
                self.assertTrue(len(a["sources"]) >= 1)
                for src in a["sources"]:
                    self.assertIn(src["status"], VALID_CITATION_STATUS)
            for lv, cnt in counts.items():
                self.assertGreaterEqual(cnt, 2, f"Preset {c['id']} lens {lv} has < 2 annotations")

            overlaps = check_interval_overlaps_across_lenses(c)
            self.assertGreaterEqual(overlaps, 2, f"Preset {c['id']} needs >= 2 multi-lens overlaps")

            nodes = c["tensionMap"]["nodes"]
            edges = c["tensionMap"]["edges"]
            self.assertGreaterEqual(len(nodes), 7)
            self.assertGreaterEqual(len(edges), 8)
            node_ids = {n["id"] for n in nodes}
            for n in nodes:
                self.assertIn(n["category"], VALID_CATEGORIES)
                self.assertIn(n["lens"], {1, 2, 3, 4, 5})
            for e in edges:
                self.assertIn(e["from"], node_ids)
                self.assertIn(e["to"], node_ids)
                self.assertIn(e["polarity"], VALID_POLARITIES)

            em = c["electricMonks"]
            for req in ("seedQuestion", "isolationMode", "isolationNotice", "monkA", "monkB", "collision"):
                self.assertTrue(em.get(req), f"Missing electricMonks.{req} in {c['id']}")
            for mkey in ("monkA", "monkB"):
                for fkey in ("name", "paradigm", "coreThesis", "steelmanMoves", "acceptedCosts", "stressBoundary"):
                    self.assertTrue(em[mkey].get(fkey))
            for ckey in ("irreducibleAxes", "sharedHiddenPremises", "immanentFractures", "reframedQuestions"):
                self.assertTrue(len(em["collision"].get(ckey, [])) >= 1)

            self.assertGreaterEqual(len(c["reframePrompts"]), 3)
            self.assertTrue(c["wikiMeta"]["slug"])
            self.assertIn("dialectica", c["wikiMeta"]["tags"])

            # Anti-premodern strictness on Dialectica analytical outputs (annotations + electricMonks + reframePrompts)
            analytical_blob = json.dumps(
                {
                    "annotations": c["annotations"],
                    "electricMonks": c["electricMonks"],
                    "reframePrompts": c["reframePrompts"],
                },
                ensure_ascii=False,
            )
            hits = ANTI_PREMODERN_FORBIDDEN_RE.findall(analytical_blob)
            self.assertEqual(hits, [], f"Anti-premodern violation in {c['id']}: {hits}")
            own_prose_blob = json.dumps(
                {
                    "annotations": [{k: v for k, v in a.items() if k != "quote"} for a in c["annotations"]],
                    "electricMonks": c["electricMonks"],
                    "reframePrompts": c["reframePrompts"],
                },
                ensure_ascii=False,
            )
            self.assertNotIn("本质上", own_prose_blob, f"Colloquial essentialist phrase in {c['id']} analytical prose")
            self.assertNotIn("一次 四十分钟", analytical_blob, f"Stray ASCII space typo in {c['id']}")

        tpl_analytical_blob = json.dumps(
            {
                "annotations": [{k: v for k, v in a.items() if k != "quote"} for a in st["annotations"]],
                "electricMonks": st["electricMonks"],
                "reframePrompts": st["reframePrompts"],
            },
            ensure_ascii=False,
        )
        self.assertNotIn("本质上", tpl_analytical_blob, "Colloquial essentialist phrase in template analytical prose")


class TestM4PlaywrightE2E(unittest.TestCase):
    """Live headless Playwright Chromium tests across Template, Demo, desktop/mobile & sandboxed iframe."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._pw = sync_playwright().start()
        cls._browser = cls._pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._browser.close()
        cls._pw.stop()

    def _open_page(
        self,
        url: str | None = None,
        *,
        html_content: str | None = None,
        viewport: tuple[int, int] = (1440, 900),
        init_script: str | None = None,
        reduced_motion: str | None = None,
    ):
        ctx_kwargs: dict[str, Any] = {
            "viewport": {"width": viewport[0], "height": viewport[1]},
            "accept_downloads": True,
        }
        if reduced_motion is not None:
            ctx_kwargs["reduced_motion"] = reduced_motion
        context = self._browser.new_context(**ctx_kwargs)
        if init_script:
            context.add_init_script(init_script)
        page = context.new_page()
        tracker = {"console_errors": [], "page_errors": [], "external_requests": []}
        page.on("console", lambda msg: tracker["console_errors"].append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: tracker["page_errors"].append(str(err)))
        page.on(
            "request",
            lambda req: tracker["external_requests"].append(req.url)
            if re.match(r"^(?:https?:)?//", req.url, re.I)
            else None,
        )
        if url is not None:
            page.goto(url, wait_until="load")
        elif html_content is not None:
            page.set_content(html_content, wait_until="load")
        return context, page, tracker

    def _flush_transitions(self, page: Any) -> None:
        page.mouse.move(0, 0)
        page.evaluate(
            """() => new Promise(resolve => {
                requestAnimationFrame(() => {
                    document.getAnimations().forEach(a => {
                        try { a.finish(); } catch (_) {}
                    });
                    requestAnimationFrame(() => {
                        document.getAnimations().forEach(a => {
                            try { a.finish(); } catch (_) {}
                        });
                        resolve();
                    });
                });
            })"""
        )

    def _assert_clean(self, tracker: dict[str, list[str]], label: str = "") -> None:
        self.assertEqual(tracker["console_errors"], [], f"Console errors ({label}): {tracker['console_errors']}")
        self.assertEqual(tracker["page_errors"], [], f"Page errors ({label}): {tracker['page_errors']}")
        self.assertEqual(tracker["external_requests"], [], f"External requests ({label}): {tracker['external_requests']}")

    def test_01_demo_presets_boot_switching_and_overlaps(self) -> None:
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            selector = page.get_by_test_id("case-selector")
            options = selector.locator("option").all_text_contents()
            self.assertEqual(len(options), 3)

            expected_snippets = [
                ("ai-alignment-tool", "前沿人工智能大模型"),
                ("meritocracy-fairness", "优绩主义之所以成为现代社会"),
                ("attention-free-choice", "批评推荐算法操纵用户"),
            ]
            for cid, snippet in expected_snippets:
                selector.select_option(cid)
                passage_text = page.get_by_test_id("source-passage").inner_text()
                self.assertIn(snippet, passage_text)
                for lv in range(1, 6):
                    self.assertEqual(page.get_by_test_id(f"lens-toggle-{lv}").get_attribute("aria-pressed"), "true")
                multi_count = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]').count()
                self.assertGreaterEqual(multi_count, 2, f"Preset {cid} expected >= 2 multi-lens marks, got {multi_count}")

                # Zero scores/verdicts in rendered Inspector/Monks text
                insp_text = page.get_by_test_id("inspector-panel").inner_text()
                self.assertEqual(ANTI_PREMODERN_FORBIDDEN_RE.findall(insp_text), [])
            self._assert_clean(tr, "demo presets boot")
        finally:
            ctx.close()

    def test_02_template_standalone_boot(self) -> None:
        ctx, page, tr = self._open_page(TEMPLATE_PATH.as_uri(), viewport=(1440, 900))
        try:
            self.assertIn("统一量化指标", page.get_by_test_id("source-passage").inner_text())
            self.assertGreaterEqual(
                page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]').count(),
                1,
            )
            page.get_by_test_id("tab-map").click()
            self.assertGreaterEqual(page.locator('[data-testid="tension-map-svg"] g.dl-map-node').count(), 5)
            page.get_by_test_id("tab-monks").click()
            self.assertIn("电子僧侣甲", page.get_by_test_id("electric-monks-panel").inner_text())
            page.get_by_test_id("tab-studio").click()
            self.assertTrue(page.get_by_test_id("studio-panel").is_visible())
            self._assert_clean(tr, "template standalone")
        finally:
            ctx.close()

    def test_03_lens_toggles_overlap_inspector_and_keyboard(self) -> None:
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            # Verify source-passage paragraph text is 100% pure verbatim prose (no bullet dots injected)
            p2_text = page.locator('[data-testid="source-passage"] p[data-paragraph-id="p2"]').text_content()
            self.assertNotIn("•", p2_text or "")
            self.assertIn("将普遍人类价值观精确编码进奖励模型", p2_text or "")

            # Click overlapping multi-lens span
            multi_span = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]').first
            expected_ids = [x for x in (multi_span.get_attribute("data-ann-ids") or "").split(",") if x]
            self.assertGreaterEqual(len(expected_ids), 2)
            multi_span.click()
            cards = page.locator('[data-testid="inspector-panel"] .dl-ann-card')
            self.assertEqual(cards.count(), len(expected_ids))
            self.assertIn("重叠显影", page.get_by_test_id("inspector-panel").inner_text())

            # Keyboard activation via Space and Enter on <mark tabindex="0">
            other_span = page.locator('[data-testid="source-passage"] mark.dl-span').nth(1)
            other_ids = [x for x in (other_span.get_attribute("data-ann-ids") or "").split(",") if x]
            other_span.focus()
            page.keyboard.press("Space")
            self.assertEqual(
                page.locator('[data-testid="inspector-panel"] .dl-ann-card').first.get_attribute("data-ann-id"),
                other_ids[0],
            )
            first_span = page.locator('[data-testid="source-passage"] mark.dl-span').first
            first_ids = [x for x in (first_span.get_attribute("data-ann-ids") or "").split(",") if x]
            first_span.focus()
            page.keyboard.press("Enter")
            self.assertEqual(
                page.locator('[data-testid="inspector-panel"] .dl-ann-card').first.get_attribute("data-ann-id"),
                first_ids[0],
            )

            # Inspector Prev/Next stepping
            before_id = page.locator('[data-testid="inspector-panel"] .dl-ann-card').first.get_attribute("data-ann-id")
            page.get_by_test_id("inspector-next").click()
            after_id = page.locator('[data-testid="inspector-panel"] .dl-ann-card').first.get_attribute("data-ann-id")
            self.assertNotEqual(before_id, after_id)
            page.get_by_test_id("inspector-prev").click()
            back_id = page.locator('[data-testid="inspector-panel"] .dl-ann-card').first.get_attribute("data-ann-id")
            self.assertEqual(back_id, before_id)

            # Toggle lens 1 off, then clear all, then show all
            page.get_by_test_id("lens-toggle-1").click()
            self.assertEqual(page.get_by_test_id("lens-toggle-1").get_attribute("aria-pressed"), "false")
            self.assertEqual(page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="1"]').count(), 0)

            page.get_by_test_id("lens-clear-all").click()
            self.assertEqual(page.locator('[data-testid="source-passage"] mark.dl-span').count(), 0)
            self.assertTrue(page.get_by_test_id("inspector-prev").is_disabled())
            self.assertTrue(page.get_by_test_id("inspector-next").is_disabled())

            page.get_by_test_id("lens-toggle-all").click()
            self.assertGreater(page.locator('[data-testid="source-passage"] mark.dl-span').count(), 5)
            self.assertFalse(page.get_by_test_id("inspector-next").is_disabled())

            self._assert_clean(tr, "lens toggles inspector keyboard")
        finally:
            ctx.close()

    def test_04_tension_map_svg_nodes_zoom_and_lens_dimming(self) -> None:
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            page.get_by_test_id("tab-map").click()
            svg = page.get_by_test_id("tension-map-svg")
            self.assertTrue(svg.is_visible())
            self.assertGreaterEqual(svg.locator("g.dl-map-node").count(), 7)
            self.assertGreaterEqual(svg.locator("g.dl-map-edge").count(), 8)

            # Every SVG <text> must be >= 12px computed AND >= 12px visually rendered
            text_metrics = page.evaluate(
                """() => Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] text')).map(t => ({
                    text: t.textContent,
                    fontSize: parseFloat(getComputedStyle(t).fontSize),
                    height: t.getBoundingClientRect().height
                }))"""
            )
            self.assertTrue(len(text_metrics) > 10)
            for m in text_metrics:
                self.assertGreaterEqual(m["fontSize"], 12.0, f"SVG text computed fontSize < 12px: {m}")
                self.assertGreaterEqual(m["height"], 12.0, f"SVG text rendered height < 12px: {m}")

            # Click node & keyboard activate another node -> map-node-detail syncs
            node2 = svg.locator('g.dl-map-node[data-node-id="n3"]')
            node2.click()
            self.assertIn("共个体化", page.get_by_test_id("map-node-detail").inner_text())

            node8 = svg.locator('g.dl-map-node[data-node-id="n8"]')
            node8.focus()
            page.keyboard.press("Enter")
            self.assertIn("可控性", page.get_by_test_id("map-node-detail").inner_text())

            # Zoom in, zoom out, reset
            w0 = svg.bounding_box()["width"]
            page.get_by_test_id("map-zoom-in").click()
            w_in = svg.bounding_box()["width"]
            self.assertGreater(w_in, w0)
            self.assertEqual(svg.get_attribute("data-zoom"), "1.15")

            page.get_by_test_id("map-zoom-reset").click()
            self.assertEqual(svg.get_attribute("data-zoom"), "1.00")

            page.get_by_test_id("map-zoom-out").click()
            self.assertEqual(svg.get_attribute("data-zoom"), "0.90")
            min_h_zoom_out = page.evaluate(
                """() => Math.min(...Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] text')).map(t => t.getBoundingClientRect().height))"""
            )
            self.assertGreaterEqual(min_h_zoom_out, 12.0, "SVG text shrank below 12px at min zoom")

            # Shared lens filter strip dims Lens 1 nodes cleanly on Map tab
            page.get_by_test_id("lens-toggle-1").click()
            dimmed_l1 = svg.locator('g.dl-map-node[data-lens="1"].is-dimmed').count()
            self.assertGreaterEqual(dimmed_l1, 1)

            self._assert_clean(tr, "tension map svg")
        finally:
            ctx.close()

    def test_05_electric_monks_panel_layout_and_zero_scoreboard(self) -> None:
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            page.get_by_test_id("tab-monks").click()
            panel = page.get_by_test_id("electric-monks-panel")
            txt = panel.inner_text()
            self.assertIn("密封原题", txt)
            self.assertIn("电子僧侣甲", txt)
            self.assertIn("电子僧侣乙", txt)
            self.assertIn("显性承担的代价", txt)
            self.assertIn("逻辑承压边界", txt)
            self.assertIn("不可通约冲突轴", txt)
            self.assertIn("双方共享的隐秘前提", txt)
            self.assertIn("内在裂隙", txt)
            self.assertIn("对撞催生的新问题域", txt)
            self.assertEqual(ANTI_PREMODERN_FORBIDDEN_RE.findall(txt), [])

            # Desktop side-by-side layout: Monk A left of Monk B
            box_a = panel.locator(".dl-monk-a").bounding_box()
            box_b = panel.locator(".dl-monk-b").bounding_box()
            self.assertLess(box_a["x"], box_b["x"])

            self._assert_clean(tr, "electric monks desktop")
        finally:
            ctx.close()

    def test_06_studio_quick_create_json_import_validation_and_xss(self) -> None:
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            page.get_by_test_id("tab-studio").click()

            # 1. Quick Text Workbench with YAML-tricky title + XSS vector
            tricky_title = 'AI: "测试" #1 [x] <img src=x onerror="window.__xss=1">'
            xss_quote = '<img src=x onerror="window.__xss=2">'
            page.get_by_test_id("studio-title-input").fill(tricky_title)
            page.get_by_test_id("studio-text-input").fill(f"这是一段包含恶意注入 {xss_quote} 的测试文本，用于验证完全无害的文本显影。")
            page.get_by_test_id("studio-quote-input").fill(xss_quote)
            page.get_by_test_id("studio-lens-select").select_option("3")
            page.get_by_test_id("studio-summary-input").fill('分析摘要 <script>window.__xss=3</script>')
            page.get_by_test_id("studio-create-btn").click()

            # Auto-switched to lens tab with new case highlighted and zero XSS
            self.assertEqual(page.evaluate("window.__xss"), None)
            self.assertIn(xss_quote, page.get_by_test_id("source-passage").inner_text())
            self.assertGreaterEqual(page.locator('[data-testid="source-passage"] mark.dl-span').count(), 1)
            cases_after_create = page.get_by_test_id("case-selector").locator("option").count()
            self.assertEqual(cases_after_create, 4)

            # 2. Malformed JSON & schema-invalid JSON -> visible studio-error & preserved state
            page.get_by_test_id("tab-studio").click()
            page.get_by_test_id("studio-json-input").fill('{"cases": [')
            page.get_by_test_id("studio-import-btn").click()
            self.assertTrue(page.get_by_test_id("studio-error").is_visible())
            self.assertEqual(page.get_by_test_id("case-selector").locator("option").count(), 4)

            page.get_by_test_id("studio-json-input").fill('{"schemaVersion":"dialectica-lens/v1","cases":[{"id":"x"}]}')
            page.get_by_test_id("studio-import-btn").click()
            self.assertTrue(page.get_by_test_id("studio-error").is_visible())
            self.assertEqual(page.get_by_test_id("case-selector").locator("option").count(), 4)

            # 3. Valid adversarial JSON import: 3-lens overlaps + unmatched quote + prototype key + javascript:/data: URLs + </script>
            adv_case = {
                "schemaVersion": "dialectica-lens/v1",
                "cases": [
                    {
                        "id": "constructor",
                        "title": '安全压力测试 </script><img src=x onerror="window.__xss=9">',
                        "sourcePassage": {
                            "paragraphs": [
                                {"id": "constructor", "text": "前半段重叠核心短语后半段扩展内容结束。"}
                            ]
                        },
                        "annotations": [
                            {
                                "id": "a1",
                                "lens": 1,
                                "paragraphId": "constructor",
                                "quote": "重叠核心短语",
                                "summary": "L1 切入",
                                "sources": [
                                    {"author": "Attacker", "work": "BadProto", "year": "2026", "status": "WORKING-ANALOGY", "url": "javascript:window.__xss=99"},
                                    {"author": "Attacker2", "work": "DataProto", "year": "2026", "status": "WORKING-ANALOGY", "url": "data:text/html,<script>window.__xss=98</script>"},
                                    {"author": "Safe", "work": "GoodLink", "year": "2026", "status": "VERIFIED-PARAPHRASE", "url": "https://example.org/safe"}
                                ]
                            },
                            {
                                "id": "a2",
                                "lens": 2,
                                "paragraphId": "constructor",
                                "quote": "重叠核心短语",
                                "summary": "L2 相同起止重叠"
                            },
                            {
                                "id": "a3",
                                "lens": 4,
                                "paragraphId": "constructor",
                                "quote": "前半段重叠核心短语后半段",
                                "summary": "L4 嵌套包含重叠"
                            },
                            {
                                "id": "a4",
                                "lens": 5,
                                "paragraphId": "constructor",
                                "quote": "完全不存在于原文的未锚定引文",
                                "summary": "测试未锚定批注托盘"
                            }
                        ],
                        "tensionMap": {
                            "nodes": [
                                {"id": "constructor", "label": "节点A", "category": "signifier", "lens": 1},
                                {"id": "toString", "label": "节点B", "category": "reframe", "lens": 5}
                            ],
                            "edges": [
                                {"id": "e1", "from": "constructor", "to": "toString", "relation": "测试链路", "polarity": "reframes"},
                                {"id": "e_bad", "from": "constructor", "to": "nonexistent_node", "relation": "悬空边", "polarity": "tension"}
                            ]
                        }
                    }
                ]
            }
            page.get_by_test_id("studio-json-input").fill(json.dumps(adv_case, ensure_ascii=False))
            page.get_by_test_id("studio-import-btn").click()

            self.assertEqual(page.evaluate("window.__xss"), None)
            self.assertEqual(page.locator('a[href^="javascript:"], a[href^="data:"]').count(), 0)
            self.assertEqual(page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="1,2,4"]').count(), 1)
            # Zero nested <mark> inside <mark>
            self.assertEqual(page.locator('[data-testid="source-passage"] mark mark').count(), 0)
            # Unanchored tray visible and clickable
            unanchored_btn = page.locator('[data-testid="source-passage"] .dl-unanchored-chip').first
            self.assertTrue(unanchored_btn.is_visible())
            unanchored_btn.click()
            self.assertIn("测试未锚定批注托盘", page.get_by_test_id("inspector-panel").inner_text())

            # studio-copy-json-btn populates valid round-trip JSON and escapes </
            page.get_by_test_id("tab-studio").click()
            page.get_by_test_id("studio-copy-json-btn").click()
            copied_val = page.get_by_test_id("studio-json-input").input_value()
            self.assertNotIn("</script", copied_val.lower())
            parsed_roundtrip = json.loads(copied_val)
            self.assertEqual(parsed_roundtrip["schemaVersion"], "dialectica-lens/v1")

            self._assert_clean(tr, "studio validation and xss")
        finally:
            ctx.close()

    def test_07_wiki_md_export_all_presets_template_and_custom(self) -> None:
        # 1. All 3 Demo presets + custom YAML-tricky case
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            selector = page.get_by_test_id("case-selector")
            demo_cases = json.loads(extract_html_parts(DEMO_PATH.read_text(encoding="utf-8")).json_blocks[0][1])["cases"]
            for idx, c in enumerate(demo_cases):
                selector.select_option(c["id"])
                page.get_by_test_id("export-wiki-btn").click()
                self.assertTrue(page.get_by_test_id("export-modal").is_visible())
                md_text = page.get_by_test_id("export-textarea").input_value()
                validate_wiki_markdown(self, md_text, c["title"], expect_full_5_lenses=True, expect_monks=True)

                if idx == 0:
                    page.get_by_test_id("export-copy-btn").click()
                    with page.expect_download() as dl_info:
                        page.get_by_test_id("export-download-btn").click()
                    self.assertTrue(dl_info.value.suggested_filename.endswith(".md"))
                page.get_by_test_id("export-close-btn").click()
                self.assertTrue(page.get_by_test_id("export-modal").is_hidden())

            # Custom Studio case with YAML-tricky title & pure CJK
            page.get_by_test_id("tab-studio").click()
            tricky_title = '测试: "引号" #标签 [方括号]'
            page.get_by_test_id("studio-title-input").fill(tricky_title)
            page.get_by_test_id("studio-text-input").fill("这是一段用于测试纯中文自定义导出与 YAML 转义的原文。")
            page.get_by_test_id("studio-quote-input").fill("纯中文自定义导出")
            page.get_by_test_id("studio-summary-input").fill("验证纯中文标题生成有效 ASCII slug 与合法 YAML frontmatter。")
            page.get_by_test_id("studio-create-btn").click()

            page.get_by_test_id("export-wiki-btn").click()
            custom_md = page.get_by_test_id("export-textarea").input_value()
            validate_wiki_markdown(self, custom_md, tricky_title, expect_full_5_lenses=False, expect_monks=False)
            page.get_by_test_id("export-close-btn").click()

            self._assert_clean(tr, "wiki export demo + custom")
        finally:
            ctx.close()

        # 2. Template starter case
        ctx2, page2, tr2 = self._open_page(TEMPLATE_PATH.as_uri(), viewport=(1440, 900))
        try:
            tpl_case = json.loads(extract_html_parts(TEMPLATE_PATH.read_text(encoding="utf-8")).json_blocks[0][1])["cases"][0]
            page2.get_by_test_id("export-wiki-btn").click()
            tpl_md = page2.get_by_test_id("export-textarea").input_value()
            validate_wiki_markdown(self, tpl_md, tpl_case["title"], expect_full_5_lenses=True, expect_monks=True)
            self._assert_clean(tr2, "wiki export template")
        finally:
            ctx2.close()

    def test_08_canvas_export_all_presets_template_and_custom(self) -> None:
        # 1. All 3 Demo presets + minimal custom case (without electricMonks)
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            selector = page.get_by_test_id("case-selector")
            demo_cases = json.loads(extract_html_parts(DEMO_PATH.read_text(encoding="utf-8")).json_blocks[0][1])["cases"]
            for idx, c in enumerate(demo_cases):
                selector.select_option(c["id"])
                page.get_by_test_id("export-canvas-btn").click()
                self.assertTrue(page.get_by_test_id("export-modal").is_visible())
                raw_canvas = page.get_by_test_id("export-textarea").input_value()
                validate_json_canvas(self, raw_canvas, expect_full_preset_colors=True)
                if idx == 0:
                    with page.expect_download() as dl_info:
                        page.get_by_test_id("export-download-btn").click()
                    self.assertTrue(dl_info.value.suggested_filename.endswith(".canvas"))
                page.get_by_test_id("export-close-btn").click()

            # Minimal custom Studio case omitting electricMonks and reframePrompts
            page.get_by_test_id("tab-studio").click()
            page.get_by_test_id("studio-title-input").fill("极简自定义画布验证")
            page.get_by_test_id("studio-text-input").fill("这是一段不包含双电子僧侣与重构列表的极简案例原文。")
            page.get_by_test_id("studio-quote-input").fill("极简案例原文")
            page.get_by_test_id("studio-lens-select").select_option("2")
            page.get_by_test_id("studio-summary-input").fill("验证极简案例导出画布无空组、无悬空边、坐标严格整数。")
            page.get_by_test_id("studio-create-btn").click()

            page.get_by_test_id("export-canvas-btn").click()
            min_canvas = page.get_by_test_id("export-textarea").input_value()
            validate_json_canvas(self, min_canvas, expect_full_preset_colors=False)
            page.get_by_test_id("export-close-btn").click()
            self._assert_clean(tr, "canvas export demo + custom")
        finally:
            ctx.close()

        # 2. Template starter case
        ctx2, page2, tr2 = self._open_page(TEMPLATE_PATH.as_uri(), viewport=(1440, 900))
        try:
            page2.get_by_test_id("export-canvas-btn").click()
            tpl_canvas = page2.get_by_test_id("export-textarea").input_value()
            validate_json_canvas(self, tpl_canvas, expect_full_preset_colors=True)
            self._assert_clean(tr2, "canvas export template")
        finally:
            ctx2.close()

    def test_09_theme_sync_and_responsive_360x640_both_files(self) -> None:
        # Theme toggle + explicit Antigravity themechange event variants
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            app = page.locator(".dl-app")
            self.assertEqual(app.get_attribute("data-theme"), "light")
            page.get_by_test_id("theme-toggle").click()
            self.assertEqual(app.get_attribute("data-theme"), "dark")
            page.get_by_test_id("theme-toggle").click()
            self.assertEqual(app.get_attribute("data-theme"), "light")

            # CustomEvent with { detail: { theme: 'dark' } } works even after manual toggle
            page.evaluate("window.dispatchEvent(new CustomEvent('themechange', { detail: { theme: 'dark' } }))")
            self.assertEqual(app.get_attribute("data-theme"), "dark")
            page.evaluate("window.dispatchEvent(new CustomEvent('themechange', { detail: 'light' }))")
            self.assertEqual(app.get_attribute("data-theme"), "light")

            # Native Antigravity html.dark + Event('themechange')
            page.evaluate("document.documentElement.classList.add('dark'); window.dispatchEvent(new Event('themechange'));")
            self.assertEqual(app.get_attribute("data-theme"), "dark")
            self._assert_clean(tr, "theme sync")
        finally:
            ctx.close()

        # Responsive 1440x900 & 360x640 overflow + SVG >= 12px + Monk vertical stacking on BOTH files
        for path in (DEMO_PATH, TEMPLATE_PATH):
            for vp in ((1440, 900), (360, 640)):
                ctx_r, page_r, tr_r = self._open_page(path.as_uri(), viewport=vp)
                try:
                    for tab_id in ("tab-lens", "tab-map", "tab-monks", "tab-studio"):
                        page_r.get_by_test_id(tab_id).click()
                        overflow = page_r.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                        self.assertFalse(overflow, f"Horizontal overflow on {path.name} {vp} {tab_id}")

                        if tab_id == "tab-map" and vp == (360, 640):
                            svg_metrics = page_r.evaluate(
                                """() => Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] text')).map(t => ({
                                    fontSize: parseFloat(getComputedStyle(t).fontSize),
                                    height: t.getBoundingClientRect().height
                                }))"""
                            )
                            self.assertTrue(len(svg_metrics) > 5)
                            for m in svg_metrics:
                                self.assertGreaterEqual(m["fontSize"], 12.0)
                                self.assertGreaterEqual(m["height"], 12.0)

                        if tab_id == "tab-monks" and vp == (360, 640):
                            ba = page_r.locator(".dl-monk-a").bounding_box()
                            bb = page_r.locator(".dl-monk-b").bounding_box()
                            self.assertLess(ba["y"], bb["y"])

                    # Export modal at 360x640 zero overflow
                    page_r.get_by_test_id("export-wiki-btn").click()
                    self.assertFalse(page_r.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
                    page_r.get_by_test_id("export-close-btn").click()

                    # 90-char unbroken token stress case at 360x640
                    if vp == (360, 640):
                        page_r.get_by_test_id("tab-studio").click()
                        long_token = "A" * 96
                        page_r.get_by_test_id("studio-title-input").fill(long_token)
                        page_r.get_by_test_id("studio-text-input").fill(f"超长无空格令牌压力测试 {long_token} 结束。")
                        page_r.get_by_test_id("studio-quote-input").fill(long_token)
                        page_r.get_by_test_id("studio-summary-input").fill(long_token)
                        page_r.get_by_test_id("studio-create-btn").click()
                        self.assertFalse(
                            page_r.evaluate("document.documentElement.scrollWidth > window.innerWidth"),
                            f"96-char unbroken token caused horizontal overflow on {path.name} 360x640",
                        )

                    self._assert_clean(tr_r, f"responsive {path.name} {vp}")
                finally:
                    ctx_r.close()

    def test_10_data_precedence_empty_state_and_sandboxed_iframe(self) -> None:
        # 1. window.DIALECTICA_DATA overrides embedded #dialectica-data on Template
        override_payload = {
            "schemaVersion": "dialectica-lens/v1",
            "activeCaseId": "injected-case",
            "cases": [
                {
                    "id": "injected-case",
                    "title": "外部注入优先级验证案例",
                    "sourcePassage": {"paragraphs": [{"id": "p1", "text": "这是一段通过 window.DIALECTICA_DATA 注入的专属文本。"}]},
                    "annotations": [
                        {
                            "id": "inj-1",
                            "lens": 1,
                            "paragraphId": "p1",
                            "quote": "专属文本",
                            "summary": "验证 window.DIALECTICA_DATA 最高优先级"
                        }
                    ]
                }
            ]
        }
        ctx1, page1, tr1 = self._open_page(
            TEMPLATE_PATH.as_uri(),
            init_script=f"window.DIALECTICA_DATA = {json.dumps(override_payload, ensure_ascii=False)};",
        )
        try:
            self.assertIn("外部注入优先级验证案例", page1.get_by_test_id("case-selector").inner_text())
            self.assertIn("专属文本", page1.get_by_test_id("source-passage").inner_text())
            self.assertEqual(page1.locator('[data-testid="source-passage"] mark.dl-span').count(), 1)
            self._assert_clean(tr1, "window.DIALECTICA_DATA precedence")
        finally:
            ctx1.close()

        # 2. Corrupted embedded JSON -> graceful empty state, zero pageerror/console.error, working Studio
        corrupted_html = re.sub(
            r'(<script type="application/json" id="dialectica-data">).*?(</script>)',
            r"\1{broken json!!!\2",
            TEMPLATE_PATH.read_text(encoding="utf-8"),
            count=1,
            flags=re.S,
        )
        ctx2, page2, tr2 = self._open_page(html_content=corrupted_html)
        try:
            self.assertTrue(page2.locator("#dl-boot-banner").is_visible())
            self.assertTrue(page2.get_by_test_id("export-wiki-btn").is_disabled())
            # Studio recovers from empty state cleanly
            page2.get_by_test_id("tab-studio").click()
            page2.get_by_test_id("studio-title-input").fill("空画布恢复案例")
            page2.get_by_test_id("studio-text-input").fill("从损坏的内置数据优雅降级后，在自定义工坊新建案例。")
            page2.get_by_test_id("studio-quote-input").fill("优雅降级")
            page2.get_by_test_id("studio-summary-input").fill("验证空状态完全可用。")
            page2.get_by_test_id("studio-create-btn").click()
            self.assertFalse(page2.get_by_test_id("export-wiki-btn").is_disabled())
            self.assertIn("优雅降级", page2.get_by_test_id("source-passage").inner_text())
            self._assert_clean(tr2, "corrupted JSON graceful empty state")
        finally:
            ctx2.close()

        # 3. Live opaque-origin sandbox="allow-scripts" iframe (no allow-same-origin, no allow-downloads)
        demo_html = DEMO_PATH.read_text(encoding="utf-8")
        host_html = '<!DOCTYPE html><html><body style="margin:0"><iframe id="sb" sandbox="allow-scripts" style="width:1280px;height:860px;border:0"></iframe></body></html>'
        ctx3, page3, tr3 = self._open_page(html_content=host_html, viewport=(1320, 900))
        try:
            page3.evaluate("(src) => { document.getElementById('sb').srcdoc = src; }", demo_html)
            frame = page3.frame_locator("#sb")
            frame.get_by_test_id("source-passage").wait_for(state="visible", timeout=10000)

            # Confirm opaque origin inside sandboxed iframe
            sb_frame = None
            for fr in page3.frames:
                if fr != page3.main_frame:
                    sb_frame = fr
                    break
            self.assertIsNotNone(sb_frame)
            self.assertEqual(sb_frame.evaluate("window.origin"), "null")

            # Interact inside strict sandbox: theme toggle, lens toggle, Export Canvas modal + copy + validate
            frame.get_by_test_id("theme-toggle").click()
            self.assertEqual(frame.locator(".dl-app").get_attribute("data-theme"), "dark")
            frame.get_by_test_id("lens-toggle-1").click()
            self.assertEqual(frame.get_by_test_id("lens-toggle-1").get_attribute("aria-pressed"), "false")

            frame.get_by_test_id("export-canvas-btn").click()
            frame.get_by_test_id("export-modal").wait_for(state="visible")
            sb_canvas = frame.get_by_test_id("export-textarea").input_value()
            validate_json_canvas(self, sb_canvas, expect_full_preset_colors=True)
            frame.get_by_test_id("export-copy-btn").click()
            frame.get_by_test_id("export-close-btn").click()

            self._assert_clean(tr3, "strict sandbox=allow-scripts iframe")
        finally:
            ctx3.close()

    def test_11_wcag_aa_contrast_and_computed_typography_both_themes(self) -> None:
        """Verify live alpha-composited WCAG 2.1 AA contrast & computed typography in Light AND Dark."""
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900), reduced_motion="reduce")
        try:
            body_font = page.evaluate("getComputedStyle(document.body).fontFamily")

            for theme in ("light", "dark"):
                current = page.locator(".dl-app").get_attribute("data-theme")
                if current != theme:
                    page.get_by_test_id("theme-toggle").click()
                    self._flush_transitions(page)
                self.assertEqual(page.locator(".dl-app").get_attribute("data-theme"), theme)

                # 1. Tabs (active & inactive) + .dl-btn-mini size
                page.get_by_test_id("tab-lens").click()
                self._flush_transitions(page)
                tab_active = measure_live_element_contrast(page, '[data-testid="tab-lens"]')
                tab_inactive = measure_live_element_contrast(page, '[data-testid="tab-map"]')
                self.assertGreaterEqual(tab_active["ratio"], 4.5, f"{theme} active tab contrast < 4.5: {tab_active}")
                self.assertGreaterEqual(tab_inactive["ratio"], 4.5, f"{theme} inactive tab contrast < 4.5: {tab_inactive}")
                self.assertNotEqual(tab_active["color"], tab_inactive["color"], f"{theme} inactive tab should use muted color")

                btn_mini = measure_live_element_contrast(page, '[data-testid="lens-toggle-all"]')
                self.assertAlmostEqual(btn_mini["fontSize"], 12.0, places=1, msg=f"{theme} .dl-btn-mini expected 12px")

                # 2. All 5 lens chips: pressed AND unpressed, font-size 12.5px, zero opacity dimming on text
                page.get_by_test_id("lens-toggle-all").click()
                self._flush_transitions(page)
                for lv in range(1, 6):
                    sel = f'[data-testid="lens-toggle-{lv}"]'
                    m_on = measure_live_element_contrast(page, sel)
                    self.assertGreaterEqual(m_on["ratio"], 4.5, f"{theme} L{lv} pressed chip contrast < 4.5: {m_on}")
                    self.assertAlmostEqual(m_on["fontSize"], 12.5, places=1, msg=f"{theme} L{lv} chip expected 12.5px")

                    page.get_by_test_id(f"lens-toggle-{lv}").click()
                    self._flush_transitions(page)
                    m_off = measure_live_element_contrast(page, sel)
                    self.assertGreaterEqual(m_off["ratio"], 4.5, f"{theme} L{lv} unpressed chip contrast < 4.5: {m_off}")
                    self.assertNotEqual(
                        m_off["color"],
                        m_on["color"],
                        f"{theme} L{lv} unpressed chip should settle to distinct muted color: {m_off} vs {m_on}",
                    )
                    self.assertAlmostEqual(m_off["opacity"], 1.0, places=2, msg=f"{theme} L{lv} unpressed chip should have opacity 1")
                    self.assertEqual(m_off["borderTopStyle"], "dashed", f"{theme} L{lv} unpressed chip should use dashed border")
                    page.get_by_test_id(f"lens-toggle-{lv}").click()
                    self._flush_transitions(page)

                # 3. All 5 Inspector .dl-lens-badge contrast ratios (step through annotations to cover L1..L5)
                seen_badge_lenses: set[int] = set()
                for _ in range(12):
                    badges = page.locator('[data-testid="inspector-panel"] .dl-lens-badge')
                    for bi in range(badges.count()):
                        lv_attr = int(badges.nth(bi).get_attribute("data-lens") or "0")
                        if lv_attr in {1, 2, 3, 4, 5} and lv_attr not in seen_badge_lenses:
                            m_b = measure_live_element_contrast(
                                page,
                                f'[data-testid="inspector-panel"] .dl-lens-badge[data-lens="{lv_attr}"]',
                            )
                            self.assertGreaterEqual(m_b["ratio"], 4.5, f"{theme} L{lv_attr} badge contrast < 4.5: {m_b}")
                            seen_badge_lenses.add(lv_attr)
                    if len(seen_badge_lenses) == 5:
                        break
                    page.get_by_test_id("inspector-next").click()
                    self._flush_transitions(page)
                self.assertEqual(seen_badge_lenses, {1, 2, 3, 4, 5}, f"{theme} did not measure all 5 lens badges")

                # Reframe move text contrast
                m_rf = measure_live_element_contrast(page, ".dl-reframe-move")
                self.assertGreaterEqual(m_rf["ratio"], 4.5, f"{theme} .dl-reframe-move contrast < 4.5: {m_rf}")

                # 4. Monk A & Monk B headings contrast
                page.get_by_test_id("tab-monks").click()
                self._flush_transitions(page)
                m_ma = measure_live_element_contrast(page, ".dl-monk-a .dl-monk-name")
                m_mb = measure_live_element_contrast(page, ".dl-monk-b .dl-monk-name")
                self.assertGreaterEqual(m_ma["ratio"], 4.5, f"{theme} Monk A heading contrast < 4.5: {m_ma}")
                self.assertGreaterEqual(m_mb["ratio"], 4.5, f"{theme} Monk B heading contrast < 4.5: {m_mb}")

                # 5. Studio primary buttons (>= 10:1), studio-error (>= 4.5:1), monospace studio-json-input
                page.get_by_test_id("tab-studio").click()
                self._flush_transitions(page)
                for cta_tid in ("studio-create-btn", "studio-import-btn"):
                    m_cta = measure_live_element_contrast(page, f'[data-testid="{cta_tid}"]')
                    self.assertGreaterEqual(m_cta["ratio"], 10.0, f"{theme} {cta_tid} contrast < 10.0: {m_cta}")

                page.get_by_test_id("studio-json-input").fill("{invalid")
                page.get_by_test_id("studio-import-btn").click()
                self._flush_transitions(page)
                self.assertTrue(page.get_by_test_id("studio-error").is_visible())
                m_err = measure_live_element_contrast(page, '[data-testid="studio-error"]')
                self.assertGreaterEqual(m_err["ratio"], 4.5, f"{theme} studio-error contrast < 4.5: {m_err}")

                m_json_ta = measure_live_element_contrast(page, '[data-testid="studio-json-input"]')
                self.assertRegex(m_json_ta["fontFamily"].lower(), r"mono|menlo|consolas|courier")
                self.assertNotEqual(m_json_ta["fontFamily"], body_font)
                self.assertAlmostEqual(m_json_ta["fontSize"], 13.0, places=1)

                # 6. Export modal primary button (>= 10:1) & monospace export-textarea
                page.get_by_test_id("export-wiki-btn").click()
                self.assertTrue(page.get_by_test_id("export-modal").is_visible())
                self._flush_transitions(page)
                m_dl = measure_live_element_contrast(page, '[data-testid="export-download-btn"]')
                self.assertGreaterEqual(m_dl["ratio"], 10.0, f"{theme} export-download-btn contrast < 10.0: {m_dl}")
                m_exp_ta = measure_live_element_contrast(page, '[data-testid="export-textarea"]')
                self.assertRegex(m_exp_ta["fontFamily"].lower(), r"mono|menlo|consolas|courier")
                self.assertNotEqual(m_exp_ta["fontFamily"], body_font)
                self.assertAlmostEqual(m_exp_ta["fontSize"], 12.5, places=1)
                page.get_by_test_id("export-close-btn").click()
                self._flush_transitions(page)

            self._assert_clean(tr, "wcag contrast and typography")
        finally:
            ctx.close()

        # 7. Empty-state CTA .dl-btn-primary contrast in Light and Dark on Template
        corrupted_html = re.sub(
            r'(<script type="application/json" id="dialectica-data">).*?(</script>)',
            r"\1{broken\2",
            TEMPLATE_PATH.read_text(encoding="utf-8"),
            count=1,
            flags=re.S,
        )
        ctx2, page2, tr2 = self._open_page(html_content=corrupted_html, reduced_motion="reduce")
        try:
            for theme in ("light", "dark"):
                if page2.locator(".dl-app").get_attribute("data-theme") != theme:
                    page2.get_by_test_id("theme-toggle").click()
                self._flush_transitions(page2)
                m_empty_cta = measure_live_element_contrast(page2, '[data-testid="source-passage"] .dl-btn-primary')
                self.assertGreaterEqual(m_empty_cta["ratio"], 10.0, f"{theme} empty-state CTA contrast < 10: {m_empty_cta}")
            self._assert_clean(tr2, "empty state CTA contrast")
        finally:
            ctx2.close()

    def test_12_sandboxed_http_iframe_clipboard_permissions_policy_zero_errors(self) -> None:
        """Serve Template & Demo over HTTP inside <iframe sandbox='allow-scripts'> and click ALL copy buttons."""
        demo_bytes = DEMO_PATH.read_bytes()
        tpl_bytes = TEMPLATE_PATH.read_bytes()
        host_demo = (
            b'<!DOCTYPE html><html><body style="margin:0">'
            b'<iframe id="sb" sandbox="allow-scripts" src="/demo.html" style="width:1280px;height:860px;border:0"></iframe>'
            b"</body></html>"
        )
        host_tpl = (
            b'<!DOCTYPE html><html><body style="margin:0">'
            b'<iframe id="sb" sandbox="allow-scripts" src="/template.html" style="width:1280px;height:860px;border:0"></iframe>'
            b"</body></html>"
        )
        routes = {
            "/host-demo.html": host_demo,
            "/host-tpl.html": host_tpl,
            "/demo.html": demo_bytes,
            "/template.html": tpl_bytes,
        }
        server = ThreadingHTTPServer(("127.0.0.1", 0), _make_static_files_handler(routes))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for label, host_path in (("demo", "/host-demo.html"), ("template", "/host-tpl.html")):
                context = self._browser.new_context(viewport={"width": 1320, "height": 900})
                page = context.new_page()
                console_errors: list[str] = []
                page_errors: list[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))
                try:
                    page.goto(f"http://127.0.0.1:{port}{host_path}", wait_until="load")
                    frame = page.frame_locator("#sb")
                    frame.get_by_test_id("source-passage").wait_for(state="visible", timeout=20000)

                    sb_frame = next(fr for fr in page.frames if fr != page.main_frame)
                    self.assertEqual(sb_frame.evaluate("window.origin"), "null")
                    self.assertTrue(sb_frame.evaluate("window.isSecureContext"))

                    # 1. Click studio-copy-json-btn
                    frame.get_by_test_id("tab-studio").click()
                    frame.get_by_test_id("studio-copy-json-btn").click()
                    self.assertIn("dialectica-lens/v1", frame.get_by_test_id("studio-json-input").input_value())

                    # 2. Click export-copy-btn for Wiki .md
                    frame.get_by_test_id("export-wiki-btn").click()
                    frame.get_by_test_id("export-modal").wait_for(state="visible")
                    frame.get_by_test_id("export-copy-btn").click()
                    frame.get_by_test_id("export-close-btn").click()

                    # 3. Click export-copy-btn for Canvas .canvas
                    frame.get_by_test_id("export-canvas-btn").click()
                    frame.get_by_test_id("export-modal").wait_for(state="visible")
                    frame.get_by_test_id("export-copy-btn").click()
                    frame.get_by_test_id("export-close-btn").click()

                    # Deterministically flush async microtasks & paint frames (zero raw sleep)
                    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                    self.assertEqual(console_errors, [], f"Sandboxed HTTP iframe ({label}) console.error: {console_errors}")
                    self.assertEqual(page_errors, [], f"Sandboxed HTTP iframe ({label}) pageerror: {page_errors}")
                finally:
                    context.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_13_studio_copy_json_html5_double_escape_roundtrip(self) -> None:
        """Verify studio-copy-json-btn defeats <!--<script> HTML5 double-escape when re-embedded in #dialectica-data."""
        hostile_payload = '<!--<script>window.__xss=99</script>&>'
        ctx, page, tr = self._open_page(DEMO_PATH.as_uri(), viewport=(1440, 900))
        try:
            page.get_by_test_id("tab-studio").click()
            page.get_by_test_id("studio-title-input").fill(f"双转义防护 {hostile_payload}")
            page.get_by_test_id("studio-text-input").fill(f"正文包含 {hostile_payload} 片段。")
            page.get_by_test_id("studio-quote-input").fill(hostile_payload)
            page.get_by_test_id("studio-summary-input").fill("验证 HTML5 script 双重转义状态安全。")
            page.get_by_test_id("studio-create-btn").click()

            page.get_by_test_id("tab-studio").click()
            page.get_by_test_id("studio-copy-json-btn").click()
            copied_json = page.get_by_test_id("studio-json-input").input_value()

            self.assertNotIn("<", copied_json)
            self.assertNotIn(">", copied_json)
            self.assertNotIn("&", copied_json)
            parsed = json.loads(copied_json)
            self.assertIn(hostile_payload, parsed["cases"][0]["title"])
            self._assert_clean(tr, "studio copy json double-escape")
        finally:
            ctx.close()

        # Re-embed copied JSON verbatim into templates/dialectical-lens.html #dialectica-data and boot live
        reembedded_html = re.sub(
            r'(<script type="application/json" id="dialectica-data">).*?(</script>)',
            lambda m: m.group(1) + "\n" + copied_json + "\n" + m.group(2),
            TEMPLATE_PATH.read_text(encoding="utf-8"),
            count=1,
            flags=re.S,
        )
        ctx2, page2, tr2 = self._open_page(html_content=reembedded_html, viewport=(1440, 900))
        try:
            self.assertEqual(page2.evaluate("window.__xss"), None)
            self.assertIn(hostile_payload, page2.locator("#dl-case-title").inner_text())
            self.assertIn(hostile_payload, page2.get_by_test_id("source-passage").inner_text())
            self.assertGreaterEqual(page2.locator('[data-testid="source-passage"] mark.dl-span').count(), 1)
            self._assert_clean(tr2, "reembedded double-escape template boot")
        finally:
            ctx2.close()

    def test_14_comma_annotation_id_and_duplicate_id_suffix_collision(self) -> None:
        """Verify comma-containing ann.id and duplicate paragraph/ann/node/edge/reframe ID collisions never mis-select."""
        collision_payload = {
            "schemaVersion": "dialectica-lens/v1",
            "cases": [
                {
                    "id": "collision-case",
                    "title": "ID 碰撞与逗号容错验证",
                    "sourcePassage": {
                        "paragraphs": [
                            {"id": "p1", "text": "Para zero alpha gamma."},
                            {"id": "p1-3", "text": "Para one beta."},
                            {"id": "p1", "text": "Para two delta."},
                        ]
                    },
                    "annotations": [
                        {"id": "a", "lens": 1, "paragraphId": "p1", "quote": "alpha", "title": "Ann0", "summary": "S0"},
                        {"id": "a-3", "lens": 2, "paragraphId": "p1-3", "quote": "beta", "title": "Ann1", "summary": "S1"},
                        {"id": "a", "lens": 3, "paragraphId": "p1", "quote": "alpha", "title": "Ann2", "summary": "S2"},
                        {"id": "ann,comma", "lens": 4, "paragraphId": "p1", "quote": "gamma", "title": "CommaIdAnn", "summary": "SComma"},
                    ],
                    "tensionMap": {
                        "nodes": [
                            {"id": "n1", "label": "节点一", "category": "signifier", "lens": 1},
                            {"id": "n1-3", "label": "节点二", "category": "mediator", "lens": 2},
                            {"id": "n1", "label": "节点三", "category": "tension", "lens": 3},
                        ],
                        "edges": [
                            {"id": "e1", "from": "n1", "to": "n1-3", "relation": "链路一", "polarity": "mediates"},
                            {"id": "e1-3", "from": "n1-3", "to": "n1", "relation": "链路二", "polarity": "tension"},
                            {"id": "e1", "from": "n1", "to": "n1-3", "relation": "链路三", "polarity": "reframes"},
                        ],
                    },
                    "reframePrompts": [
                        {"id": "rf1", "newQuestion": "重构一？"},
                        {"id": "rf1-3", "newQuestion": "重构二？"},
                        {"id": "rf1", "newQuestion": "重构三？"},
                    ],
                }
            ],
        }
        ctx, page, tr = self._open_page(
            TEMPLATE_PATH.as_uri(),
            init_script=f"window.DIALECTICA_DATA = {json.dumps(collision_payload, ensure_ascii=False)};",
        )
        try:
            # 1. Clicking 'alpha' on p1 MUST show Ann0 & Ann2 (NEVER Ann1 from p1-3!)
            alpha_mark = page.locator('[data-testid="source-passage"] mark.dl-span', has_text="alpha").first
            alpha_mark.click()
            alpha_titles = page.locator('[data-testid="inspector-panel"] .dl-ann-title').all_inner_texts()
            self.assertEqual(alpha_titles, ["Ann0", "Ann2"])
            self.assertTrue("is-active" in (alpha_mark.get_attribute("class") or ""))

            # 2. Clicking 'gamma' (originally id='ann,comma') selects CommaIdAnn and highlights .is-active
            gamma_mark = page.locator('[data-testid="source-passage"] mark.dl-span', has_text="gamma").first
            gamma_mark.click()
            gamma_titles = page.locator('[data-testid="inspector-panel"] .dl-ann-title').all_inner_texts()
            self.assertEqual(gamma_titles, ["CommaIdAnn"])
            self.assertTrue("is-active" in (gamma_mark.get_attribute("class") or ""))

            # 3. Inspector stepping visits all 4 annotations cleanly
            visited = set()
            for _ in range(4):
                visited.update(page.locator('[data-testid="inspector-panel"] .dl-ann-title').all_inner_texts())
                page.get_by_test_id("inspector-next").click()
            self.assertEqual(visited, {"Ann0", "Ann1", "Ann2", "CommaIdAnn"})

            # 4. Normalized IDs across all 5 collections are strictly unique & comma-free for annotations
            page.get_by_test_id("tab-studio").click()
            page.get_by_test_id("studio-copy-json-btn").click()
            norm_case = json.loads(page.get_by_test_id("studio-json-input").input_value())["cases"][0]
            pids = [p["id"] for p in norm_case["sourcePassage"]["paragraphs"]]
            aids = [a["id"] for a in norm_case["annotations"]]
            nids = [n["id"] for n in norm_case["tensionMap"]["nodes"]]
            eids = [e["id"] for e in norm_case["tensionMap"]["edges"]]
            rids = [r["id"] for r in norm_case["reframePrompts"]]
            for name, id_list in (("paragraphs", pids), ("annotations", aids), ("nodes", nids), ("edges", eids), ("reframes", rids)):
                self.assertEqual(len(id_list), len(set(id_list)), f"Duplicate normalized IDs in {name}: {id_list}")
            for aid in aids:
                self.assertNotIn(",", aid, f"Comma left in normalized annotation.id: {aid}")

            self._assert_clean(tr, "comma id and duplicate id collisions")
        finally:
            ctx.close()

    def test_15_adversarial_wiki_md_and_long_svg_node_label_containment(self) -> None:
        """Verify adversarial Wiki YAML/Unicode-linebreak/date/table/multiline exports and SVG node+edge containment."""
        long_cjk_label = "超长节点标签测试：当节点标签包含三十个以上中文字符时是否溢出卡片矩形边框"
        long_wide_latin = "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW"
        wide_snake_case = "maximum_minimum_momentum_commensurability_framework"
        wide_url_token = "www.medium-momentum-mechanism.org"
        wide_m_label = "m" * 32
        wide_w_label = "w" * 32
        wide_emdash_label = "—" * 24

        adv_case = {
            "schemaVersion": "dialectica-lens/v1",
            "cases": [
                {
                    "id": "adv-wiki-svg",
                    "title": '测试: "引号" --- #注释\n换行标题',
                    "subtitle": "副标题第一行\n副标题第二行",
                    "domainTag": "对抗导出测试",
                    "createdAt": "2024-02-29",
                    "sourcePassage": {
                        "contextNote": "语境第一行\n语境第二行",
                        "paragraphs": [
                            {"id": "p1", "text": "[[Alias|Link]] 与多行\n引文内容所在原文段落，包含完整测试短语。"}
                        ],
                    },
                    "annotations": [
                        {
                            "id": "adv-ann-1",
                            "lens": 1,
                            "paragraphId": "p1",
                            "quote": "[[Alias|Link]] 与多行\n引文内容",
                            "title": "批注标题第一行\n批注标题第二行",
                            "mechanism": "table_pipe_check",
                            "summary": "摘要第一行\n摘要第二行",
                            "deepCut": "深切第一行\n深切第二行",
                            "promptQuestion": "追问第一行\n追问第二行",
                            "conceptTags": ["概念锚点A"],
                            "sources": [
                                {
                                    "author": "Author\nLine2",
                                    "work": "Work\nLine2",
                                    "year": "2026",
                                    "status": "WORKING-ANALOGY",
                                    "note": "注释第一行\n注释第二行",
                                }
                            ],
                        }
                    ],
                    "tensionMap": {
                        "nodes": [
                            {"id": "n1", "label": long_cjk_label, "category": "signifier", "lens": 1, "x": 160, "y": 140},
                            {"id": "n2", "label": r"节点B \| 反斜杠管道", "category": "mediator", "lens": 2, "x": 460, "y": 140},
                            {"id": "n3", "label": r"节点C \\| 双反斜杠与 [[Page|Alias]]", "category": "tension", "lens": 3, "x": 760, "y": 140},
                            {"id": "n4", "label": long_wide_latin, "category": "reframe", "lens": 5, "x": 160, "y": 330},
                            {"id": "n5", "label": wide_snake_case, "category": "observer", "lens": 4, "x": 460, "y": 330},
                            {"id": "n6", "label": wide_url_token, "category": "mediator", "lens": 2, "x": 760, "y": 330},
                            {"id": "n7", "label": wide_m_label, "category": "signifier", "lens": 1, "x": 160, "y": 520},
                            {"id": "n8", "label": wide_w_label, "category": "tension", "lens": 3, "x": 460, "y": 520},
                            {"id": "n9", "label": wide_emdash_label, "category": "reframe", "lens": 5, "x": 760, "y": 520},
                        ],
                        "edges": [
                            {"id": "e1", "from": "n1", "to": "n2", "relation": r"关系 | 与 \| 管道", "polarity": "mediates"},
                            {"id": "e2", "from": "n2", "to": "n3", "relation": r"双斜杠 \\| 与 [[Page|Alias]]", "polarity": "tension"},
                            {"id": "e3", "from": "n3", "to": "n6", "relation": "REFRAMES FRAMEWORK", "polarity": "reframes"},
                            {"id": "e4", "from": "n4", "to": "n5", "relation": "WWWWWWWWWW", "polarity": "undermines"},
                            {"id": "e5", "from": "n7", "to": "n8", "relation": "mmmmmmmmmm", "polarity": "blindspot"},
                        ],
                    },
                    "electricMonks": {
                        "seedQuestion": "密封原题第一行\n密封原题第二行",
                        "isolationMode": "hermetic-subagent-protocol",
                        "isolationNotice": "隔离说明第一行\n隔离说明第二行",
                        "monkA": {
                            "name": "电子僧侣甲\n标题",
                            "paradigm": "Paradigm A",
                            "coreThesis": "立场甲第一行\n立场甲第二行",
                            "steelmanMoves": ["推演甲一\n换行"],
                            "acceptedCosts": ["代价甲一\n换行"],
                            "stressBoundary": "边界甲\n换行",
                        },
                        "monkB": {
                            "name": "电子僧侣乙\n标题",
                            "paradigm": "Paradigm B",
                            "coreThesis": "立场乙第一行\n立场乙第二行",
                            "steelmanMoves": ["推演乙一\n换行"],
                            "acceptedCosts": ["代价乙一\n换行"],
                            "stressBoundary": "边界乙\n换行",
                        },
                        "collision": {
                            "irreducibleAxes": [
                                {
                                    "axis": r"冲突轴 | [[Page|Alias]]",
                                    "monkAPull": r"拉扯A \\| 双反斜杠管道",
                                    "monkBPull": r"拉扯B \| 单反斜杠管道",
                                }
                            ],
                            "sharedHiddenPremises": ["共享前提\n换行"],
                            "immanentFractures": ["内在裂隙\n换行"],
                            "reframedQuestions": ["新问题\n换行"],
                        },
                    },
                    "reframePrompts": [
                        {
                            "id": "rf-adv",
                            "oldFrame": "旧框架\n换行",
                            "newQuestion": "新提问\n换行",
                            "conceptualMove": "概念操作\n换行",
                        }
                    ],
                    "wikiMeta": {
                        "slug": "adv-wiki-svg",
                        "tags": [
                            "2026",
                            "2026-11-28",
                            "1_000",
                            "0x10",
                            "0o77",
                            "1e5",
                            "yes",
                            "true",
                            "null",
                            "inf",
                            "nan",
                            "normal-tag",
                        ],
                        "relatedConcepts": ["结构张力"],
                    },
                }
            ],
        }

        for vp in ((1440, 900), (360, 640)):
            ctx, page, tr = self._open_page(
                TEMPLATE_PATH.as_uri(),
                viewport=vp,
                init_script=f"window.DIALECTICA_DATA = {json.dumps(adv_case, ensure_ascii=False)};",
            )
            try:
                if vp == (1440, 900):
                    # 1. Verify adversarial Wiki .md export (PyYAML + yq strict str tags, leap year date, table column integrity, multiline safety)
                    page.get_by_test_id("export-wiki-btn").click()
                    md_text = page.get_by_test_id("export-textarea").input_value()
                    expected_flat_title = '测试: "引号" --- #注释 换行标题'
                    validate_wiki_markdown(
                        self,
                        md_text,
                        expected_flat_title,
                        expect_full_5_lenses=False,
                        expect_monks=True,
                    )

                    # Verify ALL adversarial YAML 1.1/1.2 tags survived as strict strings with tag- prefix
                    fm_data, _, md_body = parse_yaml_frontmatter(md_text)
                    self.assertEqual(str(fm_data["created"]), "2024-02-29")
                    for expected_tag in (
                        "dialectica",
                        "tag-2026",
                        "tag-2026-11-28",
                        "tag-1_000",
                        "tag-0x10",
                        "tag-0o77",
                        "tag-1e5",
                        "tag-yes",
                        "tag-true",
                        "tag-null",
                        "tag-inf",
                        "tag-nan",
                        "normal-tag",
                    ):
                        self.assertIn(expected_tag, fm_data["tags"])

                    # Verify exact unescaped pipe count on EVERY Markdown table row
                    unescaped_pipe_re = re.compile(r"(?<!\\)(?:\\\\)*\|")
                    body_lines = md_body.splitlines()
                    tension_rows = []
                    monk_rows = []
                    in_tension = False
                    in_monk = False
                    for ln in body_lines:
                        if ln.startswith("| 起点节点 |"):
                            in_tension = True
                            in_monk = False
                        elif ln.startswith("| 不可通约冲突轴 |"):
                            in_monk = True
                            in_tension = False
                        elif not ln.startswith("|"):
                            in_tension = False
                            in_monk = False
                        if in_tension and ln.startswith("|"):
                            tension_rows.append(ln)
                        elif in_monk and ln.startswith("|"):
                            monk_rows.append(ln)

                    self.assertGreaterEqual(len(tension_rows), 7)
                    for row in tension_rows:
                        self.assertEqual(
                            len(unescaped_pipe_re.findall(row)),
                            5,
                            f"Tension table row column corruption (expected 5 unescaped pipes): {row}",
                        )
                    self.assertGreaterEqual(len(monk_rows), 3)
                    for row in monk_rows:
                        self.assertEqual(
                            len(unescaped_pipe_re.findall(row)),
                            4,
                            f"Electric Monks axes table row column corruption (expected 4 unescaped pipes): {row}",
                        )

                    # Verify multiline H1, subtitle, contextNote callout, quote, promptQuestion & isolationNotice stayed intact
                    h1_idx = body_lines.index(f"# {expected_flat_title}")
                    self.assertEqual(body_lines[h1_idx + 1], "")
                    self.assertIn("> 副标题第一行\n> 副标题第二行", md_body)
                    self.assertIn("> [!note] 语境说明\n> 语境第一行\n> 语境第二行", md_body)
                    self.assertIn("> 「[[Alias|Link]] 与多行\n> 引文内容」", md_body)
                    self.assertIn("> [!question] 思辨追问\n> 追问第一行\n> 追问第二行", md_body)
                    self.assertIn("> [!info] 隔离协议 (`hermetic-subagent-protocol`)\n> 隔离说明第一行\n> 隔离说明第二行", md_body)
                    page.get_by_test_id("export-close-btn").click()

                    # 2. Hostile YAML 1.1 Unicode line breaks (\u2028, \u2029, \u0085) + invalid Gregorian dates
                    for idx_bad, (bad_date, sep_char, sep_name) in enumerate(
                        (
                            ("2026-02-29", "\u2028", "LS"),
                            ("2026-99-99", "\u2029", "PS"),
                            ("0000-00-00", "\u0085", "NEL"),
                        )
                    ):
                        page.get_by_test_id("tab-studio").click()
                        hostile_case = {
                            "schemaVersion": "dialectica-lens/v1",
                            "cases": [
                                {
                                    "id": f"hostile-yaml-{idx_bad}",
                                    "title": f"Alpha{sep_char}---{sep_char}injected: 1",
                                    "subtitle": f"Sub{sep_char}Line2",
                                    "domainTag": f"Domain{sep_char}---{sep_char}evil: true",
                                    "createdAt": bad_date,
                                    "sourcePassage": {
                                        "contextNote": f"Ctx{sep_char}Line2",
                                        "paragraphs": [
                                            {"id": "p1", "text": f"原文段落\r\n第二行{sep_char}第三行包含完整引文片段。"}
                                        ],
                                    },
                                    "annotations": [
                                        {
                                            "id": "a1",
                                            "lens": 1,
                                            "paragraphId": "p1",
                                            "quote": "完整引文片段",
                                            "title": f"Ann{sep_char}Title",
                                            "mechanism": "unicode_sep_guard",
                                            "summary": f"Sum{sep_char}Line2",
                                            "sources": [
                                                {
                                                    "author": f"Author{sep_char}---{sep_char}injected: 2",
                                                    "work": f"Work{sep_char}Title",
                                                    "year": "2026",
                                                    "status": "WORKING-ANALOGY",
                                                }
                                            ],
                                        }
                                    ],
                                    "tensionMap": {
                                        "nodes": [
                                            {"id": "hn1", "label": wide_m_label, "category": "signifier", "lens": 1, "x": 180, "y": 160},
                                            {"id": "hn2", "label": wide_emdash_label, "category": "reframe", "lens": 5, "x": 540, "y": 160},
                                        ],
                                        "edges": [
                                            {"id": "he1", "from": "hn1", "to": "hn2", "relation": "WWWWWWWWWW", "polarity": "reframes"},
                                        ],
                                    },
                                }
                            ],
                        }
                        page.get_by_test_id("studio-json-input").fill(json.dumps(hostile_case, ensure_ascii=False))
                        page.get_by_test_id("studio-import-btn").click()
                        self.assertFalse(page.get_by_test_id("studio-error").is_visible())

                        page.get_by_test_id("export-wiki-btn").click()
                        hostile_md = page.get_by_test_id("export-textarea").input_value()
                        for forbidden_sep in ("\r", "\u0085", "\u2028", "\u2029"):
                            self.assertNotIn(
                                forbidden_sep,
                                hostile_md,
                                f"Raw {repr(forbidden_sep)} leaked into Wiki .md for {sep_name}/{bad_date}",
                            )
                        h_fm, _, _ = parse_yaml_frontmatter(hostile_md)
                        self.assertEqual(h_fm["title"], "Alpha --- injected: 1")
                        self.assertEqual(h_fm["domain"], "Domain --- evil: true")
                        self.assertNotIn("injected", h_fm)
                        self.assertNotIn("evil", h_fm)
                        self.assertNotEqual(str(h_fm["created"]), bad_date)
                        self.assertRegex(str(h_fm["created"]), r"^\d{4}-\d{2}-\d{2}$")
                        page.get_by_test_id("export-close-btn").click()

                    # Verify hidden-tab Studio import -> switching to tab-map runs live SVG geometry fit cleanly
                    page.get_by_test_id("tab-map").click()
                    imported_geo = page.evaluate(
                        """() => ({
                            nodes: Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] g.dl-map-node')).map(g => ({
                                id: g.getAttribute('data-node-id'),
                                rect: g.querySelector('rect.dl-map-node-card').getBoundingClientRect(),
                                text: g.querySelector('text.dl-map-node-title').getBoundingClientRect(),
                            })),
                            edges: Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] g.dl-map-edge')).map(g => ({
                                id: g.getAttribute('data-edge-id'),
                                halo: g.querySelector('rect.dl-map-edge-halo').getBoundingClientRect(),
                                text: g.querySelector('text.dl-map-edge-label').getBoundingClientRect(),
                            })),
                        })"""
                    )
                    for nb in imported_geo["nodes"]:
                        self.assertLessEqual(nb["text"]["width"], nb["rect"]["width"], f"Studio-imported SVG node overflow: {nb}")
                    for eb in imported_geo["edges"]:
                        self.assertLessEqual(eb["text"]["width"], eb["halo"]["width"], f"Studio-imported SVG edge halo overflow: {eb}")

                    # Switch back to adv-wiki-svg for the full 9-node + 5-edge multi-zoom containment audit
                    page.get_by_test_id("case-selector").select_option("adv-wiki-svg")

                # 3. Verify all 9 SVG node labels & 5 edge halos stay strictly contained across 100%, 90%, and 175% zoom
                page.get_by_test_id("tab-map").click()
                zoom_steps = [
                    ("100%", lambda: page.get_by_test_id("map-zoom-reset").click()),
                    ("90%", lambda: page.get_by_test_id("map-zoom-out").click()),
                    ("175%", lambda: [page.get_by_test_id("map-zoom-in").click() for _ in range(6)]),
                ]
                for zoom_label, apply_zoom in zoom_steps:
                    apply_zoom()
                    actual_zoom = page.get_by_test_id("tension-map-svg").get_attribute("data-zoom")
                    if zoom_label == "100%":
                        self.assertEqual(actual_zoom, "1.00")
                    elif zoom_label == "90%":
                        self.assertEqual(actual_zoom, "0.90")
                    else:
                        self.assertEqual(actual_zoom, "1.75")

                    svg_geo = page.evaluate(
                        """() => ({
                            nodes: Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] g.dl-map-node')).map(g => {
                                const rect = g.querySelector('rect.dl-map-node-card').getBoundingClientRect();
                                const text = g.querySelector('text.dl-map-node-title').getBoundingClientRect();
                                const titleEl = g.querySelector('title');
                                return {
                                    id: g.getAttribute('data-node-id'),
                                    tooltip: titleEl ? titleEl.textContent : '',
                                    rect: { left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom, width: rect.width, height: rect.height },
                                    text: { left: text.left, right: text.right, top: text.top, bottom: text.bottom, width: text.width, height: text.height },
                                };
                            }),
                            edges: Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] g.dl-map-edge')).map(g => {
                                const halo = g.querySelector('rect.dl-map-edge-halo').getBoundingClientRect();
                                const text = g.querySelector('text.dl-map-edge-label').getBoundingClientRect();
                                return {
                                    id: g.getAttribute('data-edge-id'),
                                    label: g.querySelector('text.dl-map-edge-label').textContent,
                                    halo: { left: halo.left, right: halo.right, width: halo.width },
                                    text: { left: text.left, right: text.right, width: text.width },
                                };
                            }),
                        })"""
                    )
                    node_boxes = svg_geo["nodes"]
                    edge_boxes = svg_geo["edges"]
                    self.assertEqual(len(node_boxes), 9)
                    self.assertEqual(len(edge_boxes), 5)
                    tooltip_by_id = {b["id"]: b["tooltip"] for b in node_boxes}
                    self.assertEqual(tooltip_by_id["n1"], long_cjk_label)
                    self.assertEqual(tooltip_by_id["n4"], long_wide_latin)
                    self.assertEqual(tooltip_by_id["n5"], wide_snake_case)
                    self.assertEqual(tooltip_by_id["n6"], wide_url_token)
                    self.assertEqual(tooltip_by_id["n7"], wide_m_label)
                    self.assertEqual(tooltip_by_id["n8"], wide_w_label)
                    self.assertEqual(tooltip_by_id["n9"], wide_emdash_label)
                    for b in node_boxes:
                        r_box = b["rect"]
                        t_box = b["text"]
                        self.assertLessEqual(t_box["width"], r_box["width"], f"SVG node text overflowed card width at {vp} {zoom_label}: {b}")
                        self.assertGreaterEqual(t_box["left"], r_box["left"] - 0.5, f"SVG node text overflowed card left at {vp} {zoom_label}: {b}")
                        self.assertLessEqual(t_box["right"], r_box["right"] + 0.5, f"SVG node text overflowed card right at {vp} {zoom_label}: {b}")
                        self.assertGreaterEqual(t_box["top"], r_box["top"] - 0.5, f"SVG node text overflowed card top at {vp} {zoom_label}: {b}")
                        self.assertLessEqual(t_box["bottom"], r_box["bottom"] + 0.5, f"SVG node text overflowed card bottom at {vp} {zoom_label}: {b}")
                    for eb in edge_boxes:
                        h_box = eb["halo"]
                        et_box = eb["text"]
                        self.assertLessEqual(et_box["width"], h_box["width"], f"SVG edge label overflowed halo width at {vp} {zoom_label}: {eb}")
                        self.assertGreaterEqual(et_box["left"], h_box["left"] - 0.5, f"SVG edge label overflowed halo left at {vp} {zoom_label}: {eb}")
                        self.assertLessEqual(et_box["right"], h_box["right"] + 0.5, f"SVG edge label overflowed halo right at {vp} {zoom_label}: {eb}")

                self._assert_clean(tr, f"adversarial wiki and long svg node {vp}")
            finally:
                ctx.close()

    def test_16_r4_surrogates_yaml_controls_and_nel_validation(self) -> None:
        """Verify surrogate-safe Quick Text Workbench slicing, YAML 1.1 control escaping, and U+0085 validation on BOTH Template and Demo."""
        js_find_lone_surrogates = """(strings) => {
            const bad = [];
            for (const item of strings) {
                const s = String(item.val == null ? '' : item.val);
                for (let i = 0; i < s.length; i++) {
                    const c = s.charCodeAt(i);
                    if (c >= 0xd800 && c <= 0xdbff) {
                        const nxt = i + 1 < s.length ? s.charCodeAt(i + 1) : 0;
                        if (nxt >= 0xdc00 && nxt <= 0xdfff) {
                            i += 1;
                        } else {
                            bad.push({ label: item.label, idx: i, code: c.toString(16) });
                        }
                    } else if (c >= 0xdc00 && c <= 0xdfff) {
                        bad.push({ label: item.label, idx: i, code: c.toString(16) });
                    }
                }
            }
            return bad;
        }"""

        def assert_utf8_no_lone_surrogates(text: str, ctx_label: str) -> None:
            for idx_c, ch in enumerate(text):
                cp = ord(ch)
                self.assertFalse(
                    0xD800 <= cp <= 0xDFFF,
                    f"Lone surrogate U+{cp:04X} at index {idx_c} in {ctx_label}: {text!r}",
                )
            self.assertNotIn("\ufffd", text, f"Unexpected replacement char in {ctx_label}: {text!r}")
            text.encode("utf-8")

        def assert_jq_valid(raw_json: str, ctx_label: str) -> Any:
            assert_utf8_no_lone_surrogates(raw_json, ctx_label)
            proc = subprocess.run(
                ["jq", "."],
                input=raw_json,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"jq failed on {ctx_label}: {proc.stderr}\nRAW:\n{raw_json[:500]}",
            )
            return json.loads(proc.stdout)

        for target_label, target_path in (("template", TEMPLATE_PATH), ("demo", DEMO_PATH)):
            ctx, page, tr = self._open_page(target_path.as_uri(), viewport=(1440, 900))
            try:
                # 1A. Quick Text Workbench: odd-offset emoji & CJK Ext-B draft chips + explicit quotes
                page.get_by_test_id("tab-studio").click()
                emoji_title = "A" + ("🚀" * 10)
                emoji_quote_long = "B" + ("🚀" * 20)
                cjk_extb_quote = "C" + ("𠀀" * 12)
                boundary_quote = "12345678901🚀extraQuote"
                passage_1a = (
                    f"Prefix {emoji_quote_long} middle {cjk_extb_quote} "
                    f"and {boundary_quote} suffix."
                )

                page.get_by_test_id("studio-title-input").fill(emoji_title)
                page.get_by_test_id("studio-text-input").fill(passage_1a)

                # Add draft 1 (>18 code points -> triggers 18-cp draft chip truncation)
                page.get_by_test_id("studio-quote-input").fill(emoji_quote_long)
                page.get_by_test_id("studio-summary-input").fill("Odd-offset emoji draft")
                page.get_by_test_id("studio-lens-select").select_option("1")
                page.get_by_test_id("studio-add-draft-btn").click()

                # Add draft 2 (CJK Extension B U+20000 surrogate pairs)
                page.get_by_test_id("studio-quote-input").fill(cjk_extb_quote)
                page.get_by_test_id("studio-summary-input").fill("CJK Ext-B surrogate draft")
                page.get_by_test_id("studio-lens-select").select_option("2")
                page.get_by_test_id("studio-add-draft-btn").click()

                draft_texts = page.evaluate(
                    "() => Array.from(document.querySelectorAll('#dl-draft-list .dl-draft-chip')).map((n, i) => ({ label: 'draft-' + i, val: n.textContent }))"
                )
                self.assertEqual(len(draft_texts), 2)
                self.assertEqual(page.evaluate(js_find_lone_surrogates, draft_texts), [])
                for dt in draft_texts:
                    assert_utf8_no_lone_surrogates(dt["val"], f"{target_label}:{dt['label']}")
                self.assertIn("B" + ("🚀" * 17) + "…", draft_texts[0]["val"])

                # Live quote crossing UTF-16 index 11/12 + create case
                page.get_by_test_id("studio-quote-input").fill(boundary_quote)
                page.get_by_test_id("studio-summary-input").fill("Index 11/12 surrogate boundary")
                page.get_by_test_id("studio-lens-select").select_option("3")
                page.get_by_test_id("studio-create-btn").click()
                self.assertFalse(page.get_by_test_id("studio-error").is_visible())

                # Verify <mark.dl-span> & Inspector .dl-ann-quote
                dom_1a = page.evaluate(
                    """() => [
                        ...Array.from(document.querySelectorAll('[data-testid="source-passage"] mark.dl-span')).map((n, i) => ({ label: 'mark-' + i, val: n.textContent })),
                        ...Array.from(document.querySelectorAll('[data-testid="inspector-panel"] .dl-ann-quote')).map((n, i) => ({ label: 'insp-' + i, val: n.textContent })),
                    ]"""
                )
                self.assertGreaterEqual(len(dom_1a), 4)
                self.assertEqual(page.evaluate(js_find_lone_surrogates, dom_1a), [])
                for item in dom_1a:
                    assert_utf8_no_lone_surrogates(item["val"], f"{target_label}:1a:{item['label']}")

                # Verify SVG <text.dl-map-node-title> & <title> + containment
                page.get_by_test_id("tab-map").click()
                svg_1a = page.evaluate(
                    """() => Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] g.dl-map-node')).map(g => {
                        const rect = g.querySelector('rect.dl-map-node-card').getBoundingClientRect();
                        const textEl = g.querySelector('text.dl-map-node-title');
                        const textBox = textEl.getBoundingClientRect();
                        const titleEl = g.querySelector('title');
                        return {
                            id: g.getAttribute('data-node-id'),
                            textVal: textEl ? textEl.textContent : '',
                            titleVal: titleEl ? titleEl.textContent : '',
                            textW: textBox.width,
                            rectW: rect.width,
                        };
                    })"""
                )
                self.assertEqual(len(svg_1a), 4)
                svg_strings_1a = [
                    {"label": f"svg-{n['id']}-{k}", "val": n[k]}
                    for n in svg_1a
                    for k in ("textVal", "titleVal")
                ]
                self.assertEqual(page.evaluate(js_find_lone_surrogates, svg_strings_1a), [])
                for n in svg_1a:
                    assert_utf8_no_lone_surrogates(n["textVal"], f"{target_label}:1a:svg-text:{n['id']}")
                    assert_utf8_no_lone_surrogates(n["titleVal"], f"{target_label}:1a:svg-title:{n['id']}")
                    self.assertLessEqual(n["textW"], n["rectW"], f"{target_label}:1a SVG overflow {n}")

                # Verify studio-copy-json-btn (jq . + UTF-8 + in-browser surrogate check)
                page.get_by_test_id("tab-studio").click()
                page.get_by_test_id("studio-copy-json-btn").click()
                copied_1a = page.get_by_test_id("studio-json-input").input_value()
                self.assertEqual(
                    page.evaluate(js_find_lone_surrogates, [{"label": "copied-1a", "val": copied_1a}]),
                    [],
                )
                assert_jq_valid(copied_1a, f"{target_label}:1a:studio-copy-json")

                # Verify Wiki .md export (UTF-8 + PyYAML + yq)
                page.get_by_test_id("export-wiki-btn").click()
                wiki_1a = page.get_by_test_id("export-textarea").input_value()
                self.assertEqual(
                    page.evaluate(js_find_lone_surrogates, [{"label": "wiki-1a", "val": wiki_1a}]),
                    [],
                )
                assert_utf8_no_lone_surrogates(wiki_1a, f"{target_label}:1a:wiki-md")
                parse_yaml_frontmatter(wiki_1a)
                page.get_by_test_id("export-close-btn").click()

                # Verify Canvas .canvas export (jq . + UTF-8 + Canvas 1.0 math)
                page.get_by_test_id("export-canvas-btn").click()
                canvas_1a = page.get_by_test_id("export-textarea").input_value()
                self.assertEqual(
                    page.evaluate(js_find_lone_surrogates, [{"label": "canvas-1a", "val": canvas_1a}]),
                    [],
                )
                assert_jq_valid(canvas_1a, f"{target_label}:1a:canvas")
                validate_json_canvas(self, canvas_1a, expect_full_preset_colors=False)
                page.get_by_test_id("export-close-btn").click()

                # 1B. Empty-quote fallback with odd-offset emoji (both <=24 cp and >24 cp) + boundary-straddling title
                boundary_title = "1234567890123🚀extraTitle"
                for fb_idx, fb_text in enumerate(
                    (
                        "A" + ("🚀" * 15) + " 思辨原文测试",
                        "A" + ("🚀" * 30) + " 思辨原文测试",
                    )
                ):
                    page.get_by_test_id("tab-studio").click()
                    page.get_by_test_id("studio-title-input").fill(boundary_title)
                    page.get_by_test_id("studio-text-input").fill(fb_text)
                    page.get_by_test_id("studio-quote-input").fill("")
                    page.get_by_test_id("studio-summary-input").fill(f"空引文回退测试-{fb_idx}")
                    page.get_by_test_id("studio-create-btn").click()
                    self.assertFalse(page.get_by_test_id("studio-error").is_visible())

                    dom_1b = page.evaluate(
                        """() => [
                            ...Array.from(document.querySelectorAll('[data-testid="source-passage"] mark.dl-span')).map((n, i) => ({ label: 'mark-' + i, val: n.textContent })),
                            ...Array.from(document.querySelectorAll('[data-testid="inspector-panel"] .dl-ann-quote')).map((n, i) => ({ label: 'insp-' + i, val: n.textContent })),
                        ]"""
                    )
                    self.assertGreaterEqual(len(dom_1b), 2, f"Empty-quote fallback failed to anchor highlight ({target_label}, {fb_idx})")
                    self.assertEqual(page.evaluate(js_find_lone_surrogates, dom_1b), [])
                    for item in dom_1b:
                        assert_utf8_no_lone_surrogates(item["val"], f"{target_label}:1b-{fb_idx}:{item['label']}")
                    self.assertTrue(
                        fb_text.startswith(dom_1b[0]["val"]),
                        f"Fallback mark text is not an exact prefix of paragraph: {dom_1b[0]['val']!r}",
                    )

                    page.get_by_test_id("tab-map").click()
                    svg_1b = page.evaluate(
                        """() => Array.from(document.querySelectorAll('[data-testid="tension-map-svg"] g.dl-map-node')).map(g => ({
                            id: g.getAttribute('data-node-id'),
                            textVal: g.querySelector('text.dl-map-node-title').textContent,
                            titleVal: g.querySelector('title').textContent,
                        }))"""
                    )
                    svg_strings_1b = [
                        {"label": f"svg-{n['id']}-{k}", "val": n[k]}
                        for n in svg_1b
                        for k in ("textVal", "titleVal")
                    ]
                    self.assertEqual(page.evaluate(js_find_lone_surrogates, svg_strings_1b), [])
                    n1_node = [n for n in svg_1b if n["id"] == "n1"][0]
                    self.assertEqual(n1_node["titleVal"], "1234567890123🚀…")

                    page.get_by_test_id("tab-studio").click()
                    page.get_by_test_id("studio-copy-json-btn").click()
                    copied_1b = page.get_by_test_id("studio-json-input").input_value()
                    assert_jq_valid(copied_1b, f"{target_label}:1b-{fb_idx}:studio-copy-json")

                    page.get_by_test_id("export-wiki-btn").click()
                    wiki_1b = page.get_by_test_id("export-textarea").input_value()
                    assert_utf8_no_lone_surrogates(wiki_1b, f"{target_label}:1b-{fb_idx}:wiki-md")
                    parse_yaml_frontmatter(wiki_1b)
                    page.get_by_test_id("export-close-btn").click()

                    page.get_by_test_id("export-canvas-btn").click()
                    canvas_1b = page.get_by_test_id("export-textarea").input_value()
                    assert_jq_valid(canvas_1b, f"{target_label}:1b-{fb_idx}:canvas")
                    validate_json_canvas(self, canvas_1b, expect_full_preset_colors=False)
                    page.get_by_test_id("export-close-btn").click()

                # 2. YAML 1.1 NON_PRINTABLE Control Escaping (\x7f, \u0080, \u0093..\u0094, \u009f, \ufffe, \uffff)
                ctrl_title = "标题\x7f\u0093quote\u0094\u0080\u009f\ufffe\uffff尾"
                ctrl_domain = "域\x7f\u0080\u0093域\u0094\u009f\ufffe\uffff"
                ctrl_author = "作者\x7f\u0093Author\u0094\u0080\u009f\ufffe\uffff"
                ctrl_case = {
                    "schemaVersion": "dialectica-lens/v1",
                    "cases": [
                        {
                            "id": "yaml-ctrl-case",
                            "title": ctrl_title,
                            "domainTag": ctrl_domain,
                            "sourcePassage": {
                                "paragraphs": [{"id": "p1", "text": "控制字符对抗样本段落包含关键引文。"}]
                            },
                            "annotations": [
                                {
                                    "id": "ctrl-a1",
                                    "lens": 1,
                                    "paragraphId": "p1",
                                    "quote": "关键引文",
                                    "summary": "验证 YAML 1.1 非打印控制字符转义",
                                    "sources": [
                                        {
                                            "author": ctrl_author,
                                            "work": "Control Hygiene",
                                            "year": "2026",
                                            "status": "WORKING-ANALOGY",
                                        }
                                    ],
                                }
                            ],
                            "wikiMeta": {
                                "slug": "yaml-ctrl-case",
                                "tags": [
                                    "\u0093quote\u0094",
                                    "\x7f\u0080\u009f\ufffe\uffff",
                                    "foo\x7fbar",
                                    "alpha\u0085beta",
                                    "\u00932026\u0094",
                                ],
                            },
                        }
                    ],
                }
                page.get_by_test_id("tab-studio").click()
                page.get_by_test_id("studio-json-input").fill(json.dumps(ctrl_case, ensure_ascii=False))
                page.get_by_test_id("studio-import-btn").click()
                self.assertFalse(page.get_by_test_id("studio-error").is_visible())

                page.get_by_test_id("export-wiki-btn").click()
                ctrl_md = page.get_by_test_id("export-textarea").input_value()
                fm_end = ctrl_md.find("\n---\n", 4)
                self.assertGreater(fm_end, 4)
                fm_raw = ctrl_md[4:fm_end]
                self.assertIsNone(
                    re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ufffe\uffff]", fm_raw),
                    f"Raw YAML 1.1 NON_PRINTABLE character leaked into frontmatter ({target_label}): {fm_raw!r}",
                )
                ctrl_fm, _, _ = parse_yaml_frontmatter(ctrl_md)
                self.assertEqual(ctrl_fm["title"], ctrl_title)
                self.assertEqual(ctrl_fm["domain"], ctrl_domain)
                self.assertTrue(ctrl_fm["sources"][0].startswith(ctrl_author + " — "))
                self.assertEqual(
                    ctrl_fm["tags"],
                    ["dialectica", "quote", "foobar", "alpha-beta", "tag-2026"],
                )
                page.get_by_test_id("export-close-btn").click()

                # 3. U+0085 (NEL)-only Title & Paragraph Rejection (Studio JSON + Quick Text Workbench)
                case_count_before = page.locator('[data-testid="case-selector"] option').count()
                active_id_before = page.get_by_test_id("case-selector").input_value()
                page.get_by_test_id("tab-studio").click()

                for nel_label, nel_payload in (
                    (
                        "json-nel-title",
                        {
                            "schemaVersion": "dialectica-lens/v1",
                            "cases": [
                                {
                                    "title": "\u0085",
                                    "sourcePassage": {"paragraphs": [{"id": "p1", "text": "Valid text."}]},
                                }
                            ],
                        },
                    ),
                    (
                        "json-nel-paragraph",
                        {
                            "schemaVersion": "dialectica-lens/v1",
                            "cases": [
                                {
                                    "title": "Valid Title",
                                    "sourcePassage": {"paragraphs": [{"id": "p1", "text": " \u0085 "}]},
                                }
                            ],
                        },
                    ),
                ):
                    page.get_by_test_id("studio-json-input").fill(json.dumps(nel_payload, ensure_ascii=False))
                    page.get_by_test_id("studio-import-btn").click()
                    self.assertTrue(
                        page.get_by_test_id("studio-error").is_visible(),
                        f"{target_label}:{nel_label} was NOT rejected!",
                    )
                    self.assertEqual(page.locator('[data-testid="case-selector"] option').count(), case_count_before)
                    self.assertEqual(page.get_by_test_id("case-selector").input_value(), active_id_before)

                # Quick Text Workbench: U+0085-only title rejected
                page.get_by_test_id("studio-title-input").fill("\u0085")
                page.get_by_test_id("studio-text-input").fill("Valid paragraph text.")
                page.get_by_test_id("studio-create-btn").click()
                self.assertTrue(page.get_by_test_id("studio-error").is_visible())
                self.assertEqual(page.locator('[data-testid="case-selector"] option').count(), case_count_before)
                self.assertEqual(page.get_by_test_id("case-selector").input_value(), active_id_before)

                # Quick Text Workbench: U+0085-only paragraph text rejected
                page.get_by_test_id("studio-title-input").fill("Valid Title")
                page.get_by_test_id("studio-text-input").fill(" \u0085 ")
                page.get_by_test_id("studio-create-btn").click()
                self.assertTrue(page.get_by_test_id("studio-error").is_visible())
                self.assertEqual(page.locator('[data-testid="case-selector"] option').count(), case_count_before)
                self.assertEqual(page.get_by_test_id("case-selector").input_value(), active_id_before)

                self._assert_clean(tr, f"r4 surrogates yaml controls and nel validation ({target_label})")
            finally:
                ctx.close()

    def test_17_r5_svg_zoom_refit_and_optional_nel_consistency(self) -> None:
        """Verify SVG Tension Map zoom-transition re-fit (BUG-R4-1) and residual optional NEL normalization on BOTH Template and Demo."""
        measure_svg_js = """() => {
            const svg = document.querySelector('[data-testid="tension-map-svg"]');
            const nodes = Array.from(svg.querySelectorAll('g.dl-map-node')).map(g => {
                const card = g.querySelector('rect.dl-map-node-card');
                const title = g.querySelector('text.dl-map-node-title');
                const cb = card.getBBox();
                const tb = title.getBBox();
                const cr = card.getBoundingClientRect();
                const tr = title.getBoundingClientRect();
                return {
                    id: g.getAttribute('data-node-id'),
                    active: g.classList.contains('is-active'),
                    text: title.textContent || '',
                    cb: { x: cb.x, y: cb.y, width: cb.width, height: cb.height },
                    tb: { x: tb.x, y: tb.y, width: tb.width, height: tb.height },
                    cr: { left: cr.left, right: cr.right, top: cr.top, bottom: cr.bottom, width: cr.width, height: cr.height },
                    tr: { left: tr.left, right: tr.right, top: tr.top, bottom: tr.bottom, width: tr.width, height: tr.height },
                };
            });
            const edges = Array.from(svg.querySelectorAll('g.dl-map-edge')).map(g => {
                const halo = g.querySelector('rect.dl-map-edge-halo');
                const lbl = g.querySelector('text.dl-map-edge-label');
                const hb = halo.getBBox();
                const lb = lbl.getBBox();
                const hr = halo.getBoundingClientRect();
                const lr = lbl.getBoundingClientRect();
                return {
                    id: g.getAttribute('data-edge-id'),
                    text: lbl.textContent || '',
                    hb: { x: hb.x, width: hb.width },
                    lb: { x: lb.x, width: lb.width },
                    hr: { left: hr.left, right: hr.right, width: hr.width },
                    lr: { left: lr.left, right: lr.right, width: lr.width },
                };
            });
            const activeEl = document.activeElement;
            return {
                zoom: svg.getAttribute('data-zoom'),
                detail: document.querySelector('[data-testid="map-node-detail"]').textContent || '',
                activeTestId: activeEl ? activeEl.getAttribute('data-testid') : null,
                nodes,
                edges,
            };
        }"""

        hostile_zoom_case = {
            "schemaVersion": "dialectica-lens/v1",
            "cases": [
                {
                    "id": "r5-svg-zoom-refit",
                    "title": "SVG 缩放重测对抗案例",
                    "sourcePassage": {
                        "paragraphs": [
                            {"id": "p1", "text": "用于验证张力图谱在任意缩放步进与滤镜切换下零溢出的原文段落。"}
                        ]
                    },
                    "annotations": [
                        {
                            "id": "a1",
                            "lens": 1,
                            "paragraphId": "p1",
                            "quote": "张力图谱",
                            "summary": "L1 缩放重测关联批注",
                        }
                    ],
                    "tensionMap": {
                        "nodes": [
                            {"id": "n1", "label": "\U00020000" * 15, "category": "signifier", "lens": 1, "detail": "CJK Ext-B 15 字节点", "x": 180, "y": 160},
                            {"id": "n2", "label": "\U0001D400" * 20, "category": "tension", "lens": 3, "detail": "Math Bold 20 字节点", "x": 640, "y": 160},
                            {"id": "n3", "label": "已选中目标节点", "category": "reframe", "lens": 5, "detail": "缩放期间必须持续保留的选中详情文本", "x": 410, "y": 360},
                        ],
                        "edges": [
                            {"id": "e_cjk_extb", "from": "n1", "to": "n2", "relation": "\U00020000" * 14, "polarity": "tension"},
                            {"id": "e_math30", "from": "n2", "to": "n3", "relation": "\U0001D400" * 30, "polarity": "reframes"},
                        ],
                    },
                }
            ],
        }

        nel_optional_case = {
            "schemaVersion": "dialectica-lens/v1",
            "cases": [
                {
                    "id": "r5-optional-nel-case",
                    "title": "次级可选字段 NEL 一致性验证",
                    "sourcePassage": {
                        "paragraphs": [{"id": "p1", "text": "这段原文用于检验次级可选字段的 NEL 空白归一化一致性。"}]
                    },
                    "annotations": [
                        {
                            "id": "a1",
                            "lens": 1,
                            "paragraphId": "p1",
                            "quote": "次级可选字段",
                            "summary": "验证 sources[].status 在仅含 U+0085 时正确回退默认值。",
                            "sources": [
                                {
                                    "author": "Tester",
                                    "work": "NEL Consistency",
                                    "year": "2026",
                                    "status": "\u0085",
                                    "note": "验证 U+0085 状态回退",
                                }
                            ],
                        }
                    ],
                    "tensionMap": {
                        "nodes": [
                            {"id": "\u0085n1\u0085", "label": "起点概念", "category": "signifier", "lens": 1, "x": 200, "y": 180},
                            {"id": "\u0085n2\u0085", "label": "终点概念", "category": "reframe", "lens": 5, "x": 620, "y": 180},
                        ],
                        "edges": [
                            {
                                "id": "\u0085e1\u0085",
                                "from": "\u0085n1\u0085",
                                "to": "\u0085n2\u0085",
                                "relation": "\u0085规范化张力边\u0085",
                                "polarity": "tension",
                            }
                        ],
                    },
                    "electricMonks": {
                        "seedQuestion": "次级字段 NEL 清洗种子问题",
                        "monkA": {
                            "name": "电子僧侣甲",
                            "coreThesis": "立场甲核心论点",
                            "steelmanMoves": ["钢化推进甲"],
                            "acceptedCosts": ["自承代价甲"],
                        },
                        "monkB": {
                            "name": "电子僧侣乙",
                            "coreThesis": "立场乙核心论点",
                            "steelmanMoves": ["钢化推进乙"],
                            "acceptedCosts": ["自承代价乙"],
                        },
                        "collision": {
                            "irreducibleAxes": [
                                {"axis": "\u0085", "monkAPull": "\u0085", "monkBPull": "\u0085"},
                                {"axis": "\u0085有效冲突轴\u0085", "monkAPull": "\u0085甲极拉扯\u0085", "monkBPull": "\u0085乙极拉扯\u0085"},
                            ],
                            "sharedHiddenPremises": ["\u0085", "真实前提"],
                            "immanentFractures": ["\u0085", "\u0085有效内在裂隙\u0085"],
                            "reframedQuestions": ["\u0085", "\u0085有效重构问题\u0085"],
                        },
                    },
                }
            ],
        }

        def assert_svg_contained(snap: dict[str, Any], ctx_label: str, expect_zoom: str, expect_focus: str | None = None) -> None:
            self.assertEqual(snap["zoom"], expect_zoom, f"{ctx_label}: unexpected zoom {snap['zoom']}")
            self.assertIn("缩放期间必须持续保留的选中详情文本", snap["detail"], f"{ctx_label}: map-node-detail selection lost")
            if expect_focus is not None:
                self.assertEqual(snap["activeTestId"], expect_focus, f"{ctx_label}: keyboard focus stolen from {expect_focus}")
            self.assertEqual(len(snap["nodes"]), 3, f"{ctx_label}: expected 3 SVG nodes")
            self.assertEqual(len(snap["edges"]), 2, f"{ctx_label}: expected 2 SVG edges")
            n3_flags = [n["active"] for n in snap["nodes"] if n["id"] == "n3"]
            self.assertEqual(n3_flags, [True], f"{ctx_label}: active highlight on n3 lost")

            for nb in snap["nodes"]:
                # Check zero lone surrogates in rendered SVG node text
                for ch in nb["text"]:
                    self.assertFalse(0xD800 <= ord(ch) <= 0xDFFF, f"{ctx_label}: lone surrogate in node {nb}")
                # getBBox() user-unit containment
                self.assertLessEqual(nb["tb"]["width"], nb["cb"]["width"] + 0.01, f"{ctx_label}: SVG node getBBox width overflow {nb}")
                self.assertGreaterEqual(nb["tb"]["x"], nb["cb"]["x"] - 0.5, f"{ctx_label}: SVG node getBBox left overflow {nb}")
                self.assertLessEqual(nb["tb"]["x"] + nb["tb"]["width"], nb["cb"]["x"] + nb["cb"]["width"] + 0.5, f"{ctx_label}: SVG node getBBox right overflow {nb}")
                # getBoundingClientRect() rendered pixel containment
                self.assertLessEqual(nb["tr"]["width"], nb["cr"]["width"] + 0.5, f"{ctx_label}: SVG node rect width overflow {nb}")
                self.assertGreaterEqual(nb["tr"]["left"], nb["cr"]["left"] - 0.5, f"{ctx_label}: SVG node rect left overflow {nb}")
                self.assertLessEqual(nb["tr"]["right"], nb["cr"]["right"] + 0.5, f"{ctx_label}: SVG node rect right overflow {nb}")

            for eb in snap["edges"]:
                # getBBox() user-unit containment
                self.assertLessEqual(eb["lb"]["width"], eb["hb"]["width"] + 0.01, f"{ctx_label}: SVG edge halo getBBox width overflow {eb}")
                self.assertGreaterEqual(eb["lb"]["x"], eb["hb"]["x"] - 0.5, f"{ctx_label}: SVG edge halo getBBox left overflow {eb}")
                self.assertLessEqual(eb["lb"]["x"] + eb["lb"]["width"], eb["hb"]["x"] + eb["hb"]["width"] + 0.5, f"{ctx_label}: SVG edge halo getBBox right overflow {eb}")
                # getBoundingClientRect() rendered pixel containment
                self.assertLessEqual(eb["lr"]["width"], eb["hr"]["width"] + 0.5, f"{ctx_label}: SVG edge halo rect width overflow {eb}")
                self.assertGreaterEqual(eb["lr"]["left"], eb["hr"]["left"] - 0.5, f"{ctx_label}: SVG edge halo rect left overflow {eb}")
                self.assertLessEqual(eb["lr"]["right"], eb["hr"]["right"] + 0.5, f"{ctx_label}: SVG edge halo rect right overflow {eb}")

        for target_label, target_path in (("template", TEMPLATE_PATH), ("demo", DEMO_PATH)):
            ctx, page, tr = self._open_page(target_path.as_uri(), viewport=(1440, 900))
            try:
                # 1. SVG Zoom-Transition Containment (BUG-R4-1)
                page.get_by_test_id("tab-studio").click()
                page.get_by_test_id("studio-json-input").fill(json.dumps(hostile_zoom_case, ensure_ascii=False))
                page.get_by_test_id("studio-import-btn").click()
                self.assertFalse(page.get_by_test_id("studio-error").is_visible())

                page.get_by_test_id("tab-map").click()
                page.locator('[data-testid="tension-map-svg"] g.dl-map-node[data-node-id="n3"]').click()
                assert_svg_contained(page.evaluate(measure_svg_js), f"{target_label}:init-100%", "1.00")

                # 100% -> 175% (5 clicks map-zoom-in)
                zoom_in_btn = page.get_by_test_id("map-zoom-in")
                zoom_in_btn.focus()
                for step_idx, exp_z in enumerate(("1.15", "1.30", "1.45", "1.60", "1.75"), start=1):
                    zoom_in_btn.click()
                    assert_svg_contained(
                        page.evaluate(measure_svg_js),
                        f"{target_label}:zoom-in-{step_idx}({exp_z})",
                        exp_z,
                        expect_focus="map-zoom-in",
                    )

                # Lens toggle OFF & ON at 175%
                page.get_by_test_id("lens-toggle-1").click()
                assert_svg_contained(page.evaluate(measure_svg_js), f"{target_label}:175%-lens1-off", "1.75")
                page.get_by_test_id("lens-toggle-1").click()
                assert_svg_contained(page.evaluate(measure_svg_js), f"{target_label}:175%-lens1-on", "1.75")

                # 175% -> 100% (map-zoom-reset)
                zoom_reset_btn = page.get_by_test_id("map-zoom-reset")
                zoom_reset_btn.focus()
                zoom_reset_btn.click()
                assert_svg_contained(
                    page.evaluate(measure_svg_js),
                    f"{target_label}:zoom-reset-100%",
                    "1.00",
                    expect_focus="map-zoom-reset",
                )

                # 100% -> 90% (map-zoom-out)
                zoom_out_btn = page.get_by_test_id("map-zoom-out")
                zoom_out_btn.focus()
                zoom_out_btn.click()
                assert_svg_contained(
                    page.evaluate(measure_svg_js),
                    f"{target_label}:zoom-out-90%",
                    "0.90",
                    expect_focus="map-zoom-out",
                )

                # 2. Residual Optional NEL Consistency
                page.get_by_test_id("tab-studio").click()
                page.get_by_test_id("studio-json-input").fill(json.dumps(nel_optional_case, ensure_ascii=False))
                page.get_by_test_id("studio-import-btn").click()
                self.assertFalse(page.get_by_test_id("studio-error").is_visible())

                # Verify sources[].status fallback in Inspector UI
                insp_text = page.get_by_test_id("inspector-panel").inner_text()
                self.assertIn("MEMORY-CONCEPTUAL", insp_text)
                self.assertNotIn("\u0085", insp_text)

                # Verify normalized edge connects in SVG Tension Map (svg_edges >= 1)
                page.get_by_test_id("tab-map").click()
                svg_edges = page.locator('[data-testid="tension-map-svg"] g.dl-map-edge')
                self.assertGreaterEqual(svg_edges.count(), 1, f"{target_label}: NEL-padded edge failed to connect")
                self.assertEqual(svg_edges.count(), 1)
                self.assertEqual(
                    page.locator('[data-testid="tension-map-svg"] g.dl-map-edge text.dl-map-edge-label').first.text_content(),
                    "规范化张力边",
                )

                # Verify U+0085-only collision entries are filtered out in Electric Monks UI
                page.get_by_test_id("tab-monks").click()
                monk_collision_lists = page.evaluate(
                    """() => {
                        const blocks = Array.from(document.querySelectorAll('[data-testid="electric-monks-panel"] .dl-collision-block'));
                        return blocks.map(b => ({
                            title: (b.querySelector('.dl-collision-block-title') || {}).textContent || '',
                            items: Array.from(b.querySelectorAll('li')).map(li => li.textContent || ''),
                            axes: Array.from(b.querySelectorAll('.dl-axis-title')).map(el => el.textContent || ''),
                        }));
                    }"""
                )
                self.assertEqual(len(monk_collision_lists), 4)
                self.assertEqual(monk_collision_lists[0]["axes"], ["有效冲突轴"])
                self.assertEqual(monk_collision_lists[1]["items"], ["真实前提"])
                self.assertEqual(monk_collision_lists[2]["items"], ["有效内在裂隙"])
                self.assertEqual(monk_collision_lists[3]["items"], ["有效重构问题"])

                # Verify Studio Copy JSON passes jq and holds exact normalized fields
                page.get_by_test_id("tab-studio").click()
                page.get_by_test_id("studio-copy-json-btn").click()
                copied_json = page.get_by_test_id("studio-json-input").input_value()
                jq_copy = subprocess.run(["jq", "."], input=copied_json, text=True, capture_output=True, check=False)
                self.assertEqual(jq_copy.returncode, 0, f"{target_label}: jq failed on copied JSON: {jq_copy.stderr}")
                norm_case = json.loads(jq_copy.stdout)["cases"][0]
                self.assertEqual(norm_case["annotations"][0]["sources"][0]["status"], "MEMORY-CONCEPTUAL")
                self.assertEqual(norm_case["tensionMap"]["nodes"][0]["id"], "n1")
                self.assertEqual(norm_case["tensionMap"]["nodes"][1]["id"], "n2")
                self.assertEqual(norm_case["tensionMap"]["edges"][0]["id"], "e1")
                self.assertEqual(norm_case["tensionMap"]["edges"][0]["from"], "n1")
                self.assertEqual(norm_case["tensionMap"]["edges"][0]["to"], "n2")
                self.assertEqual(norm_case["tensionMap"]["edges"][0]["relation"], "规范化张力边")
                self.assertEqual(norm_case["electricMonks"]["collision"]["sharedHiddenPremises"], ["真实前提"])
                self.assertEqual(norm_case["electricMonks"]["collision"]["immanentFractures"], ["有效内在裂隙"])
                self.assertEqual(norm_case["electricMonks"]["collision"]["reframedQuestions"], ["有效重构问题"])
                self.assertEqual(
                    norm_case["electricMonks"]["collision"]["irreducibleAxes"],
                    [{"axis": "有效冲突轴", "monkAPull": "甲极拉扯", "monkBPull": "乙极拉扯"}],
                )

                # Verify Wiki .md export passes PyYAML + yq (RC=0) with zero raw U+0085
                page.get_by_test_id("export-wiki-btn").click()
                nel_md = page.get_by_test_id("export-textarea").input_value()
                self.assertNotIn("\u0085", nel_md)
                self.assertIn("MEMORY-CONCEPTUAL", nel_md)
                self.assertIn("真实前提", nel_md)
                parse_yaml_frontmatter(nel_md)
                page.get_by_test_id("export-close-btn").click()

                # Verify Canvas .canvas export passes jq (RC=0) + Canvas 1.0 contract
                page.get_by_test_id("export-canvas-btn").click()
                nel_canvas = page.get_by_test_id("export-textarea").input_value()
                self.assertNotIn("\u0085", nel_canvas)
                jq_canvas = subprocess.run(["jq", "."], input=nel_canvas, text=True, capture_output=True, check=False)
                self.assertEqual(jq_canvas.returncode, 0, f"{target_label}: jq failed on Canvas export: {jq_canvas.stderr}")
                validate_json_canvas(self, nel_canvas, expect_full_preset_colors=False)
                page.get_by_test_id("export-close-btn").click()

                self._assert_clean(tr, f"r5 svg zoom refit and optional nel consistency ({target_label})")
            finally:
                ctx.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
