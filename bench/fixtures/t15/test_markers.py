import unittest

from markers import parse_ffmeta_chapters

META = """;FFMETADATA1
[CHAPTER]
TIMEBASE=1/1000
START=0
END=1500
title=Intro
[CHAPTER]
TIMEBASE=1/1000
START=1500
title=Broken
"""


class MarkersTest(unittest.TestCase):
    def test_parse(self):
        ch = parse_ffmeta_chapters(META)
        self.assertEqual(ch[0], {"title": "Intro", "start_ms": 0, "end_ms": 1500, "duration_ms": 1500})
        self.assertIsNone(ch[1]["end_ms"])
        self.assertIsNone(ch[1]["duration_ms"])

    def test_empty(self):
        self.assertEqual(parse_ffmeta_chapters(";FFMETADATA1\n"), [])


if __name__ == "__main__":
    unittest.main()
