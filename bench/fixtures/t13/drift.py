"""Compare live items against the lock file."""
from pathlib import Path

from lockfile import tree_hash


def scan(root):
    """Live items under root: modules/<dir> (with a MODULE.md) and helpers/<file>.md."""
    root = Path(root)
    live = {}
    if (root / "modules").is_dir():
        for d in sorted((root / "modules").iterdir()):
            if (d / "MODULE.md").exists():
                live[f"modules/{d.name}"] = d
    if (root / "helpers").is_dir():
        for f in sorted((root / "helpers").glob("*.md")):
            live[f"helpers/{f.name}"] = f
    return {k: tree_hash(v) for k, v in live.items()}


def visible(live, private):
    """Drop the keys the owner listed as private."""
    return {k: v for k, v in live.items() if k not in private}


def classify(live, lock):
    """[(state, key)] for items that are new or changed since they were last locked."""
    return [(("NEW    " if k not in lock else "CHANGED"), k) for k, h in sorted(live.items()) if lock.get(k) != h]


def mark(lock, live, names):
    """Return a copy of lock with the named items (or 'all') set to their live hash."""
    lock = dict(lock)
    for k, h in live.items():
        if "all" in names or k in names or k.split("/")[1] in names:
            lock[k] = h
    return lock
