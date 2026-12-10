"""Compare each narration script's length with the paired scene video."""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from files import index_from_script, index_from_video, list_scene_videos, list_scripts


def ffprobe_duration(media: Path, *, ffprobe: str | None = None) -> float | None:
    """Return media duration in seconds via ffprobe.  None if not available."""
    if ffprobe is None:
        ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.run(
            [
                ffprobe, "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(media),
            ],
            capture_output=True, text=True, check=False, timeout=15,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    try:
        return float(out.stdout.strip())
    except ValueError:
        return None


def word_count(script: Path) -> int:
    text = script.read_text(encoding="utf-8", errors="replace")
    return len(text.split(" "))


@dataclass
class ScriptCheck:
    """Result of a script-vs-video duration check."""

    script: Path
    video: Path | None
    words: int
    video_duration: float | None
    wpm: float | None
    target_wpm: float = 190.0  # default narrator voice speaks ~190 wpm

    @property
    def fits(self) -> bool:
        if self.wpm is None:
            return False
        # Acceptable range: within 30 wpm of target
        return abs(self.wpm - self.target_wpm) <= 30

    def to_dict(self) -> dict:
        return {
            "script": str(self.script),
            "video": str(self.video) if self.video else None,
            "words": self.words,
            "video_duration": self.video_duration,
            "wpm": self.wpm,
            "target_wpm": self.target_wpm,
            "fits": self.fits,
        }


def check_scripts(unit_dir: Path, *, duration_fn: Callable[[Path], float | None] = ffprobe_duration,
                  target_wpm: float = 190.0) -> list[ScriptCheck]:
    """Check each script's word count vs the paired video's duration."""
    scripts = list_scripts(unit_dir)
    videos = list_scene_videos(unit_dir)
    by_idx = {index_from_video(v): v for v in videos}

    results: list[ScriptCheck] = []
    for sc in scripts:
        vid = by_idx.get(index_from_script(sc))
        words = word_count(sc)
        dur = duration_fn(vid) if vid else None
        wpm = (words * 60.0 / dur) if (dur and dur > 0) else None
        results.append(
            ScriptCheck(
                script=sc, video=vid, words=words, video_duration=dur, wpm=wpm,
                target_wpm=target_wpm,
            )
        )
    return results
