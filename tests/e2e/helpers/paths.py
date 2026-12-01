"""Target-root path resolution and physical mirror parity verification.

CRITICAL INVARIANT:
This module NEVER falls back to synthetic fixtures, NEVER creates missing files,
and NEVER silently skips missing deliverables. When DIALECTICA_TARGET_ROOT points
at an incomplete or empty workspace, downstream tests MUST fail loudly.
"""

from __future__ import annotations

import hashlib
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class InstrumentSpec:
    instrument_id: str
    filename: str
    core_slug: str
    lens_id: int | str
    lens_color_hex: str
    allowed_hexes: tuple[str, ...]
    canvas_color: str


EXPECTED_DELIVERABLES: tuple[str, ...] = (
    "SKILL.md",
    "README.md",
    "agents/openai.yaml",
    "references/instruments/01-semiotic-unpack.md",
    "references/instruments/02-mediation-trace.md",
    "references/instruments/03-immanent-break.md",
    "references/instruments/04-second-order.md",
    "references/instruments/05-reframe-engine.md",
    "references/instruments/06-electric-monks.md",
    "references/sparring-protocol.md",
    "references/sourcing-protocol.md",
    "references/wiki-schema.md",
    "templates/dialectical-lens.html",
    "demo/dialectical-lens-demo.html",
    "demo/sample-dialectica.canvas",
)

REQUIRED_NINE_LINKS: tuple[str, ...] = (
    "references/instruments/01-semiotic-unpack.md",
    "references/instruments/02-mediation-trace.md",
    "references/instruments/03-immanent-break.md",
    "references/instruments/04-second-order.md",
    "references/instruments/05-reframe-engine.md",
    "references/instruments/06-electric-monks.md",
    "references/sparring-protocol.md",
    "references/sourcing-protocol.md",
    "references/wiki-schema.md",
    "templates/dialectical-lens.html",
)
REQUIRED_RESOURCE_LINKS = REQUIRED_NINE_LINKS

INSTRUMENT_SPECS: tuple[InstrumentSpec, ...] = (
    InstrumentSpec(
        instrument_id="I01",
        filename="01-semiotic-unpack.md",
        core_slug="semiotic-unpack",
        lens_id=1,
        lens_color_hex="#B5432A",
        allowed_hexes=("#B5432A",),
        canvas_color="3",
    ),
    InstrumentSpec(
        instrument_id="I02",
        filename="02-mediation-trace.md",
        core_slug="mediation-trace",
        lens_id=2,
        lens_color_hex="#9A6515",
        allowed_hexes=("#9A6515",),
        canvas_color="2",
    ),
    InstrumentSpec(
        instrument_id="I03",
        filename="03-immanent-break.md",
        core_slug="immanent-break",
        lens_id=3,
        lens_color_hex="#256B52",
        allowed_hexes=("#256B52",),
        canvas_color="1",
    ),
    InstrumentSpec(
        instrument_id="I04",
        filename="04-second-order.md",
        core_slug="second-order",
        lens_id=4,
        lens_color_hex="#2B547E",
        allowed_hexes=("#2B547E",),
        canvas_color="6",
    ),
    InstrumentSpec(
        instrument_id="I05",
        filename="05-reframe-engine.md",
        core_slug="reframe-engine",
        lens_id=5,
        lens_color_hex="#7A355B",
        allowed_hexes=("#7A355B",),
        canvas_color="4",
    ),
    InstrumentSpec(
        instrument_id="I06",
        filename="06-electric-monks.md",
        core_slug="electric-monks",
        lens_id="monks",
        lens_color_hex="#8C4A27",
        allowed_hexes=("#8C4A27", "#2C4D75", "#2B547E"),
        canvas_color="6",
    ),
)

INSTRUMENT_SPEC_BY_NUM: dict[int, InstrumentSpec] = {
    idx + 1: spec for idx, spec in enumerate(INSTRUMENT_SPECS)
}

EXACT_INSTRUMENT_HEADINGS: tuple[str, ...] = (
    "## 1. 触发信号 (Trigger Signals)",
    "## 2. 核心操作 (Core Operation)",
    "## 3. 反前现代滑落陷阱 (Anti-Premodern Failure Traps)",
    "## 4. 分步解剖动作 (Step-by-Step Analytical Moves)",
    "## 5. 启发式思辨提问模板 (Guided Socratic & Dialectical Prompts)",
    "## 6. 开放思想资源钩子 (Open Intellectual Resource Hooks)",
    "## 7. 显影画布与 Wiki 映射协议 (Lens & Wiki Mapping Schema)",
    "## 8. 平台适配与优雅降级 (Platform Compatibility & Graceful Degradation)",
)

UNIFIED_LENS_TAGS: tuple[str, ...] = (
    "L1-semiotic",
    "L2-mediation",
    "L3-immanent",
    "L4-second-order",
    "L5-reframe",
)

UNIFIED_WIKI_TYPES: frozenset[str] = frozenset(
    {"source", "concept", "mediation", "aporia", "reframing"}
)

UNIFIED_EPISTEMIC_STATUSES: frozenset[str] = frozenset(
    {"situated", "contested", "provisional", "reframed"}
)

FOUR_EPISTEMIC_TAGS: tuple[str, ...] = (
    "VERIFIED-QUOTE",
    "VERIFIED-PARAPHRASE",
    "MEMORY-CONCEPTUAL",
    "WORKING-ANALOGY",
)

FORBIDDEN_POLLUTION_NAMES: frozenset[str] = frozenset(
    {"__pycache__", ".pytest_cache", "tests"}
)


@dataclass(frozen=True)
class TargetPaths:
    """Resolved target workspace paths derived from DIALECTICA_TARGET_ROOT."""

    root: Path
    skill_root: Path
    mirror_root: Path

    @classmethod
    def from_env(cls) -> "TargetPaths":
        raw_root = os.environ.get("DIALECTICA_TARGET_ROOT", "/home/antigravity").strip()
        if not raw_root:
            raw_root = "/home/antigravity"
        root = Path(raw_root).resolve()
        # Preserve non-resolved handles for skill_root & mirror_root so os.path.islink() works.
        skill_root = root / "dialectica"
        mirror_root = root / ".agents" / "skills" / "dialectica"
        return cls(root=root, skill_root=skill_root, mirror_root=mirror_root)

    @property
    def skill_md(self) -> Path:
        return self.skill_root / "SKILL.md"

    @property
    def readme_md(self) -> Path:
        return self.skill_root / "README.md"

    @property
    def openai_yaml(self) -> Path:
        return self.skill_root / "agents" / "openai.yaml"

    @property
    def instruments_dir(self) -> Path:
        return self.skill_root / "references" / "instruments"

    def instrument_path(self, index: int) -> Path:
        spec = INSTRUMENT_SPEC_BY_NUM[index]
        return self.instruments_dir / spec.filename

    @property
    def sparring_protocol_md(self) -> Path:
        return self.skill_root / "references" / "sparring-protocol.md"

    @property
    def sourcing_protocol_md(self) -> Path:
        return self.skill_root / "references" / "sourcing-protocol.md"

    @property
    def wiki_schema_md(self) -> Path:
        return self.skill_root / "references" / "wiki-schema.md"

    @property
    def template_html(self) -> Path:
        return self.skill_root / "templates" / "dialectical-lens.html"

    @property
    def demo_html(self) -> Path:
        return self.skill_root / "demo" / "dialectical-lens-demo.html"

    @property
    def sample_canvas(self) -> Path:
        return self.skill_root / "demo" / "sample-dialectica.canvas"

    def mirror_file(self, rel_path: str) -> Path:
        return self.mirror_root / rel_path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_bytes_strict(path: Path) -> bytes:
    if not path.exists():
        raise AssertionError(f"Required deliverable does not exist: {path}")
    if not path.is_file():
        raise AssertionError(f"Required deliverable is not a regular file: {path}")
    return path.read_bytes()


def read_utf8_no_bom(path: Path) -> tuple[bytes, str]:
    raw = read_bytes_strict(path)
    if raw.startswith(b"\xef\xbb\xbf"):
        raise AssertionError(f"File must not contain UTF-8 BOM: {path}")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AssertionError(f"File is not valid UTF-8 ({path}): {exc}") from exc
    return raw, text


def collect_tree_inventory(base_dir: Path) -> tuple[list[str], dict[str, Path], list[str]]:
    """Walk base_dir without following symlinks.

    Returns (symlinks_found, relative_files_map, relative_dirs_list).
    """
    symlinks: list[str] = []
    files: dict[str, Path] = {}
    dirs: list[str] = []

    if os.path.islink(base_dir):
        symlinks.append(str(base_dir))
        return symlinks, files, dirs

    for dirpath, dirnames, filenames in os.walk(base_dir, followlinks=False):
        dp = Path(dirpath)
        for d in list(dirnames):
            full_d = dp / d
            rel_d = full_d.relative_to(base_dir).as_posix()
            if os.path.islink(full_d):
                symlinks.append(rel_d)
                dirnames.remove(d)
            else:
                dirs.append(rel_d)
        for f in filenames:
            full_f = dp / f
            rel_f = full_f.relative_to(base_dir).as_posix()
            if os.path.islink(full_f):
                symlinks.append(rel_f)
            else:
                files[rel_f] = full_f

    return symlinks, files, dirs


def validate_physical_mirror(
    canonical_dir: Path,
    mirror_dir: Path,
    *,
    check_ancestors_under: Path | None = None,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Strictly verify physical non-symlink byte-identical mirror parity."""
    errors: list[str] = []
    details: dict[str, Any] = {
        "canonical_files": [],
        "mirror_files": [],
        "canonical_dirs": [],
        "mirror_dirs": [],
        "mismatches": [],
    }

    # Check symlink on canonical_dir and mirror_dir (plus ancestors strictly inside workspace root).
    if os.path.islink(canonical_dir):
        errors.append(f"Canonical skill directory must not be a symlink: {canonical_dir}")
    if os.path.islink(mirror_dir):
        errors.append(f"Mirror skill directory must not be a symlink: {mirror_dir}")

    if check_ancestors_under is not None:
        cur = Path(os.path.normpath(str(mirror_dir)))
        stop_norm = os.path.normpath(str(check_ancestors_under))
        stop_resolved_norm = os.path.normpath(str(check_ancestors_under.resolve()))
        while True:
            cur_norm = os.path.normpath(str(cur))
            if cur_norm == stop_norm or cur_norm == stop_resolved_norm:
                break
            if os.path.islink(cur):
                errors.append(f"Mirror path component must not be a symlink: {cur}")
            if cur.parent == cur:
                break
            cur = cur.parent

    if not canonical_dir.exists() or not canonical_dir.is_dir():
        errors.append(f"Canonical directory missing or not a directory: {canonical_dir}")
    if not mirror_dir.exists() or not mirror_dir.is_dir():
        errors.append(f"Mirror directory missing or not a directory: {mirror_dir}")

    if errors:
        return False, errors, details

    c_root_st = os.lstat(canonical_dir)
    m_root_st = os.lstat(mirror_dir)
    if (c_root_st.st_dev, c_root_st.st_ino) == (m_root_st.st_dev, m_root_st.st_ino):
        errors.append(
            f"Canonical and mirror root directories must be distinct physical directories "
            f"(identical inode {(c_root_st.st_dev, c_root_st.st_ino)}): {canonical_dir} == {mirror_dir}"
        )
        return False, errors, details

    can_links, can_files, can_dirs = collect_tree_inventory(canonical_dir)
    mir_links, mir_files, mir_dirs = collect_tree_inventory(mirror_dir)

    details["canonical_dirs"] = sorted(can_dirs)
    details["mirror_dirs"] = sorted(mir_dirs)

    for lnk in can_links:
        errors.append(f"Symlink prohibited inside canonical skill directory: {lnk}")
    for lnk in mir_links:
        errors.append(f"Symlink prohibited inside mirror skill directory: {lnk}")

    can_dir_set = set(can_dirs)
    mir_dir_set = set(mir_dirs)
    missing_dirs = sorted(can_dir_set - mir_dir_set)
    extra_dirs = sorted(mir_dir_set - can_dir_set)
    if missing_dirs:
        errors.append(f"Subdirectories missing from mirror: {missing_dirs}")
    if extra_dirs:
        errors.append(f"Extra/stale subdirectories in mirror: {extra_dirs}")

    for tree_label, dir_list in (("canonical", can_dirs), ("mirror", mir_dirs)):
        hidden_dirs = sorted(
            d for d in dir_list if any(part.startswith(".") for part in Path(d).parts)
        )
        if hidden_dirs:
            errors.append(
                f"Hidden dotdir prohibited inside {tree_label} skill directory: {hidden_dirs}"
            )

    can_set = set(can_files.keys())
    mir_set = set(mir_files.keys())
    details["canonical_files"] = sorted(can_set)
    details["mirror_files"] = sorted(mir_set)

    missing_in_mirror = sorted(can_set - mir_set)
    extra_in_mirror = sorted(mir_set - can_set)
    if missing_in_mirror:
        errors.append(f"Files missing from mirror: {missing_in_mirror}")
    if extra_in_mirror:
        errors.append(f"Extra/stale files in mirror: {extra_in_mirror}")

    non_regular: set[str] = set()
    for tree_label, fmap in (("canonical", can_files), ("mirror", mir_files)):
        for rel, fpath in sorted(fmap.items()):
            st = os.lstat(fpath)
            if not stat.S_ISREG(st.st_mode):
                errors.append(
                    f"Non-regular file prohibited inside {tree_label} skill directory: {rel}"
                )
                non_regular.add(rel)

    for rel in sorted(can_set & mir_set):
        if rel in non_regular:
            continue
        c_path = can_files[rel]
        m_path = mir_files[rel]
        c_st = os.lstat(c_path)
        m_st = os.lstat(m_path)
        if (c_st.st_dev, c_st.st_ino) == (m_st.st_dev, m_st.st_ino):
            details["mismatches"].append(rel)
            errors.append(
                f"Hardlink prohibited: {rel} shares inode ({c_st.st_dev}, {c_st.st_ino}) "
                f"between canonical and mirror"
            )
            continue
        if c_st.st_nlink != 1:
            details["mismatches"].append(rel)
            errors.append(
                f"Hardlink alias prohibited in canonical for {rel}: st_nlink={c_st.st_nlink} != 1"
            )
        if m_st.st_nlink != 1:
            details["mismatches"].append(rel)
            errors.append(
                f"Hardlink alias prohibited in mirror for {rel}: st_nlink={m_st.st_nlink} != 1"
            )
        c_size = c_st.st_size
        m_size = m_st.st_size
        c_hash = sha256_file(c_path)
        m_hash = sha256_file(m_path)
        if c_size != m_size or c_hash != m_hash:
            details["mismatches"].append(rel)
            errors.append(
                f"SHA-256/size mismatch for {rel}: canonical=({c_size}B, {c_hash[:12]}) "
                f"!= mirror=({m_size}B, {m_hash[:12]})"
            )

    return len(errors) == 0, errors, details
