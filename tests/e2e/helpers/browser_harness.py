"""Shared Playwright BrowserPool, ErrorTrap, sandboxed srcdoc loader, and UI helpers.

Zero time.sleep() / wait_for_timeout() calls anywhere in this module — all
synchronization uses Playwright auto-waiting locators, wait_for_function, and
double-rAF style settlement with reduced_motion="reduce".
"""

from __future__ import annotations

import atexit
import html as html_lib
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/opt/ms-playwright")

from playwright.sync_api import (  # noqa: E402
    Browser,
    BrowserContext,
    Frame,
    FrameLocator,
    Page,
    Playwright,
    Route,
    sync_playwright,
)

STRICT_ANTIGRAVITY_CSP = (
    "default-src 'none'; "
    "script-src 'unsafe-inline'; "
    "style-src 'unsafe-inline'; "
    "img-src data: blob:; "
    "font-src 'none'; "
    "connect-src 'none';"
)


class BrowserPool:
    """Process-wide lazy Playwright Browser pool (1 Chromium + 1 Firefox max)."""

    _pw: Playwright | None = None
    _chromium: Browser | None = None
    _firefox: Browser | None = None

    @classmethod
    def _ensure_pw(cls) -> Playwright:
        if cls._pw is None:
            cls._pw = sync_playwright().start()
            for fd in (1, 2):
                try:
                    os.set_blocking(fd, True)
                except OSError:
                    pass
        return cls._pw

    @classmethod
    def chromium(cls) -> Browser:
        if cls._chromium is None or not cls._chromium.is_connected():
            pw = cls._ensure_pw()
            cls._chromium = pw.chromium.launch(headless=True)
        return cls._chromium

    @classmethod
    def firefox(cls) -> Browser:
        if cls._firefox is None or not cls._firefox.is_connected():
            pw = cls._ensure_pw()
            cls._firefox = pw.firefox.launch(headless=True)
        return cls._firefox

    @classmethod
    def browser(cls, engine: str = "chromium") -> Browser:
        if engine == "chromium":
            return cls.chromium()
        if engine == "firefox":
            return cls.firefox()
        raise ValueError(f"Unsupported browser engine: {engine!r}")

    @classmethod
    def close_all(cls) -> None:
        for attr in ("_chromium", "_firefox"):
            br = getattr(cls, attr)
            if br is not None:
                try:
                    br.close()
                except Exception:
                    pass
                setattr(cls, attr, None)
        if cls._pw is not None:
            try:
                cls._pw.stop()
            except Exception:
                pass
            cls._pw = None


atexit.register(BrowserPool.close_all)


class ErrorTrap:
    """Captures pageerror, console.error, downloads, and blocks external HTTP(S) requests."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.pageerrors: list[str] = []
        self.console_errors: list[str] = []
        self.external_requests: list[str] = []
        self.downloads: list[str] = []

        page.on("pageerror", self._on_pageerror)
        page.on("console", self._on_console)
        page.on("download", self._on_download)
        page.route("**/*", self._on_route)

    def _on_pageerror(self, exc: Any) -> None:
        self.pageerrors.append(str(exc))

    def _on_console(self, msg: Any) -> None:
        if msg.type == "error":
            self.console_errors.append(msg.text)

    def _on_download(self, dl: Any) -> None:
        self.downloads.append(getattr(dl, "suggested_filename", "download"))

    def _on_route(self, route: Route) -> None:
        url = route.request.url
        if url.startswith("http://") or url.startswith("https://"):
            self.external_requests.append(url)
            route.abort("blockedbyclient")
        else:
            route.continue_()

    def reset(self) -> None:
        self.pageerrors.clear()
        self.console_errors.clear()
        self.external_requests.clear()
        self.downloads.clear()

    def assert_clean(self, *, allow_console_errors: bool = False) -> None:
        problems: list[str] = []
        if self.pageerrors:
            problems.append(f"Uncaught pageerrors: {self.pageerrors}")
        if not allow_console_errors and self.console_errors:
            problems.append(f"Console errors: {self.console_errors}")
        if self.external_requests:
            problems.append(f"Forbidden external network requests: {self.external_requests}")
        if problems:
            raise AssertionError(" | ".join(problems))


@contextmanager
def isolated_page(
    *,
    engine: str = "chromium",
    viewport: tuple[int, int] = (1440, 900),
    color_scheme: str = "light",
    permissions: list[str] | None = None,
    reduced_motion: str = "reduce",
    init_script: str | None = None,
) -> Iterator[tuple[Page, ErrorTrap]]:
    """Open an isolated BrowserContext + Page + ErrorTrap and guarantee teardown."""
    browser = BrowserPool.browser(engine)
    ctx_kwargs: dict[str, Any] = {
        "viewport": {"width": viewport[0], "height": viewport[1]},
        "color_scheme": color_scheme,
        "reduced_motion": reduced_motion,
    }
    if permissions and engine == "chromium":
        ctx_kwargs["permissions"] = permissions
    context: BrowserContext = browser.new_context(**ctx_kwargs)
    try:
        if init_script:
            context.add_init_script(init_script)
        page = context.new_page()
        trap = ErrorTrap(page)
        yield page, trap
    finally:
        context.close()


def file_url(path: Path) -> str:
    return path.resolve().as_uri()


def wait_for_app_ready(root: Page | FrameLocator, timeout: int = 5000) -> None:
    root.locator(".dl-app[data-theme]").first.wait_for(state="visible", timeout=timeout)


def get_case_count(root: Page | FrameLocator) -> int:
    sel = root.locator('[data-testid="case-selector"]').first
    sel.wait_for(state="visible", timeout=5000)
    return int(
        sel.evaluate(
            """(el) => {
                if (el.tagName === 'SELECT') return el.options.length;
                const items = el.querySelectorAll('[data-case-id], button, [role="tab"], [role="option"]');
                return items.length;
            }"""
        )
    )


def select_case(root: Page | FrameLocator, index_or_id: int | str) -> None:
    """Select a case agnostically whether case-selector is a <select> or a button/tab group."""
    sel = root.locator('[data-testid="case-selector"]').first
    sel.wait_for(state="visible", timeout=5000)
    tag = sel.evaluate("(el) => el.tagName")
    if tag == "SELECT":
        if isinstance(index_or_id, int):
            sel.select_option(index=index_or_id)
        else:
            sel.select_option(value=index_or_id)
    else:
        if isinstance(index_or_id, int):
            items = sel.locator('[data-case-id], button, [role="tab"], [role="option"]')
            items.nth(index_or_id).click()
        else:
            by_id = sel.locator(f'[data-case-id="{index_or_id}"], [data-value="{index_or_id}"]')
            if by_id.count() > 0:
                by_id.first.click()
            else:
                sel.get_by_text(index_or_id).first.click()


def switch_tab(
    root: Page | FrameLocator,
    tab_testid: str,
    *,
    expect_content: bool = True,
) -> None:
    btn = root.locator(f'[data-testid="{tab_testid}"]').first
    btn.wait_for(state="visible", timeout=5000)
    btn.click()
    if not expect_content:
        # Wait for tab activation / two rAF ticks without requiring hidden empty-state map/monks panels
        if btn.get_attribute("aria-selected") is not None:
            root.locator(f'[data-testid="{tab_testid}"][aria-selected="true"]').first.wait_for(
                state="visible", timeout=5000
            )
        btn.evaluate(
            """() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"""
        )
        return
    if tab_testid == "tab-monks":
        root.locator('[data-testid="electric-monks-panel"]').first.wait_for(
            state="visible", timeout=5000
        )
    elif tab_testid == "tab-studio":
        root.locator('[data-testid="studio-panel"]').first.wait_for(
            state="visible", timeout=5000
        )
    elif tab_testid == "tab-map":
        root.locator('[data-testid="tension-map-svg"], [data-testid="map-node-detail"]').first.wait_for(
            state="visible", timeout=5000
        )


def open_export(root: Page | FrameLocator, kind: str) -> str:
    """Click export-wiki-btn or export-canvas-btn, wait for modal, return textarea string."""
    assert kind in ("wiki", "canvas"), f"Unknown export kind: {kind}"
    root.locator(f'[data-testid="export-{kind}-btn"]').first.click()
    modal = root.locator('[data-testid="export-modal"]').first
    modal.wait_for(state="visible", timeout=5000)
    ta = root.locator('[data-testid="export-textarea"]').first
    ta.wait_for(state="visible", timeout=5000)
    return ta.input_value()


def close_export(root: Page | FrameLocator) -> None:
    root.locator('[data-testid="export-close-btn"]').first.click()
    root.locator('[data-testid="export-modal"]').first.wait_for(state="hidden", timeout=5000)


def extract_visible_passage_text(root: Page | FrameLocator) -> str:
    """Extract visible text inside source-passage excluding [aria-hidden='true'] dot badges."""
    sp = root.locator('[data-testid="source-passage"]').first
    sp.wait_for(state="visible", timeout=5000)
    return str(
        sp.evaluate(
            """(el) => {
                const clone = el.cloneNode(true);
                clone.querySelectorAll('[aria-hidden="true"]').forEach((n) => n.remove());
                return clone.textContent || '';
            }"""
        )
    )


def extract_visible_paragraph_texts(root: Page | FrameLocator) -> list[str]:
    """Extract visible text per paragraph inside source-passage excluding [aria-hidden='true'] and context notes."""
    sp = root.locator('[data-testid="source-passage"]').first
    sp.wait_for(state="visible", timeout=5000)
    return list(
        sp.evaluate(
            """(el) => {
                const byId = el.querySelectorAll('[data-paragraph-id]');
                let nodes;
                if (byId.length > 0) {
                    nodes = Array.from(byId).filter(
                        (n) =>
                            !n.classList.contains('context-note') &&
                            !n.classList.contains('dl-context-note') &&
                            !n.hasAttribute('data-context-note') &&
                            !n.closest('.context-note, .dl-context-note, [data-context-note]')
                    );
                } else {
                    const ps = Array.from(el.querySelectorAll('p')).filter(
                        (n) =>
                            !n.classList.contains('context-note') &&
                            !n.classList.contains('dl-context-note') &&
                            !n.hasAttribute('data-context-note') &&
                            !n.closest('.context-note, .dl-context-note, [data-context-note]')
                    );
                    nodes = ps.length > 0 ? ps : [el];
                }
                return nodes.map((p) => {
                    const clone = p.cloneNode(true);
                    clone.querySelectorAll('[aria-hidden="true"]').forEach((n) => n.remove());
                    return (clone.textContent || '').trim();
                }).filter(Boolean);
            }"""
        )
    )


def get_svg_zoom_state(root: Page | FrameLocator) -> dict[str, Any]:
    svg = root.locator('[data-testid="tension-map-svg"]').first
    svg.wait_for(state="visible", timeout=5000)
    return dict(
        svg.evaluate(
            """(el) => {
                const rect = el.getBoundingClientRect();
                const isNonIdentityCss = (t) =>
                    t &&
                    t !== 'none' &&
                    t !== 'matrix(1, 0, 0, 1, 0, 0)' &&
                    t !== 'matrix3d(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)';
                const transforms = [];
                const svgAttr = (el.getAttribute('transform') || '').trim();
                if (svgAttr) transforms.push('svg:attr:' + svgAttr);
                const svgCss = (getComputedStyle(el).transform || 'none').trim();
                if (isNonIdentityCss(svgCss)) transforms.push('svg:css:' + svgCss);
                Array.from(el.querySelectorAll('g')).forEach((g, idx) => {
                    const attr = (g.getAttribute('transform') || '').trim();
                    if (attr) transforms.push('g' + idx + ':attr:' + attr);
                    const cssT = (getComputedStyle(g).transform || 'none').trim();
                    if (isNonIdentityCss(cssT)) transforms.push('g' + idx + ':css:' + cssT);
                });
                return {
                    viewBox: el.getAttribute('viewBox') || '',
                    transforms,
                    width: rect.width,
                    height: rect.height,
                };
            }"""
        )
    )


def svg_zoom_changed(a: dict[str, Any], b: dict[str, Any], *, px_tol: float = 1.5) -> bool:
    """Return True if SVG zoom state changed via viewBox, transform, or rendered CSS dimensions."""
    return (
        a["viewBox"] != b["viewBox"]
        or tuple(a["transforms"]) != tuple(b["transforms"])
        or abs(float(a["width"]) - float(b["width"])) > px_tol
        or abs(float(a["height"]) - float(b["height"])) > px_tol
    )


def svg_zoom_matches(a: dict[str, Any], b: dict[str, Any], *, px_tol: float = 1.5) -> bool:
    """Return True if two SVG zoom states match across viewBox, transforms, and rendered dimensions."""
    return (
        a["viewBox"] == b["viewBox"]
        and tuple(a["transforms"]) == tuple(b["transforms"])
        and abs(float(a["width"]) - float(b["width"])) <= px_tol
        and abs(float(a["height"]) - float(b["height"])) <= px_tol
    )


def wait_for_theme(root: Page | FrameLocator, expected_theme: str, timeout: int = 5000) -> None:
    app = root.locator(f'.dl-app[data-theme="{expected_theme}"]').first
    app.wait_for(state="visible", timeout=timeout)
    # Two rAF ticks to ensure computed styles settle cleanly
    app.evaluate(
        """() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"""
    )


def dispatch_antigravity_themechange(
    page_or_frame: Page | Frame,
    theme: str,
    *,
    emulate_media_page: Page | None = None,
) -> None:
    """Dispatch compliant Antigravity host theme switch (classList + dataset + media + CustomEvent)."""
    if emulate_media_page is not None:
        emulate_media_page.emulate_media(color_scheme=theme)
    page_or_frame.evaluate(
        """(t) => {
            document.documentElement.classList.remove('light', 'dark');
            document.documentElement.classList.add(t);
            document.documentElement.dataset.theme = t;
            window.dispatchEvent(new CustomEvent('themechange', { detail: { theme: t } }));
        }""",
        theme,
    )


_CSS_FLOAT_PAT = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def _parse_rgba(color_str: str) -> tuple[float, float, float, float]:
    s = color_str.strip()

    def _chan_255(tok: str) -> float:
        if tok.endswith("%"):
            return max(0.0, min(255.0, float(tok[:-1]) / 100.0 * 255.0))
        return max(0.0, min(255.0, float(tok)))

    def _chan_unit(tok: str) -> float:
        if tok.endswith("%"):
            return max(0.0, min(1.0, float(tok[:-1]) / 100.0))
        return max(0.0, min(1.0, float(tok)))

    def _alpha(tok: str | None) -> float:
        if tok is None:
            return 1.0
        val = float(tok[:-1]) / 100.0 if tok.endswith("%") else float(tok)
        return max(0.0, min(1.0, val))

    m = re.match(
        rf"rgba?\(\s*({_CSS_FLOAT_PAT}%?)\s*[,\s]\s*({_CSS_FLOAT_PAT}%?)\s*[,\s]\s*({_CSS_FLOAT_PAT}%?)"
        rf"(?:\s*[,/]\s*({_CSS_FLOAT_PAT}%?))?\s*\)",
        s,
        flags=re.I,
    )
    if m:
        return (
            _chan_255(m.group(1)),
            _chan_255(m.group(2)),
            _chan_255(m.group(3)),
            _alpha(m.group(4)),
        )

    ms = re.match(
        rf"color\(\s*srgb\s+({_CSS_FLOAT_PAT}%?)\s+({_CSS_FLOAT_PAT}%?)\s+({_CSS_FLOAT_PAT}%?)"
        rf"(?:\s*/\s*({_CSS_FLOAT_PAT}%?))?\s*\)",
        s,
        flags=re.I,
    )
    if ms:
        return (
            _chan_unit(ms.group(1)) * 255.0,
            _chan_unit(ms.group(2)) * 255.0,
            _chan_unit(ms.group(3)) * 255.0,
            _alpha(ms.group(4)),
        )

    return (0.0, 0.0, 0.0, 0.0)


def _composite_over(
    fg: tuple[float, float, float, float], bg: tuple[float, float, float]
) -> tuple[float, float, float]:
    a = fg[3]
    return (
        fg[0] * a + bg[0] * (1.0 - a),
        fg[1] * a + bg[1] * (1.0 - a),
        fg[2] * a + bg[2] * (1.0 - a),
    )


def _relative_luminance(rgb: tuple[float, float, float]) -> float:
    def chan(c: float) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    return 0.2126 * chan(rgb[0]) + 0.7152 * chan(rgb[1]) + 0.0722 * chan(rgb[2])


def wcag_contrast_ratio(fg_rgb: tuple[float, float, float], bg_rgb: tuple[float, float, float]) -> float:
    l1 = _relative_luminance(fg_rgb)
    l2 = _relative_luminance(bg_rgb)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def resolve_passage_text_selector(root: Page | FrameLocator) -> str:
    """Resolve the reading paragraph selector inside source-passage without DOM-order container masking."""
    for sel in (
        '[data-testid="source-passage"] [data-paragraph-id] p',
        '[data-testid="source-passage"] p[data-paragraph-id]',
        '[data-testid="source-passage"] p:not(.context-note):not(.dl-context-note)',
        '[data-testid="source-passage"] p',
    ):
        if root.locator(sel).count() > 0:
            return sel
    return '[data-testid="source-passage"]'


def measure_element_contrast(root: Page | FrameLocator, selector: str) -> float:
    """Measure WCAG 2.1 contrast ratio of an element's text color vs effective opaque background."""
    loc = root.locator(selector).first
    loc.wait_for(state="visible", timeout=5000)
    info = loc.evaluate(
        """(el) => {
            const fg = getComputedStyle(el).color;
            const layers = [];
            let cur = el;
            while (cur) {
                const bg = getComputedStyle(cur).backgroundColor;
                layers.push(bg);
                cur = cur.parentElement;
            }
            const app = document.querySelector('.dl-app');
            const theme = app ? (app.getAttribute('data-theme') || 'light') : 'light';
            return { fg, layers, theme };
        }"""
    )
    base_bg = (255.0, 255.0, 255.0) if info["theme"] == "light" else (18.0, 20.0, 24.0)
    eff_bg = base_bg
    for layer_str in reversed(info["layers"]):
        rgba = _parse_rgba(layer_str)
        if rgba[3] > 0.0:
            eff_bg = _composite_over(rgba, eff_bg)
    fg_rgba = _parse_rgba(info["fg"])
    eff_fg = _composite_over(fg_rgba, eff_bg)
    return wcag_contrast_ratio(eff_fg, eff_bg)


def measure_passage_span_contrasts(root: Page | FrameLocator) -> list[tuple[str, float]]:
    """Sample WCAG 2.1 contrast for generic, each single-lens (1..5), and overlapping mark.dl-span."""
    results: list[tuple[str, float]] = []
    generic_sel = '[data-testid="source-passage"] mark.dl-span'
    if root.locator(f"{generic_sel} >> visible=true").count() > 0:
        results.append((generic_sel, measure_element_contrast(root, f"{generic_sel} >> visible=true")))

    overlap_sel = '[data-testid="source-passage"] mark.dl-span[data-lenses*=","]'
    if root.locator(f"{overlap_sel} >> visible=true").count() > 0:
        results.append((overlap_sel, measure_element_contrast(root, f"{overlap_sel} >> visible=true")))

    missing_lenses: list[int] = []
    for i in range(1, 6):
        sel = f'[data-testid="source-passage"] mark.dl-span[data-lenses="{i}"]'
        vis_sel = f"{sel} >> visible=true"
        if root.locator(vis_sel).count() > 0:
            results.append((sel, measure_element_contrast(root, vis_sel)))
        else:
            missing_lenses.append(i)

    clear_btn = root.locator('[data-testid="lens-clear-all"]').first
    all_btn = root.locator('[data-testid="lens-toggle-all"]').first
    if missing_lenses and clear_btn.count() > 0 and all_btn.count() > 0 and clear_btn.is_visible() and all_btn.is_visible():
        try:
            for i in missing_lenses:
                toggle_i = root.locator(f'[data-testid="lens-toggle-{i}"]').first
                if toggle_i.count() == 0 or not toggle_i.is_visible():
                    continue
                clear_btn.click()
                toggle_i.click()
                sel = f'[data-testid="source-passage"] mark.dl-span[data-lenses="{i}"]'
                vis_sel = f"{sel} >> visible=true"
                if root.locator(vis_sel).count() > 0:
                    results.append((sel, measure_element_contrast(root, vis_sel)))
        finally:
            all_btn.click()

    return results


def inject_csp_meta(html_text: str, policy: str = STRICT_ANTIGRAVITY_CSP) -> str:
    meta = f'<meta http-equiv="Content-Security-Policy" content="{policy}">'
    if re.search(r"<head\b[^>]*>", html_text, flags=re.I):
        return re.sub(r"(<head\b[^>]*>)", rf"\1\n{meta}", html_text, count=1, flags=re.I)
    return meta + "\n" + html_text


def inject_unhandled_rejection_trap(html_text: str) -> str:
    trap = (
        '<script>window.addEventListener("unhandledrejection", function(e) { '
        'throw (e && e.reason) ? e.reason : new Error("Unhandled rejection"); '
        "});</script>"
    )
    if re.search(r"<head\b[^>]*>", html_text, flags=re.I):
        return re.sub(r"(<head\b[^>]*>)", rf"\1\n{trap}", html_text, count=1, flags=re.I)
    return trap + "\n" + html_text


def load_in_sandboxed_iframe(
    page: Page,
    html_text: str,
    *,
    inject_strict_csp: bool = True,
    trap_unhandled_rejection: bool = True,
    width: int = 1280,
    height: int = 840,
) -> tuple[FrameLocator, Frame]:
    """Load HTML into <iframe id="sb" sandbox="allow-scripts" srcdoc="..."> via page.set_content.

    Replicates Antigravity's strict opaque-origin sandbox (NO allow-downloads,
    NO allow-same-origin, NO allow-popups) with zero HTTP server or socket noise.
    """
    doc = html_text
    if inject_strict_csp:
        doc = inject_csp_meta(doc)
    if trap_unhandled_rejection:
        doc = inject_unhandled_rejection_trap(doc)

    escaped = html_lib.escape(doc, quote=True)
    host_html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'></head>"
        f"<body style='margin:0;padding:0'><iframe id='sb' sandbox='allow-scripts' "
        f"srcdoc=\"{escaped}\" style='width:{width}px;height:{height}px;border:0;display:block'>"
        "</iframe></body></html>"
    )
    if page.url != "about:blank":
        page.goto("about:blank", wait_until="load")
    page.set_content(host_html, wait_until="load")
    fl = page.frame_locator("#sb")
    wait_for_app_ready(fl, timeout=7000)
    child_frames = [f for f in page.frames if f != page.main_frame]
    if not child_frames:
        raise AssertionError("Sandboxed srcdoc iframe did not produce a child frame")
    return fl, child_frames[0]


def build_custom_v1_payload(
    *,
    case_id: str = "custom-test-01",
    title: str = "自定义测试案例：算法治理与中介结构",
    subtitle: str = "Runtime E2E Test Payload",
    domain_tag: str = "技术哲学",
    paragraphs: list[dict[str, str]] | None = None,
    annotations: list[dict[str, Any]] | None = None,
    tension_map: dict[str, Any] | None = None,
    electric_monks: dict[str, Any] | None = None,
    include_monks: bool = True,
    reframe_prompts: list[dict[str, str]] | None = None,
    extra_cases: list[dict[str, Any]] | None = None,
    active_case_id: str | None = None,
) -> dict[str, Any]:
    """Build a valid dialectica-lens/v1 runtime payload for UI input & boundary tests."""
    if paragraphs is None:
        paragraphs = [
            {
                "id": "p1",
                "text": "自动化治理平台将复杂的公共争议压缩为透明指标，但指标本身就是塑造主体与权力的技术中介装置。",
            }
        ]
    if annotations is None:
        annotations = [
            {
                "id": "a1",
                "lens": 1,
                "paragraphId": "p1",
                "quote": "透明指标",
                "title": "透明性浮动能指",
                "mechanism": "空洞能指与自然化",
                "summary": "将筛选规则伪装成无偏见的透明窗户。",
                "deepCut": "当争议被译为单一指标，语言不再描述现实而是施为地裁决现实。",
                "promptQuestion": "如果去掉“透明”二字，这个指标实际在替谁排序？",
                "conceptTags": ["浮动能指", "施为性"],
                "sources": [
                    {
                        "author": "J. L. Austin",
                        "work": "How to Do Things with Words",
                        "year": "1962",
                        "status": "MEMORY-CONCEPTUAL",
                        "note": "言语行为理论用于拆解指标的施为力量。",
                    }
                ],
            },
            {
                "id": "a2",
                "lens": 2,
                "paragraphId": "p1",
                "quote": "透明指标，但指标本身就是塑造主体与权力的技术中介装置",
                "title": "指标作为技术中介",
                "mechanism": "条件化与中介追踪",
                "summary": "指标不仅是记录工具，更是转译行为与分配可见性的基础设施。",
                "deepCut": "抽掉后台计分与接口后，原先看似自发的共识就会显露为装置效应。",
                "promptQuestion": "哪些技术与制度接口让这套指标显得“理所当然”？",
                "conceptTags": ["技术中介", "装置"],
                "sources": [
                    {
                        "author": "Bruno Latour",
                        "work": "Reassembling the Social",
                        "year": "2005",
                        "status": "MEMORY-CONCEPTUAL",
                        "note": "区分传导器与转译中介者。",
                    }
                ],
            },
        ]
    if tension_map is None:
        tension_map = {
            "nodes": [
                {"id": "n1", "label": "透明指标神话", "category": "signifier", "lens": 1, "detail": "将排序伪装为中立透明。", "x": 140, "y": 140},
                {"id": "n2", "label": "技术中介装置", "category": "mediator", "lens": 2, "detail": "算法接口与规则转译现实。", "x": 420, "y": 140},
                {"id": "n3", "label": "量化反噬张力", "category": "tension", "lens": 3, "detail": "指标越强化越诱发博弈异化。", "x": 280, "y": 300},
            ],
            "edges": [
                {"id": "e1", "from": "n1", "to": "n2", "relation": "掩盖中介", "polarity": "masks"},
                {"id": "e2", "from": "n2", "to": "n3", "relation": "诱发反噬", "polarity": "undermines"},
            ],
        }
    if electric_monks is None and include_monks:
        electric_monks = {
            "seedQuestion": "公共治理能否依赖统一指标消除价值冲突？",
            "isolationMode": "parallel-subagent-isolated",
            "isolationNotice": "电子僧侣甲与电子僧侣乙在隔离上下文中分别推演，互不可见。",
            "monkA": {
                "name": "电子僧侣甲 · 制度可审计派",
                "paradigm": "程序理性与可问责基础设施",
                "coreThesis": "公开可检验的指标虽然粗糙，却比隐秘的人情裁量更能约束权力任意性。",
                "steelmanMoves": [
                    "将隐蔽偏见转化为可公开质询的参数边界。",
                    "在大规模协作中提供跨群体可核查的最低共同基线。",
                ],
                "acceptedCosts": ["承认指标必然遗漏不可量化的情境细微差别。"],
                "stressBoundary": "当指标设计权本身被单一垄断机构封闭时失效。",
            },
            "monkB": {
                "name": "电子僧侣乙 · 境遇中介批判派",
                "paradigm": "后现象学与系统反身性批判",
                "coreThesis": "任何统一指标都会触发反身性异化，使公共生活从实践协商退化为迎合度量的表演。",
                "steelmanMoves": [
                    "揭示古德哈特定律如何把手段偷换为目的。",
                    "指出不可通约的公共价值无法被压扁为单维度标尺。",
                ],
                "acceptedCosts": ["接受持续的多元协商与高昂的制度摩擦成本。"],
                "stressBoundary": "在紧急危机需要快速跨区域统筹时面临协调过载。",
            },
            "collision": {
                "irreducibleAxes": [
                    {
                        "axis": "可审计的统一基线 vs 不可通约的情境实践",
                        "monkAPull": "坚持可复核的公共基线以遏制黑箱裁量",
                        "monkBPull": "保护实践多样性免被单一标尺殖民",
                    }
                ],
                "sharedHiddenPremises": ["双方都默认治理对象是被动等待规训或解放的既有主体，而未追问指标如何共同生产新的主体。"],
                "immanentFractures": ["可审计派需要不可量化的公共信任作为前提；批判派仍需某种最低共享程序来维系异议。"],
                "reframedQuestions": ["如何设计允许被治理者反向修改度量维度的可争议基础设施？"],
            },
        }
    if reframe_prompts is None:
        reframe_prompts = [
            {
                "id": "r1",
                "oldFrame": "指标究竟是更公平还是更不公平？",
                "newQuestion": "谁拥有定义、修订与否决指标维度的制度接口？",
                "conceptualMove": "从静态属性争论转向中介治理权与可争议性设计",
            }
        ]

    case_obj: dict[str, Any] = {
        "id": case_id,
        "title": title,
        "subtitle": subtitle,
        "domainTag": domain_tag,
        "createdAt": "2026-11-28",
        "sourcePassage": {"contextNote": "测试语境说明", "paragraphs": paragraphs},
        "annotations": annotations,
        "tensionMap": tension_map,
        "reframePrompts": reframe_prompts,
        "wikiMeta": {
            "slug": re.sub(r"[^a-z0-9-]+", "-", case_id.lower()).strip("-") or "custom-case",
            "tags": ["dialectica", "mediation"],
            "relatedConcepts": ["技术中介", "浮动能指"],
        },
    }
    if include_monks:
        case_obj["electricMonks"] = electric_monks

    cases = [case_obj]
    if extra_cases:
        cases.extend(extra_cases)

    return {
        "schemaVersion": "dialectica-lens/v1",
        "locale": "zh-CN",
        "activeCaseId": active_case_id if active_case_id is not None else case_id,
        "cases": cases,
    }


# ---------------------------------------------------------------------------
# Alias-tolerant structural helpers for unfrozen `electricMonks` nested fields
# ---------------------------------------------------------------------------

MONK_NAME_ALIASES = ("name", "title", "label", "monkName", "role")
MONK_PARADIGM_ALIASES = ("paradigm", "framework", "tradition", "school", "lens")
MONK_THESIS_ALIASES = ("coreThesis", "thesis", "claim", "position", "proposition")
MONK_MOVES_ALIASES = ("steelmanMoves", "moves", "arguments", "points", "steelman", "steps")
MONK_COSTS_ALIASES = ("acceptedCosts", "costs", "tradeoffs", "concessions")
MONK_BOUNDARY_ALIASES = ("stressBoundary", "boundary", "failureBoundary", "limit", "breakingPoint")

COLLISION_AXES_ALIASES = ("irreducibleAxes", "axes", "tensionAxes", "tensions")
COLLISION_PREMISES_ALIASES = ("sharedHiddenPremises", "hiddenPremises", "sharedPremises", "commonPremises")
COLLISION_FRACTURES_ALIASES = ("immanentFractures", "fractures", "cracks", "internalFractures")
COLLISION_REFRAMES_ALIASES = ("reframedQuestions", "reframes", "reframingQuestions", "questions", "newQuestions")


def first_present(mapping: Any, aliases: tuple[str, ...]) -> Any:
    """Return the first non-None value matching any alias key in mapping."""
    if not isinstance(mapping, dict):
        return None
    for key in aliases:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


_NON_RENDERED_METADATA_KEYS = frozenset({"id", "key", "slug"})


def collect_nonempty_strings(obj: Any) -> list[str]:
    """Recursively extract all non-empty stripped display string values from nested JSON data."""
    out: list[str] = []
    if isinstance(obj, str):
        s = obj.strip()
        if s:
            out.append(s)
    elif isinstance(obj, list):
        for item in obj:
            out.extend(collect_nonempty_strings(item))
    elif isinstance(obj, dict):
        for k, val in obj.items():
            if k in _NON_RENDERED_METADATA_KEYS:
                continue
            out.extend(collect_nonempty_strings(val))
    return out


def _as_item_list_and_strings(val: Any) -> tuple[list[Any], list[str]]:
    if val is None:
        return [], []
    if isinstance(val, str):
        s = val.strip()
        return ([s] if s else []), ([s] if s else [])
    if isinstance(val, list):
        non_empty_items = [it for it in val if collect_nonempty_strings(it)]
        return non_empty_items, collect_nonempty_strings(non_empty_items)
    if isinstance(val, dict):
        strs = collect_nonempty_strings(val)
        return ([val] if strs else []), strs
    s = str(val).strip()
    return ([s] if s else []), ([s] if s else [])


def extract_monk_slots(monk: Any) -> dict[str, Any]:
    """Extract normalized conceptual slots from an electricMonks monkA/monkB dict."""
    if not isinstance(monk, dict):
        return {
            "name": "",
            "paradigm": "",
            "thesis": "",
            "moves_items": [],
            "moves_strings": [],
            "costs_items": [],
            "costs_strings": [],
            "boundary": "",
            "all_strings": [],
        }
    name_v = first_present(monk, MONK_NAME_ALIASES)
    paradigm_v = first_present(monk, MONK_PARADIGM_ALIASES)
    thesis_v = first_present(monk, MONK_THESIS_ALIASES)
    boundary_v = first_present(monk, MONK_BOUNDARY_ALIASES)
    moves_items, moves_strings = _as_item_list_and_strings(first_present(monk, MONK_MOVES_ALIASES))
    costs_items, costs_strings = _as_item_list_and_strings(first_present(monk, MONK_COSTS_ALIASES))
    return {
        "name": str(name_v).strip() if name_v is not None else "",
        "paradigm": str(paradigm_v).strip() if paradigm_v is not None else "",
        "thesis": str(thesis_v).strip() if thesis_v is not None else "",
        "moves_items": moves_items,
        "moves_strings": moves_strings,
        "costs_items": costs_items,
        "costs_strings": costs_strings,
        "boundary": str(boundary_v).strip() if boundary_v is not None else "",
        "all_strings": collect_nonempty_strings(monk),
    }


def extract_collision_slots(collision: Any) -> dict[str, Any]:
    """Extract normalized Phase 3 collision blocks from an electricMonks.collision dict."""
    if not isinstance(collision, dict):
        return {
            "axes_items": [],
            "axes_strings": [],
            "premises_items": [],
            "premises_strings": [],
            "fractures_items": [],
            "fractures_strings": [],
            "reframes_items": [],
            "reframes_strings": [],
            "all_strings": [],
        }
    ax_i, ax_s = _as_item_list_and_strings(first_present(collision, COLLISION_AXES_ALIASES))
    pr_i, pr_s = _as_item_list_and_strings(first_present(collision, COLLISION_PREMISES_ALIASES))
    fr_i, fr_s = _as_item_list_and_strings(first_present(collision, COLLISION_FRACTURES_ALIASES))
    rf_i, rf_s = _as_item_list_and_strings(first_present(collision, COLLISION_REFRAMES_ALIASES))
    return {
        "axes_items": ax_i,
        "axes_strings": ax_s,
        "premises_items": pr_i,
        "premises_strings": pr_s,
        "fractures_items": fr_i,
        "fractures_strings": fr_s,
        "reframes_items": rf_i,
        "reframes_strings": rf_s,
        "all_strings": collect_nonempty_strings(collision),
    }


def extract_monk_anchor(monk: Any) -> str:
    """Return a reliable non-empty display string from monkA/monkB without assuming exact key names."""
    slots = extract_monk_slots(monk)
    for key in ("name", "paradigm", "thesis", "boundary"):
        if slots[key]:
            return str(slots[key])
    return slots["all_strings"][0] if slots["all_strings"] else ""


def set_aliased_field(
    mapping: dict[str, Any], aliases: tuple[str, ...], value: Any, default_key: str
) -> None:
    """Update the first matching alias key in mapping, or set default_key if absent."""
    for key in aliases:
        if key in mapping:
            mapping[key] = value
            return
    mapping[default_key] = value


def mutate_strings_deep(obj: Any, transform: Callable[[str], str]) -> Any:
    """Return a deep copy of nested JSON data with transform applied to every string leaf."""
    if isinstance(obj, str):
        return transform(obj)
    if isinstance(obj, list):
        return [mutate_strings_deep(item, transform) for item in obj]
    if isinstance(obj, dict):
        return {k: mutate_strings_deep(v, transform) for k, v in obj.items()}
    return obj
