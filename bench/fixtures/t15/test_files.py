import tempfile
import unittest
from pathlib import Path

from files import index_from_script, index_from_video, list_scene_videos, list_scripts


class FilesTest(unittest.TestCase):
    def test_index_helpers(self):
        self.assertEqual(index_from_script(Path("scripts/scene_05.txt")), "05")
        self.assertEqual(index_from_video(Path("videos/S05_Foo_Bar.mp4")), "05")
        self.assertEqual(index_from_video(Path("videos/S5_Foo.mp4")), "05")
        self.assertEqual(index_from_video(Path("videos/final.mp4")), "")

    def test_listing(self):
        d = Path(tempfile.mkdtemp())
        self.assertEqual(list_scripts(d), [])
        self.assertEqual(list_scene_videos(d), [])
        (d / "scripts").mkdir()
        (d / "videos").mkdir()
        for n in ("scene_01.txt", "scene_00.txt"):
            (d / "scripts" / n).write_text("x")
        (d / "videos" / "S00_a.mp4").write_text("")
        self.assertEqual([p.name for p in list_scripts(d)], ["scene_00.txt", "scene_01.txt"])
        self.assertEqual([p.name for p in list_scene_videos(d)], ["S00_a.mp4"])


if __name__ == "__main__":
    unittest.main()
