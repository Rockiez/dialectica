"""Tier 1 Feature Coverage Tests — M2 Six Dialectical Instrument Cards (F07-F12).

31 tests total: F07 (5), F08 (5), F09 (5), F10 (5), F11 (5), F12 (6).
"""

from __future__ import annotations

import re
import unittest

from helpers.markdown_validator import (
    validate_electric_monks_protocol,
    validate_main_agent_invariant,
)
from helpers.paths import INSTRUMENT_SPEC_BY_NUM, TargetPaths, read_bytes_strict
from helpers.yaml_validator import CJK_RE, EN_WORD_RE, validate_instrument_card


class TestTier1Instruments(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def _load_card(self, num: int) -> tuple[str, dict]:
        spec = INSTRUMENT_SPEC_BY_NUM[num]
        raw = read_bytes_strict(self.paths.instrument_path(num))
        ok, errs, parsed = validate_instrument_card(raw, spec)
        self.assertTrue(ok, f"{spec.filename} failed Contract #3 validation: {errs}")
        return raw.decode("utf-8"), parsed

    def _assert_bilingual_prompts(self, sec5: str, label: str) -> None:
        lines = [ln.strip() for ln in sec5.splitlines() if ln.strip()]
        prompt_items = [
            ln
            for ln in lines
            if re.match(r"^(?:[-*]|\d+\.|>|\*\*)", ln) or ("?" in ln or "？" in ln)
        ]
        self.assertGreaterEqual(
            len(prompt_items), 3, f"{label} Section 5 needs >= 3 concrete prompt items, found {len(prompt_items)}"
        )
        self.assertTrue(
            CJK_RE.search(sec5) or EN_WORD_RE.search(sec5),
            f"{label} Section 5 must contain substantive dialectical prompts",
        )
        question_count = sum(1 for ln in lines if ("?" in ln or "？" in ln))
        self.assertGreaterEqual(
            question_count,
            2,
            f"{label} Section 5 needs >= 2 dialectical question templates, found {question_count}",
        )

    def _assert_section8_platforms(self, sec8: str, label: str) -> None:
        self.assertRegex(sec8, r"(?i)Antigravity", f"{label} Section 8 missing Antigravity")
        self.assertRegex(sec8, r"(?i)Codex", f"{label} Section 8 missing Codex")
        self.assertRegex(
            sec8,
            r"(?i)离线|降级|极简|最小|offline|degrad|minimal",
            f"{label} Section 8 missing minimal/offline degradation",
        )

    # ------------------------------------------------------------------
    # F07: Instrument 1 — Semiotic, Pragmatic & Performative Dissection (5)
    # ------------------------------------------------------------------

    def test_f07_metadata_and_eight_section_anatomy(self) -> None:
        _, parsed = self._load_card(1)
        self.assertEqual(parsed["meta"]["instrument_id"], "I01")
        self.assertEqual(parsed["meta"]["canvas_color"], "3")
        self.assertIsInstance(parsed["meta"]["canvas_color"], str)
        self.assertEqual(len(parsed["sections"]), 8)

    def test_f07_core_semiotic_pragmatic_operations(self) -> None:
        _, parsed = self._load_card(1)
        core = "\n".join(parsed["sections"][i] for i in (1, 2, 3, 4, 6))
        self.assertRegex(core, r"(?i)能指|浮动能指|空洞能指|signifier")
        self.assertRegex(core, r"(?i)神话|自然化|myth|Barthes")
        self.assertRegex(core, r"(?i)施为|言语行为|speech.?act|felicity|Austin")
        self.assertRegex(core, r"(?i)预设|presupposition")
        self.assertRegex(core, r"(?i)增补|延异|踪迹|supplement|Derrida")

    def test_f07_traps_and_bilingual_prompts(self) -> None:
        _, parsed = self._load_card(1)
        sec3 = parsed["sections"][3]
        traps = re.findall(r"(?m)^\s*(?:[-*]|\d+\.)\s+.+", sec3)
        self.assertGreaterEqual(len(traps), 2, "I01 Section 3 needs >= 2 anti-premodern traps")
        self.assertRegex(sec3, r"(?i)词典|词源|本质|dictionary|essentialis")
        self._assert_bilingual_prompts(parsed["sections"][5], "I01")

    def test_f07_section6_non_exhaustive_disclaimer_and_sourcing_link(self) -> None:
        _, parsed = self._load_card(1)
        sec6 = parsed["sections"][6]
        self.assertRegex(sec6, r"(?i)非穷尽|非封闭|non-exhaustive|not.*closed|开放")
        self.assertRegex(sec6, r"(?:references/|\.\./)sourcing-protocol\.md")

    def test_f07_section7_schema_and_section8_degradation(self) -> None:
        _, parsed = self._load_card(1)
        sec7 = parsed["sections"][7]
        self.assertRegex(sec7, r"(?i)L1-semiotic|lens.*1|\"3\"")
        self.assertRegex(sec7, r"(?i)dialectica-lens/v1|annotations|wiki")
        self._assert_section8_platforms(parsed["sections"][8], "I01")

    # ------------------------------------------------------------------
    # F08: Instrument 2 — Conditioning & Mediation Tracing (5)
    # ------------------------------------------------------------------

    def test_f08_metadata_and_eight_section_anatomy(self) -> None:
        _, parsed = self._load_card(2)
        self.assertEqual(parsed["meta"]["instrument_id"], "I02")
        self.assertEqual(parsed["meta"]["canvas_color"], "2")
        self.assertIsInstance(parsed["meta"]["canvas_color"], str)
        self.assertEqual(len(parsed["sections"]), 8)

    def test_f08_core_conditioning_and_mediation_operations(self) -> None:
        _, parsed = self._load_card(2)
        core = "\n".join(parsed["sections"][i] for i in (1, 2, 3, 4, 6))
        self.assertRegex(core, r"(?i)可能条件|条件化|condition")
        self.assertRegex(core, r"(?i)装置|dispositif|Foucault")
        self.assertRegex(core, r"(?i)技术环境|第三持留|Simondon|Stiegler|Hui|许煜")
        self.assertRegex(core, r"(?i)中介者|转译|mediator|Latour")
        self.assertRegex(core, r"(?i)反事实|抽掉|counterfactual")

    def test_f08_traps_and_bilingual_prompts(self) -> None:
        _, parsed = self._load_card(2)
        traps = re.findall(r"(?m)^\s*(?:[-*]|\d+\.)\s+.+", parsed["sections"][3])
        self.assertGreaterEqual(len(traps), 2, "I02 Section 3 needs >= 2 anti-premodern traps")
        self._assert_bilingual_prompts(parsed["sections"][5], "I02")

    def test_f08_section6_non_exhaustive_disclaimer_and_sourcing_link(self) -> None:
        _, parsed = self._load_card(2)
        sec6 = parsed["sections"][6]
        self.assertRegex(sec6, r"(?i)非穷尽|非封闭|non-exhaustive|not.*closed|开放")
        self.assertRegex(sec6, r"(?:references/|\.\./)sourcing-protocol\.md")

    def test_f08_section7_schema_and_section8_degradation(self) -> None:
        _, parsed = self._load_card(2)
        sec7 = parsed["sections"][7]
        self.assertRegex(sec7, r"(?i)L2-mediation|mediations|mediator|\"2\"")
        self._assert_section8_platforms(parsed["sections"][8], "I02")

    # ------------------------------------------------------------------
    # F09: Instrument 3 — Immanent Critique, Binary Dissolution & Feedback (5)
    # ------------------------------------------------------------------

    def test_f09_metadata_and_eight_section_anatomy(self) -> None:
        _, parsed = self._load_card(3)
        self.assertEqual(parsed["meta"]["instrument_id"], "I03")
        self.assertEqual(parsed["meta"]["canvas_color"], "1")
        self.assertIsInstance(parsed["meta"]["canvas_color"], str)
        self.assertEqual(len(parsed["sections"]), 8)

    def test_f09_core_immanent_critique_and_feedback_operations(self) -> None:
        _, parsed = self._load_card(3)
        core = "\n".join(parsed["sections"][i] for i in (1, 2, 3, 4, 6))
        self.assertRegex(core, r"(?i)内在批判|规定性否定|determinate\s+negation|bestimmte\s+Negation|Hegel|Adorno|Jaeggi")
        self.assertRegex(core, r"(?i)二元|解体|binary|displacement|共享.*前提")
        self.assertRegex(
            core,
            r"(?i)反馈|双重束缚|必要多样性|feedback|double\s+bind|requisite\s+variety|Bateson|Ashby|Meadows|Luhmann",
        )

    def test_f09_traps_and_bilingual_prompts(self) -> None:
        _, parsed = self._load_card(3)
        sec3 = parsed["sections"][3]
        self.assertRegex(sec3, r"(?i)外在|道德|external|moral")
        self.assertRegex(sec3, r"(?i)折中|50/50|compromise|各打五十大板|和稀泥")
        self._assert_bilingual_prompts(parsed["sections"][5], "I03")

    def test_f09_section6_non_exhaustive_disclaimer_and_sourcing_link(self) -> None:
        _, parsed = self._load_card(3)
        sec6 = parsed["sections"][6]
        self.assertRegex(sec6, r"(?i)非穷尽|非封闭|non-exhaustive|not.*closed|开放")
        self.assertRegex(sec6, r"(?:references/|\.\./)sourcing-protocol\.md")

    def test_f09_section7_schema_and_section8_degradation(self) -> None:
        _, parsed = self._load_card(3)
        sec7 = parsed["sections"][7]
        self.assertRegex(sec7, r"(?i)L3-immanent|aporia|tension|undermines|\"1\"")
        self._assert_section8_platforms(parsed["sections"][8], "I03")

    # ------------------------------------------------------------------
    # F10: Instrument 4 — Second-Order Observation & Marginal Symptom (5)
    # ------------------------------------------------------------------

    def test_f10_metadata_and_eight_section_anatomy(self) -> None:
        _, parsed = self._load_card(4)
        self.assertEqual(parsed["meta"]["instrument_id"], "I04")
        self.assertEqual(parsed["meta"]["canvas_color"], "6")
        self.assertIsInstance(parsed["meta"]["canvas_color"], str)
        self.assertEqual(len(parsed["sections"]), 8)

    def test_f10_core_second_order_enunciation_and_symptom_operations(self) -> None:
        _, parsed = self._load_card(4)
        core = "\n".join(parsed["sections"][i] for i in (1, 2, 3, 4, 6))
        self.assertRegex(core, r"(?i)二阶观察|区分|盲区|盲点|Luhmann|Spencer-Brown|von\s+Foerster")
        self.assertRegex(core, r"(?i)陈述位置|陈述内容|énonciation|enunciation|Benveniste")
        self.assertRegex(core, r"(?i)四话语|大学话语|Four\s+Discourses|Lacan")
        self.assertRegex(core, r"(?i)否认|我知道.*但是|disavowal|Mannoni")
        self.assertRegex(core, r"(?i)边缘症状|认识论不公|marginal\s+symptom|Haraway|Fricker")

    def test_f10_anti_ad_hominem_and_meta_blindspot_guardrails(self) -> None:
        _, parsed = self._load_card(4)
        s23 = parsed["sections"][2] + "\n" + parsed["sections"][3]
        self.assertRegex(s23, r"(?i)人身攻击|心理揣测|动机论|ad\s+hominem|psychologiz")
        self.assertRegex(
            s23,
            r"(?i)自身.*盲[区点]|本身.*盲[区点]|观察者.*盲[区点]|二阶.*盲[区点]|own\s+blind.?spot|observer'?s?\s+blind.?spot|上帝视角|God.?Trick",
        )

    def test_f10_section5_bilingual_prompts_and_section6_sourcing_link(self) -> None:
        _, parsed = self._load_card(4)
        self._assert_bilingual_prompts(parsed["sections"][5], "I04")
        sec6 = parsed["sections"][6]
        self.assertRegex(sec6, r"(?i)非穷尽|非封闭|non-exhaustive|not.*closed|开放")
        self.assertRegex(sec6, r"(?:references/|\.\./)sourcing-protocol\.md")

    def test_f10_section7_schema_and_section8_degradation(self) -> None:
        _, parsed = self._load_card(4)
        sec7 = parsed["sections"][7]
        self.assertRegex(sec7, r"(?i)L4-second-order|observer|blindspot|\"6\"")
        self._assert_section8_platforms(parsed["sections"][8], "I04")

    # ------------------------------------------------------------------
    # F11: Instrument 5 — Problematization & Conceptual Engineering (5)
    # ------------------------------------------------------------------

    def test_f11_metadata_and_eight_section_anatomy(self) -> None:
        _, parsed = self._load_card(5)
        self.assertEqual(parsed["meta"]["instrument_id"], "I05")
        self.assertEqual(parsed["meta"]["canvas_color"], "4")
        self.assertIsInstance(parsed["meta"]["canvas_color"], str)
        self.assertEqual(len(parsed["sections"]), 8)

    def test_f11_core_problematization_and_conceptual_engineering(self) -> None:
        _, parsed = self._load_card(5)
        core = "\n".join(parsed["sections"][i] for i in (1, 2, 3, 4, 6))
        self.assertRegex(core, r"(?i)问题化|问题域重构|problematization|Foucault|Dewey")
        self.assertRegex(core, r"(?i)概念创造|concept\s+creation|Deleuze")
        self.assertRegex(core, r"(?i)概念工程|conceptual\s+engineering|Haslanger|Cappelen|Carnap")
        self.assertRegex(core, r"(?i)分析单位|尺度|unit\s+of\s+analysis|scale")
        self.assertRegex(core, r"(?i)盲区|循环效应|looping|reflexiv|Hacking")

    def test_f11_traps_and_bilingual_prompts(self) -> None:
        _, parsed = self._load_card(5)
        sec3 = parsed["sections"][3]
        traps = re.findall(r"(?m)^\s*(?:[-*]|\d+\.)\s+.+", sec3)
        self.assertGreaterEqual(len(traps), 2, "I05 Section 3 needs >= 2 anti-premodern reframing traps")
        self.assertRegex(
            sec3,
            r"(?i)教条|乌托邦|蓝图|封闭|终极|定论|本质|空洞|造词|黑话|术语|折中|dogma|utopia|closure|final|essentialis|buzzword|jargon|neologism|compromise|provisional",
        )
        self._assert_bilingual_prompts(parsed["sections"][5], "I05")

    def test_f11_section6_non_exhaustive_disclaimer_and_sourcing_link(self) -> None:
        _, parsed = self._load_card(5)
        sec6 = parsed["sections"][6]
        self.assertRegex(sec6, r"(?i)非穷尽|非封闭|non-exhaustive|not.*closed|开放")
        self.assertRegex(sec6, r"(?:references/|\.\./)sourcing-protocol\.md")

    def test_f11_section7_schema_and_section8_degradation(self) -> None:
        _, parsed = self._load_card(5)
        sec7 = parsed["sections"][7]
        self.assertRegex(sec7, r"(?i)L5-reframe|reframePrompts|reframings|\"4\"")
        self._assert_section8_platforms(parsed["sections"][8], "I05")

    # ------------------------------------------------------------------
    # F12: Instrument 6 — Dual Electric Monks Isolated Collision Protocol (6)
    # ------------------------------------------------------------------

    def test_f12_metadata_and_eight_section_anatomy(self) -> None:
        _, parsed = self._load_card(6)
        self.assertEqual(parsed["meta"]["instrument_id"], "I06")
        self.assertEqual(str(parsed["meta"]["lens_id"]).lower(), "monks")
        self.assertEqual(parsed["meta"]["canvas_color"], "6")
        self.assertIsInstance(parsed["meta"]["canvas_color"], str)
        self.assertEqual(len(parsed["sections"]), 8)

    def test_f12_three_phase_isolated_collision_protocol(self) -> None:
        text, _ = self._load_card(6)
        ok, errs = validate_electric_monks_protocol(text)
        self.assertTrue(ok, f"I06 Electric Monks protocol incomplete: {errs}")

    def test_f12_phase2_anti_hedging_seal_and_accepted_costs(self) -> None:
        text, _ = self._load_card(6)
        self.assertRegex(text, r"(?i)禁止.*对冲|不得.*对冲|anti-?hedg|on\s+the\s+other\s+hand|另一方面|折中|互不可见")
        self.assertRegex(text, r"(?i)核心论点|coreThesis|core\s+thesis")
        self.assertRegex(text, r"(?i)钢人|steelman")
        self.assertRegex(text, r"(?i)代价|成本|accepted\s*cost")
        self.assertRegex(text, r"(?i)压力边界|失效边界|边界|stress\s*boundary")

    def test_f12_codex_main_agent_reads_first_invariant(self) -> None:
        text, _ = self._load_card(6)
        ok, errs = validate_main_agent_invariant(text)
        self.assertTrue(ok, f"I06 missing Codex main-agent-reads-first invariant: {errs}")

    def test_f12_three_tier_graceful_degradation_ladder(self) -> None:
        _, parsed = self._load_card(6)
        sec8 = parsed["sections"][8]
        self.assertRegex(sec8, r"(?i)subagent|子代理")
        self.assertRegex(sec8, r"(?i)CLI|subprocess|子进程|codex\s+exec")
        self.assertRegex(
            sec8,
            r"(?i)单上下文盲协议|Single-?Context\s+Blind-?Protocol|认知隔离|Quarantine",
        )

    def test_f12_section6_sourcing_and_section7_monk_canvas_schema(self) -> None:
        text, parsed = self._load_card(6)
        sec6 = parsed["sections"][6]
        sec7 = parsed["sections"][7]
        self.assertRegex(sec6, r"(?:references/|\.\./)sourcing-protocol\.md")
        self.assertRegex(sec7, r"(?i)electricMonks|seedQuestion|monkA|monkB|collision")
        self.assertIn("#8C4A27", text.upper())
        self.assertIn("#2C4D75", text.upper())


if __name__ == "__main__":
    unittest.main()
