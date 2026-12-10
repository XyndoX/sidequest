import tempfile
import unittest
from pathlib import Path

from info import expected_layout, inspect_unit


class InfoTest(unittest.TestCase):
    def test_inspect_unit(self):
        d = Path(tempfile.mkdtemp())
        (d / "intro.py").write_text("class S00_start(Scene):\n  pass\nclass S01_next(Scene):\n  pass\n")
        (d / "scripts").mkdir()
        (d / "scripts" / "scene_00.txt").write_text("hello")
        info = inspect_unit(d)
        self.assertEqual(info.slug, "intro")
        self.assertEqual(info.scenes, ["S00_start", "S01_next"])
        out = info.to_dict()
        self.assertEqual(out["counts"], {"scenes": 2, "scripts": 1})
        self.assertEqual(out["outline_status"], "missing")

    def test_not_a_dir(self):
        with self.assertRaises(FileNotFoundError):
            inspect_unit("/nonexistent/unit")

    def test_expected_layout(self):
        self.assertEqual(expected_layout("Unit 1", "/r"), {"slug": "unit1", "unit_dir": "/r/Unit 1"})


if __name__ == "__main__":
    unittest.main()
