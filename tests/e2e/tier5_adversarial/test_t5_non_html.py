"""Tier 5 White-Box Adversarial Non-HTML Tests (`T5-NH-01` through `T5-NH-08`).

Covers all 8 non-HTML white-box gaps with live deliverable validation PLUS
isolated anti-vacuity mutation probes inside `chmod 700` temp directories.

CRITICAL INVARIANTS:
- Resolves live deliverables strictly via `TargetPaths.from_env()` (ZERO silent fallback).
- Strictly isolated from synthetic test fixtures (live workspace targets only).
- Zero test skips and zero wall-clock sleeps.
- Every test validates live deliverables FIRST so empty target roots fail loudly.
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import Any

_E2E_DIR = Path(__file__).resolve().parent.parent
if str(_E2E_DIR) not in sys.path:
    sys.path.insert(0, str(_E2E_DIR))

from helpers.canvas_validator import (  # noqa: E402
    _no_duplicate_keys_hook,
    _reject_json_constant,
    has_double_escaped_newline,
    validate_json_canvas_1_0,
)
from helpers.html_static import (  # noqa: E402
    parse_embedded_dialectica_data,
    parse_html_artifact,
)
from helpers.markdown_validator import (  # noqa: E402
    scan_affirmative_compromise,
    scan_affirmative_scoreboard,
    scan_artifact_scoreboard,
    validate_local_markdown_links,
    validate_log_entry,
    validate_obsidian_markdown,
    validate_skill_links,
)
from helpers.paths import (  # noqa: E402
    EXPECTED_DELIVERABLES,
    FOUR_EPISTEMIC_TAGS,
    INSTRUMENT_SPECS,
    TargetPaths,
    read_utf8_no_bom,
    validate_physical_mirror,
)
from helpers.yaml_validator import (  # noqa: E402
    StrictYamlError,
    extract_frontmatter,
    parse_yaml_mapping,
    pyyaml_crosscheck,
    validate_openai_yaml,
    validate_skill_md,
    validate_wiki_frontmatter,
)


def _mkdtemp_700(prefix: str = "teamwork_t5_") -> Path:
    d = Path(tempfile.mkdtemp(prefix=prefix))
    os.chmod(d, 0o700)
    return d


def _extract_fenced_blocks(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for m in re.finditer(r"```([a-zA-Z0-9_-]*)\s*\n(.*?)\n```", text, flags=re.DOTALL):
        out.append((m.group(1).strip().lower(), m.group(2)))
    return out


def _strip_yaml_delimiters(block: str) -> str:
    lines = block.strip().splitlines()
    if lines and re.fullmatch(r"---\s*", lines[0]):
        lines = lines[1:]
    if lines and re.fullmatch(r"(?:---|\.\.\.)\s*", lines[-1]):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _parse_json_strict(raw: str) -> Any:
    return json.loads(
        raw,
        object_pairs_hook=_no_duplicate_keys_hook,
        parse_constant=_reject_json_constant,
    )


def _assert_recursive_type_parity(
    tc: unittest.TestCase,
    label: str,
    left: Any,
    right: Any,
    path: str = "$",
) -> None:
    tc.assertIs(
        type(left),
        type(right),
        f"{label} {path}: type mismatch {type(left).__name__} ({left!r}) != {type(right).__name__} ({right!r})",
    )
    if isinstance(left, dict):
        tc.assertEqual(set(left.keys()), set(right.keys()), f"{label} {path}: key sets differ")
        for k in left:
            _assert_recursive_type_parity(tc, label, left[k], right[k], f"{path}.{k}")
    elif isinstance(left, list):
        tc.assertEqual(len(left), len(right), f"{label} {path}: list lengths differ")
        for idx, (a, b) in enumerate(zip(left, right)):
            _assert_recursive_type_parity(tc, label, a, b, f"{path}[{idx}]")
    else:
        tc.assertEqual(left, right, f"{label} {path}: scalar mismatch {left!r} != {right!r}")


class TestTier5NonHtmlAdversarial(unittest.TestCase):
    """8 white-box adversarial tests covering Non-HTML deliverables & validators."""

    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def test_t5_nh01_mirror_hardlink_empty_dir_hidden_dir_and_inode_isolation(self) -> None:
        """T5-NH-01: Live physical mirror inode isolation + 6 adversarial filesystem probes."""
        ok, errs, details = validate_physical_mirror(
            self.paths.skill_root,
            self.paths.mirror_root,
            check_ancestors_under=self.paths.root,
        )
        self.assertTrue(ok, f"Live physical mirror validation failed: {errs}")
        self.assertEqual(details["canonical_files"], sorted(EXPECTED_DELIVERABLES))
        self.assertEqual(details["mirror_files"], sorted(EXPECTED_DELIVERABLES))
        self.assertEqual(details["canonical_dirs"], details["mirror_dirs"])
        self.assertGreaterEqual(len(details["canonical_dirs"]), 5)

        # Distinct root directory inodes & 28/28 distinct regular-file inodes with st_nlink == 1
        c_root_st = os.lstat(self.paths.skill_root)
        m_root_st = os.lstat(self.paths.mirror_root)
        self.assertNotEqual((c_root_st.st_dev, c_root_st.st_ino), (m_root_st.st_dev, m_root_st.st_ino))

        all_inodes: set[tuple[int, int]] = set()
        for rel in EXPECTED_DELIVERABLES:
            for fp in (self.paths.skill_root / rel, self.paths.mirror_root / rel):
                st = os.lstat(fp)
                self.assertTrue(stat.S_ISREG(st.st_mode), f"Not regular file: {fp}")
                self.assertEqual(st.st_nlink, 1, f"Unexpected st_nlink={st.st_nlink} on {fp}")
                all_inodes.add((st.st_dev, st.st_ino))
        self.assertEqual(len(all_inodes), len(EXPECTED_DELIVERABLES) * 2)

        # Anti-vacuity probes in isolated chmod 700 temp directory
        tmp = _mkdtemp_700("teamwork_t5_nh01_")
        try:
            def _make_pair(name: str) -> tuple[Path, Path, Path]:
                ws = tmp / name
                can = ws / "dialectica"
                mir = ws / ".agents" / "skills" / "dialectica"
                shutil.copytree(self.paths.skill_root, can, symlinks=False)
                shutil.copytree(self.paths.skill_root, mir, symlinks=False)
                return ws, can, mir

            # (a) Hardlinked SKILL.md must fail
            ws_a, can_a, mir_a = _make_pair("hardlink")
            (mir_a / "SKILL.md").unlink()
            os.link(can_a / "SKILL.md", mir_a / "SKILL.md")
            ok_a, errs_a, _ = validate_physical_mirror(can_a, mir_a, check_ancestors_under=ws_a)
            self.assertFalse(ok_a, "Hardlinked SKILL.md escaped validate_physical_mirror")
            self.assertTrue(any("hardlink" in e.lower() or "inode" in e.lower() for e in errs_a), errs_a)

            # (b) Extra empty stale directory in mirror must fail
            ws_b, can_b, mir_b = _make_pair("extra_empty_dir")
            (mir_b / "stale_empty_dir").mkdir()
            ok_b, errs_b, _ = validate_physical_mirror(can_b, mir_b, check_ancestors_under=ws_b)
            self.assertFalse(ok_b, "Extra empty dir in mirror escaped validate_physical_mirror")
            self.assertTrue(any("subdirector" in e.lower() for e in errs_b), errs_b)

            # (c) Hidden dotdir in canonical (even if mirrored) must fail
            ws_c, can_c, mir_c = _make_pair("hidden_dir")
            (can_c / ".hidden_extra").mkdir()
            (mir_c / ".hidden_extra").mkdir()
            ok_c, errs_c, _ = validate_physical_mirror(can_c, mir_c, check_ancestors_under=ws_c)
            self.assertFalse(ok_c, "Hidden dotdir escaped validate_physical_mirror")
            self.assertTrue(any("hidden" in e.lower() or "dotdir" in e.lower() for e in errs_c), errs_c)

            # (d) Identical directory alias validate_physical_mirror(can, can) must fail
            ws_d, can_d, _ = _make_pair("same_dir")
            ok_d, errs_d, _ = validate_physical_mirror(can_d, can_d)
            self.assertFalse(ok_d, "Identical dir alias escaped validate_physical_mirror")
            self.assertTrue(any("distinct" in e.lower() or "identical" in e.lower() for e in errs_d), errs_d)

            # (e) FIFO special file must fail loudly without hanging
            ws_e, can_e, mir_e = _make_pair("fifo")
            os.mkfifo(can_e / "pipe_trap")
            os.mkfifo(mir_e / "pipe_trap")
            ok_e, errs_e, _ = validate_physical_mirror(can_e, mir_e, check_ancestors_under=ws_e)
            self.assertFalse(ok_e, "FIFO special file escaped validate_physical_mirror")
            self.assertTrue(any("non-regular" in e.lower() for e in errs_e), errs_e)

            # (f) Outer symlinked workspace root passes while inner symlinked .agents/skills fails
            ws_real, _, _ = _make_pair("outer_real")
            ws_sym = tmp / "outer_sym"
            os.symlink(ws_real, ws_sym)
            ok_f1, errs_f1, _ = validate_physical_mirror(
                ws_sym / "dialectica",
                ws_sym / ".agents" / "skills" / "dialectica",
                check_ancestors_under=ws_sym,
            )
            self.assertTrue(ok_f1, f"Symlinked outer workspace root falsely failed: {errs_f1}")

            ws_inner, can_i, _ = _make_pair("inner_sym")
            real_skills_store = tmp / "external_skills_store"
            shutil.move(str(ws_inner / ".agents" / "skills"), str(real_skills_store))
            os.symlink(real_skills_store, ws_inner / ".agents" / "skills")
            ok_f2, errs_f2, _ = validate_physical_mirror(
                can_i,
                ws_inner / ".agents" / "skills" / "dialectica",
                check_ancestors_under=ws_inner,
            )
            self.assertFalse(ok_f2, "Symlinked .agents/skills ancestor escaped check_ancestors_under")
            self.assertTrue(any("symlink" in e.lower() for e in errs_f2), errs_f2)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_t5_nh02_all_21_yaml_blocks_unique_key_pyyaml_and_yq_parity(self) -> None:
        """T5-NH-02 & T5-NH-03: All 21 YAML blocks pass UniqueKeySafeLoader, yq, and pure-Python parity + negative probes."""
        yaml_blocks: dict[str, str] = {}

        # 1. SKILL.md frontmatter
        raw_skill, _ = read_utf8_no_bom(self.paths.skill_md)
        fm_skill, _ = extract_frontmatter(raw_skill, reject_interior_triple_dash=True)
        yaml_blocks["SKILL.md:frontmatter"] = fm_skill

        # 2. agents/openai.yaml
        _, openai_txt = read_utf8_no_bom(self.paths.openai_yaml)
        yaml_blocks["agents/openai.yaml"] = openai_txt

        # 3-14. Instruments 01..06 frontmatter + §7 YAML blocks
        for idx in range(1, 7):
            ipath = self.paths.instrument_path(idx)
            iraw, itxt = read_utf8_no_bom(ipath)
            fm_i, _ = extract_frontmatter(iraw, reject_interior_triple_dash=False)
            yaml_blocks[f"{ipath.name}:frontmatter"] = fm_i
            for bidx, (lang, body) in enumerate(_extract_fenced_blocks(itxt)):
                if lang in ("yaml", "yml"):
                    yaml_blocks[f"{ipath.name}:yaml[{bidx}]"] = _strip_yaml_delimiters(body)

        # 15. sourcing-protocol.md frontmatter
        sp_raw, _ = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        fm_sp, _ = extract_frontmatter(sp_raw, reject_interior_triple_dash=False)
        yaml_blocks["sourcing-protocol.md:frontmatter"] = fm_sp

        # 16-21. wiki-schema.md §5.1 + §5.3 YAML blocks
        _, ws_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        for bidx, (lang, body) in enumerate(_extract_fenced_blocks(ws_txt)):
            if lang in ("yaml", "yml"):
                yaml_blocks[f"wiki-schema.md:yaml[{bidx}]"] = _strip_yaml_delimiters(body)

        self.assertEqual(
            len(yaml_blocks),
            21,
            f"Expected exact 21 YAML blocks across skill package, found {len(yaml_blocks)}: {sorted(yaml_blocks)}",
        )

        # Single batched UniqueKeySafeLoader PyYAML cross-check across all 21 blocks
        ok_py, errs_py, py_parsed = pyyaml_crosscheck(yaml_blocks)
        self.assertTrue(ok_py, f"Batched UniqueKeySafeLoader failed: {errs_py}")

        # Pure-Python parse_yaml_mapping + /usr/bin/yq '.' strict recursive type parity across all 21
        for label, ytext in yaml_blocks.items():
            strict_no_flow = label == "SKILL.md:frontmatter"
            pure_parsed = parse_yaml_mapping(ytext, strict_no_flow=strict_no_flow)
            _assert_recursive_type_parity(self, f"PyYAML vs pure-Python ({label})", py_parsed[label], pure_parsed)

            yq_proc = subprocess.run(
                ["/usr/bin/yq", "."],
                input=ytext,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(yq_proc.returncode, 0, f"/usr/bin/yq failed on {label}: {yq_proc.stderr}")
            yq_parsed = _parse_json_strict(yq_proc.stdout)
            _assert_recursive_type_parity(self, f"PyYAML vs yq ({label})", py_parsed[label], yq_parsed)

        # Anti-vacuity probes
        ok_dup, errs_dup, _ = pyyaml_crosscheck({"dup_key": "name: dialectica\nname: evil\n"})
        self.assertFalse(ok_dup, "pyyaml_crosscheck failed to reject duplicate YAML key")
        self.assertTrue(any("duplicate" in e.lower() for e in errs_dup), errs_dup)

        bad_skill_yaml11 = (
            "---\n"
            "name: dialectica\n"
            'description: "Non-premodern dialectical coach without scoring."\n'
            "license: MIT\n"
            "metadata:\n"
            "  active: yes\n"
            "  released: 2026-11-28\n"
            "  code: 0123\n"
            "---\n"
            "# Body\n"
        ).encode("utf-8")
        ok_y11, errs_y11, _ = validate_skill_md(bad_skill_yaml11, run_pyyaml=True)
        self.assertFalse(ok_y11, "validate_skill_md accepted unquoted YAML 1.1 metadata scalars")
        self.assertGreaterEqual(len(errs_y11), 3, f"Expected all 3 metadata scalar errors, got: {errs_y11}")

        # T5-NH-R2-03: license YAML 1.1 scalars, expanded metadata YAML 1.1 forms (incl. empty null), and tab-before-colon
        for bad_lic in ("no", "on", "yes", "2026-11-28", "1:20"):
            bad_lic_doc = (
                "---\n"
                "name: dialectica\n"
                'description: "Non-premodern dialectical coach without scoring."\n'
                f"license: {bad_lic}\n"
                "---\n"
                "# Body\n"
            ).encode("utf-8")
            for use_pyyaml in (False, True):
                ok_l, errs_l, _ = validate_skill_md(bad_lic_doc, run_pyyaml=use_pyyaml)
                self.assertFalse(
                    ok_l,
                    f"validate_skill_md(run_pyyaml={use_pyyaml}) accepted YAML 1.1 license: {bad_lic!r} ({errs_l})",
                )

        bad_meta_extended = (
            "---\n"
            "name: dialectica\n"
            'description: "Non-premodern dialectical coach without scoring."\n'
            "license: MIT\n"
            "metadata:\n"
            "  x: 1:20\n"
            "  y: -0x10\n"
            "  z: 1_000\n"
            "  p: +42\n"
            "  d: .5\n"
            "  w:\n"
            "---\n"
            "# Body\n"
        ).encode("utf-8")
        for use_pyyaml in (False, True):
            ok_me, errs_me, _ = validate_skill_md(bad_meta_extended, run_pyyaml=use_pyyaml)
            self.assertFalse(
                ok_me,
                f"validate_skill_md(run_pyyaml={use_pyyaml}) accepted extended YAML 1.1 metadata scalars",
            )
            self.assertGreaterEqual(len(errs_me), 6, f"Expected >= 6 metadata errors, got: {errs_me}")

        with self.assertRaises(StrictYamlError):
            parse_yaml_mapping('name:\tdialectica\ndescription: "ok"\n', strict_no_flow=True)
        with self.assertRaises(StrictYamlError):
            parse_yaml_mapping('name\t: dialectica\ndescription: "ok"\n', strict_no_flow=True)

        # T5-NH-R3-02: Valid next-line metadata scalar MUST pass (zero FP regression);
        # next-line YAML 1.1 scalars, indented frontmatter, expanded scalars & all unquoted tab positions MUST fail.
        valid_nextline_meta = (
            "---\n"
            "name: dialectica\n"
            'description: "Non-premodern dialectical coach without scoring."\n'
            "license:\n"
            '  "no"\n'
            "metadata:\n"
            "  author:\n"
            "    Dialectica\n"
            "  quoted_bool:\n"
            '    "yes"\n'
            "---\n"
            "# Body\n"
        ).encode("utf-8")
        for use_pyyaml in (False, True):
            ok_nl, errs_nl, _ = validate_skill_md(valid_nextline_meta, run_pyyaml=use_pyyaml)
            self.assertTrue(
                ok_nl,
                f"Valid next-line metadata/quoted scalar falsely rejected (run_pyyaml={use_pyyaml}): {errs_nl}",
            )

        r3_bad_skill_docs = [
            (
                "nextline_license_no",
                "---\nname: dialectica\ndescription: \"Valid coach.\"\nlicense:\n  no\n---\n# Body\n",
            ),
            (
                "nextline_meta_active_yes",
                "---\nname: dialectica\ndescription: \"Valid coach.\"\nlicense: MIT\nmetadata:\n  active:\n    yes\n---\n# Body\n",
            ),
            (
                "indented_fm_license_no_meta_yes_w",
                "---\n  name: dialectica\n  description: \"Valid coach.\"\n  license: no\n  metadata:\n    active: yes\n    w:\n---\n# Body\n",
            ),
            (
                "expanded_yaml11_scalars",
                (
                    "---\nname: dialectica\ndescription: \"Valid coach.\"\nlicense: MIT\n"
                    "metadata:\n"
                    "  a: 5._0\n"
                    "  b: 1:20.\n"
                    "  c: 2026-11-28 12:00:00.123456 -8\n"
                    "  d: 1e5\n"
                    "---\n# Body\n"
                ),
            ),
        ]
        for label, bad_txt in r3_bad_skill_docs:
            for use_pyyaml in (False, True):
                ok_r3, errs_r3, _ = validate_skill_md(bad_txt.encode("utf-8"), run_pyyaml=use_pyyaml)
                self.assertFalse(
                    ok_r3,
                    f"validate_skill_md(run_pyyaml={use_pyyaml}) accepted {label!r} ({errs_r3})",
                )
                if label == "expanded_yaml11_scalars":
                    self.assertGreaterEqual(len(errs_r3), 4, f"Expected >= 4 scalar errors for {label}: {errs_r3}")
                if label == "indented_fm_license_no_meta_yes_w":
                    self.assertGreaterEqual(len(errs_r3), 3, f"Expected >= 3 errors for {label}: {errs_r3}")

        # PyYAML ScannerError tab parity: reject all unquoted tab positions while allowing quoted, comment & block scalar tabs
        for bad_tab_yaml in (
            "a: \tb\n",
            'a: \t"b"\n',
            "a:\n  -\tb\n",
            "a:\n  - \tb\n",
            "a: b\t\n",
            "a: b\t# c\n",
            "a: foo\tbar\n",
            "a: don't\tbar\n",
            "\t# comment\na: 1\n",
            "a: 1\n\t\nb: 2\n",
        ):
            with self.assertRaises(StrictYamlError, msg=f"Unquoted tab accepted: {bad_tab_yaml!r}"):
                parse_yaml_mapping(bad_tab_yaml, strict_no_flow=True)

        for ok_tab_yaml, exp_val in (
            ('a: "hello\tworld"\n', "hello\tworld"),
            ("a: 'foo\tbar'\n", "foo\tbar"),
            ("a: b # comment\ttab\n", "b"),
            ("a: |\n  hello\tworld\n", "hello\tworld\n"),
        ):
            parsed_tab = parse_yaml_mapping(ok_tab_yaml, strict_no_flow=True)
            self.assertEqual(parsed_tab["a"], exp_val, f"Allowed tab case altered: {ok_tab_yaml!r}")

        bad_openai = (
            "interface:\n"
            '  display_name: "Dialectica"\n'
            '  short_description: "Dialectica 非前现代五阶结构化思辨教练：球童隐形路由与双电子僧侣对撞。Non-premodern dialectical skill."\n'
            '  brand_color: "#B5432A"\n'
            '  default_prompt: "Use $dialectica to unpack hidden premises."\n'
            '  unknown_typo_key: "oops"\n'
            "policy:\n"
            "  allow_implicit_invocation: true\n"
            "  allow_implicit_invocations: false\n"
            "unexpected_top: 123\n"
        )
        ok_oa, errs_oa, _ = validate_openai_yaml(bad_openai)
        self.assertFalse(ok_oa, "validate_openai_yaml accepted unknown/typo keys")
        self.assertGreaterEqual(len(errs_oa), 3, f"Expected top/interface/policy key errors, got: {errs_oa}")

    def test_t5_nh03_all_12_embedded_wiki_frontmatter_and_sourcing_frontmatter(self) -> None:
        """T5-NH-02 & T5-NH-03: Sourcing frontmatter + all 12 embedded Wiki YAML blocks + 10 negative probes."""
        # 1. Validate sourcing-protocol.md frontmatter and its relative path references
        sp_raw, _ = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        sp_fm_raw, _ = extract_frontmatter(sp_raw, reject_interior_triple_dash=False)
        sp_fm = parse_yaml_mapping(sp_fm_raw, strict_no_flow=False)
        self.assertEqual(sp_fm.get("protocol_id"), "sourcing-protocol")
        self.assertEqual(sp_fm.get("lens_schema"), "dialectica-lens/v1")
        skill_root_res = self.paths.skill_root.resolve()
        for key in ("parent_skill", "paired_schema"):
            rel_ref = sp_fm.get(key)
            self.assertIsInstance(rel_ref, str, f"sourcing-protocol frontmatter missing {key}")
            resolved = (self.paths.sourcing_protocol_md.parent / rel_ref).resolve()
            self.assertTrue(resolved.is_relative_to(skill_root_res), f"{key} escaped skill_root: {resolved}")
            self.assertTrue(resolved.exists(), f"sourcing-protocol frontmatter {key} dangling: {resolved}")

        # 2. Collect & strictly validate all 12 embedded Wiki YAML blocks (01..06 §7 + wiki-schema §5.1, §5.3)
        wiki_blocks: list[tuple[str, str, bool]] = []
        for idx in range(1, 7):
            ipath = self.paths.instrument_path(idx)
            _, itxt = read_utf8_no_bom(ipath)
            for bidx, (lang, body) in enumerate(_extract_fenced_blocks(itxt)):
                if lang in ("yaml", "yml"):
                    wiki_blocks.append((f"{ipath.name}:yaml[{bidx}]", _strip_yaml_delimiters(body), False))

        _, ws_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        for bidx, (lang, body) in enumerate(_extract_fenced_blocks(ws_txt)):
            if lang in ("yaml", "yml"):
                cleaned = _strip_yaml_delimiters(body)
                is_tpl = "YYYY-MM-DD" in cleaned or "<kebab-slug>" in cleaned
                wiki_blocks.append((f"wiki-schema.md:yaml[{bidx}]", cleaned, is_tpl))

        self.assertEqual(len(wiki_blocks), 12, f"Expected 12 embedded Wiki YAML blocks, got {len(wiki_blocks)}")
        for label, ybody, allow_ph in wiki_blocks:
            ok, errs, _ = validate_wiki_frontmatter(
                ybody,
                allow_placeholders=allow_ph,
                require_dialectica_tag=True,
                check_date_order=True,
            )
            self.assertTrue(ok, f"Embedded Wiki YAML {label} failed strict validation: {errs}")

        # 3. Anti-vacuity: all 10 hostile Wiki frontmatter mutations MUST be rejected
        base_fm = (
            'title: "Test Wiki Page"\n'
            'slug: "test-wiki-page"\n'
            "type: reframing\n"
            "epistemic_status: provisional\n"
            'domain: "AI Governance"\n'
            "lenses:\n"
            "  - L1-semiotic\n"
            "sources:\n"
            '  - "[[src-1]]"\n'
            "created: 2026-11-28\n"
            "updated: 2026-11-28\n"
            "tags:\n"
            "  - dialectica\n"
        )
        ok_base, errs_base, _ = validate_wiki_frontmatter(base_fm, require_dialectica_tag=True, check_date_order=True)
        self.assertTrue(ok_base, f"Base test frontmatter should pass: {errs_base}")

        hostile_cases = [
            ("uppercase_Score", base_fm + "Score: 95\n"),
            ("confidence_key", base_fm + "confidence: 0.92\n"),
            ("empty_lenses", base_fm.replace("lenses:\n  - L1-semiotic\n", "lenses: []\n")),
            ("duplicate_lenses", base_fm.replace("  - L1-semiotic\n", "  - L1-semiotic\n  - L1-semiotic\n")),
            ("invalid_calendar_date", base_fm.replace("created: 2026-11-28", "created: 2026-02-31")),
            ("updated_before_created", base_fm.replace("updated: 2026-11-28", "updated: 2026-11-01")),
            ("hash_prefix_tag", base_fm + '  - "#bad-hash"\n'),
            ("space_in_tag", base_fm + '  - "tag space"\n'),
            ("bool_in_tags", base_fm + "  - true\n"),
            ("int_in_sources", base_fm.replace('  - "[[src-1]]"\n', "  - 12345\n")),
            ("unhashable_dict_in_lenses", base_fm.replace("  - L1-semiotic\n", "  - key: val\n")),
        ]
        for name, mutant_yaml in hostile_cases:
            ok_m, errs_m, _ = validate_wiki_frontmatter(
                mutant_yaml, require_dialectica_tag=True, check_date_order=True
            )
            self.assertFalse(ok_m, f"Hostile Wiki frontmatter mutant {name!r} escaped validator! errs={errs_m}")

        # T5-NH-R3-02: invalid UTF-8 bytes must return clean validation error (zero unhandled UnicodeDecodeError)
        ok_bad_utf8, errs_bad_utf8, _ = validate_wiki_frontmatter(b"\xff\xfeinvalid")
        self.assertFalse(ok_bad_utf8)
        self.assertTrue(any("utf-8" in e.lower() for e in errs_bad_utf8), errs_bad_utf8)

    def test_t5_nh04_all_8_canvas_docs_and_12_adversarial_canvas_mutants(self) -> None:
        """T5-NH-03 & T5-NH-04: sample-dialectica.canvas + 7 embedded Canvas snippets + all 12 Canvas mutants."""
        # 1. Validate live sample-dialectica.canvas
        sample_raw, sample_txt = read_utf8_no_bom(self.paths.sample_canvas)
        ok_s, errs_s, sample_data = validate_json_canvas_1_0(
            sample_raw, require_cjk_width=True, min_margin_px=40
        )
        self.assertTrue(ok_s, f"sample-dialectica.canvas failed hardened validator: {errs_s}")

        # Verify file node subpaths in sample-dialectica.canvas match real headings in wiki-schema.md §5.3
        _, ws_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        file_nodes = [n for n in sample_data["nodes"] if n.get("type") == "file"]
        self.assertGreaterEqual(len(file_nodes), 2)
        for fn in file_nodes:
            sp = fn.get("subpath")
            self.assertTrue(sp and sp.startswith("#"), f"Expected #subpath on {fn}")
            heading_needle = "## " + sp[1:]
            self.assertIn(
                heading_needle,
                ws_txt,
                f"sample-dialectica.canvas file subpath {sp!r} missing corresponding heading {heading_needle!r} in wiki-schema.md",
            )

        # 2. Extract and validate all 7 embedded Canvas snippets (01..06 §7 + wiki-schema §7.4)
        embedded_canvases: list[tuple[str, str]] = []
        for idx in range(1, 7):
            ipath = self.paths.instrument_path(idx)
            _, itxt = read_utf8_no_bom(ipath)
            for bidx, (lang, body) in enumerate(_extract_fenced_blocks(itxt)):
                if lang == "json":
                    parsed = _parse_json_strict(body)
                    if isinstance(parsed, dict) and "nodes" in parsed and "edges" in parsed:
                        embedded_canvases.append((f"{ipath.name}:canvas[{bidx}]", body))
        for bidx, (lang, body) in enumerate(_extract_fenced_blocks(ws_txt)):
            if lang == "json":
                parsed = _parse_json_strict(body)
                if isinstance(parsed, dict) and "nodes" in parsed and "edges" in parsed:
                    embedded_canvases.append((f"wiki-schema.md:canvas[{bidx}]", body))

        self.assertEqual(len(embedded_canvases), 7, f"Expected 7 embedded Canvas snippets, got {len(embedded_canvases)}")
        for label, raw_json in embedded_canvases:
            ok_c, errs_c, _ = validate_json_canvas_1_0(raw_json, require_cjk_width=True, min_margin_px=40)
            self.assertTrue(ok_c, f"Embedded Canvas snippet {label} failed hardened validator: {errs_c}")

        # 3. Anti-vacuity: ALL 12 adversarial JSON Canvas 1.0 mutants MUST be rejected
        base = {
            "nodes": [
                {"id": "0000000000000001", "type": "group", "x": 0, "y": 0, "width": 600, "height": 400, "color": "5", "label": "G1"},
                {"id": "0000000000000002", "type": "text", "x": 40, "y": 60, "width": 460, "height": 200, "color": "3", "text": "思辨内容测试"},
                {"id": "0000000000000003", "type": "text", "x": 700, "y": 60, "width": 460, "height": 200, "color": "2", "text": "另一张思辨卡片"},
            ],
            "edges": [
                {"id": "00000000000000e1", "fromNode": "0000000000000002", "toNode": "0000000000000003", "fromSide": "right", "toSide": "left", "fromEnd": "none", "toEnd": "arrow", "color": "3"},
            ],
        }
        ok_b, errs_b, _ = validate_json_canvas_1_0(json.dumps(base, ensure_ascii=False))
        self.assertTrue(ok_b, f"Clean base canvas should pass: {errs_b}")

        mutants: list[tuple[str, str]] = []

        # M1: self-loop edge
        m1 = copy.deepcopy(base)
        m1["edges"].append({"id": "00000000000000e2", "fromNode": "0000000000000002", "toNode": "0000000000000002"})
        mutants.append(("self_loop_edge", json.dumps(m1, ensure_ascii=False)))

        # M2: duplicate JSON keys
        mutants.append((
            "duplicate_json_keys",
            '{"nodes":[{"id":"bad","id":"0000000000000002","type":"text","x":0,"y":0,"width":460,"height":200,"color":1,"color":"3","text":"hi"}],"edges":[]}',
        ))

        # M3: identical overlapping groups
        m3 = copy.deepcopy(base)
        m3["nodes"].insert(1, {"id": "0000000000000010", "type": "group", "x": 0, "y": 0, "width": 600, "height": 400, "label": "G2"})
        mutants.append(("identical_overlapping_groups", json.dumps(m3, ensure_ascii=False)))

        # M4: partially overlapping sibling groups
        m4 = copy.deepcopy(base)
        m4["nodes"].insert(1, {"id": "0000000000000011", "type": "group", "x": 500, "y": 0, "width": 600, "height": 400, "label": "G2"})
        mutants.append(("partial_overlapping_groups", json.dumps(m4, ensure_ascii=False)))

        # M5: child straddling group border
        m5 = copy.deepcopy(base)
        m5["nodes"][1]["x"] = 400  # 400 + 460 = 860 > 600
        m5["nodes"].pop(2)
        m5["edges"] = []
        mutants.append(("straddling_group_border", json.dumps(m5, ensure_ascii=False)))

        # M6: zero group top padding covering group header label
        m6 = copy.deepcopy(base)
        m6["nodes"][1]["y"] = 0
        mutants.append(("zero_group_top_padding", json.dumps(m6, ensure_ascii=False)))

        # M7: external node 5px from group (< 40px)
        m7 = copy.deepcopy(base)
        m7["nodes"][2]["x"] = 605
        mutants.append(("external_card_5px_from_group", json.dumps(m7, ensure_ascii=False)))

        # M8: whitespace-only text
        m8 = copy.deepcopy(base)
        m8["nodes"][1]["text"] = "   \n  "
        mutants.append(("whitespace_only_text", json.dumps(m8, ensure_ascii=False)))

        # M9: short CJK (<15 chars) width < 420px
        m9 = copy.deepcopy(base)
        m9["nodes"][1]["text"] = "核心张力：中立工具论"
        m9["nodes"][1]["width"] = 120
        mutants.append(("short_cjk_120px_width", json.dumps(m9, ensure_ascii=False)))

        # M10: path-traversal file & blank subpath
        m10 = copy.deepcopy(base)
        m10["nodes"].append({"id": "0000000000000004", "type": "file", "x": 1220, "y": 60, "width": 440, "height": 200, "file": "../../../etc/passwd", "subpath": "#   "})
        mutants.append(("traversal_file_and_blank_subpath", json.dumps(m10, ensure_ascii=False)))

        # M11: javascript: link URL
        m11 = copy.deepcopy(base)
        m11["nodes"].append({"id": "0000000000000005", "type": "link", "x": 1220, "y": 60, "width": 440, "height": 200, "url": "javascript:alert(1)"})
        mutants.append(("javascript_link_url", json.dumps(m11, ensure_ascii=False)))

        # M12: orphan backgroundStyle without background
        m12 = copy.deepcopy(base)
        m12["nodes"][0]["backgroundStyle"] = "cover"
        mutants.append(("orphan_backgroundStyle", json.dumps(m12, ensure_ascii=False)))

        # M13-M16 (T5-NH-R2-01): punctuation-preceded \\n in text, literal \\n in group/edge labels, invalid URL port
        m13 = copy.deepcopy(base)
        m13["nodes"][1]["text"] = "Line 1.\\nsecond line in English"
        mutants.append(("punct_preceded_bs_n_text", json.dumps(m13, ensure_ascii=False)))

        m14 = copy.deepcopy(base)
        m14["nodes"][0]["label"] = "材料来源\\n语境"
        mutants.append(("group_label_bs_n", json.dumps(m14, ensure_ascii=False)))

        m15 = copy.deepcopy(base)
        m15["edges"][0]["label"] = "Edge1\\nEdge2"
        mutants.append(("edge_label_bs_n", json.dumps(m15, ensure_ascii=False)))

        m16 = copy.deepcopy(base)
        m16["nodes"].append({"id": "0000000000000006", "type": "link", "x": 1220, "y": 60, "width": 440, "height": 200, "url": "https://example.com:99999/test"})
        mutants.append(("invalid_port_99999", json.dumps(m16, ensure_ascii=False)))

        m17 = copy.deepcopy(base)
        m17["nodes"].append({"id": "0000000000000007", "type": "link", "x": 1220, "y": 60, "width": 440, "height": 200, "url": "https://example.com:abc/test"})
        mutants.append(("invalid_port_abc", json.dumps(m17, ensure_ascii=False)))

        for mname, payload in mutants:
            ok_m, errs_m, _ = validate_json_canvas_1_0(payload, require_cjk_width=True, min_margin_px=40)
            self.assertFalse(ok_m, f"Adversarial Canvas mutant {mname!r} escaped hardened validator! errs={errs_m}")

        # Direct anti-vacuity checks on has_double_escaped_newline (T5-NH-R2-01 + T5-NH-R3-03 + T5-UI-R3-01)
        for corrupt_txt in (
            "Line 1.\\nsecond line",
            "Hello!\\nworld",
            "第一行\\nnext line",
            "中文。\\nmore text",
            "Option A:\\nnext line broken",
            "Cost $50.\\nsecond line costs $100",
            "Monk A:\\n核心命题\\n自承代价",
            "方案A:\\n第一段内容\\n第二段内容",
            "Monk B:\\nThesis.\\nCost.",
            "Option A:\\nline1\\nline2",
            "A:\\n1\\n2",
            "观点A:\\n第一行\\n第二行",
            "```a```\nCorrupt line one\\nline two\n```",
            "```foo`bar\nCorrupt\\nline\n```",
        ):
            self.assertTrue(
                has_double_escaped_newline(corrupt_txt),
                f"Corrupt double-escaped newline escaped has_double_escaped_newline: {corrupt_txt!r}",
            )
        for legit_txt in (
            "Path: C:\\new\\test",
            "路径C:\\n1\\test合法",
            "路径 C:\\new\\n\\test 合法",
            "File C:\\notes.txt",
            "Backup C:\\new\\notes.txt",
            "Gradient $\\nabla f = 0$",
            "Bare \\nabla f = 0",
            "公式 \\nabla_x f = 0",
            "公式 \\nabla方程",
            "Frequency $\\nu = 0.5$",
            "Membership $S \\ni x$",
            "Approx $a \\napprox b$ and $a \\ncong b$ and \\nobreak",
            "Use `\\n` for newline",
            "```python\ns = '\\n'\n````",
            "~~~python\ns = '\\n'\n~~~~",
        ):
            self.assertFalse(
                has_double_escaped_newline(legit_txt),
                f"Legitimate path/LaTeX/code falsely flagged by has_double_escaped_newline: {legit_txt!r}",
            )

        # Full canvas mutant for Monk A:\n核心命题\n自承代价 & 方案A:\n第一段内容\n第二段内容 (T5-NH-R3-03)
        for lbl_name, lbl_txt in (
            ("monk_a_colon_bsn", "Monk A:\\n核心命题\\n自承代价"),
            ("zh_colon_bsn", "方案A:\\n第一段内容\\n第二段内容"),
        ):
            m_lbl = copy.deepcopy(base)
            m_lbl["nodes"][1]["text"] = lbl_txt
            ok_lbl, _, _ = validate_json_canvas_1_0(json.dumps(m_lbl, ensure_ascii=False))
            self.assertFalse(ok_lbl, f"Label+\\n Canvas mutant {lbl_name!r} escaped validate_json_canvas_1_0")

    def test_t5_nh05_embedded_lens_json_and_i06_toml_bash_anti_hedging(self) -> None:
        """T5-NH-03: All 8 non-Canvas JSON snippets, I06 TOML, all 6 Bash blocks, Sealed Brief & Anti-Hedging."""
        non_canvas_jsons: list[tuple[str, Any]] = []
        toml_blocks: list[tuple[str, str]] = []
        bash_blocks: list[tuple[str, str]] = []

        # Collect from 01..06
        for idx in range(1, 7):
            ipath = self.paths.instrument_path(idx)
            _, itxt = read_utf8_no_bom(ipath)
            for bidx, (lang, body) in enumerate(_extract_fenced_blocks(itxt)):
                if lang == "json":
                    parsed = _parse_json_strict(body)
                    if not (isinstance(parsed, dict) and "nodes" in parsed and "edges" in parsed):
                        non_canvas_jsons.append((f"{ipath.name}:json[{bidx}]", parsed))
                elif lang == "toml":
                    toml_blocks.append((f"{ipath.name}:toml[{bidx}]", body))
                elif lang in ("bash", "sh"):
                    bash_blocks.append((f"{ipath.name}:bash[{bidx}]", body))

        # Collect from sourcing-protocol.md, wiki-schema.md, README.md
        for doc_p in (self.paths.sourcing_protocol_md, self.paths.wiki_schema_md, self.paths.readme_md):
            _, dtxt = read_utf8_no_bom(doc_p)
            for bidx, (lang, body) in enumerate(_extract_fenced_blocks(dtxt)):
                if lang == "json":
                    parsed = _parse_json_strict(body)
                    if not (isinstance(parsed, dict) and "nodes" in parsed and "edges" in parsed):
                        non_canvas_jsons.append((f"{doc_p.name}:json[{bidx}]", parsed))
                elif lang in ("bash", "sh"):
                    bash_blocks.append((f"{doc_p.name}:bash[{bidx}]", body))

        self.assertEqual(len(non_canvas_jsons), 8, f"Expected 8 non-Canvas JSON blocks, got {len(non_canvas_jsons)}")
        self.assertEqual(len(toml_blocks), 1, f"Expected 1 TOML block, got {len(toml_blocks)}")
        self.assertEqual(len(bash_blocks), 6, f"Expected 6 Bash blocks, got {len(bash_blocks)}")

        # Validate 01..05 §7 annotation JSON offsets & epistemic tags
        for idx in range(1, 6):
            spec = INSTRUMENT_SPECS[idx - 1]
            entry = next(p for lbl, p in non_canvas_jsons if lbl.startswith(spec.filename))
            ann = entry["annotation"]
            self.assertEqual(ann["lens"], spec.lens_id)
            self.assertEqual(
                ann["endOffset"] - ann["startOffset"],
                len(ann["quote"]),
                f"{spec.filename} §7 endOffset - startOffset != len(quote)",
            )
            for src in ann.get("sources", []):
                self.assertIn(src["status"], FOUR_EPISTEMIC_TAGS)

        # Validate sourcing-protocol.md §5.3 sources[] covers all 4 epistemic tags
        sp_json = next(p for lbl, p in non_canvas_jsons if lbl.startswith("sourcing-protocol.md"))
        sp_statuses = {s["status"] for s in sp_json["sources"]}
        self.assertEqual(sp_statuses, set(FOUR_EPISTEMIC_TAGS))

        # Validate 06-electric-monks.md §8 TOML via stdlib tomllib
        toml_label, toml_body = toml_blocks[0]
        toml_data = tomllib.loads(toml_body)
        self.assertGreaterEqual(toml_data["agents"]["max_threads"], 2, toml_label)
        self.assertGreaterEqual(toml_data["agents"]["max_depth"], 1, toml_label)

        # Validate all 6 Bash blocks with `bash -n`
        for blabel, bbody in bash_blocks:
            proc = subprocess.run(
                ["bash", "-n"],
                input=bbody,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"bash -n failed on {blabel}: {proc.stderr}")

        # Validate I06 §8 Tier 2 Bash safety flags
        i06_bash = next(b for lbl, b in bash_blocks if lbl.startswith("06-electric-monks.md"))
        for required_tok in ("--ephemeral", "mktemp -d", "chmod 700", "trap 'rm -rf -- \"$TMP_MONKS\"' EXIT"):
            self.assertIn(required_tok, i06_bash, f"I06 §8 Bash missing {required_tok!r}")
        self.assertNotIn("--resume", i06_bash)
        self.assertNotIn("exec resume", i06_bash)

        # Validate I06 §8 Sealed Brief & Antigravity JSON contain ZERO paired labels
        _, i06_txt = read_utf8_no_bom(self.paths.instrument_path(6))
        sealed_m = re.search(r"```text\s*\n(ROLE: Standalone Dialectical.*?)\n```", i06_txt, re.S)
        self.assertIsNotNone(sealed_m, "Missing Sealed Brief text block in 06-electric-monks.md")
        sealed_brief = sealed_m.group(1)
        ag_json = next(p for lbl, p in non_canvas_jsons if lbl.startswith("06-electric-monks.md") and "parallel_turn_calls" in p)
        ag_calls_str = json.dumps(ag_json["parallel_turn_calls"], ensure_ascii=False)
        paired_labels_re = re.compile(r"\b(?:Monk\s*[AB]|Side\s*[AB]|Opposing\s+Agent)\b|电子僧侣[甲乙]", re.I)
        self.assertIsNone(paired_labels_re.search(sealed_brief), "Paired label leaked into Sealed Brief")
        self.assertIsNone(paired_labels_re.search(ag_calls_str), "Paired label leaked into Antigravity dispatch calls")

        # Validate I06 §7 & all 3 Demo presets Monk A/B contain ZERO Bilingual Forbidden Bridge Phrases
        en_bridge = ("however", "on the other hand", "both sides", "balance", "middle ground", "to be fair", "admittedly", "valid point", "best of both worlds", "nuanced compromise")
        zh_bridge = ("然而另一方面", "另一方面", "折中", "综合来看", "双方都有道理", "有利有弊", "寻找平衡点", "不可否认对方", "取长补短", "兼顾两者")

        def _find_hedging(monk_obj: dict[str, Any]) -> list[str]:
            blob = " ".join(
                [
                    str(monk_obj.get("coreThesis", "")),
                    " ".join(monk_obj.get("steelmanMoves", [])),
                    " ".join(monk_obj.get("acceptedCosts", [])),
                    str(monk_obj.get("stressBoundary", "")),
                ]
            )
            hits: list[str] = []
            for p in en_bridge:
                if re.search(rf"\b{re.escape(p)}\b", blob, re.I):
                    hits.append(p)
            for p in zh_bridge:
                if p in blob:
                    hits.append(p)
            return hits

        i06_monks = next(p["electricMonks"] for lbl, p in non_canvas_jsons if lbl.startswith("06-electric-monks.md") and "electricMonks" in p)
        self.assertEqual(_find_hedging(i06_monks["monkA"]), [], "I06 §7 monkA hedged")
        self.assertEqual(_find_hedging(i06_monks["monkB"]), [], "I06 §7 monkB hedged")

        demo_data = parse_embedded_dialectica_data(parse_html_artifact(self.paths.demo_html))
        self.assertGreaterEqual(len(demo_data["cases"]), 3)
        for case in demo_data["cases"]:
            em = case["electricMonks"]
            self.assertEqual(_find_hedging(em["monkA"]), [], f"Demo {case['id']} monkA hedged")
            self.assertEqual(_find_hedging(em["monkB"]), [], f"Demo {case['id']} monkB hedged")

        # Anti-vacuity checks
        with self.assertRaises(tomllib.TOMLDecodeError):
            tomllib.loads("[agents\nmax_threads = 2\n")
        with self.assertRaises(ValueError):
            _parse_json_strict('{"a": 1, "a": 2}')
        self.assertIn("--resume", "codex exec --resume old_id")
        self.assertTrue(_find_hedging({"coreThesis": "On the other hand, 双方都有道理，应该折中。"}))

    def test_t5_nh06_caddie_s1_s7_bijection_and_link_containment(self) -> None:
        """T5-NH-05 & T5-NH-06: Exact S1-S7 Caddie routing bijection + strict skill_root link containment."""
        _, skill_txt = read_utf8_no_bom(self.paths.skill_md)

        # Parse SKILL.md §4 S1-S7 table rows to derive expected states per instrument & wiki-schema
        expected_by_inst: dict[str, set[str]] = {f"0{i}": set() for i in range(1, 7)}
        expected_wiki: set[str] = set()
        for line in skill_txt.splitlines():
            m = re.match(r"^\|\s*\*\*(S[1-7])\b[^|]*\|[^|]*\|([^|]+)\|", line)
            if not m:
                continue
            state_id = m.group(1)
            load_col = m.group(2)
            if "01`–`06" in load_col or "01-06" in load_col or "01..06" in load_col:
                for k in expected_by_inst:
                    expected_by_inst[k].add(state_id)
            else:
                for num in re.findall(r"\b(0[1-6])\b", load_col):
                    expected_by_inst[num].add(state_id)
            if "Wiki" in load_col:
                expected_wiki.add(state_id)

        self.assertEqual(
            expected_by_inst,
            {
                "01": {"S1", "S4", "S6"},
                "02": {"S1", "S2", "S6"},
                "03": {"S2", "S6"},
                "04": {"S3", "S5", "S6"},
                "05": {"S4", "S6", "S7"},
                "06": {"S3", "S6"},
            },
        )
        self.assertEqual(expected_wiki, {"S5", "S7"})

        def _extract_states(s: str) -> set[str]:
            return set(re.findall(r"\bS[1-7]\b", s))

        # Verify exact set equality in frontmatter load_condition AND §1 Caddie Routing Position
        for idx in range(1, 7):
            key = f"0{idx}"
            ipath = self.paths.instrument_path(idx)
            iraw, itxt = read_utf8_no_bom(ipath)
            fm_raw, _ = extract_frontmatter(iraw, reject_interior_triple_dash=False)
            fm = parse_yaml_mapping(fm_raw, strict_no_flow=False)
            lc_states = _extract_states(str(fm.get("load_condition", "")))
            self.assertEqual(
                lc_states,
                expected_by_inst[key],
                f"{ipath.name} frontmatter load_condition states {lc_states} != SKILL.md {expected_by_inst[key]}",
            )
            sec1_m = re.search(r"## 1\. 触发信号.*?(?=## 2\.)", itxt, re.S)
            self.assertIsNotNone(sec1_m)
            # Extract the Caddie Routing Position subsection before trigger list
            caddie_sub = re.split(r"###\s+五类|###\s+六类|###\s+四类", sec1_m.group(0))[0]
            sec1_states = _extract_states(caddie_sub)
            self.assertEqual(
                sec1_states,
                expected_by_inst[key],
                f"{ipath.name} §1 Caddie Routing Position states {sec1_states} != SKILL.md {expected_by_inst[key]}",
            )

        _, ws_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        ws_intro = "\n".join(ws_txt.splitlines()[:10])
        self.assertEqual(_extract_states(ws_intro), expected_wiki)

        # Verify ALL local Markdown links across ALL 11 .md files resolve strictly INSIDE skill_root
        md_docs = [self.paths.skill_root / rel for rel in EXPECTED_DELIVERABLES if rel.endswith(".md")]
        self.assertEqual(len(md_docs), 11)
        for doc_p in md_docs:
            _, dtxt = read_utf8_no_bom(doc_p)
            ok_l, errs_l = validate_local_markdown_links(dtxt, doc_p, self.paths.skill_root)
            self.assertTrue(ok_l, f"Link containment failed in {doc_p.name}: {errs_l}")

        # Anti-vacuity: swapped S2->S7 fails bijection, and ../../OUTSIDE_SECRET.md fails containment
        swapped = "对抗深化（S7）、刻意练习（S6）"
        self.assertNotEqual(_extract_states(swapped), expected_by_inst["03"])

        tmp = _mkdtemp_700("teamwork_t5_nh06_")
        try:
            outside_secret = tmp / "OUTSIDE_SECRET.md"
            outside_secret.write_text("secret\n", encoding="utf-8")
            fake_skill = tmp / "ws" / "dialectica"
            (fake_skill / "references" / "instruments").mkdir(parents=True)
            (fake_skill / "SKILL.md").write_text("# Skill\n", encoding="utf-8")
            doc_file = fake_skill / "references" / "wiki-schema.md"
            doc_file.write_text("See [leak](../../../OUTSIDE_SECRET.md).\n", encoding="utf-8")
            ok_esc, errs_esc = validate_local_markdown_links(doc_file.read_text("utf-8"), doc_file, fake_skill)
            self.assertFalse(ok_esc, "Path traversal link escaping skill_root was NOT rejected")
            self.assertTrue(any("escaping" in e.lower() or "traversal" in e.lower() for e in errs_esc), errs_esc)

            # T5-NH-R2-04: escape-and-reenter traversal ../../../dialectica/SKILL.md MUST be rejected
            inst_doc = fake_skill / "references" / "instruments" / "01-semiotic-unpack.md"
            inst_doc.write_text("See [reenter](../../../dialectica/SKILL.md).\n", encoding="utf-8")
            ok_re, errs_re = validate_local_markdown_links(inst_doc.read_text("utf-8"), inst_doc, fake_skill)
            self.assertFalse(ok_re, "Escape-and-reenter traversal ../../../dialectica/SKILL.md was NOT rejected")
            self.assertTrue(any("escaping" in e.lower() or "traversal" in e.lower() for e in errs_re), errs_re)

            # T5-NH-R3-01: CommonMark single-quoted title, paren title, angle-bracket & ref-style link escapes MUST fail
            (fake_skill / "references" / "sourcing-protocol.md").write_text("# Sourcing\n", encoding="utf-8")
            for cm_label, cm_body in (
                ("single_quoted_title", "See [leak](../../../OUTSIDE_SECRET.md 'escape').\n"),
                ("paren_title", "See [leak](../../../OUTSIDE_SECRET.md (escape)).\n"),
                ("angle_bracket_reenter", "See [leak](<../../../dialectica/SKILL.md>).\n"),
                ("ref_style_def", "See [leak][r].\n\n[r]: ../../../OUTSIDE_SECRET.md\n"),
            ):
                ok_cm, errs_cm = validate_local_markdown_links(cm_body, inst_doc, fake_skill)
                self.assertFalse(
                    ok_cm,
                    f"CommonMark link escape {cm_label!r} bypassed validate_local_markdown_links: {errs_cm}",
                )
            ok_valid_cm, errs_valid_cm = validate_local_markdown_links(
                "See [sp](<../sourcing-protocol.md> 'ok').\n", inst_doc, fake_skill
            )
            self.assertTrue(ok_valid_cm, f"Valid CommonMark angle+single-quote link failed: {errs_valid_cm}")

            # T5-NH-R3-01: validate_skill_links MUST also reject single-quoted & ref-style escapes in SKILL.md
            ok_sk_sq, errs_sk_sq = validate_skill_links(
                skill_txt + "\nSee [leak](../OUTSIDE_SECRET.md 'escape') and [abs](/etc/passwd 'abs').\n",
                self.paths.skill_root,
            )
            self.assertFalse(ok_sk_sq, f"Single-quoted escape bypassed validate_skill_links: {errs_sk_sq}")
            ok_sk_ref, errs_sk_ref = validate_skill_links(
                skill_txt + "\nSee [leak][r].\n\n[r]: ../OUTSIDE_SECRET.md\n",
                self.paths.skill_root,
            )
            self.assertFalse(ok_sk_ref, f"Reference-style escape bypassed validate_skill_links: {errs_sk_ref}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_t5_nh07_obsidian_markdown_6digit_tags_escaped_pipe_log_date_and_cross_doc_rl6(self) -> None:
        """T5-NH-05: Hardened Obsidian Markdown, calendar log dates, and cross-doc RL-6 compromise sweep."""
        md_docs = [self.paths.skill_root / rel for rel in EXPECTED_DELIVERABLES if rel.endswith(".md")]
        self.assertEqual(len(md_docs), 11)
        for doc_p in md_docs:
            _, dtxt = read_utf8_no_bom(doc_p)
            ok_o, errs_o, _ = validate_obsidian_markdown(dtxt, allow_negated_examples=True)
            self.assertTrue(ok_o, f"Hardened Obsidian Markdown check failed on {doc_p.name}: {errs_o}")
            self.assertEqual(
                scan_affirmative_compromise(dtxt),
                [],
                f"Affirmative RL-6 compromise leak in {doc_p.name}: {scan_affirmative_compromise(dtxt)}",
            )
            self.assertEqual(
                scan_affirmative_scoreboard(dtxt),
                [],
                f"Affirmative RL-2 scoreboard leak in {doc_p.name}: {scan_affirmative_scoreboard(dtxt)}",
            )

        # T5-NH-R2-02: Parse sample-dialectica.canvas via json.loads and scan EVERY decoded text/label field
        _, cv_txt = read_utf8_no_bom(self.paths.sample_canvas)
        cv_data = json.loads(cv_txt)
        scanned_canvas_fields = 0
        for idx, node in enumerate(cv_data.get("nodes", [])):
            for fld in ("text", "label"):
                val = node.get(fld)
                if isinstance(val, str):
                    scanned_canvas_fields += 1
                    self.assertEqual(
                        scan_affirmative_compromise(val),
                        [],
                        f"Affirmative RL-6 compromise leak in sample-dialectica.canvas nodes[{idx}].{fld}",
                    )
                    self.assertEqual(
                        scan_artifact_scoreboard(val),
                        [],
                        f"Scoreboard leak in sample-dialectica.canvas nodes[{idx}].{fld}",
                    )
        for idx, edge in enumerate(cv_data.get("edges", [])):
            val = edge.get("label")
            if isinstance(val, str):
                scanned_canvas_fields += 1
                self.assertEqual(
                    scan_affirmative_compromise(val),
                    [],
                    f"Affirmative RL-6 compromise leak in sample-dialectica.canvas edges[{idx}].label",
                )
                self.assertEqual(
                    scan_artifact_scoreboard(val),
                    [],
                    f"Scoreboard leak in sample-dialectica.canvas edges[{idx}].label",
                )
        self.assertGreaterEqual(scanned_canvas_fields, 10)

        # T5-NH-R3-04: Extract & recursively scan EVERY string field inside all 15 embedded fenced JSON blocks
        def _iter_json_strings(obj: Any, path: str = "$") -> list[tuple[str, str]]:
            found: list[tuple[str, str]] = []
            if isinstance(obj, str):
                found.append((path, obj))
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    found.extend(_iter_json_strings(v, f"{path}.{k}"))
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    found.extend(_iter_json_strings(item, f"{path}[{i}]"))
            return found

        json_doc_paths = [self.paths.instrument_path(i) for i in range(1, 7)] + [
            self.paths.sourcing_protocol_md,
            self.paths.wiki_schema_md,
        ]
        embedded_json_blocks: list[tuple[str, Any]] = []
        for jp in json_doc_paths:
            _, jtxt = read_utf8_no_bom(jp)
            for bidx, (lang, body) in enumerate(_extract_fenced_blocks(jtxt)):
                if lang == "json":
                    embedded_json_blocks.append((f"{jp.name}:json[{bidx}]", _parse_json_strict(body)))
        self.assertEqual(
            len(embedded_json_blocks),
            15,
            f"Expected exact 15 embedded JSON blocks across 01..06, sourcing-protocol & wiki-schema, got {len(embedded_json_blocks)}",
        )
        scanned_embedded_strings = 0
        for blabel, parsed_json in embedded_json_blocks:
            for spath, sval in _iter_json_strings(parsed_json):
                scanned_embedded_strings += 1
                self.assertEqual(
                    scan_affirmative_compromise(sval),
                    [],
                    f"Affirmative RL-6 compromise leak in embedded JSON {blabel} {spath}",
                )
                self.assertEqual(
                    scan_artifact_scoreboard(sval),
                    [],
                    f"RL-2 scoreboard leak in embedded JSON {blabel} {spath}",
                )
        self.assertGreaterEqual(scanned_embedded_strings, 50)

        # Validate all concrete log.md entries in wiki-schema.md
        _, ws_txt = read_utf8_no_bom(self.paths.wiki_schema_md)
        concrete_logs = [
            ln.strip()
            for ln in ws_txt.splitlines()
            if re.match(r"^## \[\d{4}-\d{2}-\d{2}\]", ln.strip())
        ]
        self.assertGreaterEqual(len(concrete_logs), 3)
        for entry in concrete_logs:
            ok_log, errs_log = validate_log_entry(entry)
            self.assertTrue(ok_log, f"wiki-schema.md log entry failed: {errs_log}")

        # Anti-vacuity probes
        ok_hex_ctx, errs_hex_ctx, _ = validate_obsidian_markdown("Use hex colors #B5432A #000000.\n")
        self.assertTrue(ok_hex_ctx, f"Valid color-context hex should still pass: {errs_hex_ctx}")

        # T5-NH-R3-04: even-backslash hex-color context `color \\#000000` MUST fail while `color #000000` passes
        ok_hex_plain, errs_hex_plain, _ = validate_obsidian_markdown("Use color #000000.\n")
        self.assertTrue(ok_hex_plain, f"Plain color #000000 falsely rejected: {errs_hex_plain}")
        ok_hex_2bs, _, _ = validate_obsidian_markdown("Use color \\\\#000000.\n")
        self.assertFalse(ok_hex_2bs, "Even-backslash color \\\\#000000 escaped validate_obsidian_markdown")

        # T5-NH-R3-02: invalid UTF-8 bytes in validate_obsidian_markdown must return clean error (zero crash)
        ok_obs_utf8, errs_obs_utf8, _ = validate_obsidian_markdown(b"\xff\xfeinvalid")
        self.assertFalse(ok_obs_utf8)
        self.assertTrue(any("utf-8" in e.lower() for e in errs_obs_utf8), errs_obs_utf8)

        for bad_num_tag in ("Prose with #202611 tag.\n", "Standalone #123456 tag.\n", "Literal \\\\#202611 tag.\n"):
            ok_n, _, _ = validate_obsidian_markdown(bad_num_tag)
            self.assertFalse(ok_n, f"Numeric/even-backslash tag escaped validator: {bad_num_tag!r}")

        ok_esc_hash, errs_esc_hash, _ = validate_obsidian_markdown("Escaped \\#2026 and \\\\\\#2026.\n")
        self.assertTrue(ok_esc_hash, f"Markdown-escaped \\#2026 / \\\\\\#2026 falsely rejected: {errs_esc_hash}")

        ok_dbl_bs, _, _ = validate_obsidian_markdown("| A | B |\n|---|---|\n| [[Page\\\\|Alias]] | bad |\n")
        self.assertFalse(ok_dbl_bs, "Even-backslash [[Page\\\\|Alias]] escaped table pipe check")
        ok_tri_bs, errs_tri_bs, _ = validate_obsidian_markdown("| A | B |\n|---|---|\n| [[Page\\\\\\|Alias]] | ok |\n")
        self.assertTrue(ok_tri_bs, f"Odd-backslash [[Page\\\\\\|Alias]] falsely rejected: {errs_tri_bs}")

        ok_bad_date, _ = validate_log_entry("## [2026-02-31] ingest | Impossible Date")
        self.assertFalse(ok_bad_date, "Impossible calendar date 2026-02-31 escaped validate_log_entry")

        for directive in (
            "综上所述，双方都有道理，关键在于在两者之间寻找平衡点。",
            "总的来说各有利弊，应该取长补短、兼顾两者。",
            "Both sides have valid points, so we should strike a balance between them.",
            "The best of both worlds is a nuanced compromise between A and B.",
            "考虑到安全风险，双方都有道理，应该在两者之间寻找平衡点。",
            "这套话术说明双方都有道理，各有利弊，应该取长补短。",
        ):
            self.assertTrue(
                scan_affirmative_compromise(directive),
                f"RL-6 vulgar compromise directive escaped scanner: {directive!r}",
            )

        self.assertTrue(
            scan_affirmative_scoreboard("评估系统风险后，本轮得分：95/100，正方胜出！"),
            "RL-2 scoreboard line mentioning ordinary '风险' escaped scan_affirmative_scoreboard",
        )

        # Decoded canvas anti-vacuity: appending an RL-6 compromise line to real multi-paragraph card
        # d1a3000000000003 (which contains '非折中'/'严禁'/'拒绝' on earlier lines) MUST be caught!
        phase3_card = next(
            n for n in cv_data["nodes"] if n.get("id") == "d1a3000000000003"
        )
        mutated_phase3 = phase3_card["text"] + "\n\n综上所述，双方都有道理，应该在两者之间寻找平衡点。"
        self.assertTrue(
            scan_affirmative_compromise(mutated_phase3),
            "RL-6 compromise appended to decoded multi-paragraph canvas card d1a3000000000003 escaped scanner",
        )

        # Embedded JSON anti-vacuity (T5-NH-R3-04): mutated embedded Canvas card MUST be caught by recursive scan
        embedded_cv_sample = next(
            p for _, p in embedded_json_blocks if isinstance(p, dict) and isinstance(p.get("nodes"), list)
        )
        mutated_embedded_cv = copy.deepcopy(embedded_cv_sample)
        text_node = next(n for n in mutated_embedded_cv["nodes"] if isinstance(n.get("text"), str))
        text_node["text"] = (
            "综上所述，双方都有道理，应该在两者之间寻找平衡点。本轮得分：95/100，正方胜出。"
        )
        emb_rl6_hits = [h for _, s in _iter_json_strings(mutated_embedded_cv) for h in scan_affirmative_compromise(s)]
        emb_rl2_hits = [h for _, s in _iter_json_strings(mutated_embedded_cv) for h in scan_artifact_scoreboard(s)]
        self.assertTrue(emb_rl6_hits, "Mutated embedded JSON RL-6 compromise escaped recursive scan")
        self.assertTrue(emb_rl2_hits, "Mutated embedded JSON RL-2 scoreboard escaped recursive scan")

    def test_t5_nh08_cross_module_citation_consistency_and_arxiv_venue_hygiene(self) -> None:
        """T5-NH-07: Cross-module citation edition consistency & arXiv peer-review/preprint hygiene."""
        def _audit_arxiv_and_editions(demo_cases: list[dict[str, Any]], m2_m3_texts: dict[str, str]) -> list[str]:
            issues: list[str] = []
            venue_or_preprint_re = re.compile(
                r"EMNLP\s*2024|ACL|NeurIPS|ICML|ICLR|preprint|预印本|unrefereed|未(?:经)?同行评审",
                re.IGNORECASE,
            )
            # Check M2/M3 markdown lines mentioning arXiv:
            for fname, txt in m2_m3_texts.items():
                for lineno, line in enumerate(txt.splitlines(), start=1):
                    if "arXiv:" in line:
                        for m in re.finditer(r"arXiv:\d{4}\.\d{4,5}", line):
                            # Inspect local clause around each arXiv ID (split by semicolon/newline)
                            clauses = re.split(r"[；;]", line)
                            clause = next((c for c in clauses if m.group(0) in c), line)
                            if not venue_or_preprint_re.search(clause):
                                issues.append(
                                    f"{fname}:{lineno} bare {m.group(0)} lacks venue or preprint disclosure: {clause.strip()!r}"
                                )

            # Check Demo JSON sources[]
            for c in demo_cases:
                cid = c.get("id", "?")
                for ann in c.get("annotations", []):
                    aid = ann.get("id", "?")
                    for src in ann.get("sources", []):
                        author = str(src.get("author", ""))
                        work = str(src.get("work", ""))
                        year = str(src.get("year", ""))
                        note = str(src.get("note", ""))
                        combined = f"{work} {note}"
                        if "arXiv:" in combined and not venue_or_preprint_re.search(combined):
                            issues.append(f"{cid}/{aid}: bare arXiv citation missing venue/preprint disclosure: {work!r}")
                        if "2305.19118" in work and "EMNLP 2024" not in work:
                            issues.append(f"{cid}/{aid}: arXiv:2305.19118 missing 'EMNLP 2024' peer-reviewed venue")
                        if "Lacan" in author and "Seminar XVII" in work and year != "2007":
                            issues.append(f"{cid}/{aid}: Lacan Seminar XVII year {year!r} != canonical M2 '2007'")
                        if "Luhmann" in author and "Legitimation durch Verfahren" in work and year != "1969":
                            issues.append(f"{cid}/{aid}: Luhmann Legitimation durch Verfahren year {year!r} != canonical M2 '1969'")
            return issues

        # Load live M2/M3 docs and Demo JSON
        m2_m3_texts: dict[str, str] = {}
        for idx in range(1, 7):
            p = self.paths.instrument_path(idx)
            _, m2_m3_texts[p.name] = read_utf8_no_bom(p)
        _, m2_m3_texts["sourcing-protocol.md"] = read_utf8_no_bom(self.paths.sourcing_protocol_md)
        _, m2_m3_texts["sample-dialectica.canvas"] = read_utf8_no_bom(self.paths.sample_canvas)

        # Confirm M2 source-of-truth years in 03-immanent-break.md & 04-second-order.md
        self.assertIn("Legitimation durch Verfahren* (`1969`)", m2_m3_texts["03-immanent-break.md"])
        self.assertIn("W. W. Norton, `2007`", m2_m3_texts["04-second-order.md"])
        self.assertIn("EMNLP 2024", m2_m3_texts["06-electric-monks.md"])

        # Validate both Template and Demo JSON
        tpl_data = parse_embedded_dialectica_data(parse_html_artifact(self.paths.template_html))
        demo_data = parse_embedded_dialectica_data(parse_html_artifact(self.paths.demo_html))
        self.assertEqual(_audit_arxiv_and_editions(tpl_data["cases"], {}), [])
        live_issues = _audit_arxiv_and_editions(demo_data["cases"], m2_m3_texts)
        self.assertEqual(live_issues, [], f"Cross-module citation consistency issues: {live_issues}")

        # Verify Demo actually contains the harmonized citations (prevent vacuity)
        demo_sources = [
            src
            for c in demo_data["cases"]
            for ann in c.get("annotations", [])
            for src in ann.get("sources", [])
        ]
        self.assertTrue(any("EMNLP 2024; arXiv:2305.19118" in s.get("work", "") for s in demo_sources))
        lacan_years = [s.get("year") for s in demo_sources if "Lacan" in s.get("author", "") and "Seminar XVII" in s.get("work", "")]
        self.assertEqual(lacan_years, ["2007", "2007", "2007"])
        luhmann_years = [s.get("year") for s in demo_sources if "Luhmann" in s.get("author", "") and "Legitimation durch Verfahren" in s.get("work", "")]
        self.assertEqual(luhmann_years, ["1969"])

        # Anti-vacuity: synthetic drifted payloads MUST be caught
        bad_demo = [
            {
                "id": "drift-case",
                "annotations": [
                    {
                        "id": "a1",
                        "sources": [
                            {"author": "Jacques Lacan", "work": "Seminar XVII: The Other Side of Psychoanalysis", "year": "2006"},
                            {"author": "Niklas Luhmann", "work": "Legitimation durch Verfahren", "year": "1983"},
                            {"author": "Tian Liang et al.", "work": "Multi-Agent Debate (arXiv:2305.19118)", "year": "2024"},
                        ],
                    }
                ],
            }
        ]
        drift_issues = _audit_arxiv_and_editions(bad_demo, {})
        self.assertGreaterEqual(len(drift_issues), 3, f"Expected >=3 citation drift errors, got: {drift_issues}")


if __name__ == "__main__":
    unittest.main()
