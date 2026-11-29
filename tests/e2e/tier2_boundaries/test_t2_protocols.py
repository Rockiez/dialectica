"""Tier 2 Boundary & Corner Case Tests — M3 Sourcing, Karpathy Wiki & Canvas (F13-F16).

25 tests total: F13 (5), F14 (5), F15 (6), F16 (9).
"""

from __future__ import annotations

import json
import re
import unittest
from typing import Any

from helpers.canvas_validator import validate_json_canvas_1_0
from helpers.markdown_validator import (
    strip_fenced_blocks,
    validate_local_markdown_links,
    validate_log_entry,
    validate_obsidian_markdown,
    validate_sourcing_gates,
    validate_sourcing_retrieval,
    validate_wiki_schema_doc,
)
from helpers.paths import FOUR_EPISTEMIC_TAGS, TargetPaths, read_bytes_strict, read_utf8_no_bom
from helpers.yaml_validator import (
    NON_FENCED_TODO_RE,
    extract_wiki_frontmatter_template,
    validate_wiki_frontmatter,
)


def _base_canvas(**overrides: Any) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "nodes": [
            {
                "id": "0000000000000001",
                "type": "group",
                "x": 0,
                "y": 0,
                "width": 1000,
                "height": 420,
                "color": "6",
                "label": "核心张力组",
            },
            {
                "id": "0000000000000002",
                "type": "text",
                "x": 40,
                "y": 60,
                "width": 420,
                "height": 200,
                "color": "3",
                "text": "这是一张包含足够多中文思辨分析文字的符号解包卡片\n换行正常。",
            },
            {
                "id": "0000000000000003",
                "type": "text",
                "x": 500,
                "y": 60,
                "width": 420,
                "height": 200,
                "color": "2",
                "text": "这是第二张包含足够多中文思辨分析文字的中介追踪卡片\n换行正常。",
            },
        ],
        "edges": [
            {
                "id": "0000000000000010",
                "fromNode": "0000000000000002",
                "toNode": "0000000000000003",
                "fromSide": "right",
                "toSide": "left",
                "fromEnd": "none",
                "toEnd": "arrow",
                "color": "1",
                "label": "揭示中介",
            }
        ],
    }
    doc.update(overrides)
    return doc


class TestTier2ProtocolBoundaries(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    # ------------------------------------------------------------------
    # F13 Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f13_boundary_gate_validator_catches_missing_gate_or_deletion_test(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        ok_live, errs_live = validate_sourcing_gates(text)
        self.assertTrue(ok_live, f"Live sourcing-protocol.md failed: {errs_live}")

        full = (
            "开放资源库无上限\n"
            "门禁 1 非前现代门禁 PASS FAIL\n"
            "门禁 2 结构杠杆门禁 PASS FAIL\n"
            "删除测试 Deletion Test\n"
            "门禁 3 化用优先与实证保真 PASS FAIL\n"
        )
        self.assertTrue(validate_sourcing_gates(full)[0])
        for drop_idx in (1, 2, 3, 4):
            lines = full.splitlines()
            del lines[drop_idx]
            self.assertFalse(validate_sourcing_gates("\n".join(lines))[0])

    def test_f13_boundary_worked_examples_validator_catches_missing_pass_or_fail(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertTrue(validate_sourcing_gates(text)[0])

        no_fails = "开放 非前现代门禁 PASS 结构杠杆门禁 删除测试 PASS 化用优先 实证保真 PASS"
        self.assertFalse(validate_sourcing_gates(no_fails)[0])

        too_few_pass = "开放 非前现代门禁 PASS FAIL 结构杠杆门禁 删除测试 FAIL 化用优先 实证保真 FAIL"
        self.assertFalse(validate_sourcing_gates(too_few_pass)[0])

    def test_f13_boundary_non_exhaustive_warning_rejects_closed_canon(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(
            text,
            r"(?i)非.*封闭|不是.*白名单|非穷尽|绝不.*白名单|never.*closed|not.*exhaustive|not.*whitelist",
        )

    def test_f13_boundary_premodern_text_nuance_not_blanket_ban(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)前现代|古典|亚里士多德|柏拉图|孔子|孟子|Aristotle|Plato|pre-?modern")
        self.assertRegex(text, r"(?i)谱系|对照|症状|历史.*对象|genealog|contrastiv|symptomatic")

    def test_f13_boundary_zero_todo_and_valid_local_links(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertEqual(NON_FENCED_TODO_RE.findall(strip_fenced_blocks(text)), [])
        ok_links, errs = validate_local_markdown_links(
            text, self.paths.sourcing_protocol_md, self.paths.skill_root
        )
        self.assertTrue(ok_links, f"Broken local links in sourcing-protocol.md: {errs}")

    # ------------------------------------------------------------------
    # F14 Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f14_boundary_epistemic_tag_validator_catches_each_missing_tag(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        ok_live, errs_live = validate_sourcing_retrieval(text)
        self.assertTrue(ok_live, f"Live sourcing-protocol.md failed: {errs_live}")

        for tag in FOUR_EPISTEMIC_TAGS:
            mutated = text.replace(tag, "REMOVED_TAG")
            self.assertFalse(
                validate_sourcing_retrieval(mutated)[0],
                f"Deleting {tag} must fail validate_sourcing_retrieval",
            )

    def test_f14_boundary_caveat_validator_catches_missing_403_preprint_or_rate_limit(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertTrue(validate_sourcing_retrieval(text)[0])

        m_403 = re.sub(r"403|Cloudflare", "REMOVED", text, flags=re.I)
        self.assertFalse(validate_sourcing_retrieval(m_403)[0], "Omitting PhilPapers 403/Cloudflare must fail")

        m_pre = re.sub(
            r"非同行评审|未经同行评审|未.*同行评审|not\s+peer.?reviewed|unrefereed|预印本|preprint",
            "REMOVED",
            text,
            flags=re.I,
        )
        self.assertFalse(validate_sourcing_retrieval(m_pre)[0], "Omitting preprint caveat must fail")

        m_rate = re.sub(r"3\s*(?:秒|s\b|sec)", "REMOVED", text, flags=re.I)
        self.assertFalse(validate_sourcing_retrieval(m_rate)[0], "Omitting arXiv 3s rate limit must fail")

    def test_f14_boundary_sandbox_network_cutoff_handled(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)沙箱|sandbox|curl|无网|断网|offline|DNS|network")

    def test_f14_boundary_all_documented_academic_endpoints_https(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        insecure = re.findall(
            r"http://(?:plato\.stanford\.edu|iep\.utm\.edu|api\.crossref\.org|api\.openalex\.org|"
            r"export\.arxiv\.org|arxiv\.org|philpapers\.org|philarchive\.org)",
            text,
            flags=re.I,
        )
        self.assertEqual(insecure, [], f"Documented academic endpoints must use https://, found {insecure}")

    def test_f14_boundary_paraphrase_no_verbatim_quotes_rule(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)VERIFIED-QUOTE")
        self.assertRegex(text, r"(?i)引号|逐字|原文|verbatim|quotation\s+mark|页码|page\s+number")

    # ------------------------------------------------------------------
    # F15 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f15_boundary_obsidian_table_pipe_escaping_validator(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        ok_live, errs_live, _ = validate_obsidian_markdown(
            text, check_frontmatter=False, allow_negated_examples=True
        )
        self.assertTrue(ok_live, f"Live wiki-schema.md failed Obsidian Markdown hygiene: {errs_live}")

        bad_table = "| Col A | Col B |\n|---|---|\n| [[Signifier|能指]] | ok |\n"
        self.assertFalse(validate_obsidian_markdown(bad_table)[0], "Unescaped table wikilink pipe must fail")

        bad_borderless = "Col A | Col B\n---|---\nRow | [[Signifier|能指]]\n"
        self.assertFalse(
            validate_obsidian_markdown(bad_borderless)[0],
            "Unescaped wikilink pipe in borderless GFM table must fail",
        )

        good_table = "| Col A | Col B |\n|---|---|\n| [[Signifier\\|能指]] | `` `[[Signifier|能指]]` `` |\n"
        self.assertTrue(
            validate_obsidian_markdown(good_table)[0],
            "Escaped table wikilink pipe and double-backtick inline code must pass",
        )

    def test_f15_boundary_numeric_tags_validator(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        ok_live, errs_live, _ = validate_obsidian_markdown(
            text, check_frontmatter=False, allow_negated_examples=True
        )
        self.assertTrue(ok_live, f"Live wiki-schema.md numeric-tag check failed: {errs_live}")

        self.assertFalse(validate_obsidian_markdown("Prose with #2026 tag.\n")[0])
        self.assertFalse(validate_obsidian_markdown("Parenthesized numeric tag (#2026).\n")[0])
        bad_fm = (
            "---\ntitle: \"T\"\nslug: \"t\"\ntype: concept\nepistemic_status: provisional\n"
            "domain: \"d\"\nlenses:\n  - L1-semiotic\nsources: []\n"
            "created: 2026-11-28\nupdated: 2026-11-28\ntags:\n  - \"1984\"\n---\nBody\n"
        )
        self.assertFalse(validate_obsidian_markdown(bad_fm, check_frontmatter=True)[0])

        good_md = (
            "### Lens #1: Semiotic Analysis\n"
            "See Annotation #2 and Reframe #3 with #dialectica #y2026 #lens/L1 "
            "and hex colors #B5432A #000000.\n"
        )
        self.assertTrue(validate_obsidian_markdown(good_md)[0])

    def test_f15_boundary_log_md_grepable_prefix_validator(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        anti_marker_re = re.compile(
            r"反例|坏例|错误|禁止|严禁|\bbad\b|\binvalid\b|\bwrong\b|\bavoid\b|\banti-?patterns?\b|❌",
            re.I,
        )
        outer_anti_label_re = re.compile(
            r"反例|坏例|错误.{0,16}(?:示例|格式)|"
            r"(?:\bbad|\binvalid|\bwrong)\s+(?:\S+\s+){0,2}(?:examples?|formats?)\b|"
            r"\banti-?patterns?\b|❌",
            re.I,
        )
        positive_marker_re = re.compile(
            r"(?<![非不])(?:标准.{0,16}(?:示例|格式)|正确(?:示例|格式)?|推荐|合法)|"
            r"(?<!\bnot\s)\b(?:good|valid|correct|standard)\b|\bPASS\b|✅",
            re.I,
        )
        outer_positive_label_re = re.compile(
            r"(?<![非不])(?:标准.{0,16}(?:示例|格式)|正确(?:示例|格式)|(?:推荐|合法)(?:示例|格式))|"
            r"(?<!\bnot\s)(?:\bgood|\bvalid|\bcorrect|\bstandard)\s+(?:\S+\s+){0,2}(?:examples?|formats?)\b|✅",
            re.I,
        )
        inline_anti_entry_re = re.compile(r"反例|坏例|\banti-?patterns?\b|\bFAIL\b|❌", re.I)

        def _classify_chunk(chunk: str, *, strict_outer: bool) -> str:
            if not chunk:
                return "neutral"
            if strict_outer:
                is_anti = bool(outer_anti_label_re.search(chunk))
                is_pos = bool(outer_positive_label_re.search(chunk) or positive_marker_re.search(chunk))
            else:
                is_anti = bool(anti_marker_re.search(chunk))
                is_pos = bool(positive_marker_re.search(chunk))
            if is_anti and not is_pos:
                return "anti"
            if is_pos and not is_anti:
                return "pos"
            if is_anti and is_pos:
                o_anti = bool(outer_anti_label_re.search(chunk))
                o_pos = bool(outer_positive_label_re.search(chunk))
                if o_anti and not o_pos:
                    return "anti"
                if o_pos and not o_anti:
                    return "pos"
            return "neutral"

        def _classify_label(line_text: str, *, strict_outer: bool) -> str:
            clean = re.sub(r"[*_`]+", "", line_text).strip()
            primary = re.sub(r"[（(][^）)]*[）)]", "", clean).strip()
            res = _classify_chunk(primary, strict_outer=strict_outer)
            if res != "neutral":
                return res
            # Pass 2 inspects parenthetical qualifiers only with strict_outer label patterns
            return _classify_chunk(clean, strict_outer=True)

        def _is_standalone_fence_label(s: str) -> bool:
            if not s or len(s) > 60:
                return False
            if re.match(r"^(?:[-*+]|\d+[.)])\s+", s):
                return False
            if s.endswith((".", "。", "!", "！")):
                return False
            if s.endswith((":", "：")):
                return True
            if (
                (s.startswith("**") and s.endswith("**") and len(s) > 4 and s.count("**") == 2)
                or (s.startswith("*") and s.endswith("*") and not s.startswith("**") and len(s) > 2 and s.count("*") == 2)
                or (s.startswith("【") and s.endswith("】") and len(s) > 2 and s.count("【") == 1 and s.count("】") == 1)
                or (s.startswith("[") and s.endswith("]") and len(s) > 2 and s.count("[") == 1 and s.count("]") == 1)
            ):
                return True
            return False

        sample_logs: list[str] = []
        in_fence = False
        fence_char = ""
        fence_len = 0
        in_anti_fence_section = False
        prev_nonblank = ""

        for raw_ln in text.splitlines():
            stripped = raw_ln.strip()
            if not in_fence:
                fm = re.match(r"^(`{3,}|~{3,})", stripped)
                if fm:
                    in_fence = True
                    fence_char = fm.group(1)[0]
                    fence_len = len(fm.group(1))
                    in_anti_fence_section = _classify_label(prev_nonblank, strict_outer=True) == "anti"
                    continue
                if re.match(r"^## \[\d{4}-\d{2}-\d{2}\]", stripped):
                    if not inline_anti_entry_re.search(stripped):
                        sample_logs.append(stripped)
                if stripped:
                    prev_nonblank = stripped
            else:
                if re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped):
                    in_fence = False
                    fence_char = ""
                    fence_len = 0
                    in_anti_fence_section = False
                    continue
                if re.match(r"^## \[\d{4}-\d{2}-\d{2}\]", stripped):
                    if not in_anti_fence_section and not inline_anti_entry_re.search(stripped):
                        sample_logs.append(stripped)
                elif stripped:
                    is_explicit_marker = stripped.startswith(("<!--", "#", "//"))
                    if is_explicit_marker:
                        label_cls = _classify_label(stripped, strict_outer=False)
                    elif _is_standalone_fence_label(stripped):
                        label_cls = _classify_label(stripped, strict_outer=True)
                    else:
                        label_cls = "neutral"
                    if label_cls == "anti":
                        in_anti_fence_section = True
                    elif label_cls == "pos":
                        in_anti_fence_section = False

        for line in sample_logs:
            ok, errs = validate_log_entry(line)
            self.assertTrue(ok, f"Documented log.md sample invalid: {errs}")

        for good in (
            "## [2026-11-28] ingest | AI Governance Passage",
            "## [2026-11-28] query | Meritocracy Aporia",
            "## [2026-11-28] lint | Anti-Premodern Audit",
        ):
            self.assertTrue(validate_log_entry(good)[0])

        for bad in (
            "## 2026-11-28 ingest | Missing Brackets",
            "## [2026-11-28] score | Invalid Op",
            "## [2026-11-28] ingest | ",
            "### [2026-11-28] ingest | Wrong Heading Level",
        ):
            self.assertFalse(validate_log_entry(bad)[0], f"Malformed log entry must fail: {bad!r}")

    def test_f15_boundary_frontmatter_rejects_verdict_and_bad_enums(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        fm_tmpl = extract_wiki_frontmatter_template(text)
        self.assertIsNotNone(fm_tmpl)
        self.assertTrue(validate_wiki_frontmatter(fm_tmpl, allow_placeholders=True)[0])

        base = (
            "title: \"Case\"\nslug: \"case-1\"\ntype: reframing\nepistemic_status: provisional\n"
            "domain: \"AI\"\nlenses:\n  - L1-semiotic\nsources: []\n"
            "created: 2026-11-28\nupdated: 2026-11-28\ntags:\n  - dialectica\n"
        )
        self.assertTrue(validate_wiki_frontmatter(base)[0])
        for bad_fm in (
            base.replace("type: reframing", "type: verdict"),
            base.replace("epistemic_status: provisional", "epistemic_status: winner"),
            base + "score: 90\n",
            base + 'winner: "Monk A"\n',
        ):
            self.assertFalse(validate_wiki_frontmatter(bad_fm)[0], f"Verdict/bad enum must fail:\n{bad_fm}")

    def test_f15_boundary_immutable_raw_validator_catches_omission(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        self.assertTrue(validate_wiki_schema_doc(text)[0])
        mutated = re.sub(r"不可变|只读|immutable|read-?only|永不修改", "REMOVED", text, flags=re.I)
        self.assertFalse(validate_wiki_schema_doc(mutated)[0])

    def test_f15_boundary_zero_todo_and_valid_local_links(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        self.assertEqual(NON_FENCED_TODO_RE.findall(strip_fenced_blocks(text)), [])
        ok_links, errs = validate_local_markdown_links(
            text, self.paths.wiki_schema_md, self.paths.skill_root
        )
        self.assertTrue(ok_links, f"Broken local links in wiki-schema.md: {errs}")

    # ------------------------------------------------------------------
    # F16 Boundaries (9 tests)
    # ------------------------------------------------------------------

    def test_f16_boundary_group_after_child_z_index_rejected(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])
        c = _base_canvas()
        # Move group node to end (after its children) -> FAIL
        c["nodes"] = [c["nodes"][1], c["nodes"][2], c["nodes"][0]]
        ok, errs, _ = validate_json_canvas_1_0(json.dumps(c, ensure_ascii=False))
        self.assertFalse(ok)
        self.assertTrue(any("z-index" in e.lower() for e in errs))

    def test_f16_boundary_float_bool_and_nonpositive_geometry_rejected(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])
        # Negative integer x/y is valid in JSON Canvas 1.0
        neg_ok = _base_canvas()
        neg_ok["nodes"][0]["x"] = -600
        neg_ok["nodes"][0]["y"] = -300
        neg_ok["nodes"][1]["x"] = -560
        neg_ok["nodes"][1]["y"] = -240
        neg_ok["nodes"][2]["x"] = -100
        neg_ok["nodes"][2]["y"] = -240
        self.assertTrue(validate_json_canvas_1_0(json.dumps(neg_ok, ensure_ascii=False))[0])

        for field, bad_val in (("x", 120.5), ("width", True), ("width", 0), ("height", -10)):
            bad = _base_canvas()
            bad["nodes"][1][field] = bad_val
            self.assertFalse(
                validate_json_canvas_1_0(json.dumps(bad, ensure_ascii=False))[0],
                f"Invalid geometry {field}={bad_val!r} must fail",
            )

    def test_f16_boundary_integer_color_and_bad_hex_rejected(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])
        for bad_c in (1, "7", "#B54", "red"):
            bad = _base_canvas()
            bad["nodes"][1]["color"] = bad_c
            self.assertFalse(
                validate_json_canvas_1_0(json.dumps(bad, ensure_ascii=False))[0],
                f"Invalid canvas color {bad_c!r} must fail",
            )
        good_hex = _base_canvas()
        good_hex["nodes"][1]["color"] = "#8C4A27"
        self.assertTrue(validate_json_canvas_1_0(json.dumps(good_hex, ensure_ascii=False))[0])

    def test_f16_boundary_hex_id_format_and_cross_union_collision_rejected(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])
        for bad_id in ("node-1", "0123456789ABCDEF", "0123456789abcde"):
            bad = _base_canvas()
            bad["nodes"][1]["id"] = bad_id
            bad["edges"][0]["fromNode"] = bad_id
            self.assertFalse(validate_json_canvas_1_0(json.dumps(bad, ensure_ascii=False))[0])

        # Node-node duplicate ID
        dup_n = _base_canvas()
        dup_n["nodes"][2]["id"] = dup_n["nodes"][1]["id"]
        self.assertFalse(validate_json_canvas_1_0(json.dumps(dup_n, ensure_ascii=False))[0])

        # Node-edge union collision
        dup_e = _base_canvas()
        dup_e["edges"][0]["id"] = dup_e["nodes"][1]["id"]
        self.assertFalse(validate_json_canvas_1_0(json.dumps(dup_e, ensure_ascii=False))[0])

    def test_f16_boundary_literal_double_escaped_newline_rejected(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])
        bad = _base_canvas()
        bad["nodes"][1]["text"] = "这是一段字面双反斜杠换行\\n错误示例，包含足够中文字符以触发检测。"
        ok, errs, _ = validate_json_canvas_1_0(json.dumps(bad, ensure_ascii=False))
        self.assertFalse(ok)
        self.assertTrue(any("\\n" in e for e in errs))

    def test_f16_boundary_file_subpath_requires_leading_hash(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])
        good = _base_canvas()
        good["nodes"][2] = {
            "id": "0000000000000003",
            "type": "file",
            "x": 500,
            "y": 60,
            "width": 420,
            "height": 200,
            "file": "wiki/concepts/signifier.md",
            "subpath": "#Heading",
        }
        self.assertTrue(validate_json_canvas_1_0(json.dumps(good, ensure_ascii=False))[0])

        bad = json.loads(json.dumps(good))
        bad["nodes"][2]["subpath"] = "Heading"
        self.assertFalse(validate_json_canvas_1_0(json.dumps(bad, ensure_ascii=False))[0])

    def test_f16_boundary_cjk_width_419_vs_420_and_overlap_39px_vs_40px(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])

        # CJK card width 419 -> FAIL; 420 -> PASS
        c419 = _base_canvas()
        c419["nodes"][1]["width"] = 419
        self.assertFalse(validate_json_canvas_1_0(json.dumps(c419, ensure_ascii=False))[0])

        c420 = _base_canvas()
        c420["nodes"][1]["width"] = 420
        c420["nodes"][2]["x"] = 500  # 40 + 420 = 460 -> gap 40px
        self.assertTrue(validate_json_canvas_1_0(json.dumps(c420, ensure_ascii=False))[0])

        # Gap 39px -> FAIL; overlapping -> FAIL
        c39 = _base_canvas()
        c39["nodes"][2]["x"] = 499  # 499 - 460 = 39px < 40px
        self.assertFalse(validate_json_canvas_1_0(json.dumps(c39, ensure_ascii=False))[0])

        cov = _base_canvas()
        cov["nodes"][2]["x"] = 200  # overlaps node 1 (40..460)
        self.assertFalse(validate_json_canvas_1_0(json.dumps(cov, ensure_ascii=False))[0])

    def test_f16_boundary_dangling_edge_and_invalid_side_end_rejected(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])

        dangling = _base_canvas()
        dangling["edges"][0]["toNode"] = "deadbeef00000000"
        self.assertFalse(validate_json_canvas_1_0(json.dumps(dangling, ensure_ascii=False))[0])

        bad_side = _base_canvas()
        bad_side["edges"][0]["fromSide"] = "center"
        self.assertFalse(validate_json_canvas_1_0(json.dumps(bad_side, ensure_ascii=False))[0])

        bad_end = _base_canvas()
        bad_end["edges"][0]["toEnd"] = "diamond"
        self.assertFalse(validate_json_canvas_1_0(json.dumps(bad_end, ensure_ascii=False))[0])

    def test_f16_boundary_null_values_non_spec_keys_and_bad_bg_style_rejected(self) -> None:
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])

        c_null = _base_canvas()
        c_null["nodes"][0]["label"] = None
        self.assertFalse(validate_json_canvas_1_0(json.dumps(c_null, ensure_ascii=False))[0])

        c_extra = _base_canvas()
        c_extra["nodes"][1]["parentId"] = "0000000000000001"
        self.assertFalse(validate_json_canvas_1_0(json.dumps(c_extra, ensure_ascii=False))[0])

        c_lens = _base_canvas()
        c_lens["nodes"][1]["lens"] = 1
        self.assertFalse(validate_json_canvas_1_0(json.dumps(c_lens, ensure_ascii=False))[0])

        c_bg = _base_canvas()
        c_bg["nodes"][0]["backgroundStyle"] = "stretch"
        self.assertFalse(validate_json_canvas_1_0(json.dumps(c_bg, ensure_ascii=False))[0])


if __name__ == "__main__":
    unittest.main()
