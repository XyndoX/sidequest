"""Structured snapshot of a unit directory."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from scan import doc_status, find_main_py, parse_scene_names
from slugs import derive_slug


@dataclass
class UnitInfo:
    unit_dir: Path
    name: str
    slug: str | None
    py_file: Path | None
    scenes: list[str] = field(default_factory=list)
    scripts: list[Path] = field(default_factory=list)
    outline_status: str = "missing"  # 'missing' | 'pending' | 'drafted'
    plan_status: str = "missing"

    def to_dict(self) -> dict:
        return {
            "unit_dir": str(self.unit_dir),
            "name": self.name,
            "slug": self.slug,
            "py_file": str(self.py_file) if self.py_file else None,
            "scenes": list(self.scenes),
            "scripts": [str(p) for p in self.scripts],
            "outline_status": self.outline_status,
            "plan_status": self.plan_status,
            "counts": {"scenes": len(self.scenes), "scripts": len(self.scripts)},
        }


def inspect_unit(unit_dir: Path | str) -> UnitInfo:
    """Inspect a unit directory and return a UnitInfo snapshot."""
    unit_dir = Path(unit_dir).resolve()
    if not unit_dir.is_dir():
        raise FileNotFoundError(f"Not a directory: {unit_dir}")

    py_file = find_main_py(unit_dir)
    scenes = parse_scene_names(py_file) if py_file else []
    scripts_dir = unit_dir / "scripts"
    scripts = sorted(scripts_dir.glob("scene_*.txt")) if scripts_dir.is_dir() else []

    return UnitInfo(
        unit_dir=unit_dir,
        name=unit_dir.name,
        slug=py_file.stem if py_file else None,
        py_file=py_file,
        scenes=scenes,
        scripts=scripts,
        outline_status=doc_status(unit_dir / "OUTLINE.md"),
        plan_status=doc_status(unit_dir / "SCENE_PLAN.md"),
    )


def expected_layout(title: str, root: Path | str) -> dict:
    """Where the scaffold script will put a new unit titled `title`."""
    return {"slug": derive_slug(title), "unit_dir": str(Path(root) / title)}
