import unittest

from slugs import derive_slug


class SlugTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(derive_slug("Unit 8 - Regression"), "unit8regression")

    def test_umlauts(self):
        self.assertEqual(derive_slug("Übung für Öl"), "uebungfueroel")

    def test_keeps_underscore(self):
        self.assertEqual(derive_slug("a_b c"), "a_bc")


if __name__ == "__main__":
    unittest.main()
