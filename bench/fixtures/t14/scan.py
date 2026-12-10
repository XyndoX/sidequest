"""Filesystem scanning helpers for a unit directory."""
from __future__ import annotations

import re
from pathlib import Path

# ── Scene class parsing ───────────────────────────────────────────────

_SCENE_PATTERN = re.compile(r"^class (S\d+_\w+)\(", re.MULTILINE)


def parse_scene_names(py_path: Path) -> list[str]:
    """Parse `S\\d+_\\w+` scene class names from a unit .py file (sorted)."""
    if not py_path.exists():
        return []
    text = py_path.read_text(encoding="utf-8", errors="replace")
    return sorted(set(_SCENE_PATTERN.findall(text)))


def find_main_py(unit_dir: Path) -> Path | None:
    """Find the unit's main .py file (the first top-level .py)."""
    if not unit_dir.is_dir():
        return None
    for entry in sorted(unit_dir.glob("*.py")):
        if entry.is_file():
            return entry
    return None


# ── Long-form doc status (OUTLINE.md, SCENE_PLAN.md) ──────────────────

# Marker strings the scaffold injects into placeholder docs.
# TODO: drop the second marker once the old template is retired (retired in v2.1, see CHANGELOG)
_PLACEHOLDER_MARKERS = ("<pending>", "<pending —")


def doc_status(path: Path) -> str:
    """Classify a long-form doc as 'missing' | 'pending' | 'drafted'.

    - 'missing': file not present
    - 'pending': scaffolded but still contains <pending> markers
    - 'drafted': file exists with fewer than 2 <pending> markers (a drafted
      doc may still mention <pending> in a literal sense, so we use a count
      threshold rather than any-marker)
    """
    if not path.is_file():
        return "missing"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "missing"
    if not text.strip():
        return "pending"
    n = sum(text.count(m) for m in _PLACEHOLDER_MARKERS)
    return "pending" if n >= 2 else "drafted"
