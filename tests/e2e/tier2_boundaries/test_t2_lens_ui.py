"""Tier 2 Boundary & Corner Case Tests — M4 Interactive Dialectical Lens UI (F17-F24).

49 tests total: F17 (6), F18 (6), F19 (6), F20 (6), F21 (6), F22 (7), F23 (6), F24 (6).
Shares one process-wide Chromium BrowserPool for fast execution.
"""

from __future__ import annotations

import json
import math
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any

from helpers.browser_harness import (
    MONK_THESIS_ALIASES,
    BrowserPool,
    ErrorTrap,
    build_custom_v1_payload,
    close_export,
    collect_nonempty_strings,
    extract_monk_anchor,
    extract_monk_slots,
    extract_visible_paragraph_texts,
    extract_visible_passage_text,
    file_url,
    get_case_count,
    get_svg_zoom_state,
    inject_csp_meta,
    isolated_page,
    load_in_sandboxed_iframe,
    mutate_strings_deep,
    open_export,
    select_case,
    set_aliased_field,
    svg_zoom_matches,
    switch_tab,
    wait_for_app_ready,
    wait_for_theme,
)
from helpers.canvas_validator import validate_json_canvas_1_0
from helpers.html_static import (
    check_css_host_root_isolation,
    check_css_no_100vh_overflow_trap,
    check_inline_js_node,
    check_zero_cdn_static,
    parse_embedded_dialectica_data,
    parse_html_artifact,
)
from helpers.markdown_validator import scan_artifact_scoreboard, validate_obsidian_markdown
from helpers.paths import TargetPaths

XSS_IMG = '<img src=x onerror="window.__xss=1">'
XSS_SCRIPT = "<script>window.__xss=1</script>"
XSS_COMBO = XSS_IMG + XSS_SCRIPT


class TestTier2LensUIBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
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

    def _prep_shared(self) -> tuple[Any, ErrorTrap]:
        page = self.shared_page
        trap = self.shared_trap
        vp = page.viewport_size
        if not vp or vp["width"] != 1440 or vp["height"] != 900:
            page.set_viewport_size({"width": 1440, "height": 900})
        try:
            page.evaluate("() => { try { localStorage.clear(); } catch (_) {} }")
        except Exception:
            pass
        trap.reset()
        return page, trap

    def _open_demo(self) -> tuple[Any, ErrorTrap]:
        page, trap = self._prep_shared()
        page.goto(file_url(self.paths.demo_html), wait_until="load")
        wait_for_app_ready(page)
        return page, trap

    def _open_with_payload(self, payload: dict[str, Any]) -> tuple[Any, ErrorTrap]:
        raw_html = self.paths.template_html.read_text(encoding="utf-8")
        encoded = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
        swapped = re.sub(
            r'(<script\b[^>]*\bid=["\']dialectica-data["\'][^>]*>).*?(</script>)',
            lambda m: m.group(1) + encoded + m.group(2),
            raw_html,
            count=1,
            flags=re.I | re.S,
        )
        with tempfile.TemporaryDirectory(prefix="e2e_t2_payload_") as td:
            p = Path(td) / "payload.html"
            p.write_text(swapped, encoding="utf-8")
            page, trap = self._prep_shared()
            page.goto(file_url(p), wait_until="load")
            wait_for_app_ready(page)
            return page, trap

    def _clone_demo_electric_monks(self) -> dict[str, Any]:
        """Clone Preset 1's electricMonks object so runtime payloads match target's exact sub-keys."""
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art).get("cases", [])
        if cases and isinstance(cases[0].get("electricMonks"), dict):
            return json.loads(json.dumps(cases[0]["electricMonks"], ensure_ascii=False))
        return json.loads(json.dumps(build_custom_v1_payload()["cases"][0]["electricMonks"], ensure_ascii=False))

    # ------------------------------------------------------------------
    # F17 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f17_t2_graceful_empty_state_when_no_data(self) -> None:
        raw_html = self.paths.template_html.read_text(encoding="utf-8")
        stripped = re.sub(
            r'<script\b[^>]*\bid=["\']dialectica-data["\'][^>]*>.*?</script>',
            "",
            raw_html,
            flags=re.I | re.S,
        )
        with tempfile.TemporaryDirectory(prefix="e2e_f17_empty_") as td:
            p = Path(td) / "empty-template.html"
            p.write_text(stripped, encoding="utf-8")
            page, trap = self._prep_shared()
            page.goto(file_url(p), wait_until="load")
            wait_for_app_ready(page)
            self.assertTrue(page.locator(".dl-app").first.inner_text().strip())
            switch_tab(page, "tab-studio")
            page.locator('[data-testid="studio-title-input"]').first.fill("空态新建案例")
            page.locator('[data-testid="studio-text-input"]').first.fill("这是一个验证空态可新建的思辨文本。")
            page.locator('[data-testid="studio-quote-input"]').first.fill("空态可新建")
            page.locator('[data-testid="studio-lens-select"]').first.select_option("1")
            page.locator('[data-testid="studio-summary-input"]').first.fill("验证空态恢复")
            page.locator('[data-testid="studio-create-btn"]').first.click()
            switch_tab(page, "tab-lens")
            self.assertIn("空态可新建", extract_visible_passage_text(page))
            trap.assert_clean()

    def test_f17_t2_corrupted_embedded_json_recovery(self) -> None:
        raw_html = self.paths.template_html.read_text(encoding="utf-8")
        broken = re.sub(
            r'(<script\b[^>]*\bid=["\']dialectica-data["\'][^>]*>).*?(</script>)',
            r'\1{"schemaVersion":"dialectica-lens/v1","cases":[\2',
            raw_html,
            flags=re.I | re.S,
        )
        with tempfile.TemporaryDirectory(prefix="e2e_f17_corrupt_") as td:
            p = Path(td) / "corrupt-template.html"
            p.write_text(broken, encoding="utf-8")
            page, trap = self._prep_shared()
            page.goto(file_url(p), wait_until="load")
            wait_for_app_ready(page)
            self.assertTrue(page.locator(".dl-app").first.inner_text().strip())
            self.assertEqual(trap.pageerrors, [], f"Corrupted JSON caused uncaught pageerror: {trap.pageerrors}")
            self.assertEqual(trap.external_requests, [])
            switch_tab(page, "tab-studio")
            valid_json = json.dumps(build_custom_v1_payload(title="受损后恢复案例"), ensure_ascii=False)
            page.locator('[data-testid="studio-json-input"]').first.fill(valid_json)
            page.locator('[data-testid="studio-import-btn"]').first.click()
            self.assertIn("受损后恢复案例", page.locator(".dl-app").first.inner_text())

    def test_f17_t2_invalid_window_data_falls_back_gracefully(self) -> None:
        init_js = 'window.DIALECTICA_DATA = { schemaVersion: "bad/v0", cases: [] };'
        with isolated_page(init_script=init_js) as (page, trap):
            page.goto(file_url(self.paths.template_html), wait_until="load")
            wait_for_app_ready(page)
            self.assertTrue(page.locator(".dl-app").first.inner_text().strip())
            self.assertEqual(trap.pageerrors, [])
            self.assertEqual(trap.external_requests, [])

    def test_f17_t2_nonexistent_active_case_id_falls_back_to_first(self) -> None:
        payload = build_custom_v1_payload(
            case_id="real-first-case",
            title="FALLBACK_TO_FIRST_CASE_TITLE",
            active_case_id="nonexistent-id-999",
        )
        init_js = f"window.DIALECTICA_DATA = {json.dumps(payload, ensure_ascii=False)};"
        with isolated_page(init_script=init_js) as (page, trap):
            page.goto(file_url(self.paths.template_html), wait_until="load")
            wait_for_app_ready(page)
            self.assertIn("FALLBACK_TO_FIRST_CASE_TITLE", page.locator(".dl-app").first.inner_text())
            trap.assert_clean()

    def test_f17_t2_sandboxed_opaque_origin_no_localstorage_crash(self) -> None:
        html_text = self.paths.template_html.read_text(encoding="utf-8")
        has_cases = (
            len(parse_embedded_dialectica_data(parse_html_artifact(self.paths.template_html)).get("cases", [])) > 0
        )
        page, trap = self._prep_shared()
        fl, _ = load_in_sandboxed_iframe(page, html_text, inject_strict_csp=True)
        t0 = fl.locator(".dl-app").first.get_attribute("data-theme")
        target = "dark" if t0 == "light" else "light"
        fl.locator('[data-testid="theme-toggle"]').first.click()
        wait_for_theme(fl, target)
        for tid in ("tab-map", "tab-monks", "tab-studio", "tab-lens"):
            switch_tab(fl, tid, expect_content=(has_cases or tid == "tab-studio"))
        trap.assert_clean()

    def test_f17_t2_strict_csp_meta_zero_violations(self) -> None:
        raw_tmpl = self.paths.template_html.read_text(encoding="utf-8")
        has_cases = (
            len(parse_embedded_dialectica_data(parse_html_artifact(self.paths.template_html)).get("cases", [])) > 0
        )
        html_text = inject_csp_meta(raw_tmpl)
        with tempfile.TemporaryDirectory(prefix="e2e_f17_csp_") as td:
            p = Path(td) / "csp-template.html"
            p.write_text(html_text, encoding="utf-8")
            page, trap = self._prep_shared()
            page.goto(file_url(p), wait_until="load")
            wait_for_app_ready(page)
            for tid in ("tab-map", "tab-monks", "tab-studio", "tab-lens"):
                switch_tab(page, tid, expect_content=(has_cases or tid == "tab-studio"))
            page.locator('[data-testid="theme-toggle"]').first.click()
            trap.assert_clean()

    # ------------------------------------------------------------------
    # F18 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f18_t2_zero_numeric_scores_or_verdicts_across_all_presets(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        data = parse_embedded_dialectica_data(art)

        def collect_strings(obj: Any) -> list[str]:
            out: list[str] = []
            if isinstance(obj, str):
                out.append(obj)
            elif isinstance(obj, list):
                for item in obj:
                    out.extend(collect_strings(item))
            elif isinstance(obj, dict):
                for v in obj.values():
                    out.extend(collect_strings(v))
            return out

        all_json_text = "\n".join(collect_strings(data))
        json_hits = scan_artifact_scoreboard(all_json_text)
        self.assertEqual(json_hits, [], f"Demo JSON leaked scoreboard/verdict: {json_hits}")

        page, trap = self._open_demo()
        for idx in range(3):
            select_case(page, idx)
            for tid in ("tab-lens", "tab-map", "tab-monks"):
                switch_tab(page, tid)
                dom_hits = scan_artifact_scoreboard(page.locator(".dl-app").first.inner_text())
                self.assertEqual(dom_hits, [], f"Preset {idx} {tid} leaked scoreboard: {dom_hits}")
        trap.assert_clean()

    def test_f18_t2_zero_vulgar_compromise_in_monk_drafts(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        hedge_re = re.compile(
            r"双方都有道理|各有利弊|折中方案|on\s+the\s+other\s+hand|both\s+sides\s+have\s+a\s+point|middle\s+ground",
            re.I,
        )
        for idx in range(3):
            em = cases[idx]["electricMonks"]
            ma_slots = extract_monk_slots(em.get("monkA"))
            mb_slots = extract_monk_slots(em.get("monkB"))
            self.assertNotEqual(
                ma_slots["paradigm"] or ma_slots["thesis"],
                mb_slots["paradigm"] or mb_slots["thesis"],
            )
            for mk in ("monkA", "monkB"):
                blob = "\n".join(collect_nonempty_strings(em.get(mk)))
                self.assertIsNone(
                    hedge_re.search(blob),
                    f"Preset {idx} {mk} violated Phase 2 anti-hedging seal",
                )

    def test_f18_t2_all_shipped_preset_quotes_anchor_cleanly(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        for idx in range(3):
            c = cases[idx]
            p_map = {p["id"]: p["text"] for p in c["sourcePassage"]["paragraphs"]}
            for a in c["annotations"]:
                pid = a["paragraphId"]
                self.assertIn(pid, p_map, f"Preset {idx} ann {a['id']} references unknown paragraph {pid}")
                ptxt = p_map[pid]
                self.assertIn(
                    a["quote"],
                    ptxt,
                    f"Preset {idx} ann {a['id']} quote {a['quote']!r} not found in paragraph {pid}",
                )
                if isinstance(a.get("startOffset"), int) and isinstance(a.get("endOffset"), int):
                    s, e = a["startOffset"], a["endOffset"]
                    self.assertEqual(
                        ptxt[s:e],
                        a["quote"],
                        f"Preset {idx} ann {a['id']} offsets [{s}:{e}] do not match quote",
                    )

    def test_f18_t2_rapid_preset_switching_no_stale_state(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        page, trap = self._open_demo()
        for idx in (0, 2, 1, 0, 2, 1):
            select_case(page, idx)
        # Final state must strictly be Preset 1 (index 1)
        switch_tab(page, "tab-lens")
        p_txt = extract_visible_passage_text(page)
        self.assertIn(cases[1]["sourcePassage"]["paragraphs"][0]["text"][:18], p_txt)
        self.assertNotIn(cases[0]["sourcePassage"]["paragraphs"][0]["text"][:18], p_txt)
        switch_tab(page, "tab-monks")
        m_txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
        self.assertIn(cases[1]["electricMonks"]["seedQuestion"], m_txt)
        self.assertNotIn(cases[2]["electricMonks"]["seedQuestion"], m_txt)
        a1 = extract_monk_anchor(cases[1]["electricMonks"].get("monkA"))
        a2 = extract_monk_anchor(cases[2]["electricMonks"].get("monkA"))
        if a1:
            self.assertIn(a1, m_txt)
        if a2 and a2 != a1:
            self.assertNotIn(a2, m_txt)
        trap.assert_clean()

    def test_f18_t2_preset_switch_rebinds_or_clears_inspector(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        case0 = parse_embedded_dialectica_data(art)["cases"][0]
        ann_by_id = {a["id"]: a for a in case0["annotations"]}
        page, trap = self._open_demo()
        first_span = page.locator('[data-testid="source-passage"] mark.dl-span').first
        first_ann_id = (first_span.get_attribute("data-ann-ids") or "").split(",")[0].strip()
        first_title = ann_by_id[first_ann_id]["title"]
        first_span.click()
        self.assertIn(first_title, page.locator('[data-testid="inspector-panel"]').first.inner_text())

        select_case(page, 1)
        insp_after = page.locator('[data-testid="inspector-panel"]').first.inner_text()
        self.assertNotIn(first_title, insp_after, "Preset 1 annotation title leaked after switching to Preset 2")
        trap.assert_clean()

    def test_f18_t2_demo_zero_external_cdn_and_zero_network(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        ok_cdn, errs_cdn = check_zero_cdn_static(art)
        self.assertTrue(ok_cdn, f"Demo failed static Zero-CDN: {errs_cdn}")
        ok_js, errs_js = check_inline_js_node(art)
        self.assertTrue(ok_js, f"Demo failed node --check: {errs_js}")

        page, trap = self._open_demo()
        for idx in range(3):
            select_case(page, idx)
            for tid in ("tab-lens", "tab-map", "tab-monks"):
                switch_tab(page, tid)
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F19 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f19_t2_zero_active_lenses_graceful_inspector_and_stepping(self) -> None:
        page, trap = self._open_demo()
        page.locator('[data-testid="lens-clear-all"]').first.click()
        insp = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertTrue(insp, "Inspector should display calm guidance when 0 lenses active")
        self.assertNotIn("undefined", insp.lower())
        self.assertNotIn("nan", insp.lower())
        for btn_id in ("inspector-next", "inspector-prev"):
            btn = page.locator(f'[data-testid="{btn_id}"]').first
            if btn.is_visible() and btn.is_enabled():
                btn.click()
        trap.assert_clean()

    def test_f19_t2_verbatim_passage_text_preserved_across_toggle_states(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        case0 = parse_embedded_dialectica_data(art)["cases"][0]
        expected_paras = [p["text"].strip() for p in case0["sourcePassage"]["paragraphs"]]
        ctx_note = str(case0["sourcePassage"].get("contextNote") or "").strip()

        def _normalized_paras(p: Any) -> list[str]:
            got = extract_visible_paragraph_texts(p)
            if ctx_note and got and got[0] == ctx_note and len(got) == len(expected_paras) + 1:
                return got[1:]
            return got

        page, trap = self._open_demo()
        # (a) All 5 lenses active
        self.assertEqual(_normalized_paras(page), expected_paras)
        # (b) Only Lens 1 & 3 active
        page.locator('[data-testid="lens-toggle-2"]').first.click()
        page.locator('[data-testid="lens-toggle-4"]').first.click()
        page.locator('[data-testid="lens-toggle-5"]').first.click()
        self.assertEqual(_normalized_paras(page), expected_paras)
        # (c) 0 lenses active
        page.locator('[data-testid="lens-clear-all"]').first.click()
        self.assertEqual(_normalized_paras(page), expected_paras)
        trap.assert_clean()

    def test_f19_t2_three_way_nested_and_partial_overlap_splitting(self) -> None:
        text = "ABCDEFGHIJKLMNOPQRSTUVWXYZ012345"
        payload = build_custom_v1_payload(
            case_id="three-way-01",
            title="Three-Way Overlap Test",
            paragraphs=[{"id": "p1", "text": text}],
            annotations=[
                {
                    "id": "a1", "lens": 1, "paragraphId": "p1", "quote": text[0:20],
                    "startOffset": 0, "endOffset": 20, "title": "ANN_L1_TITLE",
                    "mechanism": "M1", "summary": "S1", "deepCut": "D1",
                    "promptQuestion": "Q1?", "conceptTags": ["t1"], "sources": [],
                },
                {
                    "id": "a2", "lens": 2, "paragraphId": "p1", "quote": text[5:25],
                    "startOffset": 5, "endOffset": 25, "title": "ANN_L2_TITLE",
                    "mechanism": "M2", "summary": "S2", "deepCut": "D2",
                    "promptQuestion": "Q2?", "conceptTags": ["t2"], "sources": [],
                },
                {
                    "id": "a3", "lens": 3, "paragraphId": "p1", "quote": text[10:15],
                    "startOffset": 10, "endOffset": 15, "title": "ANN_L3_TITLE",
                    "mechanism": "M3", "summary": "S3", "deepCut": "D3",
                    "promptQuestion": "Q3?", "conceptTags": ["t3"], "sources": [],
                },
            ],
        )
        page, trap = self._open_with_payload(payload)
        self.assertEqual(page.locator('[data-testid="source-passage"] mark mark').count(), 0)
        triple = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="1,2,3"]').first
        triple.wait_for(state="visible")
        triple_txt = triple.evaluate(
            """(el) => {
                const c = el.cloneNode(true);
                c.querySelectorAll('[aria-hidden="true"]').forEach((n) => n.remove());
                return c.textContent || '';
            }"""
        )
        self.assertEqual(triple_txt, text[10:15])
        triple.click()
        insp = page.locator('[data-testid="inspector-panel"]').first.inner_text()
        for title in ("ANN_L1_TITLE", "ANN_L2_TITLE", "ANN_L3_TITLE"):
            self.assertIn(title, insp)
        self.assertEqual(extract_visible_paragraph_texts(page), [text])
        trap.assert_clean()

    def test_f19_t2_unmatched_quote_routes_to_fallback_tray(self) -> None:
        payload = build_custom_v1_payload(
            case_id="unmatched-01",
            title="Unmatched Quote Fallback",
            paragraphs=[{"id": "p1", "text": "这段文本根本不包含目标引文短语。"}],
            annotations=[
                {
                    "id": "a404", "lens": 4, "paragraphId": "p1", "quote": "NONEXISTENT_PHRASE_404",
                    "title": "UNANCHORED_NOTE_TITLE_404", "mechanism": "Fallback",
                    "summary": "UNANCHORED_SUMMARY_404", "deepCut": "D",
                    "promptQuestion": "Q?", "conceptTags": ["fallback"], "sources": [],
                }
            ],
        )
        page, trap = self._open_with_payload(payload)
        app_txt = page.locator(".dl-app").first.inner_text()
        self.assertIn(
            "UNANCHORED_NOTE_TITLE_404",
            app_txt,
            "Unmatched quote annotation was silently dropped instead of appearing in fallback tray",
        )
        trap.assert_clean()

    def test_f19_t2_mismatched_offsets_recover_via_quote_indexof(self) -> None:
        text = "Prefix twenty two ch--EXACT_QUOTE_TARGET--suffix."
        payload = build_custom_v1_payload(
            case_id="offset-recover-01",
            title="Offset Recovery",
            paragraphs=[{"id": "p1", "text": text}],
            annotations=[
                {
                    "id": "a_rec", "lens": 5, "paragraphId": "p1", "quote": "EXACT_QUOTE_TARGET",
                    "startOffset": 0, "endOffset": 3, "title": "RECOVERED_OFFSET_ANN",
                    "mechanism": "IndexOf", "summary": "Recovered cleanly", "deepCut": "D",
                    "promptQuestion": "Q?", "conceptTags": ["offset"], "sources": [],
                }
            ],
        )
        page, trap = self._open_with_payload(payload)
        span = page.locator('[data-testid="source-passage"] mark.dl-span').first
        span.wait_for(state="visible")
        span_txt = span.evaluate(
            """(el) => {
                const c = el.cloneNode(true);
                c.querySelectorAll('[aria-hidden="true"]').forEach((n) => n.remove());
                return c.textContent || '';
            }"""
        )
        self.assertEqual(span_txt, "EXACT_QUOTE_TARGET")
        trap.assert_clean()

    def test_f19_t2_xss_payload_neutralized_in_passage_and_annotations(self) -> None:
        payload = build_custom_v1_payload(
            case_id="xss-lens-01",
            title=f"XSS Title {XSS_COMBO}",
            paragraphs=[{"id": "p1", "text": f"Safe prefix {XSS_IMG} middle {XSS_SCRIPT} end."}],
            annotations=[
                {
                    "id": "ax1", "lens": 1, "paragraphId": "p1", "quote": XSS_IMG,
                    "title": f"Ann {XSS_COMBO}", "mechanism": XSS_IMG,
                    "summary": f"Sum {XSS_COMBO}", "deepCut": XSS_IMG,
                    "promptQuestion": f"Prompt {XSS_IMG}?", "conceptTags": [XSS_IMG],
                    "sources": [{"author": "A", "work": "W", "year": "2026", "status": "WORKING-ANALOGY", "note": XSS_COMBO}],
                }
            ],
        )
        page, trap = self._open_with_payload(payload)
        page.locator('[data-testid="source-passage"] mark.dl-span').first.click()
        self.assertIsNone(page.evaluate("() => window.__xss"))
        self.assertEqual(page.locator("img[src='x']").count(), 0)
        self.assertIn("<img src=x", extract_visible_passage_text(page))
        self.assertIn("<img src=x", page.locator('[data-testid="inspector-panel"]').first.inner_text())
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F20 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f20_t2_extreme_zoom_clamping_stability(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-map")
        s0 = get_svg_zoom_state(page)
        for _ in range(15):
            page.locator('[data-testid="map-zoom-in"]').first.click()
        s_max = get_svg_zoom_state(page)
        max_transforms = " ".join(s_max["transforms"])
        self.assertNotIn("NaN", s_max["viewBox"])
        self.assertNotIn("Infinity", s_max["viewBox"])
        self.assertNotIn("NaN", max_transforms)
        self.assertNotIn("Infinity", max_transforms)
        self.assertTrue(math.isfinite(s_max["width"]) and s_max["width"] > 0)
        self.assertTrue(math.isfinite(s_max["height"]) and s_max["height"] > 0)
        for _ in range(25):
            page.locator('[data-testid="map-zoom-out"]').first.click()
        s_min = get_svg_zoom_state(page)
        min_transforms = " ".join(s_min["transforms"])
        self.assertNotIn("NaN", s_min["viewBox"])
        self.assertNotIn("Infinity", s_min["viewBox"])
        self.assertNotIn("NaN", min_transforms)
        self.assertNotIn("Infinity", min_transforms)
        self.assertTrue(math.isfinite(s_min["width"]) and s_min["width"] > 0)
        self.assertTrue(math.isfinite(s_min["height"]) and s_min["height"] > 0)
        page.locator('[data-testid="map-zoom-reset"]').first.click()
        s_reset = get_svg_zoom_state(page)
        self.assertTrue(
            svg_zoom_matches(s0, s_reset),
            f"map-zoom-reset did not restore initial SVG view state: {s0} vs {s_reset}",
        )
        trap.assert_clean()

    def test_f20_t2_empty_tension_map_graceful_render(self) -> None:
        payload = build_custom_v1_payload(
            case_id="empty-map-01",
            title="Empty Map Case",
            tension_map={"nodes": [], "edges": []},
        )
        page, trap = self._open_with_payload(payload)
        page.locator('[data-testid="tab-map"]').first.click()
        self.assertTrue(page.locator(".dl-app").first.inner_text().strip())
        trap.assert_clean()

    def test_f20_t2_dangling_edge_endpoints_skipped_safely(self) -> None:
        payload = build_custom_v1_payload(
            case_id="dangling-edge-01",
            title="Dangling Edge Case",
            tension_map={
                "nodes": [
                    {"id": "n1", "label": "有效节点一", "category": "signifier", "lens": 1, "detail": "详情一", "x": 150, "y": 150},
                    {"id": "n2", "label": "有效节点二", "category": "mediator", "lens": 2, "detail": "详情二", "x": 450, "y": 150},
                ],
                "edges": [
                    {"id": "e1", "from": "n1", "to": "n2", "relation": "连接", "polarity": "reinforces"},
                    {"id": "e_ghost", "from": "n1", "to": "ghost_node_99", "relation": "悬空", "polarity": "undermines"},
                ],
            },
        )
        page, trap = self._open_with_payload(payload)
        switch_tab(page, "tab-map")
        paths = page.locator('[data-testid="tension-map-svg"] path').evaluate_all(
            "(els) => els.map((p) => p.getAttribute('d') || '')"
        )
        for d in paths:
            self.assertNotIn("NaN", d)
        nodes = page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        )
        self.assertGreaterEqual(nodes.count(), 2)
        nodes.nth(0).click()
        self.assertTrue(page.locator('[data-testid="map-node-detail"]').first.inner_text().strip())
        trap.assert_clean()

    def test_f20_t2_zero_active_lenses_map_remains_interactive(self) -> None:
        page, trap = self._open_demo()
        page.locator('[data-testid="lens-clear-all"]').first.click()
        switch_tab(page, "tab-map")
        nodes = page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        )
        self.assertGreater(nodes.count(), 0)
        nodes.nth(0).click()
        self.assertTrue(page.locator('[data-testid="map-node-detail"]').first.inner_text().strip())
        trap.assert_clean()

    def test_f20_t2_xss_payload_in_map_nodes_and_edges(self) -> None:
        payload = build_custom_v1_payload(
            case_id="xss-map-01",
            title="XSS Map Case",
            tension_map={
                "nodes": [
                    {"id": "n1", "label": f"Node {XSS_IMG}", "category": "signifier", "lens": 1, "detail": f"Detail {XSS_COMBO}", "x": 150, "y": 150},
                    {"id": "n2", "label": "Node Two", "category": "mediator", "lens": 2, "detail": "Clean", "x": 450, "y": 150},
                ],
                "edges": [{"id": "e1", "from": "n1", "to": "n2", "relation": XSS_IMG, "polarity": "masks"}],
            },
        )
        page, trap = self._open_with_payload(payload)
        switch_tab(page, "tab-map")
        page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).first.click()
        self.assertIsNone(page.evaluate("() => window.__xss"))
        self.assertEqual(page.locator("img[src='x']").count(), 0)
        self.assertIn("<img src=x", page.locator('[data-testid="map-node-detail"]').first.inner_text())
        trap.assert_clean()

    def test_f20_t2_mobile_360px_map_legible_and_no_page_overflow(self) -> None:
        page, trap = self._open_demo()
        page.set_viewport_size({"width": 360, "height": 640})
        switch_tab(page, "tab-map")
        self.assertTrue(
            page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth"),
            "Mobile 360px overflow on tab-map",
        )
        sizes = page.locator('[data-testid="tension-map-svg"] text').evaluate_all(
            "(els) => els.map((t) => parseFloat(getComputedStyle(t).fontSize || '0'))"
        )
        self.assertGreater(len(sizes), 0)
        self.assertGreaterEqual(min(sizes), 12.0)
        page.locator('[data-testid="map-zoom-in"]').first.click()
        page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).first.click()
        self.assertTrue(page.locator('[data-testid="map-node-detail"]').first.inner_text().strip())
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F21 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f21_t2_omitted_electric_monks_graceful_empty_state(self) -> None:
        payload = build_custom_v1_payload(case_id="no-monks-01", title="No Monks", include_monks=False)
        page, trap = self._open_with_payload(payload)
        switch_tab(page, "tab-monks")
        txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text().strip()
        self.assertTrue(txt)
        self.assertNotIn("undefined", txt.lower())
        trap.assert_clean()

    def test_f21_t2_null_electric_monks_graceful_empty_state(self) -> None:
        payload = build_custom_v1_payload(case_id="null-monks-01", title="Null Monks", include_monks=False)
        payload["cases"][0]["electricMonks"] = None
        page, trap = self._open_with_payload(payload)
        switch_tab(page, "tab-monks")
        txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text().strip()
        self.assertTrue(txt)
        self.assertNotIn("undefined", txt.lower())
        trap.assert_clean()

    def test_f21_t2_partial_electric_monks_payload_no_crash(self) -> None:
        partial = self._clone_demo_electric_monks()
        prior_seed = str(partial.get("seedQuestion", "")).strip()
        prior_monk_b_thesis = extract_monk_slots(partial.get("monkB"))["thesis"]
        partial["seedQuestion"] = "PARTIAL_SEED_QUESTION"
        partial["isolationMode"] = "single-context-blind"
        partial["isolationNotice"] = "单上下文盲协议降级"
        if isinstance(partial.get("monkA"), dict):
            set_aliased_field(partial["monkA"], MONK_THESIS_ALIASES, "PARTIAL_MONK_A_THESIS", "coreThesis")
        partial["monkB"] = None
        if isinstance(partial.get("collision"), dict):
            partial["collision"] = {k: [] for k in partial["collision"].keys()}
        payload = build_custom_v1_payload(case_id="partial-monks-01", title="Partial Monks", electric_monks=partial)
        page, trap = self._open_with_payload(payload)
        switch_tab(page, "tab-monks")
        txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
        self.assertTrue(txt.strip(), "electric-monks-panel rendered empty for partial electricMonks payload")
        self.assertNotIn("undefined", txt.lower(), f"Literal 'undefined' leaked into electric-monks-panel: {txt!r}")
        self.assertIsNone(
            re.search(r"\bnull\b", txt, re.IGNORECASE),
            f"Literal 'null' leaked into electric-monks-panel: {txt!r}",
        )
        if prior_seed and prior_seed != "PARTIAL_SEED_QUESTION":
            self.assertNotIn(prior_seed, txt, "Stale prior-preset seedQuestion leaked into partial case")
        if prior_monk_b_thesis:
            self.assertNotIn(prior_monk_b_thesis, txt, "Stale prior-preset monkB thesis leaked into partial case")
        rendered_partial = "PARTIAL_SEED_QUESTION" in txt and "PARTIAL_MONK_A_THESIS" in txt
        rendered_fallback = bool(
            re.search(
                r"未配置|暂无|未提供|尚未配置|补充\s*electricMonks|无双电子僧侣|未启用|"
                r"no\s+electric\s+monks|not\s+configured|empty|unavailable|incomplete|missing",
                txt,
                re.IGNORECASE,
            )
        )
        self.assertTrue(
            rendered_partial or rendered_fallback,
            f"Expected either partial Monk A rendering or explicit unconfigured/incomplete fallback in electric-monks-panel, got: {txt!r}",
        )
        trap.assert_clean()

    def test_f21_t2_long_unspaced_cjk_and_url_no_overflow(self) -> None:
        long_cjk = "思辨张力与技术中介结构不断塑造公共主体的认知边界" * 25
        long_tok = "superlongunbreakabletokenwithoutspaces_" * 4
        em = self._clone_demo_electric_monks()
        if isinstance(em.get("monkA"), dict):
            set_aliased_field(em["monkA"], MONK_THESIS_ALIASES, long_cjk, "coreThesis")
        if isinstance(em.get("monkB"), dict):
            set_aliased_field(em["monkB"], MONK_THESIS_ALIASES, long_tok, "coreThesis")
        payload = build_custom_v1_payload(case_id="long-monks-01", title="Long Wrap", electric_monks=em)
        page, trap = self._open_with_payload(payload)
        switch_tab(page, "tab-monks")
        for vp in ((1440, 900), (360, 640)):
            page.set_viewport_size({"width": vp[0], "height": vp[1]})
            ok = page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            self.assertTrue(ok, f"Overflow on tab-monks at viewport {vp} with long unspaced text")
        trap.assert_clean()

    def test_f21_t2_xss_payload_in_electric_monks_fields(self) -> None:
        # Inject XSS into EVERY string field of electricMonks (seedQuestion, monkA/monkB name,
        # paradigm, thesis, steelmanMoves, acceptedCosts, stressBoundary, and collision axes/premises)
        em = mutate_strings_deep(
            self._clone_demo_electric_monks(),
            lambda s: f"{s} {XSS_IMG}",
        )
        em["seedQuestion"] = f"Seed {XSS_COMBO}"
        payload = build_custom_v1_payload(case_id="xss-monks-01", title="XSS Monks", electric_monks=em)
        page, trap = self._open_with_payload(payload)
        switch_tab(page, "tab-monks")
        self.assertIsNone(page.evaluate("() => window.__xss"))
        self.assertEqual(page.locator("img[src='x']").count(), 0)
        self.assertIn("<img src=x", page.locator('[data-testid="electric-monks-panel"]').first.inner_text())
        trap.assert_clean()

    def test_f21_t2_quick_created_studio_case_monks_tab_clean(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-title-input"]').first.fill("快速新建无电子僧侣案例")
        page.locator('[data-testid="studio-text-input"]').first.fill("测试快速新建案例进入电子僧侣面板不报错。")
        page.locator('[data-testid="studio-quote-input"]').first.fill("电子僧侣面板")
        page.locator('[data-testid="studio-lens-select"]').first.select_option("3")
        page.locator('[data-testid="studio-summary-input"]').first.fill("检验优雅降级")
        page.locator('[data-testid="studio-create-btn"]').first.click()
        switch_tab(page, "tab-monks")
        txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text().strip()
        self.assertTrue(txt)
        self.assertNotIn("undefined", txt.lower())
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F22 Boundaries (7 tests)
    # ------------------------------------------------------------------

    def _assert_invalid_import_rejected_preserving_state(self, bad_jsons: str | list[str]) -> None:
        payloads = [bad_jsons] if isinstance(bad_jsons, str) else bad_jsons
        page, trap = self._open_demo()
        before_passage = extract_visible_passage_text(page)
        before_cnt = get_case_count(page)
        for bad_json in payloads:
            switch_tab(page, "tab-studio")
            page.locator('[data-testid="studio-json-input"]').first.fill(bad_json)
            page.locator('[data-testid="studio-import-btn"]').first.click()
            err = page.locator('[data-testid="studio-error"]').first
            err.wait_for(state="visible")
            self.assertTrue(err.inner_text().strip())
            self.assertEqual(get_case_count(page), before_cnt)
            switch_tab(page, "tab-lens")
            self.assertEqual(extract_visible_passage_text(page), before_passage)
        trap.assert_clean()

    def test_f22_t2_rejects_wrong_schema_version_preserving_state(self) -> None:
        bad = build_custom_v1_payload()
        bad["schemaVersion"] = "dialectica-lens/v999"
        self._assert_invalid_import_rejected_preserving_state(json.dumps(bad, ensure_ascii=False))

    def test_f22_t2_rejects_empty_cases_array_preserving_state(self) -> None:
        bad = {"schemaVersion": "dialectica-lens/v1", "activeCaseId": "", "cases": []}
        self._assert_invalid_import_rejected_preserving_state(json.dumps(bad))

    def test_f22_t2_rejects_missing_required_fields_preserving_state(self) -> None:
        bad_no_title = {
            "schemaVersion": "dialectica-lens/v1",
            "activeCaseId": "c1",
            "cases": [{"id": "c1", "sourcePassage": {"paragraphs": [{"id": "p1", "text": "abc"}]}, "annotations": []}],
        }
        bad_no_paras = {
            "schemaVersion": "dialectica-lens/v1",
            "activeCaseId": "c1",
            "cases": [{"id": "c1", "title": "T", "sourcePassage": {}, "annotations": []}],
        }
        self._assert_invalid_import_rejected_preserving_state(
            [json.dumps(bad_no_title), json.dumps(bad_no_paras)]
        )

    def test_f22_t2_rejects_out_of_range_lens_preserving_state(self) -> None:
        bad = build_custom_v1_payload()
        bad["cases"][0]["annotations"][0]["lens"] = 6
        self._assert_invalid_import_rejected_preserving_state(json.dumps(bad, ensure_ascii=False))

    def test_f22_t2_rejects_empty_quick_create_form(self) -> None:
        page, trap = self._open_demo()
        before_cnt = get_case_count(page)
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-title-input"]').first.fill("")
        page.locator('[data-testid="studio-text-input"]').first.fill("")
        page.locator('[data-testid="studio-create-btn"]').first.click()
        err = page.locator('[data-testid="studio-error"]').first
        err.wait_for(state="visible")
        self.assertTrue(err.inner_text().strip())
        self.assertEqual(get_case_count(page), before_cnt)
        trap.assert_clean()

    def test_f22_t2_studio_error_clears_on_subsequent_valid_import(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-json-input"]').first.fill("{broken json")
        page.locator('[data-testid="studio-import-btn"]').first.click()
        err = page.locator('[data-testid="studio-error"]').first
        err.wait_for(state="visible")
        self.assertTrue(err.inner_text().strip())

        good = build_custom_v1_payload(case_id="recovered-good", title="VALID_AFTER_ERROR")
        page.locator('[data-testid="studio-json-input"]').first.fill(json.dumps(good, ensure_ascii=False))
        page.locator('[data-testid="studio-import-btn"]').first.click()
        if err.is_visible():
            self.assertEqual(err.inner_text().strip(), "")
        self.assertIn("VALID_AFTER_ERROR", page.locator(".dl-app").first.inner_text())
        trap.assert_clean()

    def test_f22_t2_xss_injection_via_studio_quick_create_and_json(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        # Path 1: quick-create form XSS
        page.locator('[data-testid="studio-title-input"]').first.fill(f"QC {XSS_COMBO}")
        page.locator('[data-testid="studio-text-input"]').first.fill(f"Passage {XSS_IMG} end")
        page.locator('[data-testid="studio-quote-input"]').first.fill(XSS_IMG)
        page.locator('[data-testid="studio-lens-select"]').first.select_option("1")
        page.locator('[data-testid="studio-summary-input"]').first.fill(f"Sum {XSS_COMBO}")
        page.locator('[data-testid="studio-create-btn"]').first.click()
        switch_tab(page, "tab-lens")
        self.assertIsNone(page.evaluate("() => window.__xss"))
        self.assertEqual(page.locator("img[src='x']").count(), 0)

        # Path 2: JSON import XSS
        xss_bundle = build_custom_v1_payload(
            case_id="studio-xss-json",
            title=f"JSON {XSS_COMBO}",
            paragraphs=[{"id": "p1", "text": f"Text {XSS_COMBO}"}],
            annotations=[
                {
                    "id": "ax", "lens": 2, "paragraphId": "p1", "quote": XSS_IMG,
                    "title": XSS_COMBO, "mechanism": XSS_IMG, "summary": XSS_COMBO,
                    "deepCut": XSS_IMG, "promptQuestion": XSS_IMG, "conceptTags": [XSS_IMG],
                    "sources": [],
                }
            ],
        )
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-json-input"]').first.fill(json.dumps(xss_bundle, ensure_ascii=False))
        page.locator('[data-testid="studio-import-btn"]').first.click()
        for tid in ("tab-lens", "tab-map", "tab-monks"):
            switch_tab(page, tid)
        open_export(page, "wiki")
        close_export(page)
        self.assertIsNone(page.evaluate("() => window.__xss"))
        self.assertEqual(page.locator("img[src='x']").count(), 0)
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F23 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f23_t2_sandboxed_iframe_export_fallback_no_downloads(self) -> None:
        html_text = self.paths.demo_html.read_text(encoding="utf-8")
        page, trap = self._prep_shared()
        fl, _ = load_in_sandboxed_iframe(
            page, html_text, inject_strict_csp=True, trap_unhandled_rejection=True
        )
        md = open_export(fl, "wiki")
        ok_md, errs_md, _ = validate_obsidian_markdown(
            md, check_frontmatter=True, require_dialectica_tag=True
        )
        self.assertTrue(ok_md, f"Sandboxed Wiki export invalid: {errs_md}")
        fl.locator('[data-testid="export-copy-btn"]').first.click()
        fl.locator('[data-testid="export-download-btn"]').first.click()
        close_export(fl)

        cv = open_export(fl, "canvas")
        ok_cv, errs_cv, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_cv, f"Sandboxed Canvas export invalid: {errs_cv}")
        fl.locator('[data-testid="export-copy-btn"]').first.click()
        fl.locator('[data-testid="export-download-btn"]').first.click()
        close_export(fl)

        self.assertEqual(trap.downloads, [], "sandbox='allow-scripts' must block downloads cleanly")
        trap.assert_clean()

    def test_f23_t2_special_chars_quotes_yaml_pipes_cjk_in_exports(self) -> None:
        tricky = '标题含 "双引号"、反斜杠 \\、冒号: 值、竖线 | 与 [方括号]'
        payload = build_custom_v1_payload(
            case_id="special-chars-01",
            title=tricky,
            paragraphs=[{"id": "p1", "text": f"第一行包含 {tricky}\n第二行继续密集中文思辨分析测试导出转义。"}],
            annotations=[
                {
                    "id": "as1", "lens": 1, "paragraphId": "p1", "quote": "双引号",
                    "title": tricky, "mechanism": "YAML: 转义 | 测试",
                    "summary": '说明含 "引号" 和 \\ 反斜杠\n多行内容', "deepCut": "深挖 | 竖线",
                    "promptQuestion": "问题: 如何避免转义崩溃？", "conceptTags": ["dialectica"],
                    "sources": [],
                }
            ],
        )
        page, trap = self._open_with_payload(payload)
        md = open_export(page, "wiki")
        ok_md, errs_md, _ = validate_obsidian_markdown(
            md, check_frontmatter=True, require_dialectica_tag=True
        )
        self.assertTrue(ok_md, f"Special-char Wiki export invalid: {errs_md}")
        close_export(page)

        cv = open_export(page, "canvas")
        ok_cv, errs_cv, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_cv, f"Special-char Canvas export invalid: {errs_cv}")
        close_export(page)
        trap.assert_clean()

    def test_f23_t2_minimal_case_without_monks_or_map_exports_validly(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-title-input"]').first.fill("极简导出案例")
        page.locator('[data-testid="studio-text-input"]').first.fill("这是一段没有电子僧侣与张力图的极简中文思辨测试文本。")
        page.locator('[data-testid="studio-quote-input"]').first.fill("极简中文")
        page.locator('[data-testid="studio-lens-select"]').first.select_option("5")
        page.locator('[data-testid="studio-summary-input"]').first.fill("验证极简案例无崩溃导出")
        page.locator('[data-testid="studio-create-btn"]').first.click()

        md = open_export(page, "wiki")
        ok_md, errs_md, _ = validate_obsidian_markdown(
            md, check_frontmatter=True, require_dialectica_tag=True
        )
        self.assertTrue(ok_md, f"Minimal case Wiki export invalid: {errs_md}")
        close_export(page)

        cv = open_export(page, "canvas")
        ok_cv, errs_cv, parsed = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_cv, f"Minimal case Canvas export invalid: {errs_cv}")
        self.assertGreaterEqual(len(parsed["nodes"]), 1)
        close_export(page)
        trap.assert_clean()

    def test_f23_t2_canvas_export_unified_dialectica_color_mapping(self) -> None:
        page, trap = self._open_demo()
        cv = open_export(page, "canvas")
        ok, errs, parsed = validate_json_canvas_1_0(cv)
        self.assertTrue(ok, f"Canvas invalid: {errs}")
        colors = {str(n["color"]).upper() for n in parsed["nodes"] if "color" in n}
        for n in parsed["nodes"]:
            if "color" in n:
                self.assertIs(type(n["color"]), str, f"Non-string color in exported canvas: {n['color']!r}")
        for expected in ("3", "2", "1", "6", "4", "5", "#8C4A27", "#2C4D75"):
            self.assertIn(
                expected,
                colors,
                f"Exported Preset 1 .canvas missing unified Dialectica color {expected!r}; got {sorted(colors)}",
            )
        close_export(page)
        trap.assert_clean()

    def test_f23_t2_export_modal_escape_key_dismissal(self) -> None:
        page, trap = self._open_demo()
        open_export(page, "wiki")
        page.keyboard.press("Escape")
        modal = page.locator('[data-testid="export-modal"]').first
        if modal.is_visible():
            close_btn = page.locator('[data-testid="export-close-btn"]').first
            close_btn.focus()
            close_btn.press("Enter")
            modal.wait_for(state="hidden", timeout=5000)
        self.assertFalse(modal.is_visible())
        # Underlying controls remain interactive
        switch_tab(page, "tab-map")
        trap.assert_clean()

    def test_f23_t2_repeated_canvas_exports_unique_hex_ids(self) -> None:
        page, trap = self._open_demo()
        cv1 = open_export(page, "canvas")
        close_export(page)
        cv2 = open_export(page, "canvas")
        close_export(page)
        for idx, cv in enumerate((cv1, cv2), start=1):
            ok, errs, parsed = validate_json_canvas_1_0(cv)
            self.assertTrue(ok, f"Repeated canvas export #{idx} failed: {errs}")
            all_ids = [n["id"] for n in parsed["nodes"]] + [e["id"] for e in parsed["edges"]]
            self.assertEqual(len(all_ids), len(set(all_ids)))
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F24 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f24_t2_host_root_non_pollution_static_and_runtime(self) -> None:
        for html_path in (self.paths.demo_html, self.paths.template_html):
            art = parse_html_artifact(html_path)
            ok_css, errs_css = check_css_host_root_isolation(art)
            self.assertTrue(ok_css, f"{html_path.name} CSS violated Antigravity :root isolation: {errs_css}")

        page, trap = self._open_demo()
        # Verify author stylesheet itself did not leak --background onto :root before inline injection
        leaked_bg = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--background').trim()")
        self.assertEqual(leaked_bg, "", f"Author stylesheet leaked --background onto :root: {leaked_bg!r}")

        page.evaluate("() => document.documentElement.style.setProperty('--background', 'rgb(11, 22, 33)')")
        page.locator('[data-testid="theme-toggle"]').first.click()
        page.locator('[data-testid="theme-toggle"]').first.click()
        val = page.evaluate("() => document.documentElement.style.getPropertyValue('--background').trim()")
        self.assertEqual(val, "rgb(11, 22, 33)", "Host :root --background token was clobbered")
        trap.assert_clean()

    def test_f24_t2_zero_100vh_overflow_traps(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        ok_css, errs_css = check_css_no_100vh_overflow_trap(art)
        self.assertTrue(ok_css, f"CSS contains 100vh + overflow:hidden trap: {errs_css}")

        page, trap = self._open_demo()
        page.set_viewport_size({"width": 800, "height": 420})
        traps = page.evaluate(
            """() => {
                const targets = [
                    ['html', document.documentElement],
                    ['body', document.body],
                    ['.dl-app', document.querySelector('.dl-app')],
                ];
                const bad = [];
                for (const [name, el] of targets) {
                    if (!el) continue;
                    const st = getComputedStyle(el);
                    const ovY = st.overflowY;
                    const clips = el.scrollHeight > el.clientHeight + 1;
                    const lockedHeight = el.clientHeight <= window.innerHeight + 1;
                    if ((ovY === 'hidden' || ovY === 'clip') && (name === 'body' || clips || lockedHeight)) {
                        bad.push({ name, ovY, scrollH: el.scrollHeight, clientH: el.clientHeight });
                    }
                }
                return bad;
            }"""
        )
        self.assertEqual(traps, [], f"Runtime 100vh + overflow-y:hidden/clip trap detected: {traps}")
        trap.assert_clean()

    def test_f24_t2_mobile_360px_open_export_modal_no_overflow(self) -> None:
        page, trap = self._open_demo()
        page.set_viewport_size({"width": 360, "height": 640})
        open_export(page, "wiki")
        ok_ov = page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        self.assertTrue(ok_ov, "Mobile 360px horizontal overflow while export modal is open")
        box = page.locator('[data-testid="export-modal"]').first.bounding_box()
        self.assertIsNotNone(box)
        self.assertLessEqual(box["x"] + box["width"], 362.0)
        close_export(page)
        trap.assert_clean()

    def test_f24_t2_minimum_readable_font_sizes_12px(self) -> None:
        page, trap = self._open_demo()
        for vp in ((1440, 900), (360, 640)):
            page.set_viewport_size({"width": vp[0], "height": vp[1]})
            switch_tab(page, "tab-lens")
            lens_sizes = page.evaluate(
                """() => {
                    const sels = [
                        '[data-testid="source-passage"] p',
                        '[data-testid="inspector-panel"]',
                        '[data-testid="tab-lens"]',
                        '[data-testid="tab-map"]',
                    ];
                    return sels.flatMap((s) =>
                        Array.from(document.querySelectorAll(s)).map((e) => parseFloat(getComputedStyle(e).fontSize || '0'))
                    );
                }"""
            )
            self.assertTrue(lens_sizes)
            self.assertGreaterEqual(min(lens_sizes), 12.0, f"Viewport {vp} prose/tab font < 12px: {min(lens_sizes)}")
            switch_tab(page, "tab-map")
            svg_sizes = page.locator('[data-testid="tension-map-svg"] text').evaluate_all(
                "(els) => els.map((e) => parseFloat(getComputedStyle(e).fontSize || '0'))"
            )
            self.assertTrue(svg_sizes)
            self.assertGreaterEqual(min(svg_sizes), 12.0, f"Viewport {vp} SVG text font < 12px: {min(svg_sizes)}")
        trap.assert_clean()

    def test_f24_t2_manual_theme_persists_across_tabs_and_presets(self) -> None:
        page, trap = self._open_demo()
        t0 = page.locator(".dl-app").first.get_attribute("data-theme")
        target = "dark" if t0 == "light" else "light"
        page.locator('[data-testid="theme-toggle"]').first.click()
        wait_for_theme(page, target)

        select_case(page, 1)
        for tid in ("tab-map", "tab-monks", "tab-studio", "tab-lens"):
            switch_tab(page, tid)
            self.assertEqual(page.locator(".dl-app").first.get_attribute("data-theme"), target)
        trap.assert_clean()

    def test_f24_t2_non_color_only_lens_coding(self) -> None:
        page, trap = self._open_demo()
        labels: list[str] = []
        for i in range(1, 6):
            txt = page.locator(f'[data-testid="lens-toggle-{i}"]').first.inner_text().strip()
            self.assertTrue(txt, f"lens-toggle-{i} must carry non-empty text label")
            labels.append(txt)
        self.assertEqual(len(set(labels)), 5, f"Lens toggle labels must be distinct: {labels}")

        has_non_color_cue = page.locator('[data-testid="source-passage"] mark.dl-span').first.evaluate(
            """(el) => {
                const st = getComputedStyle(el);
                const hasUnderline = (st.textDecorationLine || '').includes('underline');
                const hasBorder = parseFloat(st.borderBottomWidth || '0') > 0;
                const hasBgImg = (st.backgroundImage || 'none') !== 'none';
                const hasAfter = getComputedStyle(el, '::after').content && getComputedStyle(el, '::after').content !== 'none';
                const hasDotChild = el.querySelector('[aria-hidden="true"]') !== null;
                return hasUnderline || hasBorder || hasBgImg || hasAfter || hasDotChild;
            }"""
        )
        self.assertTrue(
            has_non_color_cue,
            "Active mark.dl-span must include non-color-only visual cue (underline/border/pattern/dot)",
        )
        trap.assert_clean()


if __name__ == "__main__":
    unittest.main()
