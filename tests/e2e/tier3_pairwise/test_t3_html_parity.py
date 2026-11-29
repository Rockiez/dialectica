"""Tier 3 Pairwise Combination Tests — HTML Engine Parity & Cross-Feature UI Coupling (14 tests).

Covers T3-H01 through T3-H14 spanning F02/F04/F07-F12/F14-F16 <-> F17-F25.
"""

from __future__ import annotations

import json
import os
import re
import unittest
from typing import Any

from helpers.browser_harness import (
    BrowserPool,
    ErrorTrap,
    build_custom_v1_payload,
    close_export,
    dispatch_antigravity_themechange,
    extract_monk_anchor,
    extract_visible_passage_text,
    file_url,
    isolated_page,
    measure_element_contrast,
    open_export,
    select_case,
    switch_tab,
    wait_for_app_ready,
    wait_for_theme,
)
from helpers.canvas_validator import validate_json_canvas_1_0
from helpers.html_static import (
    check_template_demo_engine_parity,
    parse_embedded_dialectica_data,
    parse_html_artifact,
)
from helpers.markdown_validator import scan_artifact_scoreboard, validate_obsidian_markdown
from helpers.paths import (
    FOUR_EPISTEMIC_TAGS,
    INSTRUMENT_SPECS,
    TargetPaths,
    read_bytes_strict,
    read_utf8_no_bom,
    sha256_file,
)
from helpers.yaml_validator import (
    extract_wiki_frontmatter_template,
    validate_instrument_card,
    validate_wiki_frontmatter,
)


class TestTier3HtmlParity(unittest.TestCase):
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

    def test_t3_h01_template_demo_exact_css_js_engine_parity(self) -> None:
        ok, errs = check_template_demo_engine_parity(
            read_bytes_strict(self.paths.template_html),
            read_bytes_strict(self.paths.demo_html),
        )
        self.assertTrue(ok, f"Template <-> Demo engine parity violated: {errs}")

    def test_t3_h02_instrument_colors_match_html_palette_and_canvas_exporter(self) -> None:
        demo_art = parse_html_artifact(self.paths.demo_html)
        code_upper = ("\n".join(demo_art.styles) + "\n" + "\n".join(demo_art.exec_scripts)).upper()
        expected_canvas_colors: set[str] = set()
        for idx, spec in enumerate(INSTRUMENT_SPECS, start=1):
            ok, errs, parsed = validate_instrument_card(read_bytes_strict(self.paths.instrument_path(idx)), spec)
            self.assertTrue(ok, f"{spec.filename} invalid: {errs}")
            if idx <= 5:
                hx = spec.lens_color_hex.upper()
                r_i, g_i, b_i = int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16)
                rgb_re = re.compile(rf"\b{r_i}\s*,\s*{g_i}\s*,\s*{b_i}\b")
                self.assertTrue(
                    (hx in code_upper) or bool(rgb_re.search(code_upper)),
                    f"HTML <style>/<script> missing instrument {spec.instrument_id} color {hx} / rgb({r_i},{g_i},{b_i})",
                )
            expected_canvas_colors.add(parsed["meta"]["canvas_color"])

        page, trap = self._open_demo()
        cv_raw = open_export(page, "canvas")
        ok_cv, errs_cv, cv = validate_json_canvas_1_0(cv_raw)
        self.assertTrue(ok_cv, f"Exported canvas invalid: {errs_cv}")
        exported_colors = {str(n["color"]).upper() for n in cv["nodes"] if "color" in n}
        for c in expected_canvas_colors:
            self.assertIn(c, exported_colors, f"Exported canvas missing instrument canvas_color {c!r}")
        close_export(page)
        trap.assert_clean()

    def test_t3_h03_wiki_schema_frontmatter_matches_html_wiki_exporter(self) -> None:
        contract_4_keys = frozenset(
            {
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
        )
        _, wiki_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        fm_tmpl = extract_wiki_frontmatter_template(wiki_txt)
        self.assertIsNotNone(fm_tmpl)
        ok_t, errs_t, tmpl_parsed = validate_wiki_frontmatter(fm_tmpl, allow_placeholders=True)
        self.assertTrue(ok_t, f"wiki-schema frontmatter invalid: {errs_t}")
        tmpl_keys = set(tmpl_parsed.keys())
        self.assertTrue(
            contract_4_keys.issubset(tmpl_keys),
            f"wiki-schema.md template missing Contract #4 keys: {sorted(contract_4_keys - tmpl_keys)}",
        )

        page, trap = self._open_demo()
        for idx in range(3):
            select_case(page, idx)
            md = open_export(page, "wiki")
            ok_md, errs_md, parsed = validate_obsidian_markdown(
                md, check_frontmatter=True, require_dialectica_tag=True
            )
            self.assertTrue(ok_md, f"Preset {idx} exported Wiki .md invalid: {errs_md}")
            exported_keys = set(parsed["frontmatter"].keys())
            self.assertTrue(
                contract_4_keys.issubset(exported_keys),
                f"Preset {idx} exported Wiki frontmatter missing Contract #4 keys: {sorted(contract_4_keys - exported_keys)}",
            )
            close_export(page)
        trap.assert_clean()

    def test_t3_h04_shared_json_canvas_validator_on_exemplar_and_live_exports(self) -> None:
        ok_s, errs_s, _ = validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))
        self.assertTrue(ok_s, f"sample-dialectica.canvas invalid: {errs_s}")

        page, trap = self._open_demo()
        for idx in range(3):
            select_case(page, idx)
            cv = open_export(page, "canvas")
            ok_cv, errs_cv, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
            self.assertTrue(ok_cv, f"Preset {idx} exported .canvas failed shared validator: {errs_cv}")
            close_export(page)
        trap.assert_clean()

    def test_t3_h05_sourcing_epistemic_tags_sync_with_demo_json_and_inspector(self) -> None:
        _, src_txt = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        for tag in FOUR_EPISTEMIC_TAGS:
            self.assertIn(tag, src_txt)
        demo_data = parse_embedded_dialectica_data(parse_html_artifact(self.paths.demo_html))
        case0 = demo_data["cases"][0]
        ann_by_id = {a["id"]: a for a in case0["annotations"]}

        page, trap = self._open_demo()
        spans = page.locator('[data-testid="source-passage"] mark.dl-span')
        verified_inspector_tag = False
        for i in range(min(spans.count(), 12)):
            ann_ids = [x.strip() for x in (spans.nth(i).get_attribute("data-ann-ids") or "").split(",") if x.strip()]
            expected_statuses = [
                s["status"]
                for aid in ann_ids
                if aid in ann_by_id
                for s in ann_by_id[aid].get("sources", [])
            ]
            if expected_statuses:
                spans.nth(i).click()
                insp = page.locator('[data-testid="inspector-panel"]').first.inner_text()
                self.assertTrue(any(st in insp for st in expected_statuses))
                verified_inspector_tag = True
                break
        self.assertTrue(verified_inspector_tag, "No span with tagged epistemic citation displayed in Inspector")
        trap.assert_clean()

    def test_t3_h06_anti_premodern_zero_scorecard_across_kernel_demo_monks_exports(self) -> None:
        _, skill_txt = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(skill_txt, r"(?i)打分|判输赢|scor|verdict")

        page, trap = self._open_demo()
        switch_tab(page, "tab-monks")
        self.assertEqual(scan_artifact_scoreboard(page.locator('[data-testid="electric-monks-panel"]').first.inner_text()), [])
        md = open_export(page, "wiki")
        self.assertEqual(scan_artifact_scoreboard(md), [])
        close_export(page)
        cv = open_export(page, "canvas")
        self.assertEqual(scan_artifact_scoreboard(cv), [])
        close_export(page)
        trap.assert_clean()

    def test_t3_h07_preset_switch_lens_filter_overlap_and_map_dimming(self) -> None:
        page, trap = self._open_demo()
        select_case(page, 1)
        t2 = page.locator('[data-testid="lens-toggle-2"]').first
        if not t2.is_visible():
            switch_tab(page, "tab-lens")
        t2.click()
        self.assertEqual(t2.get_attribute("aria-pressed"), "false")

        spans_lenses = page.locator('[data-testid="source-passage"] mark.dl-span').evaluate_all(
            "(els) => els.map((e) => (e.getAttribute('data-lenses') || '').split(','))"
        )
        for parts in spans_lenses:
            self.assertNotIn("2", parts)

        switch_tab(page, "tab-map")
        opacities = page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).evaluate_all("(els) => els.map((e) => parseFloat(getComputedStyle(e).opacity || '1'))")
        self.assertTrue(any(o < 0.9 for o in opacities))
        self.assertTrue(any(o >= 0.95 for o in opacities))
        page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).first.click()
        self.assertTrue(page.locator('[data-testid="map-node-detail"]').first.inner_text().strip())
        trap.assert_clean()

    def test_t3_h08_overlapping_span_selection_theme_toggle_and_wcag_contrast(self) -> None:
        page, trap = self._open_demo()
        wait_for_theme(page, "light")
        overlap = page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]').first
        overlap.click()
        insp_light = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertTrue(insp_light)
        self.assertGreaterEqual(measure_element_contrast(page, '[data-testid="inspector-panel"]'), 4.5)

        page.locator('[data-testid="theme-toggle"]').first.click()
        wait_for_theme(page, "dark")
        insp_dark = page.locator('[data-testid="inspector-panel"]').first.inner_text().strip()
        self.assertEqual(insp_light, insp_dark, "Theme toggle lost selected Inspector content")
        self.assertGreaterEqual(measure_element_contrast(page, '[data-testid="inspector-panel"]'), 4.5)
        trap.assert_clean()

    def test_t3_h09_studio_custom_json_import_full_cross_tab_sync(self) -> None:
        bundle = build_custom_v1_payload(
            case_id="cross-tab-sync-01",
            title="CROSS_TAB_SYNC_UNIQUE_TITLE",
        )
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-json-input"]').first.fill(json.dumps(bundle, ensure_ascii=False))
        page.locator('[data-testid="studio-import-btn"]').first.click()

        switch_tab(page, "tab-lens")
        self.assertIn("透明指标", extract_visible_passage_text(page))
        page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]').first.click()
        self.assertIn("透明性浮动能指", page.locator('[data-testid="inspector-panel"]').first.inner_text())

        switch_tab(page, "tab-map")
        self.assertIn("透明指标神话", page.locator('[data-testid="tension-map-svg"]').first.text_content() or "")
        page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).first.click()
        self.assertTrue(page.locator('[data-testid="map-node-detail"]').first.inner_text().strip())

        switch_tab(page, "tab-monks")
        self.assertIn(
            bundle["cases"][0]["electricMonks"]["seedQuestion"],
            page.locator('[data-testid="electric-monks-panel"]').first.inner_text(),
        )
        trap.assert_clean()

    def test_t3_h10_studio_quick_create_to_wiki_and_canvas_export(self) -> None:
        page, trap = self._open_demo()
        switch_tab(page, "tab-studio")
        page.locator('[data-testid="studio-title-input"]').first.fill("快速创作导出联动案例")
        page.locator('[data-testid="studio-text-input"]').first.fill(
            "技术接口的默认选项悄然重塑了用户的理性判断与公共讨论议程。"
        )
        page.locator('[data-testid="studio-quote-input"]').first.fill("默认选项")
        page.locator('[data-testid="studio-lens-select"]').first.select_option("2")
        page.locator('[data-testid="studio-summary-input"]').first.fill("架构默认值充当隐性中介者")
        page.locator('[data-testid="studio-create-btn"]').first.click()

        md = open_export(page, "wiki")
        ok_md, errs_md, _ = validate_obsidian_markdown(md, check_frontmatter=True, require_dialectica_tag=True)
        self.assertTrue(ok_md, f"Quick-create Wiki export invalid: {errs_md}")
        self.assertIn("快速创作导出联动案例", md)
        self.assertIn("默认选项", md)
        close_export(page)

        cv = open_export(page, "canvas")
        ok_cv, errs_cv, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_cv, f"Quick-create Canvas export invalid: {errs_cv}")
        self.assertIn("快速创作导出联动案例", cv)
        close_export(page)
        trap.assert_clean()

    def test_t3_h11_electric_monks_panel_matches_exported_canvas_m6_group(self) -> None:
        art = parse_html_artifact(self.paths.demo_html)
        case2 = parse_embedded_dialectica_data(art)["cases"][2]
        page, trap = self._open_demo()
        select_case(page, 2)
        switch_tab(page, "tab-monks")
        monks_txt = page.locator('[data-testid="electric-monks-panel"]').first.inner_text()
        self.assertIn(case2["electricMonks"]["seedQuestion"], monks_txt)
        anchor_a = extract_monk_anchor(case2["electricMonks"].get("monkA"))
        anchor_b = extract_monk_anchor(case2["electricMonks"].get("monkB"))
        if anchor_a:
            self.assertIn(anchor_a, monks_txt)
        if anchor_b:
            self.assertIn(anchor_b, monks_txt)

        cv_raw = open_export(page, "canvas")
        ok_cv, errs_cv, cv = validate_json_canvas_1_0(cv_raw)
        self.assertTrue(ok_cv, f"Preset 3 canvas invalid: {errs_cv}")
        nodes = cv["nodes"]
        monk_a_idx = [i for i, n in enumerate(nodes) if str(n.get("color", "")).upper() == "#8C4A27"]
        monk_b_idx = [i for i, n in enumerate(nodes) if str(n.get("color", "")).upper() == "#2C4D75"]
        purple_groups = [i for i, n in enumerate(nodes) if n["type"] == "group" and n.get("color") == "6"]
        self.assertTrue(monk_a_idx, "Exported .canvas missing Monk A card (#8C4A27)")
        self.assertTrue(monk_b_idx, "Exported .canvas missing Monk B card (#2C4D75)")
        self.assertTrue(purple_groups, "Exported .canvas missing M6 purple group (color='6')")
        self.assertLess(min(purple_groups), min(monk_a_idx))
        self.assertLess(min(purple_groups), min(monk_b_idx))
        close_export(page)
        trap.assert_clean()

    def test_t3_h12_template_window_data_injection_to_studio_and_exports(self) -> None:
        payload = build_custom_v1_payload(
            case_id="injected-export-01",
            title="INJECTED_EXPORT_PIPELINE_TITLE",
        )
        init_js = f"window.DIALECTICA_DATA = {json.dumps(payload, ensure_ascii=False)};"
        with isolated_page(permissions=["clipboard-read", "clipboard-write"], init_script=init_js) as (page, trap):
            page.goto(file_url(self.paths.template_html), wait_until="load")
            wait_for_app_ready(page)
            switch_tab(page, "tab-studio")
            page.locator('[data-testid="studio-copy-json-btn"]').first.click()
            copied = page.evaluate("() => navigator.clipboard.readText()")
            if not copied.strip():
                copied = page.locator('[data-testid="studio-json-input"]').first.input_value()
            self.assertIn("INJECTED_EXPORT_PIPELINE_TITLE", copied)

            md = open_export(page, "wiki")
            self.assertTrue(validate_obsidian_markdown(md, check_frontmatter=True, require_dialectica_tag=True)[0])
            self.assertIn("INJECTED_EXPORT_PIPELINE_TITLE", md)
            close_export(page)

            cv = open_export(page, "canvas")
            self.assertTrue(validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)[0])
            self.assertIn("INJECTED_EXPORT_PIPELINE_TITLE", cv)
            close_export(page)
            trap.assert_clean()

    def test_t3_h13_svg_map_antigravity_themechange_and_mobile_360px(self) -> None:
        page, trap = self._open_demo()
        page.set_viewport_size({"width": 360, "height": 640})
        wait_for_theme(page, "light")
        switch_tab(page, "tab-map")
        page.locator('[data-testid="map-zoom-in"]').first.click()
        page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).first.click()
        detail_before = page.locator('[data-testid="map-node-detail"]').first.inner_text().strip()
        self.assertTrue(detail_before)

        dispatch_antigravity_themechange(page, "dark", emulate_media_page=page)
        wait_for_theme(page, "dark")
        self.assertEqual(
            page.locator('[data-testid="map-node-detail"]').first.inner_text().strip(),
            detail_before,
        )
        sizes = page.locator('[data-testid="tension-map-svg"] text').evaluate_all(
            "(els) => els.map((e) => parseFloat(getComputedStyle(e).fontSize || '0'))"
        )
        self.assertGreaterEqual(min(sizes), 12.0)
        self.assertTrue(
            page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        )
        page.emulate_media(color_scheme="light")
        trap.assert_clean()

    def test_t3_h14_canonical_html_matches_physical_mirror_byte_for_byte(self) -> None:
        for rel in ("templates/dialectical-lens.html", "demo/dialectical-lens-demo.html"):
            c_path = self.paths.skill_root / rel
            m_path = self.paths.mirror_root / rel
            self.assertTrue(c_path.is_file(), f"Canonical missing {rel}")
            self.assertTrue(m_path.is_file(), f"Mirror missing {rel}")
            self.assertFalse(os.path.islink(self.paths.mirror_root))
            self.assertFalse(os.path.islink(m_path))
            self.assertEqual(sha256_file(c_path), sha256_file(m_path), f"HTML mirror drift on {rel}")


if __name__ == "__main__":
    unittest.main()
