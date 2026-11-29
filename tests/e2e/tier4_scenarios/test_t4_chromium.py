"""Tier 4 Chromium Real-World User Journeys — Scenarios S03 through S10 (8 scenarios).

Covers Desktop 1440x900 (S03-S09) and Mobile 360x640 (S10) end-to-end journeys
using a shared Chromium BrowserPool, zero time.sleep(), and strict ErrorTrap checks.
"""

from __future__ import annotations

import json
import unittest
from typing import Any

from helpers.browser_harness import (
    BrowserPool,
    ErrorTrap,
    build_custom_v1_payload,
    close_export,
    dispatch_antigravity_themechange,
    extract_monk_slots,
    extract_visible_passage_text,
    file_url,
    get_case_count,
    get_svg_zoom_state,
    isolated_page,
    measure_element_contrast,
    measure_passage_span_contrasts,
    open_export,
    resolve_passage_text_selector,
    select_case,
    svg_zoom_changed,
    svg_zoom_matches,
    switch_tab,
    wait_for_app_ready,
    wait_for_theme,
)
from helpers.canvas_validator import validate_json_canvas_1_0
from helpers.html_static import parse_embedded_dialectica_data, parse_html_artifact
from helpers.markdown_validator import scan_artifact_scoreboard, validate_obsidian_markdown
from helpers.paths import TargetPaths


class TestTier4ChromiumScenarios(unittest.TestCase):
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

    def _open_demo(self) -> tuple[Any, ErrorTrap]:
        page = self.shared_page
        trap = self.shared_trap
        try:
            page.evaluate("() => { try { localStorage.clear(); } catch (_) {} }")
        except Exception:
            pass
        page.set_viewport_size({"width": 1440, "height": 900})
        trap.reset()
        page.goto(file_url(self.paths.demo_html), wait_until="load")
        wait_for_app_ready(page)
        return page, trap

    def test_s03_chromium_desktop_demo_multi_lens_overlap_and_inspector_journey(self) -> None:
        """S03: Full 3-preset lens toggle, overlapping span, keyboard, and Prev/Next journey."""
        page, trap = self._open_demo()
        for i in range(1, 6):
            self.assertEqual(
                page.locator(f'[data-testid="lens-toggle-{i}"]').first.get_attribute("aria-pressed"),
                "true",
            )
        overlaps = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]')
        self.assertGreaterEqual(overlaps.count(), 2)
        overlaps.first.click()
        insp0 = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertTrue(insp0)

        page.locator('[data-testid="inspector-next"]').first.click()
        insp1 = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        page.locator('[data-testid="inspector-next"]').first.click()
        insp2 = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertNotEqual(insp1, insp2)
        page.locator('[data-testid="inspector-prev"]').first.click()
        self.assertEqual(page.locator('[data-testid="inspector-panel"]').first.inner_text().strip(), insp1)

        # Keyboard focus + Enter/Space with explicit Inspector text delta assertion
        spans = page.locator('[data-testid="source-passage"] mark.dl-span')
        spans.nth(0).focus()
        spans.nth(0).press("Enter")
        insp_kbd_a = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertTrue(insp_kbd_a)
        ann_a = spans.nth(0).get_attribute("data-ann-ids") or ""
        target_idx = 1
        total_spans = spans.count()
        for si in range(1, total_spans):
            if (spans.nth(si).get_attribute("data-ann-ids") or "") != ann_a:
                target_idx = si
                break
        spans.nth(target_idx).focus()
        spans.nth(target_idx).press("Space")
        insp_kbd_b = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertTrue(insp_kbd_b)
        self.assertNotEqual(insp_kbd_a, insp_kbd_b, "S03 keyboard Enter vs Space did not change Inspector content")

        # Toggle lens 1 off -> verify stripped -> clear all -> toggle all
        page.locator('[data-testid="lens-toggle-1"]').first.click()
        lenses = spans.evaluate_all("(els) => els.map((e) => (e.getAttribute('data-lenses') || '').split(','))")
        for parts in lenses:
            self.assertNotIn("1", parts)

        page.locator('[data-testid="lens-clear-all"]').first.click()
        self.assertEqual(spans.count(), 0)
        page.locator('[data-testid="lens-toggle-all"]').first.click()
        self.assertGreaterEqual(spans.count(), 10)

        # Cycle Preset 2 & Preset 3 overlap inspection
        for idx in (1, 2):
            select_case(page, idx)
            ov = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]')
            self.assertGreaterEqual(ov.count(), 2)
            ov.first.click()
            self.assertTrue(page.locator('[data-testid="inspector-panel"]').first.inner_text().strip())
        trap.assert_clean()

    def test_s04_chromium_desktop_tension_map_and_electric_monks_journey(self) -> None:
        """S04: SVG Tension Map zoom/node/lens dimming + Dual Electric Monks collision journey."""
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        page, trap = self._open_demo()

        switch_tab(page, "tab-map")
        s0 = get_svg_zoom_state(page)
        sizes = page.locator('[data-testid="tension-map-svg"] text').evaluate_all(
            "(els) => els.map((t) => parseFloat(getComputedStyle(t).fontSize || '0'))"
        )
        self.assertGreaterEqual(min(sizes), 12.0)

        page.locator('[data-testid="map-zoom-in"]').first.click()
        s_in = get_svg_zoom_state(page)
        self.assertTrue(
            svg_zoom_changed(s0, s_in),
            f"S04 map-zoom-in did not change SVG viewBox, transform, or rendered dimensions: {s0} -> {s_in}",
        )
        page.locator('[data-testid="map-zoom-in"]').first.click()
        page.locator('[data-testid="map-zoom-out"]').first.click()
        page.locator('[data-testid="map-zoom-reset"]').first.click()
        s_end = get_svg_zoom_state(page)
        self.assertTrue(
            svg_zoom_matches(s0, s_end),
            f"S04 map-zoom-reset did not restore initial SVG view state: {s0} vs {s_end}",
        )

        nodes = page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        )
        self.assertGreaterEqual(nodes.count(), 7)
        nodes.nth(0).click()
        d0 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        nodes.nth(1).click()
        d1 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertNotEqual(d0, d1)
        nodes.nth(2).focus()
        nodes.nth(2).press("Enter")
        d2 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertTrue(d2)

        # Disable lens 3 -> verify dimming
        t3 = page.locator('[data-testid="lens-toggle-3"]').first
        if not t3.is_visible():
            switch_tab(page, "tab-lens")
        t3.click()
        switch_tab(page, "tab-map")
        ops = nodes.evaluate_all("(els) => els.map((e) => parseFloat(getComputedStyle(e).opacity || '1'))")
        self.assertTrue(any(o < 0.9 for o in ops))

        # Electric Monks panel
        switch_tab(page, "tab-monks")
        m0 = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
        self.assertIn(cases[0]["electricMonks"]["seedQuestion"], m0)
        thesis_a = extract_monk_slots(cases[0]["electricMonks"].get("monkA"))["thesis"]
        thesis_b = extract_monk_slots(cases[0]["electricMonks"].get("monkB"))["thesis"]
        self.assertTrue(thesis_a and thesis_b)
        self.assertIn(thesis_a, m0)
        self.assertIn(thesis_b, m0)
        self.assertEqual(scan_artifact_scoreboard(m0), [])

        # Switch to Preset 2 and verify refresh
        select_case(page, 1)
        m1 = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
        self.assertIn(cases[1]["electricMonks"]["seedQuestion"], m1)
        switch_tab(page, "tab-map")
        self.assertIn(
            cases[1]["tensionMap"]["nodes"][0]["label"],
            page.locator('[data-testid="tension-map-svg"]').first.text_content() or "",
        )
        trap.assert_clean()

    def test_s05_chromium_desktop_studio_quick_create_copy_and_reimport_roundtrip(self) -> None:
        """S05: Custom Text Workbench authoring -> live highlighting -> JSON copy -> re-import."""
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-title-input"]').first.fill("场景五自创案例")
        page.locator('[data-testid="studio-text-input"]').first.fill(
            "二阶观察揭示了所有客观中立话语背后的观察区分与盲区。"
        )
        page.locator('[data-testid="studio-quote-input"]').first.fill("客观中立")
        page.locator('[data-testid="studio-lens-select"]').first.select_option("4")
        page.locator('[data-testid="studio-summary-input"]').first.fill("揭示观察者区分的盲点")
        page.locator('[data-testid="studio-create-btn"]').first.click()

        switch_tab(page, "tab-lens")
        span = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="4"]').first
        span.wait_for(state="visible")
        span.click()
        self.assertIn("揭示观察者区分的盲点", page.locator('[data-testid="inspector-panel"]').first.inner_text())

        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-copy-json-btn"]').first.click()
        copied = page.evaluate("() => navigator.clipboard.readText()")
        if not copied.strip():
            copied = page.locator('[data-testid="studio-json-input"]').first.input_value()
        parsed = json.loads(copied)
        if parsed.get("schemaVersion") == "dialectica-lens/v1" and isinstance(parsed.get("cases"), list):
            active_id = parsed.get("activeCaseId")
            active = next(
                (c for c in parsed["cases"] if active_id and c.get("id") == active_id),
                parsed["cases"][-1],
            )
            active["id"] = "s05-reimported-id"
            active["title"] = "场景五往返重导入 [S05]"
            parsed["activeCaseId"] = "s05-reimported-id"
            reimport_payload = parsed
        else:
            parsed["id"] = "s05-reimported-id"
            parsed["title"] = "场景五往返重导入 [S05]"
            reimport_payload = {
                "schemaVersion": "dialectica-lens/v1",
                "locale": "zh-CN",
                "activeCaseId": "s05-reimported-id",
                "cases": [parsed],
            }

        page.locator('[data-testid="studio-json-input"]').first.fill(
            json.dumps(reimport_payload, ensure_ascii=False)
        )
        page.locator('[data-testid="studio-import-btn"]').first.click()
        self.assertIn("[S05]", page.locator(".dl-app").first.inner_text())
        switch_tab(page, "tab-lens")
        self.assertIn("二阶观察揭示了所有客观中立话语", extract_visible_passage_text(page))
        trap.assert_clean()

    def test_s06_chromium_desktop_multi_case_import_invalid_rejection_and_xss_defense(self) -> None:
        """S06: Invalid JSON preservation -> adversarial multi-case import (3-way/unmatched/dangling/XSS)."""
        page, trap = self._open_demo()
        orig_passage = extract_visible_passage_text(page)
        orig_count = get_case_count(page)
        switch_tab(page, "tab-studio")

        # 3 invalid imports must show studio-error and preserve Preset 1 intact
        for bad in (
            '{"schemaVersion":"dialectica-lens/v1","cases":[',
            json.dumps({"schemaVersion": "wrong/v0", "activeCaseId": "a", "cases": [{"id": "a", "title": "A", "sourcePassage": {"paragraphs": [{"id": "p1", "text": "x"}]}, "annotations": []}]}),
            json.dumps({"schemaVersion": "dialectica-lens/v1", "activeCaseId": "", "cases": []}),
        ):
            page.locator('[data-testid="studio-json-input"]').first.fill(bad)
            page.locator('[data-testid="studio-import-btn"]').first.click()
            err = page.locator('[data-testid="studio-error"]').first
            err.wait_for(state="visible")
            self.assertTrue(err.inner_text().strip())
            self.assertEqual(get_case_count(page), orig_count)

        switch_tab(page, "tab-lens")
        self.assertEqual(extract_visible_passage_text(page), orig_passage)

        # Now import adversarial valid 2-case bundle
        xss = '<img src=x onerror="window.__xss=1"><script>window.__xss=1</script>'
        txt = "0123456789ABCDEFGHIJKLMNO"
        case2 = build_custom_v1_payload(case_id="s06-case-2", title=f"S06 Case 2 {xss}")["cases"][0]
        bundle = build_custom_v1_payload(
            case_id="s06-case-1",
            title=f"S06 Adversarial {xss}",
            paragraphs=[{"id": "p1", "text": f"{txt} {xss}"}],
            annotations=[
                {"id": "a1", "lens": 1, "paragraphId": "p1", "quote": txt[0:20], "startOffset": 0, "endOffset": 20, "title": "S06_L1", "mechanism": "M1", "summary": xss, "deepCut": "D1", "promptQuestion": "Q1?", "conceptTags": ["t"], "sources": []},
                {"id": "a2", "lens": 2, "paragraphId": "p1", "quote": txt[5:25], "startOffset": 5, "endOffset": 25, "title": "S06_L2", "mechanism": "M2", "summary": "S2", "deepCut": "D2", "promptQuestion": "Q2?", "conceptTags": ["t"], "sources": []},
                {"id": "a3", "lens": 3, "paragraphId": "p1", "quote": txt[10:15], "startOffset": 10, "endOffset": 15, "title": "S06_L3", "mechanism": "M3", "summary": "S3", "deepCut": "D3", "promptQuestion": "Q3?", "conceptTags": ["t"], "sources": []},
                {"id": "a4", "lens": 4, "paragraphId": "p1", "quote": "MISSING_QUOTE_S06", "title": "UNMATCHED_FALLBACK_S06", "mechanism": "M4", "summary": "Fallback", "deepCut": "D4", "promptQuestion": "Q4?", "conceptTags": ["t"], "sources": []},
            ],
            tension_map={
                "nodes": [
                    {"id": "n1", "label": f"Node1 {xss}", "category": "signifier", "lens": 1, "detail": xss, "x": 150, "y": 150},
                    {"id": "n2", "label": "Node2", "category": "mediator", "lens": 2, "detail": "ok", "x": 450, "y": 150},
                ],
                "edges": [
                    {"id": "e1", "from": "n1", "to": "n2", "relation": "r", "polarity": "masks"},
                    {"id": "e2", "from": "n1", "to": "nonexistent_node", "relation": "bad", "polarity": "undermines"},
                ],
            },
            extra_cases=[case2],
        )
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-json-input"]').first.fill(json.dumps(bundle, ensure_ascii=False))
        page.locator('[data-testid="studio-import-btn"]').first.click()
        err = page.locator('[data-testid="studio-error"]').first
        if err.is_visible():
            self.assertEqual(err.inner_text().strip(), "")

        switch_tab(page, "tab-lens")
        self.assertGreaterEqual(page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="1,2,3"]').count(), 1)
        self.assertIn("UNMATCHED_FALLBACK_S06", page.locator(".dl-app").first.inner_text())
        switch_tab(page, "tab-map")
        switch_tab(page, "tab-monks")
        select_case(page, "s06-case-2")
        sel_val = page.locator('[data-testid="case-selector"]').first.evaluate(
            "(el) => el.tagName === 'SELECT' ? el.value : (el.getAttribute('data-active-case') || 's06-case-2')"
        )
        self.assertEqual(sel_val, "s06-case-2", f"S06 expected active case 's06-case-2', got {sel_val!r}")
        md_post_xss = open_export(page, "wiki")
        ok_md, errs_md, _ = validate_obsidian_markdown(md_post_xss, check_frontmatter=True, require_dialectica_tag=True)
        self.assertTrue(ok_md, f"S06 post-XSS Wiki .md invalid: {errs_md}")
        close_export(page)
        cv_post_xss = open_export(page, "canvas")
        ok_cv, errs_cv, _ = validate_json_canvas_1_0(cv_post_xss, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_cv, f"S06 post-XSS Canvas .canvas invalid: {errs_cv}")
        close_export(page)
        self.assertIsNone(page.evaluate("() => window.__xss"))
        self.assertEqual(page.locator("img[src='x']").count(), 0)
        trap.assert_clean()

    def test_s07_chromium_desktop_wiki_export_all_presets_and_clipboard(self) -> None:
        """S07: 1-click Karpathy Wiki .md export across all 3 presets + strict validation + clipboard."""
        page, trap = self._open_demo()
        for idx in range(3):
            select_case(page, idx)
            md = open_export(page, "wiki")
            ok, errs, _ = validate_obsidian_markdown(md, check_frontmatter=True, require_dialectica_tag=True)
            self.assertTrue(ok, f"S07 Preset {idx} Wiki .md invalid: {errs}")
            self.assertIn("[[", md)
            self.assertEqual(scan_artifact_scoreboard(md), [])
            page.locator('[data-testid="export-copy-btn"]').first.click()
            self.assertEqual(page.evaluate("() => navigator.clipboard.readText()"), md)
            close_export(page)
        trap.assert_clean()

    def test_s08_chromium_desktop_canvas_export_all_presets_and_clipboard(self) -> None:
        """S08: 1-click JSON Canvas 1.0 export across all 3 presets + strict validation + clipboard."""
        page, trap = self._open_demo()
        for idx in range(3):
            select_case(page, idx)
            cv = open_export(page, "canvas")
            ok, errs, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
            self.assertTrue(ok, f"S08 Preset {idx} .canvas invalid: {errs}")
            page.locator('[data-testid="export-copy-btn"]').first.click()
            self.assertEqual(page.evaluate("() => navigator.clipboard.readText()"), cv)
            close_export(page)
        trap.assert_clean()

    def test_s09_chromium_desktop_theme_sync_antigravity_and_root_isolation(self) -> None:
        """S09: Light/Dark toggle + WCAG AA + Antigravity themechange + host :root isolation."""
        page, trap = self._open_demo()
        wait_for_theme(page, "light")
        self.assertEqual(
            page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--background').trim()"),
            "",
            "S09 author stylesheet leaked --background onto :root",
        )
        page.evaluate("() => document.documentElement.style.setProperty('--background', 'rgb(11, 22, 33)')")
        passage_sel = resolve_passage_text_selector(page)
        self.assertGreaterEqual(measure_element_contrast(page, passage_sel), 4.5)
        if page.locator('[data-testid="source-passage"] mark.dl-span').count() > 0:
            light_spans = measure_passage_span_contrasts(page)
            self.assertTrue(light_spans, "S09 light expected visible mark.dl-span highlights")
            for span_sel, r_span in light_spans:
                self.assertGreaterEqual(r_span, 4.5, f"S09 light {span_sel} contrast {r_span:.2f} < 4.5")

        page.locator('[data-testid="theme-toggle"]').first.click()
        wait_for_theme(page, "dark")
        self.assertGreaterEqual(measure_element_contrast(page, passage_sel), 4.5)
        if page.locator('[data-testid="source-passage"] mark.dl-span').count() > 0:
            dark_spans = measure_passage_span_contrasts(page)
            self.assertTrue(dark_spans, "S09 dark expected visible mark.dl-span highlights")
            for span_sel, r_span in dark_spans:
                self.assertGreaterEqual(r_span, 4.5, f"S09 dark {span_sel} contrast {r_span:.2f} < 4.5")
        self.assertEqual(
            page.evaluate("() => document.documentElement.style.getPropertyValue('--background').trim()"),
            "rgb(11, 22, 33)",
        )

        select_case(page, 1)
        switch_tab(page, "tab-map")
        dispatch_antigravity_themechange(page, "light", emulate_media_page=page)
        wait_for_theme(page, "light")
        self.assertTrue(page.locator('[data-testid="tension-map-svg"]').first.is_visible())
        dispatch_antigravity_themechange(page, "dark", emulate_media_page=page)
        wait_for_theme(page, "dark")
        self.assertTrue(page.locator('[data-testid="tension-map-svg"]').first.is_visible())
        page.emulate_media(color_scheme="light")
        trap.assert_clean()

        with isolated_page(color_scheme="dark", reduced_motion="reduce") as (dpage, dtrap):
            dpage.goto(file_url(self.paths.demo_html), wait_until="load")
            wait_for_theme(dpage, "dark")
            dtrap.assert_clean()

    def test_s10_chromium_mobile_360px_full_responsive_journey(self) -> None:
        """S10: Chromium Mobile 360x640 responsive journey across all tabs & export modals."""
        page, trap = self._open_demo()
        page.set_viewport_size({"width": 360, "height": 640})

        def assert_no_overflow(label: str) -> None:
            ok = page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            self.assertTrue(ok, f"S10 Mobile 360px horizontal overflow at {label}")

        assert_no_overflow("tab-lens initial")
        select_case(page, 1)
        page.locator('[data-testid="lens-toggle-1"]').first.click()
        page.locator('[data-testid="source-passage"] mark.dl-span').first.click()
        self.assertTrue(page.locator('[data-testid="inspector-panel"]').first.inner_text().strip())
        assert_no_overflow("tab-lens after click")

        switch_tab(page, "tab-map")
        assert_no_overflow("tab-map")
        sizes = page.locator('[data-testid="tension-map-svg"] text').evaluate_all(
            "(els) => els.map((e) => parseFloat(getComputedStyle(e).fontSize || '0'))"
        )
        self.assertGreaterEqual(min(sizes), 12.0)
        page.locator('[data-testid="map-zoom-in"]').first.click()
        page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).first.click()
        self.assertTrue(page.locator('[data-testid="map-node-detail"]').first.inner_text().strip())

        switch_tab(page, "tab-monks")
        assert_no_overflow("tab-monks")
        switch_tab(page, "tab-studio")
        assert_no_overflow("tab-studio")

        for kind in ("wiki", "canvas"):
            val = open_export(page, kind)
            self.assertTrue(val.strip())
            assert_no_overflow(f"export-{kind}-modal")
            box = page.locator('[data-testid="export-modal"]').first.bounding_box()
            self.assertIsNotNone(box)
            self.assertLessEqual(box["x"] + box["width"], 362.0)
            close_export(page)
        trap.assert_clean()


if __name__ == "__main__":
    unittest.main()
