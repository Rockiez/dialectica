"""Static HTML/CSS/JS analyzer for Dialectical Lens templates and demos.

- Parses HTML via stdlib HTMLParser (never regex-hacking tags)
- Enforces Zero-CDN static rule while excluding `#dialectica-data` JSON (where
  optional bibliographic `sources[].url` metadata is permitted by PROJECT.md)
- Runs `node --check` directly over stdin with NO filename argument (NEVER `/dev/stdin`)
- Checks Template <-> Demo exact CSS/JS engine parity
- Checks Antigravity host `:root` non-pollution and zero `100vh` overflow traps
"""

from __future__ import annotations

import html
import json
import re
import subprocess
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

EXTERNAL_URL_RE = re.compile(
    r"(?:https?://[^\s'\"<>)]+|(?<=['\"`])//[^\s'\"<>`)]+)", re.IGNORECASE
)
CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
CSS_ESCAPE_RE = re.compile(r"\\(?:([0-9a-fA-F]{1,6})(?:\r\n|[ \t\r\n\f])?|([^\r\n\f0-9a-fA-F]))")
CSS_IMPORT_RE = re.compile(r"@import\s*(?:url\(\s*)?['\"]?([^)'\";\s]+)", re.IGNORECASE)
CSS_URL_RE = re.compile(r"url\(\s*['\"]?([^)'\"]+)['\"]?\s*\)", re.IGNORECASE)
CSS_IMAGE_SET_RE = re.compile(
    r"(?:-webkit-)?image-set\(\s*((?:[^()]|\([^()]*\))*)\)", re.IGNORECASE
)
CSS_QUOTED_REMOTE_RE = re.compile(r"['\"]((?:https?:)?//[^'\"]+)['\"]", re.IGNORECASE)
JS_EXTERNAL_LOAD_RE = re.compile(
    r"\b(?:fetch|XMLHttpRequest|importScripts|EventSource|WebSocket|sendBeacon)\b|"
    r"\bnew\s+(?:Image|Worker|SharedWorker)\b|"
    r"\bserviceWorker\s*\??\.\s*register\b|"
    r"\bimport\s*\(",
    re.IGNORECASE,
)


def _unescape_css(css_text: str) -> str:
    """Decode CSS Syntax Level 3 backslash escapes after comment stripping."""
    if "\\" not in css_text:
        return css_text

    def _repl(m: re.Match[str]) -> str:
        hex_part = m.group(1)
        if hex_part is not None:
            cp = int(hex_part, 16)
            if cp == 0 or cp > 0x10FFFF or (0xD800 <= cp <= 0xDFFF):
                return "\ufffd"
            return chr(cp)
        return m.group(2) or ""

    return CSS_ESCAPE_RE.sub(_repl, css_text)
ALLOWED_XML_NAMESPACES = frozenset(
    {"http://www.w3.org/2000/svg", "http://www.w3.org/1999/xlink"}
)
INLINE_EVENT_ATTR_RE = re.compile(r"^on[a-z]+$", re.IGNORECASE)
HOST_FORBIDDEN_ROOT_TOKENS = (
    "--background",
    "--foreground",
    "--card",
    "--card-border",
    "--border",
    "--muted-foreground",
    "--primary",
    "--accent",
    "--content",
    "--sidebar",
    "--chart-1",
    "--chart-2",
    "--chart-3",
    "--chart-4",
    "--chart-5",
    "--chart-6",
)


@dataclass
class HtmlArtifact:
    raw_bytes: bytes
    text: str
    title: str = ""
    styles: list[str] = field(default_factory=list)
    exec_scripts: list[str] = field(default_factory=list)
    data_json_raw: str | None = None
    external_tag_refs: list[str] = field(default_factory=list)
    iframe_srcdocs: list[str] = field(default_factory=list)
    has_doctype: bool = False


class _DialecticaHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.styles: list[str] = []
        self.exec_scripts: list[str] = []
        self.data_json_raw: str | None = None
        self.title: str = ""
        self.external_tag_refs: list[str] = []
        self.iframe_srcdocs: list[str] = []
        self._capture_kind: str | None = None
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        # HTMLParser already unescapes attribute values once even with convert_charrefs=False.
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        def _is_remote(url_val: str) -> bool:
            low = url_val.strip().lower()
            return low.startswith("http://") or low.startswith("https://") or low.startswith("//")

        # 1) Inline event handler attributes forbidden on ANY tag (CSP / XSS hardening)
        for k_raw, _v_raw in attrs:
            k_low = k_raw.lower()
            if INLINE_EVENT_ATTR_RE.fullmatch(k_low):
                self.external_tag_refs.append(f"<{t} {k_low}=...> (inline event handler forbidden)")

        # 2) Dangerous URI schemes forbidden in URI attributes (incl. data:application/xhtml+xml & legacy background)
        for uri_attr in ("href", "src", "data", "action", "formaction", "xlink:href", "background"):
            uval = attr_map.get(uri_attr, "").strip()
            if uval:
                u_compact = re.sub(r"[\x00-\x20]+", "", uval).lower()
                if u_compact.startswith(
                    (
                        "javascript:",
                        "vbscript:",
                        "data:text/html",
                        "data:image/svg+xml",
                        "data:application/xhtml+xml",
                    )
                ):
                    self.external_tag_refs.append(
                        f"<{t} {uri_attr}={uval!r}> (forbidden dangerous URI scheme)"
                    )

        # 3) Inline style="...url(https://...)..." & image-set("https://...") remote asset check (comment-stripped + CSS unescaped)
        inline_style = attr_map.get("style", "")
        if inline_style:
            style_clean = _unescape_css(CSS_COMMENT_RE.sub(" ", inline_style))
            for m in CSS_URL_RE.finditer(style_clean):
                u = m.group(1).strip()
                if _is_remote(u):
                    self.external_tag_refs.append(f"<{t} style=url({u!r})>")
            for m in CSS_IMAGE_SET_RE.finditer(style_clean):
                for qm in CSS_QUOTED_REMOTE_RE.finditer(m.group(1)):
                    u = qm.group(1).strip()
                    if _is_remote(u):
                        self.external_tag_refs.append(f"<{t} style=image-set({u!r})>")

        # 4) Multi-candidate srcset / imagesrcset inspection on any tag
        for srcset_attr in ("srcset", "imagesrcset"):
            srcset_val = attr_map.get(srcset_attr, "").strip()
            if srcset_val:
                for cand in srcset_val.split(","):
                    tok = cand.strip().split()[0] if cand.strip() else ""
                    if tok and _is_remote(tok):
                        self.external_tag_refs.append(f"<{t} {srcset_attr}={tok!r}>")

        # 5) Legacy background attribute remote URL check on any tag (body, table, tr, td, th, etc.)
        bg_val = attr_map.get("background", "").strip()
        if bg_val and _is_remote(bg_val):
            self.external_tag_refs.append(f"<{t} background={bg_val!r}>")

        if t == "script":
            ext_script_ref = False
            for s_attr in ("src", "href", "xlink:href"):
                sval = attr_map.get(s_attr, "").strip()
                if sval:
                    self.external_tag_refs.append(f"<script {s_attr}={sval!r}>")
                    ext_script_ref = True
            stype = attr_map.get("type", "").strip().lower()
            sid = attr_map.get("id", "").strip()
            if stype == "application/json" and sid == "dialectica-data":
                self._capture_kind = "data_json"
                self._buf = []
            elif stype == "application/json":
                self._capture_kind = "other_json"
                self._buf = []
            elif not ext_script_ref:
                self._capture_kind = "exec_script"
                self._buf = []
        elif t == "style":
            self._capture_kind = "style"
            self._buf = []
        elif t == "title":
            self._capture_kind = "title"
            self._buf = []
        elif t == "link":
            href = attr_map.get("href", "").strip()
            if href:
                self.external_tag_refs.append(f"<link href={href!r}>")
        elif t == "base":
            href = attr_map.get("href", "").strip()
            if href and _is_remote(href):
                self.external_tag_refs.append(f"<base href={href!r}>")
        elif t == "meta":
            if attr_map.get("http-equiv", "").strip().lower() == "refresh":
                content = attr_map.get("content", "")
                if re.search(
                    r"(?:url\s*=\s*|;\s*)['\"]?\s*(?:(?:https?:)?//|javascript:|vbscript:|data:text/html|data:application/xhtml\+xml)",
                    content,
                    re.I,
                ):
                    self.external_tag_refs.append(
                        f"<meta http-equiv='refresh' content={content!r}>"
                    )
        elif t in ("image", "feimage", "use"):
            for attr_name in ("href", "xlink:href"):
                val = attr_map.get(attr_name, "").strip()
                if val and _is_remote(val):
                    self.external_tag_refs.append(f"<{t} {attr_name}={val!r}>")
        elif t in ("img", "iframe", "source", "video", "audio", "embed", "object", "input", "track"):
            for attr_name in ("src", "data", "poster", "formaction"):
                val = attr_map.get(attr_name, "").strip()
                if val and _is_remote(val):
                    self.external_tag_refs.append(f"<{t} {attr_name}={val!r}>")
            if t == "iframe" and "srcdoc" in attr_map:
                srcdoc_val = attr_map["srcdoc"]
                if srcdoc_val.strip():
                    self.iframe_srcdocs.append(srcdoc_val)
        elif t in ("form", "button"):
            for attr_name in ("action", "formaction"):
                val = attr_map.get(attr_name, "").strip()
                if val and _is_remote(val):
                    self.external_tag_refs.append(f"<{t} {attr_name}={val!r}>")
        elif t in ("a", "area"):
            ping_val = attr_map.get("ping", "").strip()
            if ping_val:
                for tok in ping_val.split():
                    if _is_remote(tok):
                        self.external_tag_refs.append(f"<{t} ping={tok!r}>")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "style" and self._capture_kind == "style":
            self.styles.append("".join(self._buf))
            self._capture_kind = None
            self._buf = []
        elif t == "script" and self._capture_kind in ("exec_script", "data_json", "other_json"):
            content = "".join(self._buf)
            if self._capture_kind == "exec_script":
                if content.strip():
                    self.exec_scripts.append(content)
            elif self._capture_kind == "data_json":
                self.data_json_raw = content
            self._capture_kind = None
            self._buf = []
        elif t == "title" and self._capture_kind == "title":
            self.title = "".join(self._buf).strip()
            self._capture_kind = None
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._capture_kind is not None:
            self._buf.append(data)

    def handle_entityref(self, name: str) -> None:
        if self._capture_kind == "title":
            self._buf.append(html.unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        if self._capture_kind == "title":
            self._buf.append(html.unescape(f"&#{name};"))


def parse_html_artifact(path_or_bytes: Path | bytes) -> HtmlArtifact:
    if isinstance(path_or_bytes, Path):
        if not path_or_bytes.exists():
            raise AssertionError(f"HTML file does not exist: {path_or_bytes}")
        raw = path_or_bytes.read_bytes()
    else:
        raw = path_or_bytes

    if raw.startswith(b"\xef\xbb\xbf"):
        raise AssertionError("HTML file must not start with UTF-8 BOM")
    text = raw.decode("utf-8")

    parser = _DialecticaHtmlParser()
    parser.feed(text)
    parser.close()

    has_doctype = bool(re.match(r"^\s*<!DOCTYPE\s+html\b", text, flags=re.IGNORECASE))
    return HtmlArtifact(
        raw_bytes=raw,
        text=text,
        title=parser.title,
        styles=parser.styles,
        exec_scripts=parser.exec_scripts,
        data_json_raw=parser.data_json_raw,
        external_tag_refs=parser.external_tag_refs,
        iframe_srcdocs=parser.iframe_srcdocs,
        has_doctype=has_doctype,
    )


def parse_embedded_dialectica_data(artifact: HtmlArtifact) -> dict[str, Any]:
    if artifact.data_json_raw is None:
        raise AssertionError("HTML is missing <script type='application/json' id='dialectica-data'>")
    try:
        data = json.loads(artifact.data_json_raw)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"Invalid JSON inside #dialectica-data: {exc}") from exc
    if not isinstance(data, dict):
        raise AssertionError(f"#dialectica-data root must be object, got {type(data).__name__}")
    return data


def check_zero_cdn_static(artifact: HtmlArtifact, *, _depth: int = 0) -> tuple[bool, list[str]]:
    """Enforce zero external CDN/assets while allowing optional sources[].url in #dialectica-data."""
    errors: list[str] = []

    for ref in artifact.external_tag_refs:
        errors.append(f"Forbidden external/linked asset tag: {ref}")

    for idx, css in enumerate(artifact.styles):
        css_clean = _unescape_css(CSS_COMMENT_RE.sub(" ", css))
        for m in CSS_IMPORT_RE.finditer(css_clean):
            errors.append(f"<style>[{idx}] contains forbidden @import: {m.group(0)!r}")
        for m in CSS_URL_RE.finditer(css_clean):
            u = m.group(1).strip()
            if u.lower().startswith(("http://", "https://", "//")):
                errors.append(f"<style>[{idx}] contains forbidden remote CSS url(): {u!r}")
        for m in CSS_IMAGE_SET_RE.finditer(css_clean):
            for qm in CSS_QUOTED_REMOTE_RE.finditer(m.group(1)):
                u = qm.group(1).strip()
                if u.lower().startswith(("http://", "https://", "//")):
                    errors.append(f"<style>[{idx}] contains forbidden remote CSS image-set(): {u!r}")

    for idx, js in enumerate(artifact.exec_scripts):
        # Strip full-line `// ...` comments so banner comments like `//dialectical-lens.js`
        # never false-trigger while keeping quoted/executable URLs intact.
        js_scan = re.sub(r"(?m)^\s*//.*$", "", js)
        for m in JS_EXTERNAL_LOAD_RE.finditer(js_scan):
            errors.append(f"<script>[{idx}] contains forbidden external network API: {m.group(0)!r}")
        # Reject ANY remote http(s):// or protocol-relative URL in executable JS outside W3C SVG/XLink namespaces
        for m in EXTERNAL_URL_RE.finditer(js_scan):
            url = m.group(0).rstrip(".,;:")
            if url in ALLOWED_XML_NAMESPACES:
                continue
            errors.append(f"<script>[{idx}] references external remote URL: {url!r}")

    for idx, srcdoc in enumerate(artifact.iframe_srcdocs):
        if _depth >= 3:
            errors.append(f"<iframe srcdoc>[{idx}] exceeds maximum recursive inspection depth ({_depth})")
            continue
        sub_art = parse_html_artifact(srcdoc.lstrip("\ufeff").encode("utf-8"))
        sub_ok, sub_errs = check_zero_cdn_static(sub_art, _depth=_depth + 1)
        if not sub_ok:
            for se in sub_errs:
                errors.append(f"<iframe srcdoc>[{idx}]: {se}")

    return len(errors) == 0, errors


def check_inline_js_node(artifact: HtmlArtifact) -> tuple[bool, list[str]]:
    """Validate inline executable JS syntax using `node --check` over stdin (NEVER /dev/stdin)."""
    if not artifact.exec_scripts:
        return False, ["HTML contains zero executable inline <script> blocks"]
    combined = "\n;\n".join(artifact.exec_scripts)
    proc = subprocess.run(
        ["node", "--check"],
        input=combined,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        return False, [f"node --check syntax error:\n{proc.stderr.strip() or proc.stdout.strip()}"]
    return True, []


def _normalize_shell_for_parity(html_text: str) -> str:
    """Strip <title>, #dialectica-data, and HTML comments for exact engine parity."""
    out = re.sub(r"<title\b[^>]*>.*?</title>", "<title>__NORMALIZED__</title>", html_text, flags=re.I | re.S)
    out = re.sub(
        r"(<script\b[^>]*\bid=[\"']dialectica-data[\"'][^>]*>).*?(</script>)",
        r"\1__NORMALIZED_DATA__\2",
        out,
        flags=re.I | re.S,
    )
    out = re.sub(r"(?m)^[ \t]*<!--(?:(?!-->).)*-->[ \t]*(?:\r?\n|$)", "", out, flags=re.S)
    out = re.sub(r"<!--(?:(?!-->).)*-->", "", out, flags=re.S)
    return out.strip()


def check_template_demo_engine_parity(
    template_bytes: bytes, demo_bytes: bytes
) -> tuple[bool, list[str]]:
    """Assert exact CSS, JS, and normalized HTML shell parity between Template and Demo."""
    errors: list[str] = []
    t_art = parse_html_artifact(template_bytes)
    d_art = parse_html_artifact(demo_bytes)

    if t_art.styles != d_art.styles:
        errors.append(
            f"Template and Demo <style> blocks diverge "
            f"(template={len(t_art.styles)} blocks, demo={len(d_art.styles)} blocks)"
        )
    if t_art.exec_scripts != d_art.exec_scripts:
        errors.append(
            f"Template and Demo executable <script> blocks diverge "
            f"(template={len(t_art.exec_scripts)} blocks, demo={len(d_art.exec_scripts)} blocks)"
        )

    t_shell = _normalize_shell_for_parity(t_art.text)
    d_shell = _normalize_shell_for_parity(d_art.text)
    if t_shell != d_shell:
        errors.append(
            "Template and Demo HTML shells diverge outside <title> and #dialectica-data"
        )

    return len(errors) == 0, errors


def _iter_css_rule_blocks(css_clean: str) -> list[tuple[list[str], str]]:
    """Extract innermost CSS (selector_parts, declarations) tuples after stripping comments."""
    blocks: list[tuple[list[str], str]] = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css_clean, flags=re.S):
        sel_raw = m.group(1).rsplit(";", 1)[-1].strip()
        if not sel_raw or sel_raw.startswith("@"):
            continue
        decls = m.group(2)
        parts = [p.strip() for p in sel_raw.split(",") if p.strip()]
        if parts:
            blocks.append((parts, decls))
    return blocks


def _subject_selector(selector_part: str) -> str:
    """Return the rightmost compound selector with [...] attribute clauses stripped."""
    no_attrs = re.sub(r"\[[^\]]*\]", "", selector_part).strip()
    if not no_attrs:
        return ""
    tokens = [t for t in re.split(r"[\s>+~]+", no_attrs) if t]
    return tokens[-1] if tokens else ""


def check_css_host_root_isolation(artifact: HtmlArtifact) -> tuple[bool, list[str]]:
    """Verify CSS does not pollute Antigravity host :root/html tokens or use internal IDE vars."""
    errors: list[str] = []
    combined_css = "\n".join(artifact.styles)
    css_clean = re.sub(r"/\*.*?\*/", "", combined_css, flags=re.S)

    if re.search(r"var\(\s*--(?:vscode|app)-", css_clean, flags=re.I):
        errors.append("CSS references forbidden host-internal var(--vscode-*) or var(--app-*)")

    for sel_parts, block in _iter_css_rule_blocks(css_clean):
        targets_root = any(
            (
                re.search(r":root\b", _subject_selector(sp), flags=re.I)
                or re.match(r"^html(?:$|[.:])", _subject_selector(sp), flags=re.I)
            )
            for sp in sel_parts
        )
        if not targets_root:
            continue
        for tok in HOST_FORBIDDEN_ROOT_TOKENS:
            if re.search(rf"(?:^|[;\s]){re.escape(tok)}\s*:", block):
                errors.append(
                    f"CSS selector {', '.join(sel_parts)!r} overrides forbidden Antigravity host token {tok!r}"
                )

    return len(errors) == 0, errors


def check_css_no_100vh_overflow_trap(artifact: HtmlArtifact) -> tuple[bool, list[str]]:
    """Verify html/body/.dl-app never combine height: 100vh with overflow: hidden/clip (even across split rules)."""
    errors: list[str] = []
    combined_css = re.sub(r"/\*.*?\*/", "", "\n".join(artifact.styles), flags=re.S)
    flags_by_target: dict[str, dict[str, bool]] = {
        "html": {"100vh": False, "overflow_hidden": False},
        "body": {"100vh": False, "overflow_hidden": False},
        ".dl-app": {"100vh": False, "overflow_hidden": False},
    }

    for sel_parts, decls in _iter_css_rule_blocks(combined_css):
        has_100vh = bool(
            re.search(r"(?:^|;)\s*(?:max-)?height\s*:\s*100(?:d|s|l)?vh\b", decls, flags=re.I)
        )
        has_overflow_hidden = bool(
            re.search(
                r"(?:^|;)\s*overflow(?:-y)?\s*:\s*(?:(?:visible|auto|scroll|hidden|clip)\s+)?(?:hidden|clip)(?:\s*!important)?\s*(?:$|;)",
                decls,
                flags=re.I,
            )
        )
        if not (has_100vh or has_overflow_hidden):
            continue
        for sp in sel_parts:
            subj = _subject_selector(sp)
            m_tgt = re.match(r"^(html|body|\.dl-app)(?:$|[.:])", subj, flags=re.I)
            if not m_tgt:
                continue
            key = m_tgt.group(1).lower()
            if has_100vh:
                flags_by_target[key]["100vh"] = True
            if has_overflow_hidden:
                flags_by_target[key]["overflow_hidden"] = True

    for target, st in flags_by_target.items():
        if st["100vh"] and st["overflow_hidden"]:
            errors.append(
                f"CSS target {target!r} combines 100vh height with overflow: hidden/clip trap"
            )
    return len(errors) == 0, errors
