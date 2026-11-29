"""Tier 4 Platform Scenarios — S01 (Antigravity), S02 (Codex), and S14 (Full Batched Audit)."""

from __future__ import annotations

import os
import re
import unittest

from helpers.canvas_validator import validate_json_canvas_1_0
from helpers.html_static import (
    check_inline_js_node,
    check_template_demo_engine_parity,
    check_zero_cdn_static,
    parse_html_artifact,
)
from helpers.markdown_validator import (
    validate_caddie_routing,
    validate_coaching_continuity,
    validate_electric_monks_protocol,
    validate_main_agent_invariant,
    validate_obsidian_markdown,
    validate_red_lines,
    validate_skill_links,
    validate_sourcing_gates,
    validate_sourcing_retrieval,
    validate_wiki_schema_doc,
)
from helpers.paths import (
    INSTRUMENT_SPEC_BY_NUM,
    INSTRUMENT_SPECS,
    REQUIRED_NINE_LINKS,
    TargetPaths,
    collect_tree_inventory,
    read_bytes_strict,
    read_utf8_no_bom,
    validate_physical_mirror,
)
from helpers.yaml_validator import (
    CJK_RE,
    EN_WORD_RE,
    extract_wiki_frontmatter_template,
    pyyaml_crosscheck,
    validate_instrument_card,
    validate_openai_yaml,
    validate_skill_md,
)


class TestTier4PlatformScenarios(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def test_s01_antigravity_cold_start_discovery_and_progressive_workflow(self) -> None:
        """S01: Antigravity workspace discovery -> Tier-1/2/3 progressive walk -> Mirror parity."""
        mir = self.paths.mirror_root
        # 1. Workspace physical discovery (zero symlinks + exact uppercase SKILL.md)
        ok_mir, errs_mir, _ = validate_physical_mirror(
            self.paths.skill_root, mir, check_ancestors_under=self.paths.root
        )
        self.assertTrue(ok_mir, f"S01 Antigravity physical mirror invalid: {errs_mir}")
        self.assertIn("SKILL.md", os.listdir(mir))

        # 2. Tier-1 Discovery & Tier-2 Activation load
        raw_skill = read_bytes_strict(mir / "SKILL.md")
        ok_s, errs_s, parsed_s = validate_skill_md(raw_skill, folder_name="dialectica")
        self.assertTrue(ok_s, f"S01 SKILL.md validation failed: {errs_s}")
        fm = parsed_s["frontmatter"]
        self.assertEqual(fm["name"], "dialectica")
        self.assertTrue(CJK_RE.search(fm["description"]) and EN_WORD_RE.search(fm["description"]))
        self.assertLess(parsed_s["line_count"], 150)

        skill_text = raw_skill.decode("utf-8")
        self.assertTrue(validate_red_lines(skill_text)[0])
        self.assertTrue(validate_caddie_routing(skill_text)[0])
        self.assertTrue(validate_coaching_continuity(skill_text)[0])
        self.assertTrue(validate_skill_links(skill_text, mir)[0])

        # 3. Tier-3 Progressive Disclosure 4-turn walk
        # Turn 1 (S1 Opening -> I01 Semiotic Unpack)
        raw_i01 = read_bytes_strict(mir / "references/instruments/01-semiotic-unpack.md")
        ok_i1, errs_i1, p_i1 = validate_instrument_card(raw_i01, INSTRUMENT_SPEC_BY_NUM[1])
        self.assertTrue(ok_i1, f"S01 Turn 1 I01 invalid: {errs_i1}")
        self.assertEqual(str(p_i1["meta"]["lens_id"]), "1")
        self.assertEqual(p_i1["meta"]["canvas_color"], "3")

        # Turn 2 (S3 Stuck Loop -> I06 Dual Electric Monks)
        raw_i06 = read_bytes_strict(mir / "references/instruments/06-electric-monks.md")
        ok_i6, errs_i6, _ = validate_instrument_card(raw_i06, INSTRUMENT_SPEC_BY_NUM[6])
        self.assertTrue(ok_i6, f"S01 Turn 2 I06 invalid: {errs_i6}")
        ok_em, errs_em = validate_electric_monks_protocol(raw_i06.decode("utf-8"))
        self.assertTrue(ok_em, f"S01 Turn 2 Electric Monks protocol invalid: {errs_em}")
        self.assertRegex(raw_i06.decode("utf-8"), r"(?i)Antigravity")

        # Turn 3 (Source Verification -> sourcing-protocol.md)
        _, src_txt = read_utf8_no_bom(mir / "references/sourcing-protocol.md")
        self.assertTrue(validate_sourcing_gates(src_txt)[0])
        self.assertTrue(validate_sourcing_retrieval(src_txt)[0])

        # Turn 4 (S5 Reflection & Visual Artifact -> wiki-schema + sample.canvas + template.html)
        _, wiki_txt = read_utf8_no_bom(mir / "references/wiki-schema.md")
        self.assertTrue(validate_wiki_schema_doc(wiki_txt)[0])
        self.assertTrue(
            validate_obsidian_markdown(
                wiki_txt, check_frontmatter=False, allow_negated_examples=True
            )[0]
        )
        ok_cv, errs_cv, _ = validate_json_canvas_1_0(read_bytes_strict(mir / "demo/sample-dialectica.canvas"))
        self.assertTrue(ok_cv, f"S01 Turn 4 Canvas invalid: {errs_cv}")

        tmpl_art = parse_html_artifact(mir / "templates/dialectical-lens.html")
        self.assertTrue(check_zero_cdn_static(tmpl_art)[0])
        self.assertRegex("\n".join(tmpl_art.exec_scripts), r"themechange")

    def test_s02_codex_quick_validate_discoveryv2_and_main_agent_i6_workflow(self) -> None:
        """S02: Codex host_roots/loader -> quick_validate + strictyaml -> DiscoveryV2 -> I6 invariant."""
        mir = self.paths.mirror_root
        self.assertTrue(mir.is_dir(), f"S02 Codex skill root missing: {mir}")
        self.assertIn("SKILL.md", os.listdir(mir))

        # 1. Codex loader bounds: max depth <= 6, dir count <= 2000, entry count <= 20000, zero hidden dirs
        symlinks, files, dirs = collect_tree_inventory(mir)
        self.assertEqual(symlinks, [], f"S02 symlinks found: {symlinks}")
        self.assertLessEqual(len(dirs), 2000)
        self.assertLessEqual(len(files) + len(dirs), 20000)
        for d in dirs:
            parts = d.split("/")
            self.assertLessEqual(len(parts), 6, f"Codex scan depth exceeded: {d}")
            for part in parts:
                self.assertFalse(part.startswith("."), f"Hidden dir inside skill skipped by Codex: {d}")

        # 2. Codex quick_validate.py + skills-ref strictyaml + PyYAML
        raw_skill = read_bytes_strict(mir / "SKILL.md")
        ok_s, errs_s, parsed_s = validate_skill_md(raw_skill, folder_name="dialectica", run_pyyaml=True)
        self.assertTrue(ok_s, f"S02 Codex quick_validate/strictyaml failed: {errs_s}")
        skill_fm = parsed_s["frontmatter"]

        # 3. Codex agents/openai.yaml & DiscoveryV2 catalog simulation (render.rs:79-85)
        raw_oai = read_bytes_strict(mir / "agents/openai.yaml")
        ok_o, errs_o, oai = validate_openai_yaml(raw_oai, expected_name="dialectica", require_bilingual=True)
        self.assertTrue(ok_o, f"S02 openai.yaml invalid: {errs_o}")
        catalog_desc = (
            oai.get("interface", {}).get("short_description")
            or skill_fm.get("metadata", {}).get("short-description")
            or skill_fm["description"]
        ).strip()
        self.assertGreaterEqual(len(catalog_desc), 70)
        self.assertLessEqual(len(catalog_desc), 180)
        self.assertTrue(CJK_RE.search(catalog_desc) and EN_WORD_RE.search(catalog_desc))

        # 4. Codex catalog_prompt.rs 1-hop & main-agent-reads-I6 invariant
        skill_txt = raw_skill.decode("utf-8")
        self.assertTrue(validate_skill_links(skill_txt, mir)[0])
        for rel in REQUIRED_NINE_LINKS:
            self.assertIn(rel, skill_txt)
        self.assertTrue(validate_main_agent_invariant(skill_txt)[0])
        _, i06_txt = read_utf8_no_bom(mir / "references/instruments/06-electric-monks.md")
        self.assertTrue(validate_main_agent_invariant(i06_txt)[0])
        self.assertTrue(validate_electric_monks_protocol(i06_txt)[0])

        # 5. Codex standalone HTML & offline readiness (node --check, zero Antigravity-only embeds)
        for rel in ("templates/dialectical-lens.html", "demo/dialectical-lens-demo.html"):
            art = parse_html_artifact(mir / rel)
            ok_cdn, errs_cdn = check_zero_cdn_static(art)
            self.assertTrue(ok_cdn, f"S02 {rel} CDN leak: {errs_cdn}")
            ok_js, errs_js = check_inline_js_node(art)
            self.assertTrue(ok_js, f"S02 {rel} JS syntax error: {errs_js}")
            self.assertNotIn("<agent-embed", art.text.lower())

        _, readme_txt = read_utf8_no_bom(mir / "README.md")
        self.assertRegex(readme_txt, r"(?i)Codex")
        self.assertIn("$dialectica", readme_txt)

    def test_s14_cross_platform_mirror_pyyaml_node_canvas_audit(self) -> None:
        """S14: Full workspace batched PyYAML cross-check + node --check + Canvas + Mirror parity."""
        ok_mir, errs_mir, _ = validate_physical_mirror(
            self.paths.skill_root, self.paths.mirror_root, check_ancestors_under=self.paths.root
        )
        self.assertTrue(ok_mir, f"S14 mirror parity failed: {errs_mir}")

        # Collect every YAML block in one single batched /usr/bin/python3 PyYAML call (~58ms)
        yaml_docs: dict[str, str] = {}
        ok_s, errs_s, ps = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_s, f"SKILL.md failed: {errs_s}")
        yaml_docs["SKILL.md"] = ps["frontmatter_raw"]
        yaml_docs["agents/openai.yaml"] = read_utf8_no_bom(self.paths.openai_yaml)[1]

        for idx, spec in enumerate(INSTRUMENT_SPECS, start=1):
            ok_c, errs_c, pc = validate_instrument_card(read_bytes_strict(self.paths.instrument_path(idx)), spec)
            self.assertTrue(ok_c, f"{spec.filename} failed: {errs_c}")
            yaml_docs[spec.filename] = pc["meta_raw"]

        _, wiki_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        fm_tmpl = extract_wiki_frontmatter_template(wiki_txt)
        self.assertIsNotNone(fm_tmpl)
        yaml_docs["wiki-frontmatter-template"] = fm_tmpl

        ok_py, errs_py, py_parsed = pyyaml_crosscheck(yaml_docs)
        self.assertTrue(ok_py, f"Batched PyYAML cross-check failed: {errs_py}")
        self.assertEqual(py_parsed["SKILL.md"]["name"], "dialectica")
        self.assertIs(py_parsed["agents/openai.yaml"]["policy"]["allow_implicit_invocation"], True)
        for spec in INSTRUMENT_SPECS:
            self.assertEqual(py_parsed[spec.filename]["canvas_color"], spec.canvas_color)
            self.assertIs(type(py_parsed[spec.filename]["canvas_color"]), str)

        # Engine parity + node --check + JSON Canvas 1.0
        ok_par, errs_par = check_template_demo_engine_parity(
            read_bytes_strict(self.paths.template_html),
            read_bytes_strict(self.paths.demo_html),
        )
        self.assertTrue(ok_par, f"Template/Demo parity failed: {errs_par}")
        self.assertTrue(check_inline_js_node(parse_html_artifact(self.paths.demo_html))[0])
        self.assertTrue(validate_json_canvas_1_0(read_bytes_strict(self.paths.sample_canvas))[0])


if __name__ == "__main__":
    unittest.main()
