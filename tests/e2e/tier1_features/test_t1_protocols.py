"""Tier 1 Feature Coverage Tests — M3 Sourcing, Karpathy Wiki & Canvas (F13-F16).

23 tests total: F13 (5), F14 (6), F15 (6), F16 (6).
"""

from __future__ import annotations

import re
import unittest

from helpers.canvas_validator import CJK_CHAR_RE, HEX16_RE, validate_json_canvas_1_0
from helpers.markdown_validator import (
    LOG_ENTRY_RE,
    scan_affirmative_compromise,
    scan_affirmative_scoreboard,
    validate_local_markdown_links,
    validate_obsidian_markdown,
    validate_sourcing_gates,
    validate_sourcing_retrieval,
    validate_wiki_schema_doc,
)
from helpers.paths import FOUR_EPISTEMIC_TAGS, TargetPaths, read_bytes_strict, read_utf8_no_bom
from helpers.yaml_validator import (
    extract_wiki_frontmatter_template,
    validate_wiki_frontmatter,
)


class TestTier1Protocols(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    # ------------------------------------------------------------------
    # F13: Open Resource Universe & 3 Admission Gates (5 tests)
    # ------------------------------------------------------------------

    def test_f13_unbounded_open_resource_compass(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)开放|无上限|无限|unbounded|非穷尽|non-exhaustive")
        clusters = [
            r"辩证法|黑格尔|阿多诺|dialectic|Hegel|Adorno",
            r"符号学|语言哲学|解构|semiotic|Derrida|Austin|Barthes",
            r"拉康|精神分析|话语|Lacan|psychoanal",
            r"系统论|谱系|技术哲学|Luhmann|Foucault|Simondon|Stiegler|Latour",
            r"认知科学|控制论|政治经济|前沿论文|cognitive|cybernetic|Bateson|Ashby|arXiv",
        ]
        matched = sum(1 for pat in clusters if re.search(pat, text, re.I))
        self.assertGreaterEqual(matched, 5, f"Expected >= 5 distinct disciplinary clusters, found {matched}")

    def test_f13_gate1_non_premodern_and_historical_text_rule(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)非前现代门禁|Non-?Premodern\s+Gate|门禁\s*1|Gate\s*1")
        self.assertRegex(text, r"(?i)历史文本|前现代文本|谱系|对照|症状|genealog|contrastiv|symptomatic")

    def test_f13_gate2_structural_leverage_and_deletion_test(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)结构杠杆门禁|Structural\s+Leverage\s+Gate|门禁\s*2|Gate\s*2")
        self.assertRegex(text, r"(?i)删除测试|Deletion\s+Test")

    def test_f13_gate3_assimilation_first_and_empirical_fidelity(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)化用优先|Assimilation-?First")
        self.assertRegex(text, r"(?i)实证保真|Empirical\s+Fidelity|编造|伪造|fabricat")

    def test_f13_worked_pass_and_fail_examples_all_three_gates(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        ok, errs = validate_sourcing_gates(text)
        self.assertTrue(ok, f"Sourcing Gates validation failed: {errs}")

    # ------------------------------------------------------------------
    # F14: Live Academic Retrieval, 4-Tier Citation Hygiene & Offline (6 tests)
    # ------------------------------------------------------------------

    def test_f14_four_tier_academic_retrieval_ladder(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        ok, errs = validate_sourcing_retrieval(text)
        self.assertTrue(ok, f"Sourcing retrieval validation failed: {errs}")

    def test_f14_arxiv_polite_rate_limit_documented(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)arXiv")
        self.assertRegex(text, r"(?i)3\s*(?:秒|s\b|sec)")

    def test_f14_philpapers_403_and_philarchive_preprint_caveats(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)403|Cloudflare")
        self.assertRegex(
            text,
            r"(?i)非同行评审|未经同行评审|未.*同行评审|not\s+peer.?reviewed|unrefereed|预印本|preprint",
        )

    def test_f14_four_epistemic_attribution_tags_exact(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        for tag in FOUR_EPISTEMIC_TAGS:
            self.assertIn(tag, text, f"Missing exact epistemic tag {tag!r}")

    def test_f14_antigravity_codex_offline_degradation_matrix(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)Antigravity")
        self.assertRegex(text, r"(?i)Codex")
        self.assertRegex(text, r"(?i)离线|气隙|无网|offline|air-?gapped|sandbox|沙箱")

    def test_f14_offline_mode_forbids_fabrication_without_blocking(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertRegex(text, r"(?i)禁止编造|严禁编造|不编造|never\s+fabricat|do\s+not\s+fabricat|零伪造|不得编造")
        self.assertIn("MEMORY-CONCEPTUAL", text)
        self.assertIn("WORKING-ANALOGY", text)

    # ------------------------------------------------------------------
    # F15: Karpathy LLM Wiki Schema (Non-Premodern Adaptation) (6 tests)
    # ------------------------------------------------------------------

    def test_f15_karpathy_three_layers_and_immutable_raw(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        ok, errs = validate_wiki_schema_doc(text)
        self.assertTrue(ok, f"wiki-schema.md structure validation failed: {errs}")

    def test_f15_two_nav_files_index_and_grepable_log(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        self.assertIn("index.md", text)
        self.assertIn("log.md", text)
        has_grepable = bool(
            re.search(r"## \[YYYY-MM-DD\]", text)
            or any(LOG_ENTRY_RE.fullmatch(ln.strip()) for ln in text.splitlines())
        )
        self.assertTrue(has_grepable, "wiki-schema.md must document grepable log.md entry format")

    def test_f15_three_operations_ingest_query_fileback_lint(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        self.assertRegex(text, r"(?i)\bIngest\b|摄入")
        self.assertRegex(text, r"(?i)\bQuery\b|查询")
        self.assertRegex(text, r"(?i)file-?back|回写|归档")
        self.assertRegex(text, r"(?i)\bLint\b|巡检|体检")
        self.assertRegex(text, r"(?i)反前现代.*(?:巡检|检查|Lint)|anti-?premodern.*lint|打分|本质化")

    def test_f15_unified_non_verdict_yaml_frontmatter_schema(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        fm_block = extract_wiki_frontmatter_template(text)
        self.assertIsNotNone(fm_block, "wiki-schema.md missing fenced YAML frontmatter template")
        ok, errs, parsed = validate_wiki_frontmatter(fm_block, allow_placeholders=True)
        self.assertTrue(ok, f"wiki-schema.md frontmatter template invalid: {errs}")
        for enum_val in ("situated", "contested", "provisional", "reframed"):
            self.assertIn(enum_val, text, f"Missing non-verdict epistemic_status enum {enum_val!r}")

    def test_f15_contradictions_elevated_to_aporias(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        self.assertIn("aporias/", text)
        self.assertRegex(text, r"(?i)矛盾|悖论|aporia|冲突|不可通约")

    def test_f15_obsidian_markdown_hygiene_rules(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        self.assertRegex(text, r"\[\[.+\\\|.+\]\]")
        self.assertRegex(text, r"(?i)文件名|filename|basename|alias|别名")
        self.assertRegex(text, r"(?i)纯数字|numeric|all-?digit|#\d+")

    # ------------------------------------------------------------------
    # F16: Obsidian JSON Canvas 1.0 Spec, Exemplar & Fallback (6 tests)
    # ------------------------------------------------------------------

    def test_f16_wiki_schema_documents_json_canvas_1_0_contract(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        self.assertRegex(text, r"(?i)JSON\s+Canvas\s+1\.0")
        for token in ("nodes", "edges", "group", "subpath", "#8C4A27", "#2C4D75", "420"):
            self.assertIn(token, text, f"wiki-schema.md missing JSON Canvas 1.0 token {token!r}")
        self.assertRegex(text, r"(?i)z-?index|分组在前|group.*在前|groups?.first")

    def test_f16_wiki_schema_documents_no_obsidian_fallback(self) -> None:
        _, text = read_utf8_no_bom(self.paths.wiki_schema_md)
        self.assertRegex(text, r"(?i)Mermaid")
        self.assertIn("dialectical-lens.html", text)

    def test_f16_sample_canvas_passes_strict_spec_1_0_validator(self) -> None:
        raw = read_bytes_strict(self.paths.sample_canvas)
        ok, errs, _ = validate_json_canvas_1_0(raw, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok, f"sample-dialectica.canvas failed JSON Canvas 1.0 validation: {errs}")

    def test_f16_sample_canvas_semantic_dialectica_coverage(self) -> None:
        raw = read_bytes_strict(self.paths.sample_canvas)
        ok, errs, parsed = validate_json_canvas_1_0(raw)
        self.assertTrue(ok, f"Canvas invalid: {errs}")
        groups = [n for n in parsed["nodes"] if n["type"] == "group"]
        non_groups = [n for n in parsed["nodes"] if n["type"] != "group"]
        self.assertGreaterEqual(len(groups), 1, "sample-dialectica.canvas needs >= 1 group node")
        self.assertGreaterEqual(len(non_groups), 5, "sample-dialectica.canvas needs >= 5 non-group nodes")
        self.assertGreaterEqual(len(parsed["edges"]), 4, "sample-dialectica.canvas needs >= 4 edges")
        all_text = "\n".join(str(n.get("text", "")) + str(n.get("label", "")) for n in parsed["nodes"])
        self.assertGreaterEqual(
            len(CJK_CHAR_RE.findall(all_text)),
            30,
            "sample-dialectica.canvas should contain substantive Chinese dialectical content",
        )

    def test_f16_sample_canvas_z_index_cjk_width_and_spacing(self) -> None:
        raw = read_bytes_strict(self.paths.sample_canvas)
        ok, errs, parsed = validate_json_canvas_1_0(raw, require_cjk_width=True, min_margin_px=40)
        self.assertTrue(ok, f"Geometry/z-index/CJK width failed: {errs}")
        cjk_cards = [
            n
            for n in parsed["nodes"]
            if n["type"] == "text" and len(CJK_CHAR_RE.findall(n.get("text", ""))) >= 15
        ]
        self.assertGreaterEqual(len(cjk_cards), 1, "Expected >= 1 substantive CJK text card")
        for c in cjk_cards:
            self.assertGreaterEqual(c["width"], 420)

    def test_f16_sample_canvas_zero_dangling_edges_and_strict_keys(self) -> None:
        raw = read_bytes_strict(self.paths.sample_canvas)
        ok, errs, parsed = validate_json_canvas_1_0(raw)
        self.assertTrue(ok, f"Canvas referential integrity failed: {errs}")
        node_ids = {n["id"] for n in parsed["nodes"]}
        for n in parsed["nodes"]:
            self.assertRegex(n["id"], HEX16_RE)
        for e in parsed["edges"]:
            self.assertRegex(e["id"], HEX16_RE)
            self.assertIn(e["fromNode"], node_ids)
            self.assertIn(e["toNode"], node_ids)

    # ------------------------------------------------------------------
    # Sparring Protocol: Adversarial Arena & Direct-Blade Theory Weaving (4 tests)
    # ------------------------------------------------------------------

    def test_sparring_modes_topic_taxonomy_and_anti_fluff_red_lines(self) -> None:
        raw, text = read_utf8_no_bom(self.paths.sparring_protocol_md)
        self.assertGreater(len(raw), 500)
        for token in ("Factual", "Value", "Policy", "Conceptual", "R1", "R2", "R3", "R4", "闪电辩论"):
            self.assertIn(token, text, f"sparring-protocol.md missing mode/taxonomy token {token!r}")
        self.assertRegex(text, r"苏格拉底")
        self.assertRegex(text, r"不做.*确认|廉价确认")
        self.assertRegex(text, r"模糊语言|模糊.*评价")
        self.assertRegex(text, r"泛泛而谈")

    def test_sparring_six_axis_opponent_controls_and_live_commands(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sparring_protocol_md)
        for axis in ("攻击压力", "破绽暴露", "策略多样性", "Steelman", "维度聚焦"):
            self.assertIn(axis, text, f"sparring-protocol.md missing opponent control axis {axis!r}")
        for cmd in ("/pause", "/hint", "/switch", "/adjust", "/meta", "/monks"):
            self.assertIn(cmd, text, f"sparring-protocol.md missing live command {cmd!r}")

    def test_sparring_direct_blade_theory_tactics_and_fallacy_alerts(self) -> None:
        _, text = read_utf8_no_bom(self.paths.sparring_protocol_md)
        self.assertRegex(text, r"直接亮剑|Direct-Blade")
        self.assertRegex(text, r"删除测试|Deletion\s+Test")
        for tactic in (
            "Reductio ad absurdum",
            "Counter-example",
            "Distinction",
            "Burden shift",
            "Framework challenge",
            "Concede-and-pivot",
        ):
            self.assertIn(tactic, text, f"sparring-protocol.md missing rebuttal tactic {tactic!r}")
        self.assertIn("⚠️", text)
        self.assertRegex(text, r"修复切口|修复")

    def test_sparring_non_numeric_6dim_diagnostics_micro_drills_and_hygiene(self) -> None:
        raw, text = read_utf8_no_bom(self.paths.sparring_protocol_md)
        self.assertEqual(scan_affirmative_scoreboard(text), [], "sparring-protocol.md must pass anti-scoreboard scan")
        self.assertEqual(scan_affirmative_compromise(text), [], "sparring-protocol.md must pass anti-compromise scan")
        ok_obs, obs_errs, _ = validate_obsidian_markdown(raw, allow_negated_examples=True)
        self.assertTrue(ok_obs, f"sparring-protocol.md Obsidian hygiene failed: {obs_errs}")
        ok_links, link_errs = validate_local_markdown_links(
            text, self.paths.sparring_protocol_md, self.paths.skill_root
        )
        self.assertTrue(ok_links, f"sparring-protocol.md broken local links: {link_errs}")
        for state in ("断裂", "承压", "未封堵", "稳固", "转化反攻"):
            self.assertIn(state, text, f"sparring-protocol.md missing non-numeric diagnostic state {state!r}")
        self.assertRegex(text, r"Chain-of-Thought|CoT")
        self.assertRegex(text, r"5\s*分钟.*微练习|微型.*练习")
        self.assertIn("MEMORY-CONCEPTUAL", text)


if __name__ == "__main__":
    unittest.main()
