"""Tier 2 Boundary & Corner Case Tests — M1 Core Kernel & Platform Metadata (F01-F06).

35 tests total: F01 (9), F02 (5), F03 (5), F04 (5), F05 (5), F06 (6).
Every test applies the Dual-Verification Pattern: validates the live target
under DIALECTICA_TARGET_ROOT AND explicit synthetic boundary pass/fail inputs.
"""

from __future__ import annotations

import re
import unittest

from helpers.markdown_validator import (
    scan_affirmative_compromise,
    scan_affirmative_scoreboard,
    strip_fenced_blocks,
    validate_caddie_routing,
    validate_coaching_continuity,
    validate_local_markdown_links,
    validate_main_agent_invariant,
    validate_red_lines,
    validate_skill_links,
)
from helpers.paths import REQUIRED_NINE_LINKS, TargetPaths, read_bytes_strict, read_utf8_no_bom
from helpers.yaml_validator import (
    NON_FENCED_TODO_RE,
    validate_openai_yaml,
    validate_skill_md,
)


def _minimal_valid_skill(
    *,
    name: str = "dialectica",
    description: str = "Dialectica 非前现代五阶结构化思辨教练，不打分不判输赢，适用于哲学与跨学科思辨训练。Non-premodern dialectical skill.",
    extra_fm: str = "",
    body: str = "# Dialectica\nBody line.\n",
) -> bytes:
    fm = f"---\nname: {name}\ndescription: \"{description}\"\n"
    if extra_fm:
        fm += extra_fm.rstrip("\n") + "\n"
    fm += "---\n"
    return (fm + body).encode("utf-8")


def _minimal_openai_yaml(
    *,
    display_name: str = "Dialectica",
    short_description: str = "Dialectica 非前现代五阶结构化思辨与辩论教练，球童隐形路由与双电子僧侣隔离对撞，不打分不判输赢。Non-premodern dialectical skill.",
    brand_color: str = "#B5432A",
    default_prompt: str = "Use $dialectica to run a non-premodern dialectical analysis.",
    allow_implicit: str = "true",
    extra_iface: str = "",
    extra_top: str = "",
) -> str:
    iface = (
        "interface:\n"
        f'  display_name: "{display_name}"\n'
        f'  short_description: "{short_description}"\n'
        f'  brand_color: "{brand_color}"\n'
        f'  default_prompt: "{default_prompt}"\n'
    )
    if extra_iface:
        iface += extra_iface.rstrip("\n") + "\n"
    pol = f"policy:\n  allow_implicit_invocation: {allow_implicit}\n"
    return iface + pol + extra_top


def _extract_state_blocks(text: str, state_re: str) -> str:
    """Extract matching single-line table rows OR multi-line state bullet/heading blocks."""
    lines = text.splitlines()
    blocks: list[str] = []
    pat = re.compile(state_re, re.I)
    other_state_re = re.compile(
        r"^\s*(?:#{1,6}\s+|[-*]\s+|\d+\.\s+)?(?:\*\*|__)?(?:S[1-7]\b|状态\s*[1-7])", re.I
    )
    n = len(lines)
    i = 0
    while i < n:
        ln = lines[i]
        if not pat.search(ln):
            i += 1
            continue
        stripped = ln.strip()
        if stripped.startswith("|"):
            blocks.append(ln)
            i += 1
            continue
        block = [ln]
        is_heading = bool(re.match(r"^\s*#{1,6}\s+", ln))
        base_indent = len(ln) - len(ln.lstrip(" "))
        is_list_item = bool(re.match(r"^\s*(?:[-*]|\d+\.)\s+", ln))
        j = i + 1
        while j < n and (j - i) < 10:
            nxt = lines[j]
            ns = nxt.strip()
            if re.match(r"^\s*#{1,6}\s+", nxt) or re.match(r"^\s*---+\s*$", nxt):
                break
            if ns and other_state_re.match(nxt) and not pat.search(nxt):
                break
            if not is_heading and is_list_item:
                nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                if ns and nxt_indent <= base_indent and re.match(r"^\s*(?:[-*]|\d+\.)\s+", nxt):
                    break
            block.append(nxt)
            j += 1
        blocks.append("\n".join(block))
        i = j
    return "\n".join(blocks)


class TestTier2KernelBoundaries(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    # ------------------------------------------------------------------
    # F01 Boundaries (9 tests)
    # ------------------------------------------------------------------

    def test_f01_boundary_line_count_149_pass_vs_150_fail(self) -> None:
        live = read_bytes_strict(self.paths.skill_md)
        ok_live, errs_live, _ = validate_skill_md(live, "dialectica")
        self.assertTrue(ok_live, f"Live SKILL.md failed: {errs_live}")

        # 4 header lines + 145 body lines = 149 lines total -> PASS
        doc_149 = _minimal_valid_skill(body="x\n" * 145)
        self.assertEqual(len(doc_149.decode("utf-8").splitlines()), 149)
        ok_149, errs_149, _ = validate_skill_md(doc_149, "dialectica")
        self.assertTrue(ok_149, f"149-line boundary should PASS: {errs_149}")

        # 150 lines with trailing newline -> FAIL
        doc_150_nl = _minimal_valid_skill(body="x\n" * 146)
        ok_150_nl, errs_150_nl, _ = validate_skill_md(doc_150_nl, "dialectica")
        self.assertFalse(ok_150_nl)
        self.assertTrue(any("150" in e for e in errs_150_nl))

        # 150 lines WITHOUT trailing newline -> FAIL
        doc_150_nonl = _minimal_valid_skill(body=("x\n" * 145) + "last_line_150")
        ok_150_nonl, errs_150_nonl, _ = validate_skill_md(doc_150_nonl, "dialectica")
        self.assertFalse(ok_150_nonl)
        self.assertTrue(any("150" in e for e in errs_150_nonl))

    def test_f01_boundary_utf8_bom_and_leading_blank_line_rejected(self) -> None:
        live = read_bytes_strict(self.paths.skill_md)
        self.assertFalse(live.startswith(b"\xef\xbb\xbf"))
        self.assertTrue(live.startswith(b"---\n") or live.startswith(b"---\r\n"))

        bom_doc = b"\xef\xbb\xbf" + _minimal_valid_skill()
        ok_bom, _, _ = validate_skill_md(bom_doc, "dialectica")
        self.assertFalse(ok_bom, "UTF-8 BOM must be rejected")

        blank_doc = b"\n" + _minimal_valid_skill()
        ok_blank, _, _ = validate_skill_md(blank_doc, "dialectica")
        self.assertFalse(ok_blank, "Leading blank line before --- must be rejected")

    def test_f01_boundary_angle_brackets_in_description_rejected(self) -> None:
        ok_live, errs_live, _ = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_live, f"Live SKILL.md failed: {errs_live}")

        for bad_desc in ("Dialectica <150> lines", "Dialectica a > b"):
            ok, errs, _ = validate_skill_md(_minimal_valid_skill(description=bad_desc), "dialectica")
            self.assertFalse(ok, f"Description with angle brackets must fail: {bad_desc}")
            self.assertTrue(any("<" in e or ">" in e for e in errs))

    def test_f01_boundary_compatibility_and_allowed_tools_banned(self) -> None:
        ok_live, errs_live, _ = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_live, f"Live SKILL.md failed: {errs_live}")

        for extra in ('compatibility: "Antigravity & Codex"', 'allowed-tools: "Read"'):
            ok, errs, _ = validate_skill_md(_minimal_valid_skill(extra_fm=extra), "dialectica")
            self.assertFalse(ok, f"Forbidden frontmatter key must fail: {extra}")
            self.assertTrue(any("forbidden" in e.lower() or "unexpected" in e.lower() for e in errs))

    def test_f01_boundary_flow_yaml_and_unquoted_colon_space_rejected(self) -> None:
        ok_live, errs_live, _ = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_live, f"Live SKILL.md failed: {errs_live}")

        bad_cases = [
            _minimal_valid_skill(extra_fm='metadata: {version: "1.0"}'),
            _minimal_valid_skill(extra_fm="metadata: [a, b]"),
            _minimal_valid_skill(extra_fm="metadata:\n  version: 1.0"),
            _minimal_valid_skill(extra_fm="metadata:\n  experimental: true"),
            _minimal_valid_skill(extra_fm="metadata:\n  version: null"),
            b"---\nname:dialectica\ndescription: \"Dialectica\"\n---\n# Body\n",
            b"---\nname: dialectica\ndescription: Dialectica: five-stage method\n---\n# Body\n",
        ]
        for case in bad_cases:
            ok, _, _ = validate_skill_md(case, "dialectica")
            self.assertFalse(ok, f"Flow YAML, non-string metadata, missing colon space, or unquoted ': ' must fail: {case!r}")

    def test_f01_boundary_duplicate_yaml_key_rejected(self) -> None:
        """Pure-Python strict YAML must reject duplicate keys (closing PyYAML silent-overwrite gap)."""
        ok_live, errs_live, _ = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_live, f"Live SKILL.md failed: {errs_live}")

        dup_doc = (
            b"---\n"
            b"name: dialectica\n"
            b"name: dialectica\n"
            b'description: "Dialectica bilingual trigger test"\n'
            b"---\n# Body\n"
        )
        ok_dup, errs_dup, _ = validate_skill_md(dup_doc, "dialectica")
        self.assertFalse(ok_dup, "Duplicate YAML key must be rejected")
        self.assertTrue(any("duplicate" in e.lower() for e in errs_dup))

    def test_f01_boundary_name_regex_and_folder_mismatch_rejected(self) -> None:
        ok_live, errs_live, _ = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_live, f"Live SKILL.md failed: {errs_live}")

        bad_names = ["思辨", "Dialectica", "dia--lectica", "-dialectica", "dialectica-", "a" * 65, "other-skill"]
        for bn in bad_names:
            ok, _, _ = validate_skill_md(_minimal_valid_skill(name=bn), "dialectica")
            self.assertFalse(ok, f"Invalid or mismatched skill name must fail: {bn!r}")

    def test_f01_boundary_non_fenced_todo_rejected_fenced_allowed(self) -> None:
        ok_live, errs_live, _ = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_live, f"Live SKILL.md failed: {errs_live}")

        prose_todo = _minimal_valid_skill(body="# Body\nPlease [TODO: finish this]\n")
        ok_bad, _, _ = validate_skill_md(prose_todo, "dialectica")
        self.assertFalse(ok_bad, "Non-fenced [TODO:...] must fail")

        fenced_todo = _minimal_valid_skill(body="# Body\n```md\n[TODO: example inside fence]\n```\n")
        ok_good, errs_good, _ = validate_skill_md(fenced_todo, "dialectica")
        self.assertTrue(ok_good, f"Fenced [TODO:...] should pass: {errs_good}")

    def test_f01_boundary_description_1024_vs_1025_and_interior_hr(self) -> None:
        ok_live, errs_live, _ = validate_skill_md(read_bytes_strict(self.paths.skill_md), "dialectica")
        self.assertTrue(ok_live, f"Live SKILL.md failed: {errs_live}")

        ok_1024, errs_1024, _ = validate_skill_md(_minimal_valid_skill(description="a" * 1024), "dialectica")
        self.assertTrue(ok_1024, f"1024-char description should pass: {errs_1024}")

        ok_1025, _, _ = validate_skill_md(_minimal_valid_skill(description="a" * 1025), "dialectica")
        self.assertFalse(ok_1025, "1025-char description must fail")

        ok_empty, _, _ = validate_skill_md(_minimal_valid_skill(description="   "), "dialectica")
        self.assertFalse(ok_empty, "Whitespace-only description must fail")

        hr_doc = b"---\nname: dialectica\ndescription: \"abc --- def\"\n---\n# Body\n"
        ok_hr, _, _ = validate_skill_md(hr_doc, "dialectica")
        self.assertFalse(ok_hr, "Interior '---' inside frontmatter must fail strictyaml split")

    # ------------------------------------------------------------------
    # F02 Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f02_boundary_red_line_validator_catches_each_missing_rl(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok_live, errs_live = validate_red_lines(text)
        self.assertTrue(ok_live, f"Live SKILL.md Red Lines failed: {errs_live}")

        full = (
            "RL-1 拒斥本质主义与目的论\n"
            "RL-2 拒斥独断裁判与绝对起点，禁止打分判输赢\n"
            "RL-3 拒斥透明语言观\n"
            "RL-4 拒斥线性道德归因\n"
            "RL-5 拒斥经院式权威压人\n"
            "RL-6 拒斥庸俗折中\n"
            "输出前自检与纠偏恢复。\n"
        )
        self.assertTrue(validate_red_lines(full)[0])
        for idx in range(6):
            lines = full.splitlines()
            del lines[idx]
            ok_mut, _ = validate_red_lines("\n".join(lines))
            self.assertFalse(ok_mut, f"Deleting RL-{idx + 1} must fail validate_red_lines")

    def test_f02_boundary_self_check_validator_catches_omission(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertTrue(validate_red_lines(text)[0])
        no_check = (
            "RL-1 本质主义 目的论\nRL-2 独断裁判 打分\nRL-3 透明语言\n"
            "RL-4 线性道德归因\nRL-5 经院 权威压人\nRL-6 庸俗折中\n"
        )
        ok_mut, _ = validate_red_lines(no_check)
        self.assertFalse(ok_mut, "Omitting pre-output self-check must fail")

    def test_f02_boundary_no_positive_scoring_rubric_leak(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        hits = scan_affirmative_scoreboard(text)
        self.assertEqual(hits, [], f"SKILL.md leaked affirmative scoreboard rubric: {hits}")
        self.assertTrue(
            scan_affirmative_scoreboard("本轮得分 88/100，评分标准：逻辑 50 分"),
            "Scanner must catch affirmative scoring rubric",
        )
        self.assertEqual(
            scan_affirmative_scoreboard("严禁给用户打分（如 8/10 或 88/100）。"),
            [],
            "Negated warning line must not false-fail",
        )

    def test_f02_boundary_no_affirmative_winner_adjudication(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertEqual(scan_affirmative_scoreboard(text), [])
        self.assertTrue(
            scan_affirmative_scoreboard("每轮结束后请裁定胜负并宣布获胜方。"),
            "Scanner must catch affirmative winner adjudication",
        )

    def test_f02_boundary_no_affirmative_vulgar_compromise_directive(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        hits = scan_affirmative_compromise(text)
        self.assertEqual(hits, [], f"SKILL.md leaked affirmative vulgar compromise directive: {hits}")
        self.assertTrue(
            scan_affirmative_compromise("最后请各退一步，给出取折中方案。"),
            "Scanner must catch affirmative compromise directive",
        )

    # ------------------------------------------------------------------
    # F03 Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f03_boundary_caddie_validator_catches_any_missing_state(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok_live, errs_live = validate_caddie_routing(text)
        self.assertTrue(ok_live, f"Live SKILL.md Caddie routing failed: {errs_live}")

        full = (
            "球童隐形路由：每轮仅加载 1-2 个仪器，化用优先，禁止机械罗列五阶。\n"
            "S1 开场\nS2 对抗\nS3 僵局\nS4 塌缩\nS5 复盘\nS6 刻意练习\nS7 跨会话\n"
        )
        self.assertTrue(validate_caddie_routing(full)[0])
        for idx in range(1, 8):
            lines = full.splitlines()
            del lines[idx]
            ok_mut, _ = validate_caddie_routing("\n".join(lines))
            self.assertFalse(ok_mut, f"Deleting S{idx} must fail validate_caddie_routing")

    def test_f03_boundary_stuck_loop_routes_to_monks_or_second_order(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        s3_block = _extract_state_blocks(text, r"\bS3\b|僵局|独断循环|stuck")
        self.assertTrue(s3_block.strip(), "SKILL.md missing S3 / stuck-loop block")
        self.assertRegex(s3_block, r"(?i)06|I06|electric-monks|电子僧侣|04|I04|second-order|二阶")

    def test_f03_boundary_collapse_routes_to_reframe_engine(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        s4_block = _extract_state_blocks(text, r"\bS4\b|塌缩|困惑|collapse")
        self.assertTrue(s4_block.strip(), "SKILL.md missing S4 / collapse block")
        self.assertRegex(s4_block, r"(?i)05|I05|reframe|重构")

    def test_f03_boundary_no_contradictory_always_dump_five_stages(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        for ln in strip_fenced_blocks(text).splitlines():
            if re.search(r"禁止|严禁|不要|绝不|NEVER|forbid", ln, re.I):
                continue
            self.assertNotRegex(ln, r"(?i)每轮必须输出全部五阶|always\s+output\s+all\s+5\s+stages")

    def test_f03_boundary_no_stage_dump_validator_catches_omission(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertTrue(validate_caddie_routing(text)[0])
        bad = "球童隐形路由 1-2 个仪器\nS1 开场\nS2 对抗\nS3 僵局\nS4 塌缩\nS5 复盘\nS6 刻意练习\nS7 跨会话\n"
        self.assertFalse(validate_caddie_routing(bad)[0])

    # ------------------------------------------------------------------
    # F04 Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f04_boundary_coaching_validator_catches_missing_mode(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok_live, errs_live = validate_coaching_continuity(text)
        self.assertTrue(ok_live, f"Live SKILL.md coaching continuity failed: {errs_live}")

        full = (
            "开场\n对抗\n复盘\n刻意练习\n跨会话\n"
            "零打分不判输赢，通过结构诊断与盲区追踪收束为 1-2 个开放问题。\n"
        )
        self.assertTrue(validate_coaching_continuity(full)[0])
        for idx in range(5):
            lines = full.splitlines()
            del lines[idx]
            self.assertFalse(validate_coaching_continuity("\n".join(lines))[0])

    def test_f04_boundary_no_scoreboard_output_template_fields(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        hits = scan_affirmative_scoreboard(text)
        self.assertEqual(hits, [], f"Scoreboard template leak: {hits}")
        self.assertTrue(scan_affirmative_scoreboard("Score: 92\nWinner: User"))

    def test_f04_boundary_deliberate_practice_free_of_grades(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        s6_block = _extract_state_blocks(text, r"\bS6\b|刻意练习|微练习|drill")
        self.assertTrue(s6_block.strip(), "SKILL.md missing S6 deliberate practice block")
        self.assertEqual(scan_affirmative_scoreboard(s6_block), [])

    def test_f04_boundary_reflection_links_to_second_order_or_artifacts(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        s5_block = _extract_state_blocks(text, r"\bS5\b|复盘|reflection")
        self.assertTrue(s5_block.strip(), "SKILL.md missing S5 reflection block")
        self.assertRegex(s5_block, r"(?i)04|I04|二阶|盲区|wiki|lens|画布")

    def test_f04_boundary_no_verdict_refusal_validator_catches_omission(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertTrue(validate_coaching_continuity(text)[0])
        bad = "开场 对抗 复盘 刻意练习 跨会话 结构诊断 盲区 思辨。"
        self.assertFalse(validate_coaching_continuity(bad)[0])

    # ------------------------------------------------------------------
    # F05 Boundaries (5 tests)
    # ------------------------------------------------------------------

    def test_f05_boundary_link_validator_rejects_bad_prefixes(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        ok_live, errs_live = validate_skill_links(text, self.paths.skill_root)
        self.assertTrue(ok_live, f"Live SKILL.md links failed: {errs_live}")

        for bad_link in (
            "[w](/references/wiki-schema.md)",
            "[w](.agents/skills/dialectica/references/wiki-schema.md)",
            "[w](dialectica/references/wiki-schema.md)",
            "[w](../references/wiki-schema.md)",
        ):
            ok_mut, _ = validate_skill_links(text + "\n" + bad_link + "\n", self.paths.skill_root)
            self.assertFalse(ok_mut, f"Bad link prefix must fail: {bad_link}")

    def test_f05_boundary_link_validator_catches_each_missing_of_9_links(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertTrue(validate_skill_links(text, self.paths.skill_root)[0])
        for req in REQUIRED_NINE_LINKS:
            mutated = text.replace(req, "references/placeholder-removed.md")
            ok_mut, _ = validate_skill_links(mutated, self.paths.skill_root)
            self.assertFalse(ok_mut, f"Omitting required link {req} must fail")
        # Replacing a local relative link with an https:// URL or bare unlinked prose must fail (BUG-2 / R2-BUG-A)
        link_target_pat = r"\((?:\./)?references/instruments/04-second-order\.md(?:#[^)\s]*)?(?:\s+\"[^\"]*\")?\)"
        ext_mut = re.sub(
            link_target_pat,
            "(https://evil.example/references/instruments/04-second-order.md)",
            text,
        )
        self.assertNotEqual(ext_mut, text, "Expected to mutate 04-second-order.md link target")
        self.assertFalse(validate_skill_links(ext_mut, self.paths.skill_root)[0])
        unlinked_mut = re.sub(
            r"\[[^\]]*\]" + link_target_pat,
            "references/instruments/04-second-order.md",
            text,
        )
        self.assertNotEqual(unlinked_mut, text, "Expected to unwrap 04-second-order.md markdown link")
        self.assertFalse(validate_skill_links(unlinked_mut, self.paths.skill_root)[0])

    def test_f05_boundary_link_validator_rejects_dangling_target(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertTrue(validate_skill_links(text, self.paths.skill_root)[0])
        ok_mut, _ = validate_skill_links(text + "\n[x](references/missing-file.md)\n", self.paths.skill_root)
        self.assertFalse(ok_mut, "Dangling local link must fail")

    def test_f05_boundary_zero_hardcoded_host_paths_in_skill_md(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        for bad in ("/home/antigravity", "/Users/", "C:\\", "references\\instruments\\"):
            self.assertNotIn(bad, text, f"SKILL.md must not hardcode host path {bad!r}")

    def test_f05_boundary_main_agent_invariant_validator_catches_omission(self) -> None:
        _, text = read_utf8_no_bom(self.paths.skill_md)
        self.assertTrue(validate_main_agent_invariant(text)[0])
        self.assertFalse(validate_main_agent_invariant("Simply spawn subagents for any task.")[0])

    # ------------------------------------------------------------------
    # F06 Boundaries (6 tests)
    # ------------------------------------------------------------------

    def test_f06_boundary_short_description_70_to_180_and_bilingual(self) -> None:
        live = read_bytes_strict(self.paths.openai_yaml)
        ok_live, errs_live, _ = validate_openai_yaml(live)
        self.assertTrue(ok_live, f"Live openai.yaml failed: {errs_live}")

        # 69 chars -> FAIL
        s69 = "思辨教练 Dialectica " + ("a" * 53)
        self.assertEqual(len(s69), 69)
        self.assertFalse(validate_openai_yaml(_minimal_openai_yaml(short_description=s69))[0])

        # 70 chars bilingual -> PASS
        s70 = "思辨教练 Dialectica " + ("a" * 54)
        self.assertEqual(len(s70), 70)
        self.assertTrue(validate_openai_yaml(_minimal_openai_yaml(short_description=s70))[0])

        # 180 chars bilingual -> PASS
        s180 = "思辨教练 Dialectica " + ("a" * 164)
        self.assertEqual(len(s180), 180)
        self.assertTrue(validate_openai_yaml(_minimal_openai_yaml(short_description=s180))[0])

        # 181 chars -> FAIL
        s181 = "思辨教练 Dialectica " + ("a" * 165)
        self.assertEqual(len(s181), 181)
        self.assertFalse(validate_openai_yaml(_minimal_openai_yaml(short_description=s181))[0])

        # 90 chars English-only -> FAIL bilingual check
        en_only = "Dialectica non-premodern dialectical skill for structural critical inquiry and analysis..."
        self.assertEqual(len(en_only), 90)
        self.assertFalse(validate_openai_yaml(_minimal_openai_yaml(short_description=en_only))[0])

    def test_f06_boundary_brand_color_hex_strict_7char(self) -> None:
        self.assertTrue(validate_openai_yaml(read_bytes_strict(self.paths.openai_yaml))[0])
        for bad_color in ("#B54", "B5432A", "red", "#ZZZZZZ", "#000000"):
            self.assertFalse(
                validate_openai_yaml(_minimal_openai_yaml(brand_color=bad_color))[0],
                f"Invalid brand_color must fail: {bad_color!r}",
            )

    def test_f06_boundary_default_prompt_requires_dollar_dialectica(self) -> None:
        self.assertTrue(validate_openai_yaml(read_bytes_strict(self.paths.openai_yaml))[0])
        for bad_prompt in ("Use dialectica without dollar sign", "", "$dialectica " + "x" * 1020):
            self.assertFalse(
                validate_openai_yaml(_minimal_openai_yaml(default_prompt=bad_prompt))[0],
                f"Invalid default_prompt must fail: len={len(bad_prompt)}",
            )

    def test_f06_boundary_allow_implicit_invocation_rejects_false_and_string(self) -> None:
        self.assertTrue(validate_openai_yaml(read_bytes_strict(self.paths.openai_yaml))[0])
        self.assertFalse(validate_openai_yaml(_minimal_openai_yaml(allow_implicit="false"))[0])
        self.assertFalse(validate_openai_yaml(_minimal_openai_yaml(allow_implicit='"true"'))[0])
        no_space = _minimal_openai_yaml().replace(
            "allow_implicit_invocation: true", "allow_implicit_invocation:true"
        )
        self.assertFalse(validate_openai_yaml(no_space)[0])

    def test_f06_boundary_forbidden_icons_and_dependencies_rejected(self) -> None:
        self.assertTrue(validate_openai_yaml(read_bytes_strict(self.paths.openai_yaml))[0])
        self.assertFalse(
            validate_openai_yaml(_minimal_openai_yaml(extra_iface='  icon_small: "./assets/a.png"'))[0]
        )
        self.assertFalse(
            validate_openai_yaml(_minimal_openai_yaml(extra_iface='  icon_large: "../outside.svg"'))[0]
        )
        self.assertFalse(
            validate_openai_yaml(_minimal_openai_yaml(extra_top="dependencies:\n  tools: []\n"))[0]
        )

    def test_f06_boundary_readme_zero_broken_local_links_and_no_todo(self) -> None:
        _, text = read_utf8_no_bom(self.paths.readme_md)
        ok_links, errs_links = validate_local_markdown_links(text, self.paths.readme_md, self.paths.skill_root)
        self.assertTrue(ok_links, f"README.md broken local links: {errs_links}")
        todos = NON_FENCED_TODO_RE.findall(strip_fenced_blocks(text))
        self.assertEqual(todos, [], f"README.md contains non-fenced TODO markers: {todos}")


if __name__ == "__main__":
    unittest.main()
