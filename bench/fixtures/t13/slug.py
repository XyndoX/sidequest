"""Turn a git remote URL into an 'owner/name' slug."""
import re


def slug(url):
    m = re.search(r"git\.example\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url or "")
    return f"{m[1]}/{m[2]}" if m else None
