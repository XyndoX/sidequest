import unittest

from config_lines import parse_lines


class ParseLinesTest(unittest.TestCase):
    def test_skips_blank_and_comment_lines(self):
        self.assertEqual(parse_lines("# head\nalpha\n\nbeta\n"), ["alpha", "beta"])

    def test_empty(self):
        self.assertEqual(parse_lines(""), [])


if __name__ == "__main__":
    unittest.main()
