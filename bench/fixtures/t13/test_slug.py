import unittest

from slug import slug


class SlugTest(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(slug("https://git.example.com/a/b.git"), "a/b")
        self.assertEqual(slug("git@git.example.com:a/b"), "a/b")
        self.assertEqual(slug("https://git.example.com/a/b/"), "a/b")

    def test_not_a_match(self):
        self.assertIsNone(slug("https://other.example.org/a/b"))
        self.assertIsNone(slug(None))


if __name__ == "__main__":
    unittest.main()
