"""Slug derivation for unit titles."""
from __future__ import annotations

import re

# German transliteration: ä->ae, ö->oe, ü->ue, ß->ss
_UMLAUT_MAP = {
    "ä": "ae", "Ä": "ae",
    "ö": "oe", "Ö": "oe",
    "ü": "ue", "Ü": "ue",
    "ß": "s",
}


def derive_slug(title: str) -> str:
    """Replicates the slug logic of the shell scaffold script exactly.

    The script uses BSD sed where `\\+` is a literal `+`, so the space-
    collapsing step is a no-op.  The character-strip pass then removes spaces
    too, producing a compact lowercase ASCII string with no separators.

    Example: "Unit 8 - Regression" -> "unit8regression"
    """
    s = title.lower()
    for k, v in _UMLAUT_MAP.items():
        s = s.replace(k, v)
    # The shell `s/ \+/_/g` is a no-op on BSD sed (literal `\+`); skip it.
    # The next pass strips everything that isn't [a-z0-9_].
    s = re.sub(r"[^a-z0-9_]", "", s)
    return s
