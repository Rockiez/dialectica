"""Tier 4 Firefox Cross-Browser & Sandboxed CSP Scenarios — S11, S12, S13 (3 scenarios).

Shares one process-wide Firefox BrowserPool + Chromium BrowserPool so S11-S13
run swiftly (~5-7s combined) with zero external network requests or console errors.
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers.browser_harness import (
    BrowserPool,
    ErrorTrap,
    build_custom_v1_payload,
    close_export,
    dispatch_antigravity_themechange,
    extract_visible_passage_text,
    file_url,
    get_svg_zoom_state,
    inject_csp_meta,
    isolated_page,
    load_in_sandboxed_iframe,
    open_export,
    select_case,
    svg_zoom_changed,
    svg_zoom_matches,
    switch_tab,
    wait_for_app_ready,
    wait_for_theme,
)
from helpers.canvas_validator import validate_json_canvas_1_0
from helpers.html_static import parse_embedded_dialectica_data, parse_html_artifact
from helpers.markdown_validator import validate_obsidian_markdown
from helpers.paths import TargetPaths


class TestTier4FirefoxAndSandbox(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ff_context = BrowserPool.firefox().new_context(
            viewport={"width": 1440, "height": 900},
            reduced_motion="reduce",
        )
        cls.ff_page = cls.ff_context.new_page()
        cls.ff_trap = ErrorTrap(cls.ff_page)
        cls.cr_context = BrowserPool.chromium().new_context(
            viewport={"width": 1440, "height": 900},
            reduced_motion="reduce",
        )
        cls.cr_page = cls.cr_context.new_page()
        cls.cr_trap = ErrorTrap(cls.cr_page)

    @classmethod
    def tearDownClass(cls) -> None:
        for attr in ("ff_context", "cr_context"):
            ctx = getattr(cls, attr, None)
            if ctx is not None:
                try:
                    ctx.close()
                except Exception:
                    pass

    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def _prep(self, page, trap, vp: tuple[int, int] = (1440, 900)) -> None:
        try:
            page.evaluate("() => { try { localStorage.clear(); } catch (_) {} }")
        except Exception:
            pass
        page.set_viewport_size({"width": vp[0], "height": vp[1]})
        trap.reset()

    def test_s11_firefox_desktop_demo_full_journey(self) -> None:
        """S11: Firefox Desktop 1440x900 full interactive journey on demo/dialectical-lens-demo.html."""
        page, trap = self.ff_page, self.ff_trap
        self._prep(page, trap, (1440, 900))
        page.goto(file_url(self.paths.demo_html), wait_until="load")
        wait_for_app_ready(page)

        for idx in (0, 1, 2, 0):
            select_case(page, idx)
            self.assertTrue(extract_visible_passage_text(page).strip())

        page.locator('[data-testid="lens-toggle-2"]').first.click()
        self.assertEqual(
            page.locator('[data-testid="lens-toggle-2"]').first.get_attribute("aria-pressed"),
            "false",
        )
        page.locator('[data-testid="lens-toggle-2"]').first.click()
        page.locator('[data-testid="source-passage"] mark.dl-span[data-lenses*=","]').first.click()
        self.assertTrue(page.locator('[data-testid="inspector-panel"]').first.inner_text().strip())

        switch_tab(page, "tab-map")
        sizes = page.locator('[data-testid="tension-map-svg"] text').evaluate_all(
            "(els) => els.map((e) => parseFloat(getComputedStyle(e).fontSize || '0'))"
        )
        self.assertGreaterEqual(min(sizes), 12.0)
        s0 = get_svg_zoom_state(page)
        page.locator('[data-testid="map-zoom-in"]').first.click()
        s_in = get_svg_zoom_state(page)
        self.assertTrue(
            svg_zoom_changed(s0, s_in),
            f"S11 Firefox map-zoom-in did not change SVG zoom state: {s0} -> {s_in}",
        )
        page.locator('[data-testid="map-zoom-reset"]').first.click()
        s_reset = get_svg_zoom_state(page)
        self.assertTrue(
            svg_zoom_matches(s0, s_reset),
            f"S11 Firefox map-zoom-reset did not restore initial SVG view state: {s0} vs {s_reset}",
        )
        page.locator(
            '[data-testid="tension-map-svg"] [role="button"], '
            '[data-testid="tension-map-svg"] [tabindex="0"]'
        ).first.click()
        self.assertTrue(page.locator('[data-testid="map-node-detail"]').first.inner_text().strip())

        switch_tab(page, "tab-monks")
        self.assertTrue(page.locator('[data-testid="electric-monks-panel"]').first.inner_text().strip())

        md = open_export(page, "wiki")
        ok_md, errs_md, _ = validate_obsidian_markdown(md, check_frontmatter=True, require_dialectica_tag=True)
        self.assertTrue(ok_md, f"S11 Firefox Wiki export invalid: {errs_md}")
        close_export(page)

        cv = open_export(page, "canvas")
        ok_cv, errs_cv, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok_cv, f"S11 Firefox Canvas export invalid: {errs_cv}")
        close_export(page)

        t0 = page.locator(".dl-app").first.get_attribute("data-theme")
        target = "dark" if t0 == "light" else "light"
        page.locator('[data-testid="theme-toggle"]').first.click()
        wait_for_theme(page, target)
        page.locator('[data-testid="theme-toggle"]').first.click()
        wait_for_theme(page, t0)
        trap.assert_clean()

    def test_s12_firefox_mobile_template_empty_and_global_injection(self) -> None:
        """S12: Firefox Mobile 360x640 on templates/dialectical-lens.html (starter, empty, window.DIALECTICA_DATA)."""
        raw_tmpl = self.paths.template_html.read_text(encoding="utf-8")
        stripped = re.sub(
            r'<script\b[^>]*\bid=["\']dialectica-data["\'][^>]*>.*?</script>',
            "",
            raw_tmpl,
            flags=re.I | re.S,
        )

        # (1) Direct template load + (2) Stripped empty-state load reusing shared Firefox page
        with tempfile.TemporaryDirectory(prefix="e2e_s12_ff_") as td:
            empty_path = Path(td) / "empty.html"
            empty_path.write_text(stripped, encoding="utf-8")

            page, trap = self.ff_page, self.ff_trap
            self._prep(page, trap, (360, 640))
            page.goto(file_url(self.paths.template_html), wait_until="load")
            wait_for_app_ready(page)
            self.assertTrue(
                page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"),
                "S12 Firefox Mobile overflow on raw template",
            )
            trap.assert_clean()

            page.goto(file_url(empty_path), wait_until="load")
            wait_for_app_ready(page)
            self.assertTrue(page.locator(".dl-app").first.inner_text().strip())
            switch_tab(page, "tab-studio")
            page.locator('[data-testid="studio-title-input"]').first.fill("火狐空态新建")
            page.locator('[data-testid="studio-text-input"]').first.fill("移动端空态新建测试思辨文本。")
            page.locator('[data-testid="studio-quote-input"]').first.fill("移动端空态")
            page.locator('[data-testid="studio-lens-select"]').first.select_option("1")
            page.locator('[data-testid="studio-summary-input"]').first.fill("移动端恢复正常")
            page.locator('[data-testid="studio-create-btn"]').first.click()
            switch_tab(page, "tab-lens")
            self.assertIn("移动端空态", extract_visible_passage_text(page))
            trap.assert_clean()

        # (3) window.DIALECTICA_DATA injection precedence + mobile export modal
        payload = build_custom_v1_payload(
            case_id="ff-mobile-injected",
            title="FF_MOBILE_INJECTED_TITLE",
        )
        init_js = f"window.DIALECTICA_DATA = {json.dumps(payload, ensure_ascii=False)};"
        with isolated_page(engine="firefox", viewport=(360, 640), init_script=init_js) as (page, trap):
            page.goto(file_url(self.paths.template_html), wait_until="load")
            wait_for_app_ready(page)
            self.assertIn("FF_MOBILE_INJECTED_TITLE", page.locator(".dl-app").first.inner_text())
            self.assertTrue(
                page.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"),
                "S12 Firefox Mobile overflow with injected window.DIALECTICA_DATA",
            )
            md = open_export(page, "wiki")
            self.assertTrue(validate_obsidian_markdown(md, check_frontmatter=True, require_dialectica_tag=True)[0])
            box = page.locator('[data-testid="export-modal"]').first.bounding_box()
            self.assertIsNotNone(box)
            self.assertLessEqual(box["x"] + box["width"], 362.0)
            close_export(page)

            cv = open_export(page, "canvas")
            self.assertTrue(validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)[0])
            close_export(page)
            trap.assert_clean()

    def test_s13_sandboxed_srcdoc_strict_csp_export_fallback_both_browsers(self) -> None:
        """S13: Sandboxed srcdoc (sandbox='allow-scripts') + strict CSP + Export Modal on Template & Demo in Chromium & Firefox."""
        tmpl_html = self.paths.template_html.read_text(encoding="utf-8")
        demo_html = self.paths.demo_html.read_text(encoding="utf-8")
        tmpl_has_cases = len(parse_embedded_dialectica_data(parse_html_artifact(self.paths.template_html)).get("cases", [])) > 0

        for engine, page, trap in (
            ("chromium", self.cr_page, self.cr_trap),
            ("firefox", self.ff_page, self.ff_trap),
        ):
            self._prep(page, trap, (1440, 900))
            fl, child = load_in_sandboxed_iframe(
                page, demo_html, inject_strict_csp=True, trap_unhandled_rejection=True
            )
            select_case(fl, 1)
            switch_tab(fl, "tab-map")
            switch_tab(fl, "tab-monks")
            switch_tab(fl, "tab-lens")

            dispatch_antigravity_themechange(child, "dark")
            wait_for_theme(fl, "dark")

            md = open_export(fl, "wiki")
            ok_md, errs_md, _ = validate_obsidian_markdown(
                md, check_frontmatter=True, require_dialectica_tag=True
            )
            self.assertTrue(ok_md, f"S13 {engine} Demo sandboxed Wiki invalid: {errs_md}")
            fl.locator('[data-testid="export-copy-btn"]').first.click()
            fl.locator('[data-testid="export-download-btn"]').first.click()
            close_export(fl)

            cv = open_export(fl, "canvas")
            ok_cv, errs_cv, _ = validate_json_canvas_1_0(cv, require_cjk_width=True, min_margin_px=40)
            self.assertTrue(ok_cv, f"S13 {engine} Demo sandboxed Canvas invalid: {errs_cv}")
            fl.locator('[data-testid="export-copy-btn"]').first.click()
            fl.locator('[data-testid="export-download-btn"]').first.click()
            close_export(fl)

            self.assertEqual(trap.downloads, [], f"S13 {engine} sandbox must block native downloads")
            trap.assert_clean()

            # B. Template inside sandboxed srcdoc + strict CSP
            fl_t, child_t = load_in_sandboxed_iframe(
                page, tmpl_html, inject_strict_csp=True, trap_unhandled_rejection=True
            )
            dispatch_antigravity_themechange(child_t, "dark")
            wait_for_theme(fl_t, "dark")
            if tmpl_has_cases:
                md_t = open_export(fl_t, "wiki")
                self.assertTrue(
                    validate_obsidian_markdown(md_t, check_frontmatter=True, require_dialectica_tag=True)[0]
                )
                close_export(fl_t)
            else:
                switch_tab(fl_t, "tab-studio")
            trap.assert_clean()

        # C. Direct offline file:// with strict CSP <meta> in Chromium
        with tempfile.TemporaryDirectory(prefix="e2e_s13_csp_") as td:
            csp_demo = Path(td) / "csp-demo.html"
            csp_demo.write_text(inject_csp_meta(demo_html), encoding="utf-8")
            page, trap = self.cr_page, self.cr_trap
            self._prep(page, trap, (1440, 900))
            page.goto(file_url(csp_demo), wait_until="load")
            wait_for_app_ready(page)
            for tid in ("tab-map", "tab-monks", "tab-studio", "tab-lens"):
                switch_tab(page, tid)
            open_export(page, "canvas")
            close_export(page)
            trap.assert_clean()


if __name__ == "__main__":
    unittest.main()
