"""Tier 2 Boundary & Corner Case Tests — M2 Six Dialectical Instrument Cards (F07-F12).

31 tests total: F07 (5), F08 (5), F09 (5), F10 (5), F11 (5), F12 (6).
"""

from __future__ import annotations

import re
import unittest

from helpers.markdown_validator import (
    scan_affirmative_scoreboard,
    strip_fenced_blocks,
    validate_electric_monks_protocol,
    validate_local_markdown_links,
    validate_main_agent_invariant,
)
from helpers.paths import (
    EXACT_INSTRUMENT_HEADINGS,
    INSTRUMENT_SPEC_BY_NUM,
    TargetPaths,
    read_bytes_strict,
    read_utf8_no_bom,
)
from helpers.yaml_validator import NON_FENCED_TODO_RE, validate_instrument_card


def _synthetic_card(
    num: int,
    *,
    fenced: bool = False,
    canvas_color_raw: str | None = None,
    lens_hex_override: str | None = None,
    drop_key: str | None = None,
    drop_heading_idx: int | None = None,
    swap_headings: tuple[int, int] | None = None,
    drift_heading3: bool = False,
    drop_sec6_disclaimer: bool = False,
    drop_sec6_link: bool = False,
) -> str:
    spec = INSTRUMENT_SPEC_BY_NUM[num]
    cc_val = canvas_color_raw if canvas_color_raw is not None else f'"{spec.canvas_color}"'
    lh_val = lens_hex_override if lens_hex_override is not None else spec.lens_color_hex
    meta_lines = [
        ("instrument_id", f'"{spec.instrument_id}"'),
        ("slug", f'"{spec.filename[:-3]}"'),
        ("stage_label", '"Stage Test"'),
        ("lens_id", f'"{spec.lens_id}"' if isinstance(spec.lens_id, str) else str(spec.lens_id)),
        ("lens_color_hex", f'"{lh_val}"'),
        ("canvas_color", cc_val),
        ("primary_operation", '"Dialectical operation"'),
        ("load_condition", '"Load on demand"'),
    ]
    meta_body = "\n".join(f"{k}: {v}" for k, v in meta_lines if k != drop_key)
    if fenced:
        header = f"# Instrument {num}\n\n```yaml\n{meta_body}\n```\n\n"
    else:
        header = f"---\n{meta_body}\n---\n\n# Instrument {num}\n\n"

    headings = list(EXACT_INSTRUMENT_HEADINGS)
    if drift_heading3:
        headings[2] = "## 3. Traps"
    if swap_headings is not None:
        i, j = swap_headings
        headings[i], headings[j] = headings[j], headings[i]

    blocks: list[str] = []
    for idx, h in enumerate(headings):
        if drop_heading_idx is not None and idx == drop_heading_idx:
            continue
        if idx == 5:  # Section 6
            parts = []
            if not drop_sec6_disclaimer:
                parts.append("本清单为开放非穷尽示例（non-exhaustive）。")
            if not drop_sec6_link:
                parts.append("详见 [sourcing-protocol.md](references/sourcing-protocol.md)。")
            body = " ".join(parts) or "Placeholder"
        else:
            body = f"Section {idx + 1} operational detail."
        blocks.append(f"{h}\n\n{body}\n")
    return header + "\n".join(blocks)


class TestTier2InstrumentBoundaries(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def _validate_live(self, num: int) -> tuple[str, dict]:
        spec = INSTRUMENT_SPEC_BY_NUM[num]
        raw = read_bytes_strict(self.paths.instrument_path(num))
        ok, errs, parsed = validate_instrument_card(raw, spec)
        self.assertTrue(ok, f"Live {spec.filename} invalid: {errs}")
        return raw.decode("utf-8"), parsed

    def _check_clean_file(self, num: int) -> None:
        path = self.paths.instrument_path(num)
        _, text = read_utf8_no_bom(path)
        todos = NON_FENCED_TODO_RE.findall(strip_fenced_blocks(text))
        self.assertEqual(todos, [], f"{path.name} has non-fenced TODO: {todos}")
        ok_links, errs_links = validate_local_markdown_links(text, path, self.paths.skill_root)
        self.assertTrue(ok_links, f"{path.name} broken local links: {errs_links}")

    # ------------------------------------------------------------------
    # F07 (I01) Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f07_boundary_canvas_color_strict_string_not_int(self) -> None:
        _, parsed = self._validate_live(1)
        self.assertIs(type(parsed["meta"]["canvas_color"]), str)
        self.assertEqual(parsed["meta"]["canvas_color"], "3")
        spec = INSTRUMENT_SPEC_BY_NUM[1]
        self.assertFalse(validate_instrument_card(_synthetic_card(1, canvas_color_raw="3"), spec)[0])
        self.assertFalse(validate_instrument_card(_synthetic_card(1, canvas_color_raw='"1"'), spec)[0])

    def test_f07_boundary_missing_or_swapped_heading_rejected(self) -> None:
        self._validate_live(1)
        spec = INSTRUMENT_SPEC_BY_NUM[1]
        self.assertFalse(validate_instrument_card(_synthetic_card(1, drop_heading_idx=2), spec)[0])
        self.assertFalse(validate_instrument_card(_synthetic_card(1, swap_headings=(5, 6)), spec)[0])

    def test_f07_boundary_missing_non_exhaustive_disclaimer_or_link_rejected(self) -> None:
        self._validate_live(1)
        spec = INSTRUMENT_SPEC_BY_NUM[1]
        self.assertFalse(validate_instrument_card(_synthetic_card(1, drop_sec6_disclaimer=True), spec)[0])
        self.assertFalse(validate_instrument_card(_synthetic_card(1, drop_sec6_link=True), spec)[0])

    def test_f07_boundary_dictionary_essentialism_trap_and_zero_scoring(self) -> None:
        _, parsed = self._validate_live(1)
        self.assertRegex(parsed["sections"][3], r"(?i)词典|词源|本质|dictionary|essentialis")
        self.assertEqual(scan_affirmative_scoreboard(parsed["sections"][5]), [])

    def test_f07_boundary_zero_todo_and_clean_utf8_no_bom(self) -> None:
        self._check_clean_file(1)

    # ------------------------------------------------------------------
    # F08 (I02) Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f08_boundary_canvas_color_strict_string_2_and_hex(self) -> None:
        _, parsed = self._validate_live(2)
        self.assertIs(type(parsed["meta"]["canvas_color"]), str)
        self.assertEqual(parsed["meta"]["canvas_color"], "2")
        spec = INSTRUMENT_SPEC_BY_NUM[2]
        self.assertFalse(validate_instrument_card(_synthetic_card(2, canvas_color_raw="2"), spec)[0])
        self.assertFalse(validate_instrument_card(_synthetic_card(2, lens_hex_override="#B5432A"), spec)[0])

    def test_f08_boundary_metadata_8_keys_each_required(self) -> None:
        self._validate_live(2)
        spec = INSTRUMENT_SPEC_BY_NUM[2]
        for key in (
            "instrument_id",
            "slug",
            "stage_label",
            "lens_id",
            "lens_color_hex",
            "canvas_color",
            "primary_operation",
            "load_condition",
        ):
            self.assertFalse(
                validate_instrument_card(_synthetic_card(2, drop_key=key), spec)[0],
                f"Dropping required metadata key {key!r} must fail",
            )

    def test_f08_boundary_guards_genetic_fallacy_determinism_and_conspiracy(self) -> None:
        _, parsed = self._validate_live(2)
        sec3 = parsed["sections"][3]
        traps = re.findall(r"(?m)^\s*(?:[-*]|\d+\.)\s+.+", sec3)
        self.assertGreaterEqual(len(traps), 2, "I02 Section 3 needs >= 2 anti-premodern traps")
        self.assertRegex(
            sec3,
            r"(?i)发生学|起源|还原|归因|本质|线性|因果|决定论|genetic\s+fallacy|origin|reductionis|essentialis|determinis|linear",
        )
        self.assertRegex(
            sec3,
            r"(?i)决定论|determinis|阴谋|conspirac|反派|villain|道德|moral|工具论|instrumental|线性|本质",
        )

    def test_f08_boundary_supports_both_frontmatter_and_fenced_yaml_metadata(self) -> None:
        self._validate_live(2)
        spec = INSTRUMENT_SPEC_BY_NUM[2]
        self.assertTrue(validate_instrument_card(_synthetic_card(2, fenced=False), spec)[0])
        self.assertTrue(validate_instrument_card(_synthetic_card(2, fenced=True), spec)[0])
        self.assertFalse(validate_instrument_card("# No metadata block\n## 1. x\n", spec)[0])

    def test_f08_boundary_zero_todo_and_clean_utf8_no_bom(self) -> None:
        self._check_clean_file(2)

    # ------------------------------------------------------------------
    # F09 (I03) Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f09_boundary_canvas_color_string_1_not_swapped_with_l1(self) -> None:
        _, parsed = self._validate_live(3)
        self.assertIs(type(parsed["meta"]["canvas_color"]), str)
        self.assertEqual(parsed["meta"]["canvas_color"], "1")
        spec = INSTRUMENT_SPEC_BY_NUM[3]
        self.assertFalse(validate_instrument_card(_synthetic_card(3, canvas_color_raw='"3"'), spec)[0])
        self.assertFalse(validate_instrument_card(_synthetic_card(3, canvas_color_raw="1"), spec)[0])

    def test_f09_boundary_heading_exactness_rejects_drifted_title(self) -> None:
        self._validate_live(3)
        spec = INSTRUMENT_SPEC_BY_NUM[3]
        self.assertFalse(validate_instrument_card(_synthetic_card(3, drift_heading3=True), spec)[0])

    def test_f09_boundary_rejects_external_moralizing_and_vulgar_compromise(self) -> None:
        _, parsed = self._validate_live(3)
        sec3 = parsed["sections"][3]
        self.assertRegex(sec3, r"(?i)外在|道德|external|moral")
        self.assertRegex(sec3, r"(?i)折中|50/50|compromise|和稀泥|各打五十大板")

    def test_f09_boundary_section7_routes_tensions_to_aporias_not_verdicts(self) -> None:
        _, parsed = self._validate_live(3)
        sec7 = parsed["sections"][7]
        self.assertRegex(sec7, r"(?i)aporia")
        self.assertEqual(scan_affirmative_scoreboard(sec7), [])

    def test_f09_boundary_zero_todo_and_clean_utf8_no_bom(self) -> None:
        self._check_clean_file(3)

    # ------------------------------------------------------------------
    # F10 (I04) Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f10_boundary_canvas_color_string_6_and_hex_2B547E(self) -> None:
        _, parsed = self._validate_live(4)
        self.assertIs(type(parsed["meta"]["canvas_color"]), str)
        self.assertEqual(parsed["meta"]["canvas_color"], "6")
        self.assertEqual(parsed["meta"]["lens_color_hex"].upper(), "#2B547E")
        spec = INSTRUMENT_SPEC_BY_NUM[4]
        self.assertFalse(validate_instrument_card(_synthetic_card(4, canvas_color_raw="6"), spec)[0])
        self.assertFalse(validate_instrument_card(_synthetic_card(4, lens_hex_override="#9A6515"), spec)[0])

    def test_f10_boundary_anti_ad_hominem_validator_catches_omission(self) -> None:
        _, parsed = self._validate_live(4)
        pat = re.compile(r"人身攻击|心理揣测|动机论|ad\s+hominem|psychologiz", re.I)
        self.assertTrue(pat.search(parsed["sections"][3]), "I04 Section 3 missing anti-ad-hominem guardrail")
        self.assertFalse(pat.search("Observe the distinction made by the observer without traps."))

    def test_f10_boundary_guards_against_lacanian_jargon_bullying(self) -> None:
        _, parsed = self._validate_live(4)
        self.assertRegex(parsed["sections"][3], r"(?i)术语|matheme|经院|jargon|RL-5|黑话")

    def test_f10_boundary_rejects_blindspot_free_god_trick_pedestal(self) -> None:
        _, parsed = self._validate_live(4)
        s23 = parsed["sections"][2] + "\n" + parsed["sections"][3]
        self.assertRegex(
            s23,
            r"(?i)上帝视角|全知|God.?Trick|自身.*盲[区点]|本身.*盲[区点]|观察者.*盲[区点]|二阶.*盲[区点]|own\s+blind.?spot|observer'?s?\s+blind.?spot",
        )

    def test_f10_boundary_zero_todo_and_clean_utf8_no_bom(self) -> None:
        self._check_clean_file(4)

    # ------------------------------------------------------------------
    # F11 (I05) Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f11_boundary_canvas_color_string_4_and_hex_7A355B(self) -> None:
        _, parsed = self._validate_live(5)
        self.assertIs(type(parsed["meta"]["canvas_color"]), str)
        self.assertEqual(parsed["meta"]["canvas_color"], "4")
        self.assertEqual(parsed["meta"]["lens_color_hex"].upper(), "#7A355B")
        spec = INSTRUMENT_SPEC_BY_NUM[5]
        self.assertFalse(validate_instrument_card(_synthetic_card(5, canvas_color_raw="4"), spec)[0])
        self.assertFalse(validate_instrument_card(_synthetic_card(5, lens_hex_override="#256B52"), spec)[0])

    def test_f11_boundary_guards_new_dogma_and_empty_neologisms(self) -> None:
        _, parsed = self._validate_live(5)
        sec3 = parsed["sections"][3]
        traps = re.findall(r"(?m)^\s*(?:[-*]|\d+\.)\s+.+", sec3)
        self.assertGreaterEqual(len(traps), 2, "I05 Section 3 needs >= 2 anti-premodern reframing traps")
        self.assertRegex(
            sec3,
            r"(?i)教条|乌托邦|蓝图|封闭|终极|定论|本质|空洞|造词|黑话|术语|折中|dogma|utopia|closure|final|essentialis|buzzword|jargon|neologism|compromise|provisional",
        )

    def test_f11_boundary_outputs_provisional_open_questions_not_final_answer(self) -> None:
        _, parsed = self._validate_live(5)
        s47 = parsed["sections"][4] + "\n" + parsed["sections"][7]
        self.assertRegex(s47, r"(?i)开放.*问题|reframePrompts|provisional|reframed|暂定")
        self.assertEqual(scan_affirmative_scoreboard(s47), [])

    def test_f11_boundary_reflexive_self_check_validator_catches_omission(self) -> None:
        _, parsed = self._validate_live(5)
        pat = re.compile(r"盲区|盲点|循环效应|looping|reflexiv|Hacking|反身", re.I)
        self.assertTrue(pat.search(parsed["sections"][4] + "\n" + parsed["sections"][2]))
        self.assertFalse(pat.search("Propose a new concept and stop."))

    def test_f11_boundary_zero_todo_and_clean_utf8_no_bom(self) -> None:
        self._check_clean_file(5)

    # ------------------------------------------------------------------
    # F12 (I06) Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f12_boundary_rejects_same_frame_pro_con_fake_debate(self) -> None:
        _, parsed = self._validate_live(6)
        s13 = parsed["sections"][2] + "\n" + parsed["sections"][3]
        self.assertRegex(s13, r"(?i)正反|Pro/Con|同一框架|功利|same.?frame|假辩论|伪对立")

    def test_f12_boundary_contaminated_hedging_violation_handling(self) -> None:
        _, parsed = self._validate_live(6)
        s34 = parsed["sections"][3] + "\n" + parsed["sections"][4]
        self.assertRegex(s34, r"(?i)对冲|污染|hedg|contaminat|重跑|驳回|重写|隔离")

    def test_f12_boundary_phase3_forbids_winner_and_50_50_blend(self) -> None:
        text, _ = self._validate_live(6)
        self.assertRegex(text, r"(?i)RL-2|判输赢|胜出|winner|裁决")
        self.assertRegex(text, r"(?i)RL-6|折中|50/50|调和|compromise")

    def test_f12_boundary_three_tier_degradation_validator_catches_missing_tier(self) -> None:
        text, _ = self._validate_live(6)
        self.assertTrue(validate_electric_monks_protocol(text)[0])

        full = (
            "范式拆分 隔离 不可化约 共享前提 代价 压力边界\n"
            "主代理必须自行读取并下发简报\n"
            "Tier 1: 原生 subagent 子代理\n"
            "Tier 2: CLI subprocess codex exec\n"
            "Tier 3: Single-Context Blind-Protocol Fallback 单上下文盲协议 认知隔离\n"
        )
        self.assertTrue(validate_electric_monks_protocol(full)[0])
        for drop_idx in (2, 3, 4):
            lines = full.splitlines()
            del lines[drop_idx]
            self.assertFalse(validate_electric_monks_protocol("\n".join(lines))[0])

    def test_f12_boundary_main_agent_reads_first_validator_catches_omission(self) -> None:
        text, _ = self._validate_live(6)
        self.assertTrue(validate_main_agent_invariant(text)[0])
        self.assertFalse(validate_main_agent_invariant("Delegate reading 06-electric-monks.md to worker A.")[0])

    def test_f12_boundary_canvas_color_string_6_and_exact_monk_hexes(self) -> None:
        text, parsed = self._validate_live(6)
        self.assertIs(type(parsed["meta"]["canvas_color"]), str)
        self.assertEqual(parsed["meta"]["canvas_color"], "6")
        self.assertIn("#8C4A27", text.upper())
        self.assertIn("#2C4D75", text.upper())
        spec = INSTRUMENT_SPEC_BY_NUM[6]
        self.assertFalse(validate_instrument_card(_synthetic_card(6, canvas_color_raw="6"), spec)[0])


if __name__ == "__main__":
    unittest.main()
