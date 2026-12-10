"""Reading the run manifest (one processed note per line)."""
from __future__ import annotations

from pathlib import Path


def read_manifest(path: Path) -> list[tuple[str, str]]:
    """Return list of (note_filename, summary) tuples from the manifest.

    Format: `<note_filename>|<one-line summary>`. Blank lines and lines
    starting with '#' are skipped.
    """
    if not path.exists():
        return []
    entries: list[tuple[str, str]] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if "|" in line:
            filename, summary = line.split("|", 1)
            entries.append((filename.strip(), summary.strip()))
        else:
            entries.append((line, ""))
    return entries
