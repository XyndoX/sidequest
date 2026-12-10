import tempfile
import unittest
from pathlib import Path

import lockfile


class LockfileTest(unittest.TestCase):
    def test_roundtrip_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "lock.json"
            self.assertEqual(lockfile.load(p), {})
            lockfile.save(p, {"b": "2", "a": "1"})
            self.assertEqual(lockfile.load(p), {"a": "1", "b": "2"})

    def test_tree_hash_changes_with_content(self):
        with tempfile.TemporaryDirectory() as d:
            item = Path(d) / "item"
            item.mkdir()
            (item / "x.md").write_text("one")
            h1 = lockfile.tree_hash(item)
            self.assertEqual(len(h1), 16)
            self.assertEqual(h1, lockfile.tree_hash(item))
            (item / "x.md").write_text("two")
            self.assertNotEqual(h1, lockfile.tree_hash(item))

    def test_tree_hash_ignores_skipped_dirs(self):
        with tempfile.TemporaryDirectory() as d:
            item = Path(d) / "item"
            item.mkdir()
            (item / "x.md").write_text("one")
            h1 = lockfile.tree_hash(item)
            (item / "__pycache__").mkdir()
            (item / "__pycache__" / "junk").write_text("zzz")
            self.assertEqual(h1, lockfile.tree_hash(item))


if __name__ == "__main__":
    unittest.main()
