import unittest

from digest import build_email

CFG = {"to": "a@example.com", "from": "b@example.com"}
ENTRIES = [(f"n{i}.md", f"s{i}") for i in range(5)]


def bodies(msg):
    plain, html = msg.get_payload()
    return plain.get_payload(decode=True).decode(), html.get_payload(decode=True).decode()


class HiddenT16(unittest.TestCase):
    def test_truncates(self):
        msg = build_email(ENTRIES, CFG, max_items=2)
        plain, html = bodies(msg)
        for body in (plain, html):
            self.assertIn("n0.md", body)
            self.assertIn("n1.md", body)
            self.assertNotIn("n2.md", body)
            self.assertNotIn("n4.md", body)
            self.assertIn("and 3 more", body)
        self.assertEqual(html.count("<li"), 3)

    def test_subject_and_header_count_all(self):
        msg = build_email(ENTRIES, CFG, max_items=2)
        plain, _ = bodies(msg)
        self.assertIn("5 new post(s)", msg["Subject"])
        self.assertIn("5 new note(s) created.", plain)

    def test_no_limit_or_fits(self):
        for kwargs in ({}, {"max_items": None}, {"max_items": 5}, {"max_items": 10}):
            plain, html = bodies(build_email(ENTRIES, CFG, **kwargs))
            self.assertNotIn(" more", plain)
            self.assertNotIn(" more", html)
            self.assertIn("n4.md", plain)
            self.assertEqual(html.count("<li"), 5)


if __name__ == "__main__":
    unittest.main()
