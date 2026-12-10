import tempfile
import unittest
from pathlib import Path

from info import inspect_unit
from scan import missing_scene_numbers


class HiddenT14(unittest.TestCase):
    def test_gaps(self):
        self.assertEqual(missing_scene_numbers(["S00_a", "S02_b", "S05_c"]), [1, 3, 4])

    def test_no_gaps_and_empty(self):
        self.assertEqual(missing_scene_numbers(["S00_a", "S01_b"]), [])
        self.assertEqual(missing_scene_numbers([]), [])

    def test_unsorted_duplicates_and_unpadded(self):
        self.assertEqual(missing_scene_numbers(["S3_x", "S00_a", "S3_y", "S01_b"]), [2])

    def test_starts_above_zero(self):
        self.assertEqual(missing_scene_numbers(["S02_a"]), [0, 1])

    def test_ignores_non_scene_names(self):
        self.assertEqual(missing_scene_numbers(["Helper", "S01_a"]), [0])

    def test_to_dict(self):
        d = Path(tempfile.mkdtemp())
        (d / "u.py").write_text("class S00_a(Scene):\n  pass\nclass S02_b(Scene):\n  pass\n")
        self.assertEqual(inspect_unit(d).to_dict()["missing_scenes"], [1])
        e = Path(tempfile.mkdtemp())
        self.assertEqual(inspect_unit(e).to_dict()["missing_scenes"], [])


if __name__ == "__main__":
    unittest.main()
