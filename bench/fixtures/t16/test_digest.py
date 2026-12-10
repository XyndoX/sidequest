import unittest

from digest import build_email, skip_reason

CFG = {"to": "a@example.com", "from": "b@example.com", "smtp_host": "h", "smtp_port": 587,
       "smtp_user": "u", "smtp_password": "p", "enabled": True}
ENTRIES = [("one.md", "first"), ("two.md", "")]


def bodies(msg):
    plain, html = msg.get_payload()
    return plain.get_payload(decode=True).decode(), html.get_payload(decode=True).decode()


class DigestTest(unittest.TestCase):
    def test_build_email(self):
        msg = build_email(ENTRIES, CFG)
        self.assertEqual(msg["To"], "a@example.com")
        self.assertIn("2 new post(s)", msg["Subject"])
        plain, html = bodies(msg)
        self.assertIn("• one.md", plain)
        self.assertIn("    first", plain)
        self.assertIn("<li", html)
        self.assertIn("two.md", html)

    def test_html_escapes_angle_brackets(self):
        _, html = bodies(build_email([("<b>.md", "x")], CFG))
        self.assertIn("&lt;b&gt;.md", html)

    def test_skip_reason(self):
        full = {"notifications": {"email": dict(CFG)}}
        self.assertIsNone(skip_reason(full, ENTRIES))
        self.assertEqual(skip_reason({}, ENTRIES), "email notifications disabled")
        self.assertEqual(skip_reason(full, []), "no entries in manifest")
        broken = {"notifications": {"email": {"enabled": True, "to": "x"}}}
        self.assertIn("from", skip_reason(broken, ENTRIES))


if __name__ == "__main__":
    unittest.main()
