import tempfile
import unittest
from pathlib import Path

from check import ScriptCheck, check_scripts


def make_unit(text):
    d = Path(tempfile.mkdtemp())
    (d / "scripts").mkdir()
    (d / "videos").mkdir()
    (d / "scripts" / "scene_00.txt").write_text(text)
    (d / "videos" / "S00_x.mp4").write_text("")
    return d


class HiddenT15(unittest.TestCase):
    def test_default_tolerance_unchanged(self):
        c = ScriptCheck(Path("s"), None, 1, 1.0, 215.0)
        self.assertTrue(c.fits)
        self.assertEqual(c.to_dict()["tolerance"], 30)
        self.assertFalse(ScriptCheck(Path("s"), None, 1, 1.0, 225.0).fits)

    def test_tolerance_field(self):
        c = ScriptCheck(Path("s"), None, 1, 1.0, 205.0, tolerance=10)
        self.assertFalse(c.fits)
        self.assertTrue(ScriptCheck(Path("s"), None, 1, 1.0, 195.0, tolerance=10).fits)
        self.assertTrue(ScriptCheck(Path("s"), None, 1, 1.0, 140.0, target_wpm=150.0, tolerance=10).fits)

    def test_check_scripts_passes_tolerance(self):
        d = make_unit(" ".join(["w"] * 210))  # 210 words in 60 s = 210 wpm
        strict = check_scripts(d, duration_fn=lambda p: 60.0, tolerance=10)
        loose = check_scripts(d, duration_fn=lambda p: 60.0, tolerance=25)
        default = check_scripts(d, duration_fn=lambda p: 60.0)
        self.assertEqual([r.fits for r in strict], [False])
        self.assertEqual([r.fits for r in loose], [True])
        self.assertEqual([r.fits for r in default], [True])
        self.assertEqual(strict[0].to_dict()["tolerance"], 10)


if __name__ == "__main__":
    unittest.main()
