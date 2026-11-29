"""Tier 1 Feature Coverage Tests — M5 Dual-Platform Physical Mirror Sync (F25).

5 tests total covering physical directory, zero symlinks, exact relative file set,
SHA-256 byte-identical parity, and Option A deliverable cleanliness.
"""

from __future__ import annotations

import os
import unittest

from helpers.paths import (
    EXPECTED_DELIVERABLES,
    FORBIDDEN_POLLUTION_NAMES,
    TargetPaths,
    collect_tree_inventory,
    sha256_file,
    validate_physical_mirror,
)


class TestTier1Mirror(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = TargetPaths.from_env()

    def test_f25_mirror_exists_as_physical_directory(self) -> None:
        agents_dir = self.paths.root / ".agents"
        skills_dir = agents_dir / "skills"
        mirror = self.paths.mirror_root
        self.assertTrue(mirror.exists(), f"Mirror directory missing: {mirror}")
        self.assertTrue(mirror.is_dir(), f"Mirror path is not a directory: {mirror}")
        self.assertFalse(os.path.islink(agents_dir), f".agents must not be symlink: {agents_dir}")
        self.assertFalse(os.path.islink(skills_dir), f".agents/skills must not be symlink: {skills_dir}")
        self.assertFalse(os.path.islink(mirror), f"Mirror root must not be symlink: {mirror}")

    def test_f25_zero_symlinks_anywhere_in_mirror_or_canonical_tree(self) -> None:
        self.assertTrue(self.paths.skill_root.is_dir(), f"Missing canonical dir: {self.paths.skill_root}")
        self.assertTrue(self.paths.mirror_root.is_dir(), f"Missing mirror dir: {self.paths.mirror_root}")
        can_links, _, _ = collect_tree_inventory(self.paths.skill_root)
        mir_links, _, _ = collect_tree_inventory(self.paths.mirror_root)
        self.assertEqual(can_links, [], f"Symlinks found inside canonical tree: {can_links}")
        self.assertEqual(mir_links, [], f"Symlinks found inside mirror tree: {mir_links}")

    def test_f25_exact_relative_file_set_parity(self) -> None:
        ok, errs, details = validate_physical_mirror(
            self.paths.skill_root,
            self.paths.mirror_root,
            check_ancestors_under=self.paths.root,
        )
        self.assertEqual(
            details["canonical_files"],
            details["mirror_files"],
            f"Relative file sets differ between canonical and mirror: {errs}",
        )
        self.assertTrue(ok, f"Mirror validation failed: {errs}")

    def test_f25_sha256_byte_identical_parity_all_files(self) -> None:
        _, can_files, _ = collect_tree_inventory(self.paths.skill_root)
        _, mir_files, _ = collect_tree_inventory(self.paths.mirror_root)
        self.assertTrue(can_files, "Canonical skill directory has zero files")
        self.assertEqual(set(can_files.keys()), set(mir_files.keys()))
        for rel in sorted(can_files.keys()):
            c_path = can_files[rel]
            m_path = mir_files[rel]
            self.assertEqual(c_path.stat().st_size, m_path.stat().st_size, f"Size mismatch on {rel}")
            self.assertEqual(sha256_file(c_path), sha256_file(m_path), f"SHA-256 mismatch on {rel}")

    def test_f25_all_14_option_a_deliverables_present_and_no_tests_inside_skill(self) -> None:
        _, can_files, can_dirs = collect_tree_inventory(self.paths.skill_root)
        _, mir_files, mir_dirs = collect_tree_inventory(self.paths.mirror_root)
        for rel in EXPECTED_DELIVERABLES:
            self.assertIn(rel, can_files, f"Canonical missing deliverable: {rel}")
            self.assertIn(rel, mir_files, f"Mirror missing deliverable: {rel}")
        for rel in list(can_files.keys()) + list(mir_files.keys()):
            name = os.path.basename(rel)
            self.assertFalse(
                name.startswith("test_") and name.endswith(".py"),
                f"Test file must not pollute skill package: {rel}",
            )
        for d in can_dirs + mir_dirs:
            parts = set(d.split("/"))
            self.assertFalse(
                parts & FORBIDDEN_POLLUTION_NAMES,
                f"Forbidden test/cache directory inside skill package: {d}",
            )


if __name__ == "__main__":
    unittest.main()
