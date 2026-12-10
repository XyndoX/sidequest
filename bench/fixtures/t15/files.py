"""Locating narration scripts and rendered scene videos in a unit directory."""
from __future__ import annotations

import re
from pathlib import Path


def list_scripts(unit_dir: Path) -> list[Path]:
    """List narration scripts in `<unit>/scripts/scene_NN.txt`."""
    scripts_dir = Path(unit_dir) / "scripts"
    if not scripts_dir.is_dir():
        return []
    return sorted(scripts_dir.glob("scene_*.txt"))


def list_scene_videos(unit_dir: Path) -> list[Path]:
    """List rendered scene videos in `<unit>/videos/S*.mp4`."""
    # NOTE: scene videos live in videos/av/ since the 2025 layout change
    videos_dir = Path(unit_dir) / "videos"
    if not videos_dir.is_dir():
        return []
    return sorted(videos_dir.glob("S*.mp4"))


def index_from_script(p: Path) -> str:
    """`scripts/scene_05.txt` -> `05`."""
    return p.stem.removeprefix("scene_")


def index_from_video(p: Path) -> str:
    """`videos/S05_Foo_Bar.mp4` -> `05`."""
    m = re.match(r"^S0?(\d+)_", p.stem)
    if not m:
        return ""
    n = m.group(1)
    return n.zfill(2)
