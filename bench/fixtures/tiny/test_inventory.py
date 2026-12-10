import unittest

from inventory import add_item, remove_item, summary


class InventoryTest(unittest.TestCase):
    def test_add_and_remove(self):
        s = add_item({}, "apple", 3)
        self.assertEqual(remove_item(s, "apple", 1), {"apple": 2})

    def test_summary(self):
        self.assertEqual(summary({"apple": 2, "pear": 1}), "2 apples\n1 pear")


if __name__ == "__main__":
    unittest.main()
