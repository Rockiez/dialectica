"""Tier 1 Feature Coverage Tests — M4 Interactive Dialectical Lens UI (F17-F24).

48 tests total (6 per feature across F17-F24) sharing a process-wide Chromium
BrowserPool with fresh per-test pages and strict ErrorTrap assertions.
"""

from __future__ import annotations

import json
import re
import unittest
from typing import Any

from helpers.browser_harness import (
    BrowserPool,
    ErrorTrap,
    build_custom_v1_payload,
    close_export,
    dispatch_antigravity_themechange,
    extract_collision_slots,
    extract_monk_anchor,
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
from helpers.html_static import (
    check_inline_js_node,
    check_zero_cdn_static,
    parse_embedded_dialectica_data,
    parse_html_artifact,
)
from helpers.markdown_validator import scan_artifact_scoreboard, validate_obsidian_markdown
from helpers.paths import FOUR_EPISTEMIC_TAGS, TargetPaths


class TestTier1LensUI(unittest.TestCase):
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

    def _open_url(self, url: str) -> tuple[Any, ErrorTrap]:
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
        page.goto(url, wait_until="load")
        wait_for_app_ready(page)
        return page, trap

    def _open_demo(self) -> tuple[Any, ErrorTrap]:
        return self._open_url(file_url(self.paths.demo_html))

    def _open_template(self) -> tuple[Any, ErrorTrap]:
        return self._open_url(file_url(self.paths.template_html))

    def _ensure_lens_toggle_visible(self, page: Any) -> None:
        toggle = page.locator('[data-testid="lens-toggle-1"]').first
        if not toggle.is_visible():
            switch_tab(page, "tab-lens")
            toggle.wait_for(state="visible", timeout=5000)

    # ------------------------------------------------------------------
    # F17: Reusable Zero-CDN Dialectical Lens HTML Template (6 tests)
    # ------------------------------------------------------------------

    def test_f17_t1_template_exists_valid_html5_utf8(self) -> None:
        art = parse_html_artifact(self.paths.template_html)
        self.assertTrue(art.has_doctype, "Template missing <!DOCTYPE html>")
        self.assertGreaterEqual(len(art.styles), 1, "Template missing inline <style>")
        self.assertIsNotNone(art.data_json_raw, "Template missing #dialectica-data JSON script")
        self.assertGreaterEqual(len(art.exec_scripts), 1, "Template missing inline executable <script>")

    def test_f17_t1_zero_external_cdn_static(self) -> None:
        art = parse_html_artifact(self.paths.template_html)
        ok, errs = check_zero_cdn_static(art)
        self.assertTrue(ok, f"Template failed static Zero-CDN check: {errs}")

    def test_f17_t1_inline_js_node_check(self) -> None:
        art = parse_html_artifact(self.paths.template_html)
        ok, errs = check_inline_js_node(art)
        self.assertTrue(ok, f"Template inline JS syntax error: {errs}")

    def test_f17_t1_loads_embedded_dialectica_data(self) -> None:
        art = parse_html_artifact(self.paths.template_html)
        data = parse_embedded_dialectica_data(art)
        self.assertEqual(data.get("schemaVersion"), "dialectica-lens/v1")
        self.assertIsInstance(data.get("cases"), list)

        page, trap = self._open_template()
        for tid in ("tab-lens", "tab-map", "tab-monks", "tab-studio"):
            self.assertTrue(page.locator(f'[data-testid="{tid}"]').first.is_visible())
        if len(data["cases"]) > 0:
            self.assertTrue(page.locator('[data-testid="case-selector"]').first.is_visible())
            self.assertTrue(page.locator('[data-testid="source-passage"]').first.is_visible())
            for i in range(1, 6):
                self.assertTrue(page.locator(f'[data-testid="lens-toggle-{i}"]').first.is_visible())
        else:
            # Calibration #1: empty starter payload -> verify graceful empty state + Studio works
            app_text = page.locator(".dl-app").first.inner_text().strip()
            self.assertTrue(app_text, "Template empty state rendered blank screen")
            switch_tab(page, "tab-studio")
            self.assertTrue(page.locator('[data-testid="studio-panel"]').first.is_visible())
        trap.assert_clean()

    def test_f17_t1_window_dialectica_data_precedence(self) -> None:
        payload = build_custom_v1_payload(
            case_id="override-case-01",
            title="INJECTED_WINDOW_PRECEDENCE_TITLE",
            paragraphs=[{"id": "p1", "text": "INJECTED_UNIQUE_PASSAGE_ALPHA 透明指标 检验优先级。"}],
        )
        init_js = f"window.DIALECTICA_DATA = {json.dumps(payload, ensure_ascii=False)};"
        with isolated_page(init_script=init_js) as (page, trap):
            page.goto(file_url(self.paths.template_html), wait_until="load")
            wait_for_app_ready(page)
            app_text = page.locator(".dl-app").first.inner_text()
            self.assertIn("INJECTED_WINDOW_PRECEDENCE_TITLE", app_text)
            self.assertIn("INJECTED_UNIQUE_PASSAGE_ALPHA", extract_visible_passage_text(page))
            trap.assert_clean()

    def test_f17_t1_zero_network_and_runtime_errors(self) -> None:
        art = parse_html_artifact(self.paths.template_html)
        data = parse_embedded_dialectica_data(art)
        has_cases = len(data.get("cases", [])) > 0
        page, trap = self._open_template()
        for tid in ("tab-map", "tab-monks", "tab-studio", "tab-lens"):
            switch_tab(page, tid, expect_content=(has_cases or tid == "tab-studio"))
        page.locator('[data-testid="theme-toggle"]').first.click()
        if has_cases:
            if page.locator('[data-testid="lens-toggle-1"]').first.is_visible():
                page.locator('[data-testid="lens-toggle-1"]').first.click()
            open_export(page, "wiki")
            close_export(page)
            open_export(page, "canvas")
            close_export(page)
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F18: Previewable Live Demo with 3 Philosophical Presets (6 tests)
    # ------------------------------------------------------------------

    def test_f18_t1_demo_has_three_domain_presets(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        data = parse_embedded_dialectica_data(art)
        self.assertEqual(data.get("schemaVersion"), "dialectica-lens/v1")
        cases = data.get("cases", [])
        self.assertGreaterEqual(len(cases), 3, f"Demo must ship >= 3 presets, got {len(cases)}")

        blobs = [
            f"{c.get('title', '')} {c.get('subtitle', '')} {c.get('domainTag', '')}"
            for c in cases
        ]
        all_blob = "\n".join(blobs)
        self.assertRegex(all_blob, r"(?i)AI|对齐|治理|alignment|governance")
        self.assertRegex(all_blob, r"(?i)优绩|公平|效率|meritocra|fairness")
        self.assertRegex(all_blob, r"(?i)注意力|自由选择|推荐|attention")

        page, trap = self._open_demo()
        self.assertGreaterEqual(get_case_count(page), 3)
        trap.assert_clean()

    def test_f18_t1_each_preset_all_five_lenses_and_overlaps(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        page, trap = self._open_demo()

        for idx in range(3):
            c = cases[idx]
            anns = c.get("annotations", [])
            self.assertGreaterEqual(len(anns), 10, f"Preset {idx} has < 10 annotations")
            counts = {i: 0 for i in range(1, 6)}
            for a in anns:
                lens_val = int(a["lens"])
                if lens_val in counts:
                    counts[lens_val] += 1
            for lid, cnt in counts.items():
                self.assertGreaterEqual(cnt, 2, f"Preset {idx} lens {lid} has {cnt} < 2 annotations")

            select_case(page, idx)
            overlaps = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]').count()
            self.assertGreaterEqual(
                overlaps,
                2,
                f"Preset {idx} must render >= 2 overlapping multi-lens spans, got {overlaps}",
            )
        trap.assert_clean()

    def test_f18_t1_each_preset_tension_map_density_and_integrity(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        page, trap = self._open_demo()

        for idx in range(3):
            tm = cases[idx].get("tensionMap", {})
            nodes = tm.get("nodes", [])
            edges = tm.get("edges", [])
            self.assertGreaterEqual(len(nodes), 7, f"Preset {idx} tensionMap needs >= 7 nodes")
            self.assertGreaterEqual(len(edges), 8, f"Preset {idx} tensionMap needs >= 8 edges")
            nids = {n["id"] for n in nodes}
            self.assertEqual(len(nids), len(nodes), f"Preset {idx} has duplicate tensionMap node IDs")
            for n in nodes:
                for k in ("label", "category", "detail"):
                    self.assertTrue(str(n.get(k, "")).strip(), f"Preset {idx} node missing {k}")
            for e in edges:
                self.assertIn(e["from"], nids, f"Preset {idx} dangling edge from={e['from']}")
                self.assertIn(e["to"], nids, f"Preset {idx} dangling edge to={e['to']}")
                self.assertTrue(str(e.get("relation", "")).strip())
                self.assertTrue(str(e.get("polarity", "")).strip())

            select_case(page, idx)
            switch_tab(page, "tab-map")
            rendered_nodes = page.locator(
                '[data-testid="tension-map-svg"] [role="button"], '
                '[data-testid="tension-map-svg"] [tabindex="0"]'
            ).count()
            self.assertGreaterEqual(rendered_nodes, len(nodes))
        trap.assert_clean()

    def test_f18_t1_each_preset_complete_electric_monks_and_reframes(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        for idx in range(3):
            c = cases[idx]
            em = c.get("electricMonks", {})
            for k in ("seedQuestion", "isolationMode", "isolationNotice"):
                self.assertTrue(str(em.get(k, "")).strip(), f"Preset {idx} electricMonks missing {k}")
            for mk in ("monkA", "monkB"):
                slots = extract_monk_slots(em.get(mk))
                self.assertTrue(slots["name"] or slots["paradigm"], f"Preset {idx} {mk} missing name/title")
                self.assertTrue(slots["paradigm"], f"Preset {idx} {mk} missing paradigm")
                self.assertTrue(slots["thesis"], f"Preset {idx} {mk} missing thesis/coreThesis")
                self.assertTrue(slots["boundary"], f"Preset {idx} {mk} missing stressBoundary/boundary")
                self.assertGreaterEqual(len(slots["moves_items"]), 2, f"Preset {idx} {mk} needs >= 2 steelman moves")
                self.assertGreaterEqual(len(slots["costs_items"]), 1, f"Preset {idx} {mk} needs >= 1 accepted cost")
            col_slots = extract_collision_slots(em.get("collision"))
            for ck_label, ck_key in (
                ("irreducibleAxes", "axes_items"),
                ("sharedHiddenPremises", "premises_items"),
                ("immanentFractures", "fractures_items"),
                ("reframedQuestions", "reframes_items"),
            ):
                self.assertGreaterEqual(len(col_slots[ck_key]), 1, f"Preset {idx} collision missing {ck_label}")
            reframes = c.get("reframePrompts", [])
            self.assertGreaterEqual(len(reframes), 3, f"Preset {idx} needs >= 3 reframePrompts")
            for r in reframes:
                for rk in ("oldFrame", "newQuestion", "conceptualMove"):
                    self.assertTrue(str(r.get(rk, "")).strip())

    def test_f18_t1_verified_tagged_citations_all_presets(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        allowed = set(FOUR_EPISTEMIC_TAGS)
        for idx in range(3):
            sources = [
                s
                for a in cases[idx].get("annotations", [])
                for s in a.get("sources", [])
            ]
            self.assertGreaterEqual(len(sources), 5, f"Preset {idx} needs >= 5 citations")
            for s in sources:
                for k in ("author", "work", "year", "note"):
                    self.assertTrue(str(s.get(k, "")).strip(), f"Preset {idx} citation missing {k}")
                self.assertIn(
                    s.get("status"),
                    allowed,
                    f"Preset {idx} citation has invalid epistemic status {s.get('status')!r}",
                )

    def test_f18_t1_live_preset_switching_updates_all_views(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        page, trap = self._open_demo()

        seen_passages: list[str] = []
        for idx in (0, 1, 2, 0):
            select_case(page, idx)
            switch_tab(page, "tab-lens")
            p_text = extract_visible_passage_text(page)
            self.assertIn(cases[idx]["sourcePassage"]["paragraphs"][0]["text"][:16], p_text)
            if idx < 3 and len(seen_passages) < 3:
                seen_passages.append(p_text)
            switch_tab(page, "tab-map")
            svg_text = page.locator('[data-testid="tension-map-svg"]').first.text_content() or ""
            self.assertIn(cases[idx]["tensionMap"]["nodes"][0]["label"], svg_text)
            switch_tab(page, "tab-monks")
            monks_text = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
            self.assertIn(cases[idx]["electricMonks"]["seedQuestion"], monks_text)
            anchor_a = extract_monk_anchor(cases[idx]["electricMonks"].get("monkA"))
            if anchor_a:
                self.assertIn(anchor_a, monks_text)
        self.assertEqual(len(set(seen_passages)), 3, "Three presets must show distinct passages")
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F19: Multi-Lens Overlapping Span Highlighting & Inspector (6 tests)
    # ------------------------------------------------------------------

    def test_f19_t1_span_dom_and_aria_contract(self) -> None:
        page, trap = self._open_demo()
        spans = page.locator('[data-testid="source-passage"] mark.dl-span')
        cnt = spans.count()
        self.assertGreaterEqual(cnt, 10, f"Expected >= 10 rendered spans, got {cnt}")
        self.assertEqual(
            page.locator('[data-testid="source-passage"] mark mark').count(),
            0,
            "Flat boundary splitting violated: nested <mark><mark> detected",
        )
        attrs = spans.evaluate_all(
            """(els) => els.map((e) => ({
                lenses: e.getAttribute('data-lenses') || '',
                annIds: e.getAttribute('data-ann-ids') || '',
                tabindex: e.getAttribute('tabindex'),
                role: e.getAttribute('role'),
            }))"""
        )
        for a in attrs:
            self.assertRegex(a["lenses"], r"^[1-5](,[1-5])*$")
            self.assertTrue(a["annIds"].strip())
            self.assertEqual(a["tabindex"], "0")
            self.assertEqual(a["role"], "button")
        trap.assert_clean()

    def test_f19_t1_overlapping_span_multi_lens_inspector_stack(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        case0 = parse_embedded_dialectica_data(art)["cases"][0]
        ann_by_id = {a["id"]: a for a in case0["annotations"]}

        page, trap = self._open_demo()
        overlap = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]').first
        overlap.wait_for(state="visible")
        ann_ids = [x.strip() for x in (overlap.get_attribute("data-ann-ids") or "").split(",") if x.strip()]
        self.assertGreaterEqual(len(ann_ids), 2)
        overlap.click()

        insp_text = page.locator('[data-testid="inspector-panel"]').first.inner_text()
        for aid in ann_ids:
            ann = ann_by_id[aid]
            self.assertIn(ann["title"], insp_text)
            self.assertIn(ann["summary"], insp_text)
            self.assertIn(ann["promptQuestion"], insp_text)
            if ann.get("sources"):
                self.assertIn(ann["sources"][0]["status"], insp_text)
        trap.assert_clean()

    def test_f19_t1_individual_lens_toggles_update_aria_and_spans(self) -> None:
        page, trap = self._open_demo()
        for i in range(1, 6):
            self.assertEqual(
                page.locator(f'[data-testid="lens-toggle-{i}"]').first.get_attribute("aria-pressed"),
                "true",
            )
        t1 = page.locator('[data-testid="lens-toggle-1"]').first
        t1.click()
        self.assertEqual(t1.get_attribute("aria-pressed"), "false")

        lenses_after = page.locator('[data-testid="source-passage"] mark.dl-span').evaluate_all(
            "(els) => els.map((e) => (e.getAttribute('data-lenses') || '').split(','))"
        )
        self.assertTrue(len(lenses_after) > 0, "Other lenses should remain highlighted")
        for parts in lenses_after:
            self.assertNotIn("1", parts, "Lens 1 span remained active after toggling Lens 1 off")

        t1.click()
        self.assertEqual(t1.get_attribute("aria-pressed"), "true")
        has_l1 = page.locator('[data-testid="source-passage"] mark.dl-span').evaluate_all(
            "(els) => els.some((e) => (e.getAttribute('data-lenses') || '').split(',').includes('1'))"
        )
        self.assertTrue(has_l1, "Lens 1 spans did not restore after re-enabling")
        trap.assert_clean()

    def test_f19_t1_clear_all_and_toggle_all_lenses(self) -> None:
        page, trap = self._open_demo()
        initial_marks = page.locator('[data-testid="source-passage"] mark.dl-span').count()
        self.assertGreater(initial_marks, 0)

        page.locator('[data-testid="lens-clear-all"]').first.click()
        for i in range(1, 6):
            self.assertEqual(
                page.locator(f'[data-testid="lens-toggle-{i}"]').first.get_attribute("aria-pressed"),
                "false",
            )
        self.assertEqual(page.locator('[data-testid="source-passage"] mark.dl-span').count(), 0)
        self.assertTrue(extract_visible_passage_text(page).strip())

        page.locator('[data-testid="lens-toggle-all"]').first.click()
        for i in range(1, 6):
            self.assertEqual(
                page.locator(f'[data-testid="lens-toggle-{i}"]').first.get_attribute("aria-pressed"),
                "true",
            )
        self.assertEqual(
            page.locator('[data-testid="source-passage"] mark.dl-span').count(),
            initial_marks,
        )
        trap.assert_clean()

    def test_f19_t1_inspector_prev_next_stepping(self) -> None:
        page, trap = self._open_demo()
        page.locator('[data-testid="source-passage"] mark.dl-span').first.click()
        page.locator('[data-testid="inspector-next"]').first.click()
        t1 = page.locator('[data-testid="inspector-panel"]').first.inner_text()
        page.locator('[data-testid="inspector-next"]').first.click()
        t2 = page.locator('[data-testid="inspector-panel"]').first.inner_text()
        self.assertNotEqual(t1, t2, "inspector-next did not step to a different annotation")
        page.locator('[data-testid="inspector-prev"]').first.click()
        t_back = page.locator('[data-testid="inspector-panel"]').first.inner_text()
        self.assertEqual(t1, t_back, "inspector-prev did not return to prior stepped annotation")
        trap.assert_clean()

    def test_f19_t1_keyboard_activation_enter_and_space(self) -> None:
        page, trap = self._open_demo()
        spans = page.locator('[data-testid="source-passage"] mark.dl-span')
        first_ids = spans.nth(0).get_attribute("data-ann-ids")
        second_idx = 1
        for i in range(1, spans.count()):
            if spans.nth(i).get_attribute("data-ann-ids") != first_ids:
                second_idx = i
                break
        spans.nth(0).focus()
        spans.nth(0).press("Enter")
        insp_a = page.locator('[data-testid="inspector-panel"]').first.inner_text()

        spans.nth(second_idx).focus()
        spans.nth(second_idx).press("Space")
        insp_b = page.locator('[data-testid="inspector-panel"]').first.inner_text()

        self.assertTrue(insp_a.strip())
        self.assertTrue(insp_b.strip())
        self.assertNotEqual(insp_a, insp_b, "Keyboard Enter/Space did not switch Inspector selection")
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F20: Interactive Inline SVG Tension & Mediation Map (6 tests)
    # ------------------------------------------------------------------

    def test_f20_t1_svg_rendered_with_typed_nodes_and_bezier_edges(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        case0 = parse_embedded_dialectica_data(art)["cases"][0]
        page, trap = self._open_demo()
        switch_tab(page, "tab-map")

        svg = page.locator('[data-testid="tension-map-svg"]').first
        info = svg.evaluate(
            """(el) => {
                const r = el.getBoundingClientRect();
                const paths = Array.from(el.querySelectorAll('path')).map((p) => p.getAttribute('d') || '');
                const markers = el.querySelectorAll('defs marker').length;
                const nodes = el.querySelectorAll('[role="button"], [tabindex="0"]').length;
                return { tag: el.tagName.toLowerCase(), w: r.width, h: r.height, paths, markers, nodes };
            }"""
        )
        self.assertEqual(info["tag"], "svg")
        self.assertGreater(info["w"], 200)
        self.assertGreater(info["h"], 150)
        self.assertGreaterEqual(info["nodes"], len(case0["tensionMap"]["nodes"]))
        self.assertTrue(
            any(("Q" in d or "C" in d or "q" in d or "c" in d) for d in info["paths"]),
            "Tension Map SVG must render curved Bézier path edges (Q/C)",
        )
        self.assertGreaterEqual(info["markers"], 1, "Tension Map SVG missing <defs><marker> arrowheads")
        trap.assert_clean()

    def test_f20_t1_svg_label_font_size_minimum_12px(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-map")
        sizes = page.locator('[data-testid="tension-map-svg"] text').evaluate_all(
            "(els) => els.map((t) => parseFloat(getComputedStyle(t).fontSize || '0'))"
        )
        self.assertGreater(len(sizes), 0)
        self.assertGreaterEqual(min(sizes), 12.0, f"SVG <text> fontSize fell below 12px: {min(sizes)}")
        trap.assert_clean()

    def test_f20_t1_zoom_in_out_reset_controls(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-map")
        s0 = get_svg_zoom_state(page)
        page.locator('[data-testid="map-zoom-in"]').first.click()
        s_in = get_svg_zoom_state(page)
        self.assertTrue(
            svg_zoom_changed(s0, s_in),
            f"map-zoom-in did not change SVG viewBox, transform, or rendered dimensions: {s0} -> {s_in}",
        )
        page.locator('[data-testid="map-zoom-out"]').first.click()
        s_out = get_svg_zoom_state(page)
        self.assertTrue(
            svg_zoom_changed(s_in, s_out),
            f"map-zoom-out did not change SVG zoom state: {s_in} -> {s_out}",
        )
        # Ensure we are away from initial state before exercising map-zoom-reset
        if svg_zoom_matches(s0, s_out):
            page.locator('[data-testid="map-zoom-in"]').first.click()
            s_pre_reset = get_svg_zoom_state(page)
            self.assertTrue(
                svg_zoom_changed(s0, s_pre_reset),
                f"map-zoom-in before reset did not leave initial SVG state: {s0} -> {s_pre_reset}",
            )
        page.locator('[data-testid="map-zoom-reset"]').first.click()
        s_reset = get_svg_zoom_state(page)
        self.assertTrue(
            svg_zoom_matches(s0, s_reset),
            f"map-zoom-reset did not restore initial SVG view state: {s0} vs {s_reset}",
        )
        trap.assert_clean()

    def test_f20_t1_clickable_node_updates_map_node_detail(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-map")
        nodes = page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        )
        self.assertGreaterEqual(nodes.count(), 2)
        nodes.nth(0).click()
        d0 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        nodes.nth(1).click()
        d1 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertTrue(d0 and d1)
        self.assertNotEqual(d0, d1, "Clicking distinct SVG nodes did not update map-node-detail")
        trap.assert_clean()

    def test_f20_t1_keyboard_focusable_node_activation(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-map")
        nodes = page.locator('[data-testid="tension-map-svg"] [tabindex="0"]')
        self.assertGreaterEqual(nodes.count(), 2)
        nodes.nth(0).focus()
        nodes.nth(0).press("Enter")
        d0 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        nodes.nth(1).focus()
        nodes.nth(1).press("Space")
        d1 = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertTrue(d0 and d1)
        self.assertNotEqual(d0, d1)
        trap.assert_clean()

    def test_f20_t1_lens_filter_dims_inactive_nodes(self) -> None:
        page, trap = self._open_demo()
        self._ensure_lens_toggle_visible(page)
        page.locator('[data-testid="lens-toggle-1"]').first.click()
        switch_tab(page, "tab-map")

        opacities = page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).evaluate_all("(els) => els.map((e) => parseFloat(getComputedStyle(e).opacity || '1'))")
        self.assertTrue(any(o < 0.9 for o in opacities), f"Expected dimmed Lens-1 nodes (<0.9), got {opacities}")
        self.assertTrue(any(o >= 0.95 for o in opacities), f"Expected active nodes (>=0.95), got {opacities}")

        self._ensure_lens_toggle_visible(page)
        page.locator('[data-testid="lens-toggle-1"]').first.click()
        switch_tab(page, "tab-map")
        restored = page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).evaluate_all("(els) => els.map((e) => parseFloat(getComputedStyle(e).opacity || '1'))")
        self.assertTrue(all(o >= 0.95 for o in restored), f"Nodes did not restore full opacity: {restored}")
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F21: Dual Electric Monks Collision Panel (6 tests)
    # ------------------------------------------------------------------

    def test_f21_t1_monks_panel_seed_question_and_isolation_badge(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        em = parse_embedded_dialectica_data(art)["cases"][0]["electricMonks"]
        page, trap = self._open_demo()
        switch_tab(page, "tab-monks")
        txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
        self.assertIn(em["seedQuestion"], txt)
        self.assertIn(em["isolationNotice"], txt)
        trap.assert_clean()

    def test_f21_t1_monk_a_and_monk_b_all_required_slots(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        em = parse_embedded_dialectica_data(art)["cases"][0]["electricMonks"]
        page, trap = self._open_demo()
        switch_tab(page, "tab-monks")
        txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
        for mk in ("monkA", "monkB"):
            slots = extract_monk_slots(em.get(mk))
            self.assertTrue(slots["paradigm"] and slots["thesis"] and slots["boundary"], f"{mk} missing core slots")
            self.assertGreaterEqual(len(slots["moves_strings"]), 2, f"{mk} missing steelman moves")
            self.assertGreaterEqual(len(slots["costs_strings"]), 1, f"{mk} missing accepted costs")
            if slots["name"]:
                self.assertIn(slots["name"], txt)
            self.assertIn(slots["paradigm"], txt)
            self.assertIn(slots["thesis"], txt)
            self.assertIn(slots["boundary"], txt)
            for mv in slots["moves_strings"]:
                self.assertIn(mv, txt)
            for cost in slots["costs_strings"]:
                self.assertIn(cost, txt)
        trap.assert_clean()

    def test_f21_t1_phase3_collision_all_four_blocks(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        col_slots = extract_collision_slots(
            parse_embedded_dialectica_data(art)["cases"][0]["electricMonks"].get("collision")
        )
        page, trap = self._open_demo()
        switch_tab(page, "tab-monks")
        txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
        for block_name in ("axes_strings", "premises_strings", "fractures_strings", "reframes_strings"):
            self.assertGreaterEqual(len(col_slots[block_name]), 1, f"Collision missing {block_name}")
            for s in col_slots[block_name]:
                self.assertIn(s, txt)
        trap.assert_clean()

    def test_f21_t1_zero_scores_or_winner_verdicts_in_panel(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-monks")
        for idx in range(3):
            select_case(page, idx)
            txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
            hits = scan_artifact_scoreboard(txt)
            self.assertEqual(hits, [], f"Preset {idx} Monks panel leaked scoreboard/verdict: {hits}")
        trap.assert_clean()

    def test_f21_t1_preset_switch_updates_monks_panel(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        page, trap = self._open_demo()
        switch_tab(page, "tab-monks")
        for idx in range(3):
            select_case(page, idx)
            txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
            self.assertIn(cases[idx]["electricMonks"]["seedQuestion"], txt)
            anchor = extract_monk_slots(cases[idx]["electricMonks"].get("monkA"))["paradigm"] or extract_monk_anchor(
                cases[idx]["electricMonks"].get("monkA")
            )
            if anchor:
                self.assertIn(anchor, txt)
        trap.assert_clean()

    def test_f21_t1_responsive_monks_layout_desktop_and_mobile(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-monks")
        desk_ov = page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        self.assertTrue(desk_ov, "Desktop 1440px horizontal overflow on tab-monks")
        page.set_viewport_size({"width": 360, "height": 640})
        mob_ov = page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        self.assertTrue(mob_ov, "Mobile 360px horizontal overflow on tab-monks")
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F22: Live Custom Text & JSON Studio / Importer (6 tests)
    # ------------------------------------------------------------------

    def test_f22_t1_studio_panel_all_contract_controls_present(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        for tid in (
            "studio-panel",
            "studio-title-input",
            "studio-text-input",
            "studio-quote-input",
            "studio-lens-select",
            "studio-summary-input",
            "studio-create-btn",
            "studio-json-input",
            "studio-import-btn",
            "studio-copy-json-btn",
        ):
            self.assertTrue(
                page.locator(f'[data-testid="{tid}"]').first.is_visible(),
                f"Missing visible Studio control: {tid}",
            )
        self.assertGreaterEqual(page.locator('[data-testid="studio-error"]').count(), 1)
        trap.assert_clean()

    def test_f22_t1_quick_create_text_case_and_highlight(self) -> None:
        page, trap = self._open_demo()
        before_cnt = get_case_count(page)
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-title-input"]').first.fill("自定义思辨案例")
        page.locator('[data-testid="studio-text-input"]').first.fill(
            "算法推荐并不是中立镜子，它在塑造注意力结构。"
        )
        page.locator('[data-testid="studio-quote-input"]').first.fill("中立镜子")
        page.locator('[data-testid="studio-lens-select"]').first.select_option("2")
        page.locator('[data-testid="studio-summary-input"]').first.fill("将中介伪装成透明载体")
        page.locator('[data-testid="studio-create-btn"]').first.click()

        self.assertGreater(get_case_count(page), before_cnt)
        switch_tab(page, "tab-lens")
        self.assertIn("算法推荐并不是中立镜子", extract_visible_passage_text(page))
        span = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses="2"]').first
        span.wait_for(state="visible")
        self.assertIn("中立镜子", span.inner_text())
        span.click()
        self.assertIn("将中介伪装成透明载体", page.locator('[data-testid="inspector-panel"]').first.inner_text())
        trap.assert_clean()

    def test_f22_t1_import_valid_v1_json_bundle(self) -> None:
        extra = build_custom_v1_payload(
            case_id="imported-second-02",
            title="导入案例二：二次观察",
        )["cases"][0]
        bundle = build_custom_v1_payload(
            case_id="imported-first-01",
            title="导入案例一：透明指标",
            extra_cases=[extra],
        )
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-json-input"]').first.fill(
            json.dumps(bundle, ensure_ascii=False)
        )
        page.locator('[data-testid="studio-import-btn"]').first.click()

        err_el = page.locator('[data-testid="studio-error"]').first
        if err_el.is_visible():
            self.assertEqual(err_el.inner_text().strip(), "")
        switch_tab(page, "tab-lens")
        self.assertIn("透明指标", extract_visible_passage_text(page))
        switch_tab(page, "tab-map")
        self.assertIn("透明指标神话", page.locator('[data-testid="tension-map-svg"]').first.text_content() or "")
        switch_tab(page, "tab-monks")
        self.assertIn(
            bundle["cases"][0]["electricMonks"]["seedQuestion"],
            page.locator('[data-testid="electric-monks-panel"]').first.inner_text(),
        )
        trap.assert_clean()

    def test_f22_t1_copy_json_emits_valid_v1_schema(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        case0_title = parse_embedded_dialectica_data(art)["cases"][0]["title"]
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-copy-json-btn"]').first.click()
        copied = page.evaluate("() => navigator.clipboard.readText()")
        if not copied.strip():
            copied = page.locator('[data-testid="studio-json-input"]').first.input_value()
        parsed = json.loads(copied)
        if parsed.get("schemaVersion") == "dialectica-lens/v1":
            self.assertGreaterEqual(len(parsed.get("cases", [])), 1)
            self.assertTrue(any(c.get("title") == case0_title for c in parsed["cases"]))
        else:
            self.assertEqual(parsed.get("title"), case0_title)
            self.assertIn("sourcePassage", parsed)
            self.assertIn("annotations", parsed)
        trap.assert_clean()

    def test_f22_t1_copy_modify_reimport_roundtrip(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-copy-json-btn"]').first.click()
        copied = page.evaluate("() => navigator.clipboard.readText()")
        if not copied.strip():
            copied = page.locator('[data-testid="studio-json-input"]').first.input_value()
        parsed = json.loads(copied)
        if parsed.get("schemaVersion") == "dialectica-lens/v1" and isinstance(parsed.get("cases"), list):
            parsed["cases"][0]["id"] = "roundtrip-case-01"
            parsed["cases"][0]["title"] = parsed["cases"][0]["title"] + " [RT]"
            parsed["activeCaseId"] = "roundtrip-case-01"
            reimport_payload = parsed
        else:
            parsed["id"] = "roundtrip-case-01"
            parsed["title"] = str(parsed.get("title", "Case")) + " [RT]"
            reimport_payload = {
                "schemaVersion": "dialectica-lens/v1",
                "locale": "zh-CN",
                "activeCaseId": "roundtrip-case-01",
                "cases": [parsed],
            }

        page.locator('[data-testid="studio-json-input"]').first.fill(
            json.dumps(reimport_payload, ensure_ascii=False)
        )
        page.locator('[data-testid="studio-import-btn"]').first.click()
        self.assertIn("[RT]", page.locator(".dl-app").first.inner_text())
        trap.assert_clean()

    def test_f22_t1_malformed_json_inline_error_preserves_state(self) -> None:
        page, trap = self._open_demo()
        before_passage = extract_visible_passage_text(page)
        before_cnt = get_case_count(page)
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-json-input"]').first.fill(
            '{"schemaVersion":"dialectica-lens/v1","cases":['
        )
        page.locator('[data-testid="studio-import-btn"]').first.click()

        err = page.locator('[data-testid="studio-error"]').first
        err.wait_for(state="visible")
        self.assertTrue(err.inner_text().strip(), "Malformed JSON must render non-empty studio-error")
        self.assertEqual(get_case_count(page), before_cnt)
        switch_tab(page, "tab-lens")
        self.assertEqual(extract_visible_passage_text(page), before_passage)
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F23: 1-Click Karpathy Wiki .md & JSON Canvas 1.0 .canvas Export (6)
    # ------------------------------------------------------------------

    def test_f23_t1_wiki_export_modal_controls_and_close(self) -> None:
        page, trap = self._open_demo()
        md = open_export(page, "wiki")
        self.assertTrue(md.strip())
        for tid in ("export-copy-btn", "export-download-btn", "export-close-btn"):
            self.assertTrue(page.locator(f'[data-testid="{tid}"]').first.is_visible())
        close_export(page)
        self.assertFalse(page.locator('[data-testid="export-modal"]').first.is_visible())
        trap.assert_clean()

    def test_f23_t1_exported_wiki_passes_unified_schema_and_hygiene(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        case0 = parse_embedded_dialectica_data(art)["cases"][0]
        page, trap = self._open_demo()
        md = open_export(page, "wiki")
        self.assertTrue(md.startswith("---\n") or md.startswith("---\r\n"))
        ok, errs, parsed = validate_obsidian_markdown(
            md,
            check_frontmatter=True,
            allow_placeholders=False,
            require_dialectica_tag=True,
        )
        self.assertTrue(ok, f"Exported Wiki .md failed unified schema/hygiene: {errs}")
        self.assertIn(case0["title"], md)
        self.assertIn("[[", md, "Exported Wiki .md should include Obsidian [[wikilinks]]")
        self.assertEqual(scan_artifact_scoreboard(md), [], "Exported Wiki .md leaked scoreboard")
        close_export(page)
        trap.assert_clean()

    def test_f23_t1_canvas_export_modal_controls_and_close(self) -> None:
        page, trap = self._open_demo()
        raw_canvas = open_export(page, "canvas")
        self.assertTrue(raw_canvas.strip().startswith("{"))
        close_export(page)
        self.assertFalse(page.locator('[data-testid="export-modal"]').first.is_visible())
        trap.assert_clean()

    def test_f23_t1_exported_canvas_passes_strict_json_canvas_1_0(self) -> None:
        page, trap = self._open_demo()
        raw_canvas = open_export(page, "canvas")
        ok, errs, parsed = validate_json_canvas_1_0(raw_canvas, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok, f"Exported .canvas failed JSON Canvas 1.0 validator: {errs}")
        self.assertGreaterEqual(len(parsed["nodes"]), 5)
        self.assertGreaterEqual(len(parsed["edges"]), 3)
        close_export(page)
        trap.assert_clean()

    def test_f23_t1_export_copy_btn_copies_exact_textarea_content(self) -> None:
        page, trap = self._open_demo()
        for kind in ("wiki", "canvas"):
            expected = open_export(page, kind)
            page.locator('[data-testid="export-copy-btn"]').first.click()
            copied = page.evaluate("() => navigator.clipboard.readText()")
            self.assertEqual(copied, expected, f"export-copy-btn clipboard mismatch for {kind}")
            close_export(page)
        trap.assert_clean()

    def test_f23_t1_exports_refresh_freshly_across_all_three_presets(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        page, trap = self._open_demo()
        seen_titles: set[str] = set()
        for idx in range(3):
            select_case(page, idx)
            md = open_export(page, "wiki")
            ok_md, errs_md, _ = validate_obsidian_markdown(
                md, check_frontmatter=True, require_dialectica_tag=True
            )
            self.assertTrue(ok_md, f"Preset {idx} Wiki export invalid: {errs_md}")
            self.assertIn(cases[idx]["title"], md)
            seen_titles.add(cases[idx]["title"])
            close_export(page)

            cv = open_export(page, "canvas")
            ok_cv, errs_cv, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
            self.assertTrue(ok_cv, f"Preset {idx} Canvas export invalid: {errs_cv}")
            self.assertIn(cases[idx]["title"][:8], cv)
            close_export(page)
        self.assertEqual(len(seen_titles), 3)
        trap.assert_clean()

    # ------------------------------------------------------------------
    # F24: Atelier Design System, Theme Sync & Accessibility (6 tests)
    # ------------------------------------------------------------------

    def test_f24_t1_theme_toggle_flips_data_theme_and_colors(self) -> None:
        page, trap = self._open_demo()
        app = page.locator(".dl-app").first
        t0 = app.get_attribute("data-theme")
        self.assertIn(t0, ("light", "dark"))
        c0 = app.evaluate("(el) => ({ bg: getComputedStyle(el).backgroundColor, fg: getComputedStyle(el).color })")

        target = "dark" if t0 == "light" else "light"
        page.locator('[data-testid="theme-toggle"]').first.click()
        wait_for_theme(page, target)
        c1 = app.evaluate("(el) => ({ bg: getComputedStyle(el).backgroundColor, fg: getComputedStyle(el).color })")
        self.assertNotEqual(c0["bg"], c1["bg"], "Background color did not change between light and dark")
        self.assertNotEqual(c0["fg"], c1["fg"], "Text color did not change between light and dark")

        page.locator('[data-testid="theme-toggle"]').first.click()
        wait_for_theme(page, t0)
        trap.assert_clean()

    def test_f24_t1_prefers_color_scheme_emulation_light_and_dark(self) -> None:
        with isolated_page(color_scheme="dark") as (dpage, dtrap):
            dpage.goto(file_url(self.paths.demo_html), wait_until="load")
            wait_for_theme(dpage, "dark")
            self.assertEqual(dpage.locator(".dl-app").first.get_attribute("data-theme"), "dark")
            dtrap.assert_clean()

        with isolated_page(color_scheme="light") as (lpage, ltrap):
            lpage.goto(file_url(self.paths.demo_html), wait_until="load")
            wait_for_theme(lpage, "light")
            self.assertEqual(lpage.locator(".dl-app").first.get_attribute("data-theme"), "light")
            ltrap.assert_clean()

    def test_f24_t1_synthetic_antigravity_themechange_sync(self) -> None:
        page, trap = self._open_demo()
        wait_for_theme(page, "light")
        select_case(page, 1)
        switch_tab(page, "tab-map")

        dispatch_antigravity_themechange(page, "dark", emulate_media_page=page)
        wait_for_theme(page, "dark")
        self.assertTrue(page.locator('[data-testid="tension-map-svg"]').first.is_visible())

        dispatch_antigravity_themechange(page, "light", emulate_media_page=page)
        wait_for_theme(page, "light")
        self.assertTrue(page.locator('[data-testid="tension-map-svg"]').first.is_visible())
        trap.assert_clean()

    def test_f24_t1_zero_horizontal_overflow_desktop_and_mobile(self) -> None:
        page, trap = self._open_demo()
        for tid in ("tab-lens", "tab-map", "tab-monks", "tab-studio"):
            switch_tab(page, tid)
            ok = page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            self.assertTrue(ok, f"Desktop 1440px overflow on {tid}")
        page.set_viewport_size({"width": 360, "height": 640})
        for tid in ("tab-lens", "tab-map", "tab-monks", "tab-studio"):
            switch_tab(page, tid)
            ok = page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            self.assertTrue(ok, f"Mobile 360px overflow on {tid}")
        trap.assert_clean()

    def test_f24_t1_wcag_aa_contrast_both_themes(self) -> None:
        page, trap = self._open_demo()
        for theme in ("light", "dark"):
            if page.locator(".dl-app").first.get_attribute("data-theme") != theme:
                page.locator('[data-testid="theme-toggle"]').first.click()
            wait_for_theme(page, theme)
            passage_sel = resolve_passage_text_selector(page)
            r_passage = measure_element_contrast(page, passage_sel)
            r_heading = measure_element_contrast(page, ".dl-app h1, .dl-app h2")
            r_insp = measure_element_contrast(page, '[data-testid="inspector-panel"]')
            self.assertGreaterEqual(r_passage, 4.5, f"{theme} passage contrast {r_passage:.2f} < 4.5 ({passage_sel})")
            self.assertGreaterEqual(r_heading, 4.5, f"{theme} heading contrast {r_heading:.2f} < 4.5")
            self.assertGreaterEqual(r_insp, 4.5, f"{theme} inspector contrast {r_insp:.2f} < 4.5")
            if page.locator('[data-testid="source-passage"] mark.dl-span').count() > 0:
                span_contrasts = measure_passage_span_contrasts(page)
                self.assertTrue(span_contrasts, f"{theme} expected visible mark.dl-span highlights")
                for span_sel, r_span in span_contrasts:
                    self.assertGreaterEqual(r_span, 4.5, f"{theme} {span_sel} contrast {r_span:.2f} < 4.5")
        trap.assert_clean()

    def test_f24_t1_aria_landmarks_and_keyboard_navigation(self) -> None:
        page, trap = self._open_demo()
        self.assertGreaterEqual(page.locator('header, [role="banner"]').count(), 1)
        self.assertGreaterEqual(page.locator('main, [role="main"]').count(), 1)
        for tid in (
            "theme-toggle",
            "lens-toggle-1",
            "lens-toggle-5",
            "export-wiki-btn",
            "export-canvas-btn",
            "tab-lens",
            "tab-map",
            "tab-monks",
            "tab-studio",
        ):
            name = page.locator(f'[data-testid="{tid}"]').first.evaluate(
                "(el) => (el.getAttribute('aria-label') || el.textContent || '').trim()"
            )
            self.assertTrue(name, f"Control {tid} lacks accessible name")

        tab_map = page.locator('[data-testid="tab-map"]').first
        tab_map.focus()
        tab_map.press("Enter")
        page.locator('[data-testid="tension-map-svg"]').first.wait_for(state="visible", timeout=5000)
        trap.assert_clean()


if __name__ == "__main__":
    unittest.main()
