import tempfile
import unittest
from pathlib import Path

from manifest import read_manifest


class ManifestTest(unittest.TestCase):
    def test_missing_file(self):
        self.assertEqual(read_manifest(Path("/nonexistent/summary.txt")), [])

    def test_parse(self):
        p = Path(tempfile.mkdtemp()) / "summary.txt"
        p.write_text("a.md|first note\n\nb.md\nc.md| with | pipe \n", encoding="utf-8")
        self.assertEqual(
            read_manifest(p),
            [("a.md", "first note"), ("b.md", ""), ("c.md", "with | pipe")],
        )


if __name__ == "__main__":
    unittest.main()
