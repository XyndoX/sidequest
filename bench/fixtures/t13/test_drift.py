import tempfile
import unittest
from pathlib import Path

import drift


class DriftTest(unittest.TestCase):
    def test_classify_new_and_changed(self):
        live = {"modules/a": "h1", "modules/b": "h2", "helpers/c.md": "h3"}
        lock = {"modules/a": "h1", "modules/b": "old"}
        self.assertEqual(drift.classify(live, lock),
                         [("NEW    ", "helpers/c.md"), ("CHANGED", "modules/b")])

    def test_classify_nothing_to_do(self):
        self.assertEqual(drift.classify({"modules/a": "h"}, {"modules/a": "h"}), [])

    def test_visible_drops_private(self):
        self.assertEqual(drift.visible({"a": 1, "b": 2}, {"b"}), {"a": 1})

    def test_mark_by_key_short_name_and_all(self):
        live = {"modules/a": "h1", "helpers/b.md": "h2"}
        self.assertEqual(drift.mark({}, live, ["a"]), {"modules/a": "h1"})
        self.assertEqual(drift.mark({}, live, ["helpers/b.md"]), {"helpers/b.md": "h2"})
        self.assertEqual(drift.mark({}, live, ["all"]),
                         {"modules/a": "h1", "helpers/b.md": "h2"})

    def test_scan(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "modules" / "m1").mkdir(parents=True)
            (root / "modules" / "m1" / "MODULE.md").write_text("x")
            (root / "modules" / "stray").mkdir()
            (root / "helpers").mkdir()
            (root / "helpers" / "h.md").write_text("y")
            self.assertEqual(sorted(drift.scan(root)), ["helpers/h.md", "modules/m1"])


if __name__ == "__main__":
    unittest.main()
