"""Tier 1 Feature Coverage Tests — M1 Core Kernel & Platform Metadata (F01-F06).

33 tests total: F01 (6), F02 (6), F03 (5), F04 (5), F05 (5), F06 (6).
"""

from __future__ import annotations

import os
import re
import unittest

from helpers.markdown_validator import (
    extract_markdown_links,
    is_external_or_anchor,
    scan_affirmative_scoreboard,
    validate_caddie_routing,
    validate_coaching_continuity,
    validate_main_agent_invariant,
    validate_red_lines,
    validate_skill_links,
)
from helpers.paths import REQUIRED_NINE_LINKS, TargetPaths, read_bytes_strict, read_utf8_no_bom
from helpers.yaml_validator import (
    CJK_RE,
    EN_WORD_RE,
    HEX_COLOR_RE,
    SKILL_NAME_RE,
    validate_openai_yaml,
    validate_skill_md,
)


class TestTier1Kernel(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    # ------------------------------------------------------------------
    # F01: <150-Line Progressive SKILL.md & Safe Frontmatter (6 tests)
    # ------------------------------------------------------------------

    def test_f01_skill_md_exact_uppercase_path_and_utf8(self) -> None:
        self.assertTrue(
            self.paths.skill_root.is_dir(),
            f"Skill root directory missing: {self.paths.skill_root}",
        )
        entries = os.listdir(self.paths.skill_root)
        self.assertIn(
            "SKILL.md",
            entries,
            f"Exact uppercase 'SKILL.md' missing in {self.paths.skill_root}; found {entries}",
        )
        raw = read_bytes_strict(self.paths.skill_md)
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), "SKILL.md must not contain UTF-8 BOM")
        raw.decode("utf-8")
        self.assertTrue(
            raw.startswith(b"---\n") or raw.startswith(b"---\r\n"),
            "SKILL.md must begin at byte 0 with '---\\n'",
        )

    def test_f01_line_budget_strictly_under_150(self) -> None:
        raw, text = read_utf8_no_bom(self.paths.skill_md)
        nl_count = raw.count(b"\n")
        line_count = len(text.splitlines())
        self.assertLess(nl_count, 150, f"SKILL.md newline count must be < 150, got {nl_count}")
        self.assertLessEqual(line_count, 149, f"SKILL.md splitlines() must be <= 149, got {line_count}")
        self.assertGreaterEqual(line_count, 40, f"SKILL.md appears stubbed ({line_count} lines < 40)")

    def test_f01_frontmatter_name_matches_folder_and_ascii_regex(self) -> None:
        raw = read_bytes_strict(self.paths.skill_md)
        ok, errs, parsed = validate_skill_md(raw, folder_name="dialectica")
        fm = parsed.get("frontmatter", {})
        name = fm.get("name")
        self.assertEqual(name, "dialectica", f"Unexpected skill name={name!r}; errs={errs}")
        self.assertTrue(SKILL_NAME_RE.fullmatch(name))
        self.assertFalse(name.startswith("-") or name.endswith("-") or "--" in name)
        self.assertEqual(name, self.paths.skill_root.name)
        self.assertTrue(ok, f"SKILL.md validation errors: {errs}")

    def test_f01_frontmatter_description_bilingual_and_bounded(self) -> None:
        raw = read_bytes_strict(self.paths.skill_md)
        ok, errs, parsed = validate_skill_md(raw, folder_name="dialectica")
        self.assertTrue(ok, f"SKILL.md validation errors: {errs}")
        desc = parsed["frontmatter"]["description"].strip()
        self.assertGreaterEqual(len(desc), 80, f"description too short ({len(desc)} chars)")
        self.assertLessEqual(len(desc), 1024, f"description exceeds 1024 chars ({len(desc)})")
        self.assertTrue(CJK_RE.search(desc), "SKILL.md description must include Chinese triggers")
        self.assertTrue(EN_WORD_RE.search(desc), "SKILL.md description must include English triggers")
        self.assertRegex(
            desc,
            r"打分|评分|判输赢|无打分|不打分|scor|verdict|judge|arbiter",
            "SKILL.md description must declare non-scoring / non-verdict boundary",
        )

    def test_f01_frontmatter_allowed_keys_and_block_metadata(self) -> None:
        raw = read_bytes_strict(self.paths.skill_md)
        ok, errs, parsed = validate_skill_md(raw, folder_name="dialectica")
        self.assertTrue(ok, f"SKILL.md validation errors: {errs}")
        fm = parsed["frontmatter"]
        self.assertTrue(
            set(fm.keys()).issubset({"name", "description", "license", "metadata"}),
            f"Disallowed frontmatter keys: {sorted(fm.keys())}",
        )
        if "metadata" in fm:
            self.assertIsInstance(fm["metadata"], dict)
            for k, v in fm["metadata"].items():
                self.assertIsInstance(
                    v, str, f"metadata.{k} must be a string (map<string, string>), got {type(v).__name__}"
                )

    def test_f01_codex_quick_validate_and_strictyaml_pass(self) -> None:
        raw = read_bytes_strict(self.paths.skill_md)
        ok, errs, _ = validate_skill_md(raw, folder_name="dialectica", run_pyyaml=True)
        self.assertTrue(ok, f"Dual-validator (strictyaml + quick_validate + PyYAML) failed: {errs}")

    # ------------------------------------------------------------------
    # F02: Six Anti-Premodern Red Lines RL-1..RL-6 (6 tests)
    # ------------------------------------------------------------------

    def test_f02_rl1_rejects_essentialism_and_teleology(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(text, r"(?i)本质主义|essentialis")
        self.assertRegex(text, r"(?i)目的论|teleolog")

    def test_f02_rl2_rejects_dogmatic_referee_and_scoring(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(text, r"(?i)独断裁判|绝对起点|dogmatic|arbiter|referee|God\s*Trick")
        self.assertRegex(text, r"(?i)打分|判输赢|评分|scor|win.?loss|verdict")

    def test_f02_rl3_and_rl4_transparent_language_and_linear_moral(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(text, r"(?i)透明语言|transparent\s+language|施为|performative")
        self.assertRegex(text, r"(?i)线性道德归因|道德归因|linear\s+moral|moral\s+attribution")

    def test_f02_rl5_and_rl6_scholastic_authority_and_vulgar_compromise(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(text, r"(?i)经院|权威压人|scholastic|authority|jargon|术语.*压")
        self.assertRegex(text, r"(?i)庸俗折中|vulgar\s+compromise|各打五十大板|有利有弊|both.?sides|平衡点")

    def test_f02_six_distinct_red_line_entries_structured(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        rl_tags = set(re.findall(r"\bRL-[1-6]\b", text))
        if len(rl_tags) == 6:
            return
        # Fallback: locate the Red Lines section and count >= 6 bullet/numbered/table items
        m = re.search(
            r"(?im)^#{2,3}\s+.*(?:红线|Red\s*Line).*?\n(.*?)(?=^#{2,3}\s+|\Z)",
            text,
            flags=re.S | re.M,
        )
        self.assertIsNotNone(m, "SKILL.md missing structured Anti-Premodern Red Lines section")
        sec = m.group(1)
        items = re.findall(r"(?m)^\s*(?:[-*]|\d+\.|\|\s*(?:RL-?\d|\d))\s+.+", sec)
        self.assertGreaterEqual(
            len(items), 6, f"Expected >= 6 structured Red Line entries, found {len(items)}"
        )

    def test_f02_pre_output_self_check_and_recovery_present(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok, errs = validate_red_lines(text)
        self.assertTrue(ok, f"Red Lines & self-check validation failed: {errs}")

    # ------------------------------------------------------------------
    # F03: Caddie Invisible Routing (5 tests)
    # ------------------------------------------------------------------

    def test_f03_caddie_concept_and_max_one_to_two_instruments(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(text, r"(?i)球童|Caddie|隐形路由|invisible\s+routing")
        self.assertRegex(text, r"(?i)1\s*[-–—~至到]\s*2|一到两|一两|最多\s*2")

    def test_f03_all_seven_conversational_states_covered(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok, errs = validate_caddie_routing(text)
        self.assertTrue(ok, f"Caddie routing incomplete: {errs}")

    def test_f03_assimilation_first_prose_mandate(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(text, r"(?i)化用优先|assimilation-?first|自然语言|日常语言")

    def test_f03_no_mechanical_stage_dumping_rule(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(
            text,
            r"(?i)机械.*五阶|机械.*罗列|stage.?dump|dump.*all\s*5|全量.*五阶|禁止.*五步|不要.*第一步|按顺序堆砌|不机械",
        )

    def test_f03_states_mapped_to_concrete_instruments_and_artifacts(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        for num in ("01", "02", "03", "04", "05", "06"):
            self.assertRegex(
                text,
                rf"(?:I{num}|{num}-|仪器\s*{int(num)}|操作\s*{int(num)})",
                f"SKILL.md missing mapping reference to instrument {num}",
            )
        self.assertIn("wiki-schema.md", text)
        self.assertIn("dialectical-lens.html", text)

    # ------------------------------------------------------------------
    # F04: Non-Scoreboard Coaching Continuity (5 tests)
    # ------------------------------------------------------------------

    def test_f04_preserves_all_five_coaching_modes(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok, errs = validate_coaching_continuity(text)
        self.assertTrue(ok, f"Coaching continuity validation failed: {errs}")

    def test_f04_explicit_refusal_of_grading_and_win_loss(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(
            text,
            r"(?i)不打分|零打分|禁止打分|拒绝.*打分|无打分|判输赢|no.?scor|no.?grad|no.?winner|win.?loss",
        )

    def test_f04_structural_diagnostics_and_blind_spot_tracing(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(
            text,
            r"(?i)结构诊断|盲区|盲点|区分|思维轨迹|structural\s+diagnostic|blind.?spot|trace",
        )

    def test_f04_dialogical_open_question_turn_closure(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(
            text,
            r"(?i)思辨|辩证|结构.*(?:诊断|张力|追问|分析)|张力|问题域|重构|追问|开放.*(?:问题|探索|提问)|dialectic|structural\s+inquiry|refram|tension",
        )
        self.assertEqual(
            scan_affirmative_scoreboard(text),
            [],
            "SKILL.md must coach via dialectical inquiry rather than affirmative scoring",
        )

    def test_f04_cross_session_wiki_and_graceful_degradation(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertIn("references/wiki-schema.md", text)
        self.assertRegex(text, r"(?i)降级|degrad|无.*Obsidian|无工具|离线|offline")

    # ------------------------------------------------------------------
    # F05: 1-Hop Relative Progressive Links & Main-Agent Invariant (5 tests)
    # ------------------------------------------------------------------

    def test_f05_all_nine_frozen_resource_paths_present_in_skill_md(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        local_targets = {
            tgt.split("#", 1)[0].removeprefix("./")
            for tgt in extract_markdown_links(text, include_fences=False)
            if not is_external_or_anchor(tgt)
        }
        for req in REQUIRED_NINE_LINKS:
            self.assertIn(
                req,
                local_targets,
                f"SKILL.md missing required 1-hop relative Markdown link target [label]({req})",
            )

    def test_f05_all_local_links_strictly_relative_to_skill_root(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok, errs = validate_skill_links(text, self.paths.skill_root)
        self.assertTrue(ok, f"SKILL.md 1-hop relative link validation failed: {errs}")

    def test_f05_conditional_on_demand_loading_triggers_stated(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertRegex(text, r"(?i)按需|仅当|仅在|用到才|on-?demand|ONLY\s+when|only\s+when|渐进")

    def test_f05_codex_main_agent_reads_skill_invariant_present(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok, errs = validate_main_agent_invariant(text)
        self.assertTrue(ok, f"SKILL.md missing Codex main-agent-reads-first invariant: {errs}")

    def test_f05_zero_two_hop_indirection_index_links(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        for bad in ("references/README.md", "references/instruments/README.md", "references/index.md"):
            self.assertNotIn(bad, text, f"Prohibited 2-hop indirection link {bad} found in SKILL.md")
        for req in REQUIRED_NINE_LINKS:
            self.assertTrue(
                (self.paths.skill_root / req).is_file(),
                f"1-hop target does not exist on disk: {self.paths.skill_root / req}",
            )

    # ------------------------------------------------------------------
    # F06: Codex Sidecar Metadata (agents/openai.yaml) & README.md (6 tests)
    # ------------------------------------------------------------------

    def test_f06_openai_yaml_exists_and_parses_cleanly(self) -> None:
        raw = read_bytes_strict(self.paths.openai_yaml)
        ok, errs, parsed = validate_openai_yaml(raw, expected_name="dialectica")
        self.assertTrue(ok, f"agents/openai.yaml failed validation: {errs}")
        self.assertIsInstance(parsed.get("interface"), dict)
        self.assertIsInstance(parsed.get("policy"), dict)

    def test_f06_openai_yaml_interface_identity_brand_and_prompt(self) -> None:
        raw = read_bytes_strict(self.paths.openai_yaml)
        ok, errs, parsed = validate_openai_yaml(raw, expected_name="dialectica")
        self.assertTrue(ok, f"agents/openai.yaml failed validation: {errs}")
        iface = parsed["interface"]
        self.assertEqual(iface["display_name"], "Dialectica")
        self.assertEqual(iface["brand_color"].upper(), "#B5432A")
        self.assertTrue(HEX_COLOR_RE.fullmatch(iface["brand_color"]))
        self.assertIn("$dialectica", iface["default_prompt"])

    def test_f06_openai_yaml_short_description_discoveryv2_safe(self) -> None:
        raw = read_bytes_strict(self.paths.openai_yaml)
        ok, errs, parsed = validate_openai_yaml(raw, expected_name="dialectica", require_bilingual=True)
        self.assertTrue(ok, f"agents/openai.yaml failed validation: {errs}")
        sd = parsed["interface"]["short_description"].strip()
        self.assertGreaterEqual(len(sd), 70)
        self.assertLessEqual(len(sd), 180)
        self.assertTrue(CJK_RE.search(sd))
        self.assertTrue(EN_WORD_RE.search(sd))

    def test_f06_openai_yaml_policy_and_omitted_optional_fields(self) -> None:
        raw = read_bytes_strict(self.paths.openai_yaml)
        ok, errs, parsed = validate_openai_yaml(raw, expected_name="dialectica")
        self.assertTrue(ok, f"agents/openai.yaml failed validation: {errs}")
        self.assertIs(parsed["policy"]["allow_implicit_invocation"], True)
        self.assertNotIn("icon_small", parsed["interface"])
        self.assertNotIn("icon_large", parsed["interface"])
        self.assertNotIn("dependencies", parsed)

    def test_f06_readme_covers_antigravity_and_codex_install_and_no_symlink(self) -> None:
        _, text = read_utf8_no_bom(self.paths.readme_md)
        self.assertRegex(text, r"(?i)Antigravity")
        self.assertRegex(text, r"(?i)Codex")
        self.assertIn(".agents/skills/dialectica", text)
        self.assertRegex(text, r"(?i)/dialectica")
        self.assertIn("$dialectica", text)
        self.assertRegex(text, r"(?i)symlink|软链|符号链接|物理复制|physical\s+copy|复制|拷贝|cp\s+-r")

    def test_f06_readme_covers_demo_preview_and_graceful_degradation(self) -> None:
        _, text = read_utf8_no_bom(self.paths.readme_md)
        self.assertIn("demo/dialectical-lens-demo.html", text)
        self.assertIn("templates/dialectical-lens.html", text)
        self.assertRegex(text, r"(?i)降级|degrad|离线|offline|无.*Obsidian|no.?Obsidian")


if __name__ == "__main__":
    unittest.main()
