"""Tier 3 Pairwise Combination Tests — Cross-Milestone Skill & Protocol Contracts (14 tests).

Covers M1 <-> M2 <-> M3 <-> M4 <-> M5 seams across F01-F18 & F25.
"""

from __future__ import annotations

import re
import unittest

from helpers.canvas_validator import validate_json_canvas_1_0
from helpers.html_static import parse_embedded_dialectica_data, parse_html_artifact
from helpers.markdown_validator import (
    scan_affirmative_scoreboard,
    scan_artifact_scoreboard,
    validate_local_markdown_links,
    validate_main_agent_invariant,
    validate_skill_links,
    validate_sourcing_gates,
    validate_sourcing_retrieval,
    validate_wiki_schema_doc,
)
from helpers.paths import (
    FOUR_EPISTEMIC_TAGS,
    INSTRUMENT_SPECS,
    REQUIRED_NINE_LINKS,
    UNIFIED_LENS_TAGS,
    TargetPaths,
    read_bytes_strict,
    read_utf8_no_bom,
    validate_physical_mirror,
)
from helpers.yaml_validator import (
    CJK_RE,
    EN_WORD_RE,
    extract_wiki_frontmatter_template,
    validate_instrument_card,
    validate_openai_yaml,
    validate_skill_md,
    validate_wiki_frontmatter,
)


class TestTier3SkillContracts(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def test_p01_skill_nine_one_hop_links_resolve_to_valid_files(self) -> None:
        _, skill_txt = read_utf8_no_bom(self.paths.skill_md)
        ok, errs = validate_skill_links(skill_txt, self.paths.skill_root)
        self.assertTrue(ok, f"SKILL.md link contract failed: {errs}")
        for rel in REQUIRED_NINE_LINKS:
            p = self.paths.skill_root / rel
            raw, text = read_utf8_no_bom(p)
            self.assertGreater(len(raw), 50, f"Linked resource {rel} appears empty/stubbed")
            self.assertTrue(text.strip())

    def test_p02_caddie_routing_aligns_with_instrument_load_conditions(self) -> None:
        _, skill_txt = read_utf8_no_bom(self.paths.skill_md)
        for idx, spec in enumerate(INSTRUMENT_SPECS, start=1):
            self.assertIn(spec.filename, skill_txt)
            raw = read_bytes_strict(self.paths.instrument_path(idx))
            ok, errs, parsed = validate_instrument_card(raw, spec)
            self.assertTrue(ok, f"{spec.filename} invalid: {errs}")
            self.assertTrue(str(parsed["meta"].get("load_condition", "")).strip())
            self.assertTrue(parsed["sections"][1].strip())

    def test_p03_openai_yaml_identity_and_brand_align_with_skill_and_l1(self) -> None:
        ok_s, errs_s, s_parsed = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_s, f"SKILL.md invalid: {errs_s}")
        ok_o, errs_o, o_parsed = validate_openai_yaml(read_bytes_strict(self.paths.openai_yaml))
        self.assertTrue(ok_o, f"openai.yaml invalid: {errs_o}")
        ok_i1, errs_i1, i1_parsed = validate_instrument_card(
            read_bytes_strict(self.paths.instrument_path(1)), INSTRUMENT_SPECS[0]
        )
        self.assertTrue(ok_i1, f"I01 invalid: {errs_i1}")

        sname = s_parsed["frontmatter"]["name"]
        iface = o_parsed["interface"]
        self.assertEqual(iface["display_name"].lower(), sname)
        self.assertIn(f"${sname}", iface["default_prompt"])
        self.assertTrue(CJK_RE.search(iface["short_description"]) and EN_WORD_RE.search(iface["short_description"]))
        self.assertEqual(
            iface["brand_color"].upper(),
            str(i1_parsed["meta"]["lens_color_hex"]).upper(),
            "openai.yaml brand_color must match I01 lens_color_hex (#B5432A)",
        )

    def test_p04_instrument_colors_unified_across_cards_wiki_and_canvas(self) -> None:
        _, wiki_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        ok_cv, errs_cv, cv_parsed = validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))
        self.assertTrue(ok_cv, f"sample-dialectica.canvas invalid: {errs_cv}")

        for idx, spec in enumerate(INSTRUMENT_SPECS, start=1):
            ok_c, errs_c, parsed = validate_instrument_card(read_bytes_strict(self.paths.instrument_path(idx)), spec)
            self.assertTrue(ok_c, f"{spec.filename} invalid: {errs_c}")
            self.assertEqual(parsed["meta"]["canvas_color"], spec.canvas_color)

        for preset_digit in ("3", "2", "1", "6", "4", "5"):
            self.assertRegex(
                wiki_txt,
                rf'["\']{preset_digit}["\']',
                f"wiki-schema.md missing JSON Canvas preset color string '{preset_digit}'",
            )

        for monk_hex in ("#8C4A27", "#2C4D75"):
            self.assertIn(monk_hex, wiki_txt.upper())

        canvas_colors = {str(n["color"]).upper() for n in cv_parsed["nodes"] if "color" in n}
        allowed_palette = {"1", "2", "3", "4", "5", "6", "#8C4A27", "#2C4D75"}
        self.assertTrue(
            canvas_colors.issubset(allowed_palette),
            f"sample-dialectica.canvas uses unexpected colors outside unified map: {canvas_colors - allowed_palette}",
        )

    def test_p05_instrument_lens_ids_match_wiki_frontmatter_lenses_enum(self) -> None:
        _, wiki_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        fm_tmpl = extract_wiki_frontmatter_template(wiki_txt)
        self.assertIsNotNone(fm_tmpl)
        ok_fm, errs_fm, fm = validate_wiki_frontmatter(fm_tmpl, allow_placeholders=True)
        self.assertTrue(ok_fm, f"wiki-schema frontmatter invalid: {errs_fm}")
        self.assertEqual(tuple(fm["lenses"]), UNIFIED_LENS_TAGS)

        for idx in range(1, 6):
            spec = INSTRUMENT_SPECS[idx - 1]
            ok_c, errs_c, parsed = validate_instrument_card(read_bytes_strict(self.paths.instrument_path(idx)), spec)
            self.assertTrue(ok_c, f"{spec.filename} invalid: {errs_c}")
            self.assertEqual(str(parsed["meta"]["lens_id"]), str(idx))
            self.assertIn(UNIFIED_LENS_TAGS[idx - 1], parsed["sections"][7])

    def test_p06_all_instruments_section6_integrate_with_sourcing_protocol(self) -> None:
        _, src_txt = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        self.assertTrue(validate_sourcing_gates(src_txt)[0])
        for idx, spec in enumerate(INSTRUMENT_SPECS, start=1):
            p = self.paths.instrument_path(idx)
            raw = read_bytes_strict(p)
            ok, errs, parsed = validate_instrument_card(raw, spec)
            self.assertTrue(ok, f"{spec.filename} invalid: {errs}")
            sec6 = parsed["sections"][6]
            self.assertRegex(sec6, r"(?:references/|\.\./)sourcing-protocol\.md")
            ok_links, l_errs = validate_local_markdown_links(raw.decode("utf-8"), p, self.paths.skill_root)
            self.assertTrue(ok_links, f"{spec.filename} broken links: {l_errs}")

    def test_p07_anti_scoreboard_invariant_across_kernel_cards_wiki_and_canvas(self) -> None:
        _, skill_txt = read_utf8_no_bom(self.paths.skill_md)
        self.assertEqual(scan_affirmative_scoreboard(skill_txt), [])

        _, sparring_txt = read_utf8_no_bom(self.paths.sparring_protocol_md)
        self.assertEqual(scan_affirmative_scoreboard(sparring_txt), [], "sparring-protocol.md leaked scoreboard")

        for idx in range(1, 7):
            _, card_txt = read_utf8_no_bom(self.paths.instrument_path(idx))
            self.assertEqual(scan_affirmative_scoreboard(card_txt), [], f"Instrument {idx} leaked scoreboard")

        _, wiki_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        fm_tmpl = extract_wiki_frontmatter_template(wiki_txt)
        self.assertIsNotNone(fm_tmpl)
        self.assertTrue(validate_wiki_frontmatter(fm_tmpl, allow_placeholders=True)[0])

        ok_cv, errs_cv, cv = validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))
        self.assertTrue(ok_cv, f"Canvas invalid: {errs_cv}")
        canvas_texts = "\n".join(str(n.get("text", "")) + "\n" + str(n.get("label", "")) for n in cv["nodes"])
        self.assertEqual(scan_artifact_scoreboard(canvas_texts), [])

    def test_p08_codex_main_agent_reads_first_consistent_skill_and_i06(self) -> None:
        _, skill_txt = read_utf8_no_bom(self.paths.skill_md)
        _, i06_txt = read_utf8_no_bom(self.paths.instrument_path(6))
        self.assertTrue(validate_main_agent_invariant(skill_txt)[0])
        self.assertTrue(validate_main_agent_invariant(i06_txt)[0])
        # Ensure I06 never instructs subagents to read 06-electric-monks.md themselves
        for ln in i06_txt.splitlines():
            if re.search(r"禁止|严禁|不得|不要|NEVER|do\s+not", ln, re.I):
                continue
            self.assertNotRegex(
                ln,
                r"(?i)(?:subagent|子代理).*?(?:读取|read).*?06-electric-monks\.md",
            )

    def test_p09_graceful_degradation_coherent_across_all_docs(self) -> None:
        doc_paths = [
            self.paths.skill_md,
            self.paths.readme_md,
            self.paths.instrument_path(6),
            self.paths.sparring_protocol_md,
            self.paths.sourcing_protocol_md,
            self.paths.wiki_schema_md,
        ]
        for p in doc_paths:
            _, txt = read_utf8_no_bom(p)
            self.assertRegex(
                txt,
                r"(?i)降级|degrad|fallback|离线|offline|无.*Obsidian|无工具",
                f"{p.name} missing graceful degradation specification",
            )

    def test_p10_sample_canvas_file_nodes_and_colors_conform_to_wiki_schema(self) -> None:
        ok_cv, errs_cv, cv = validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))
        self.assertTrue(ok_cv, f"Canvas invalid: {errs_cv}")
        valid_prefixes = (
            "wiki/sources/",
            "wiki/concepts/",
            "wiki/mediations/",
            "wiki/aporias/",
            "wiki/reframings/",
            "wiki/canvases/",
            "wiki/index.md",
            "wiki/log.md",
            "raw/",
        )
        for n in cv["nodes"]:
            if n["type"] == "file":
                fpath = n["file"]
                self.assertTrue(
                    fpath.startswith(valid_prefixes),
                    f"Canvas file node points outside Karpathy vault schema: {fpath!r}",
                )
                if "subpath" in n:
                    self.assertTrue(n["subpath"].startswith("#"))

    def test_p11_epistemic_tags_consistent_between_sourcing_and_demo_html(self) -> None:
        _, src_txt = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        for tag in FOUR_EPISTEMIC_TAGS:
            self.assertIn(tag, src_txt)
        art = parse_html_artifact(self.paths.demo_html)
        cases = parse_embedded_dialectica_data(art)["cases"]
        allowed = set(FOUR_EPISTEMIC_TAGS)
        total_sources = 0
        for c in cases:
            for a in c.get("annotations", []):
                for s in a.get("sources", []):
                    total_sources += 1
                    self.assertIn(s.get("status"), allowed)
        self.assertGreaterEqual(total_sources, 15)

    def test_p12_instrument_section7_keys_match_html_v1_payload_schema(self) -> None:
        art_demo = parse_html_artifact(self.paths.demo_html)
        demo_data = parse_embedded_dialectica_data(art_demo)
        art_tmpl = parse_html_artifact(self.paths.template_html)
        tmpl_data = parse_embedded_dialectica_data(art_tmpl)
        self.assertEqual(demo_data["schemaVersion"], "dialectica-lens/v1")
        self.assertEqual(tmpl_data["schemaVersion"], "dialectica-lens/v1")
        case0 = demo_data["cases"][0]

        for idx, key_check in (
            (1, "annotations"),
            (2, "tensionMap"),
            (3, "tensionMap"),
            (4, "annotations"),
            (5, "reframePrompts"),
            (6, "electricMonks"),
        ):
            self.assertIn(key_check, case0)
            spec = INSTRUMENT_SPECS[idx - 1]
            ok, errs, parsed = validate_instrument_card(read_bytes_strict(self.paths.instrument_path(idx)), spec)
            self.assertTrue(ok, f"{spec.filename} invalid: {errs}")
            self.assertTrue(parsed["sections"][7].strip())

    def test_p13_physical_mirror_independently_passes_full_m1_m2_m3_suite(self) -> None:
        ok_m, errs_m, _ = validate_physical_mirror(
            self.paths.skill_root,
            self.paths.mirror_root,
            check_ancestors_under=self.paths.root,
        )
        self.assertTrue(ok_m, f"Physical mirror parity failed: {errs_m}")

        mir = self.paths.mirror_root
        self.assertTrue(validate_skill_md(read_bytes_strict(mir / "SKILL.md"), "dialectica")[0])
        self.assertTrue(validate_openai_yaml(read_bytes_strict(mir / "agents" / "openai.yaml"))[0])
        for spec in INSTRUMENT_SPECS:
            self.assertTrue(
                validate_instrument_card(
                    read_bytes_strict(mir / "references" / "instruments" / spec.filename), spec
                )[0]
            )
        _, m_src = read_utf8_no_bom(mir / "references" / "sourcing-protocol.md")
        self.assertTrue(validate_sourcing_gates(m_src)[0])
        self.assertTrue(validate_sourcing_retrieval(m_src)[0])
        _, m_wiki = read_utf8_no_bom(mir / "references" / "wiki-schema.md")
        self.assertTrue(validate_wiki_schema_doc(m_wiki)[0])
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(mir / "demo" / "sample-dialectica.canvas"))[0])

    def test_p14_readme_paths_match_canonical_and_mirror_deliverables(self) -> None:
        _, readme_txt = read_utf8_no_bom(self.paths.readme_md)
        ok_links, errs = validate_local_markdown_links(readme_txt, self.paths.readme_md, self.paths.skill_root)
        self.assertTrue(ok_links, f"README broken links in canonical: {errs}")
        ok_m_links, m_errs = validate_local_markdown_links(
            readme_txt, self.paths.mirror_root / "README.md", self.paths.mirror_root
        )
        self.assertTrue(ok_m_links, f"README broken links in mirror: {m_errs}")
        for rel in ("SKILL.md", "agents/openai.yaml", "demo/dialectical-lens-demo.html", "templates/dialectical-lens.html"):
            self.assertTrue((self.paths.skill_root / rel).is_file())
            self.assertTrue((self.paths.mirror_root / rel).is_file())


if __name__ == "__main__":
    unittest.main()
