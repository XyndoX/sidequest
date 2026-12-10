import tempfile
import unittest
from pathlib import Path

from scan import doc_status, find_main_py, parse_scene_names


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_parse_scene_names_sorted_unique(self):
        py = self.tmp / "u.py"
        py.write_text("class S01_b(Scene):\n  pass\nclass S00_a(Scene):\n  pass\nclass Helper:\n  pass\n")
        self.assertEqual(parse_scene_names(py), ["S00_a", "S01_b"])

    def test_parse_missing_file(self):
        self.assertEqual(parse_scene_names(self.tmp / "nope.py"), [])

    def test_find_main_py(self):
        self.assertIsNone(find_main_py(self.tmp))
        (self.tmp / "b.py").write_text("")
        (self.tmp / "a.py").write_text("")
        self.assertEqual(find_main_py(self.tmp).name, "a.py")

    def test_doc_status(self):
        p = self.tmp / "OUTLINE.md"
        self.assertEqual(doc_status(p), "missing")
        p.write_text("")
        self.assertEqual(doc_status(p), "pending")
        p.write_text("<pending>\n<pending>\n")
        self.assertEqual(doc_status(p), "pending")
        p.write_text("Real text with one <pending> mention")
        self.assertEqual(doc_status(p), "drafted")


if __name__ == "__main__":
    unittest.main()
