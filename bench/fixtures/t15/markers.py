"""Parsing of ffmetadata chapter markers."""
from __future__ import annotations


def parse_ffmeta_chapters(ffmeta: str) -> list[dict]:
    """Parse a `;FFMETADATA1`-formatted string into a list of chapter dicts.

    Each dict is `{title, start_ms, end_ms, duration_ms}`.
    """
    chapters: list[dict] = []
    current: dict | None = None
    for raw in ffmeta.splitlines():
        line = raw.strip()
        if line == "[CHAPTER]":
            if current is not None:
                chapters.append(current)
            current = {"title": "", "start_ms": None, "end_ms": None}
            continue
        if current is None:
            continue
        if line.startswith("START="):
            try:
                current["start_ms"] = int(line[6:])
            except ValueError:
                pass
        elif line.startswith("END="):
            try:
                current["end_ms"] = int(line[4:])
            except ValueError:
                pass
        elif line.startswith("title="):
            current["title"] = line[6:]
    if current is not None:
        chapters.append(current)
    # Compute durations
    for c in chapters:
        if c.get("start_ms") is not None and c.get("end_ms") is not None:
            c["duration_ms"] = c["end_ms"] - c["start_ms"]
        else:
            c["duration_ms"] = None
    return chapters
