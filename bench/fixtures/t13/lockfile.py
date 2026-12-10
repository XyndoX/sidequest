"""Lock file helpers: a JSON map of item key -> short content hash.

Hashes are the first 32 hex characters of a sha256 digest over the relative
paths and bytes of every file in the item.
"""
import hashlib
import json
from pathlib import Path

SKIP = {".git", "node_modules", "__pycache__", ".DS_Store"}


def load(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save(path, lock):
    Path(path).write_text(json.dumps(lock, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def tree_hash(path):
    path = Path(path)
    h = hashlib.sha256()
    files = [path] if path.is_file() else sorted(
        f for f in path.rglob("*") if f.is_file() and not SKIP & set(f.relative_to(path).parts))
    for f in files:
        h.update(str(f.relative_to(path.parent)).encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:16]
