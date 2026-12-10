import tempfile
import unittest
from pathlib import Path

from check import ScriptCheck, check_scripts, word_count


def make_unit(words_by_scene):
    d = Path(tempfile.mkdtemp())
    (d / "scripts").mkdir()
    (d / "videos").mkdir()
    for idx, text in words_by_scene.items():
        (d / "scripts" / f"scene_{idx}.txt").write_text(text)
        (d / "videos" / f"S{idx}_x.mp4").write_text("")
    return d


class CheckTest(unittest.TestCase):
    def test_word_count(self):
        d = make_unit({"00": "one two three"})
        self.assertEqual(word_count(d / "scripts" / "scene_00.txt"), 3)

    def test_wpm_and_fits(self):
        text = " ".join(["w"] * 190)
        d = make_unit({"00": text, "01": text})
        durations = {"S00_x.mp4": 60.0, "S01_x.mp4": 30.0}
        res = check_scripts(d, duration_fn=lambda p: durations[p.name])
        self.assertEqual([round(r.wpm) for r in res], [190, 380])
        self.assertEqual([r.fits for r in res], [True, False])

    def test_missing_video_or_probe(self):
        d = make_unit({"00": "a b"})
        (d / "scripts" / "scene_07.txt").write_text("a")
        res = check_scripts(d, duration_fn=lambda p: None)
        self.assertEqual([r.wpm for r in res], [None, None])
        self.assertIsNone(res[1].video)
        self.assertFalse(res[0].fits)

    def test_to_dict(self):
        c = ScriptCheck(Path("s.txt"), None, 10, 5.0, 120.0)
        self.assertEqual(c.to_dict()["target_wpm"], 190.0)
        self.assertFalse(c.to_dict()["fits"])


if __name__ == "__main__":
    unittest.main()
