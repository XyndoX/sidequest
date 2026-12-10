"""Read the plain-text config lists (one entry per line, '#' starts a comment line)."""


def parse_lines(text):
    return [l for l in text.splitlines() if l.strip() and not l.startswith("#")]
