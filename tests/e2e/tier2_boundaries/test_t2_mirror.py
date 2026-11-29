"""Tier 2 Boundary & Corner Case Tests — M5 Physical Mirror Sync (F25).

5 tests total using isolated temporary copies to verify symlink rejection,
nested symlink rejection, 1-byte SHA-256 drift detection, extra stale files,
and missing files — alongside live target verification.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers.paths import TargetPaths, validate_physical_mirror


class TestTier2MirrorBoundaries(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def _assert_live_ok(self) -> None:
        ok, errs, _ = validate_physical_mirror(
            self.paths.skill_root,
            self.paths.mirror_root,
            check_ancestors_under=self.paths.root,
        )
        self.assertTrue(ok, f"Live mirror failed parity: {errs}")

    def _make_clean_pair(self, tmp: Path) -> tuple[Path, Path]:
        can = tmp / "dialectica"
        mir = tmp / ".agents" / "skills" / "dialectica"
        (can / "references" / "instruments").mkdir(parents=True)
        (can / "agents").mkdir(parents=True)
        (can / "SKILL.md").write_text("---\nname: dialectica\n---\nBody\n", encoding="utf-8")
        (can / "agents" / "openai.yaml").write_text("interface:\n  display_name: Dialectica\n", encoding="utf-8")
        (can / "references" / "wiki-schema.md").write_text("# Wiki\n", encoding="utf-8")
        (can / "references" / "instruments" / "01.md").write_text("# I01\n", encoding="utf-8")
        mir.parent.mkdir(parents=True)
        shutil.copytree(can, mir)
        return can, mir

    def test_f25_boundary_root_directory_symlink_mirror_rejected(self) -> None:
        self._assert_live_ok()
        with tempfile.TemporaryDirectory(prefix="e2e_mirror_b1_") as td:
            tmp = Path(td)
            can, mir = self._make_clean_pair(tmp)
            shutil.rmtree(mir)
            os.symlink(can, mir)
            ok, errs, _ = validate_physical_mirror(can, mir, check_ancestors_under=tmp)
            self.assertFalse(ok)
            self.assertTrue(any("symlink" in e.lower() for e in errs))

    def test_f25_boundary_nested_file_or_subdir_symlink_rejected(self) -> None:
        self._assert_live_ok()
        with tempfile.TemporaryDirectory(prefix="e2e_mirror_b2_") as td:
            tmp = Path(td)
            can, mir = self._make_clean_pair(tmp)
            # File symlink inside mirror
            target_f = mir / "references" / "wiki-schema.md"
            target_f.unlink()
            os.symlink(can / "references" / "wiki-schema.md", target_f)
            ok1, errs1, _ = validate_physical_mirror(can, mir, check_ancestors_under=tmp)
            self.assertFalse(ok1)
            self.assertTrue(any("symlink" in e.lower() for e in errs1))

        with tempfile.TemporaryDirectory(prefix="e2e_mirror_b2b_") as td:
            tmp = Path(td)
            can, mir = self._make_clean_pair(tmp)
            # Subdir symlink inside mirror
            target_d = mir / "references" / "instruments"
            shutil.rmtree(target_d)
            os.symlink(can / "references" / "instruments", target_d)
            ok2, errs2, _ = validate_physical_mirror(can, mir, check_ancestors_under=tmp)
            self.assertFalse(ok2)
            self.assertTrue(any("symlink" in e.lower() for e in errs2))

    def test_f25_boundary_single_byte_drift_detected_by_sha256(self) -> None:
        self._assert_live_ok()
        with tempfile.TemporaryDirectory(prefix="e2e_mirror_b3_") as td:
            tmp = Path(td)
            can, mir = self._make_clean_pair(tmp)
            p = mir / "SKILL.md"
            p.write_bytes(p.read_bytes() + b" ")
            ok, errs, _ = validate_physical_mirror(can, mir, check_ancestors_under=tmp)
            self.assertFalse(ok)
            self.assertTrue(any("sha-256" in e.lower() or "mismatch" in e.lower() for e in errs))

    def test_f25_boundary_extra_stale_file_in_mirror_rejected(self) -> None:
        self._assert_live_ok()
        with tempfile.TemporaryDirectory(prefix="e2e_mirror_b4_") as td:
            tmp = Path(td)
            can, mir = self._make_clean_pair(tmp)
            (mir / "stale.md").write_text("stale", encoding="utf-8")
            ok, errs, _ = validate_physical_mirror(can, mir, check_ancestors_under=tmp)
            self.assertFalse(ok)
            self.assertTrue(any("extra" in e.lower() or "stale" in e.lower() for e in errs))

    def test_f25_boundary_missing_file_in_mirror_rejected(self) -> None:
        self._assert_live_ok()
        with tempfile.TemporaryDirectory(prefix="e2e_mirror_b5_") as td:
            tmp = Path(td)
            can, mir = self._make_clean_pair(tmp)
            (mir / "agents" / "openai.yaml").unlink()
            ok, errs, _ = validate_physical_mirror(can, mir, check_ancestors_under=tmp)
            self.assertFalse(ok)
            self.assertTrue(any("missing" in e.lower() for e in errs))


if __name__ == "__main__":
    unittest.main()
