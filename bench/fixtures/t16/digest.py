"""Build the e-mail digest for the latest pipeline run.

Skips (instead of failing) on disabled notifications, missing SMTP settings or
an empty manifest, so the scheduled pipeline never aborts because of
notification problems.
"""
from __future__ import annotations

from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

REQUIRED_FIELDS = ("to", "from", "smtp_host", "smtp_port", "smtp_password")


def skip_reason(config: dict, entries: list[tuple[str, str]]) -> str | None:
    """Return why no digest should be sent, or None when it should."""
    notif = (config.get("notifications") or {}).get("email") or {}
    if not notif.get("enabled"):
        return "email notifications disabled"
    missing = [k for k in REQUIRED_FIELDS if not notif.get(k)]
    if missing:
        return f"email config missing field(s): {', '.join(missing)}"
    if not entries:
        return "no entries in manifest"
    return None


def build_email(entries: list[tuple[str, str]], cfg: dict) -> MIMEMultipart:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    subject = f"Import Pipeline — {len(entries)} new post(s) processed ({now})"

    plain_lines: list[str] = [
        f"Import pipeline run @ {now}",
        f"{len(entries)} new note(s) created.",
        "",
    ]
    html_items: list[str] = []
    for filename, summary in entries:
        plain_lines.append(f"• {filename}")
        if summary:
            plain_lines.append(f"    {summary}")
        plain_lines.append("")
        safe_filename = filename.replace("<", "&lt;").replace(">", "&gt;")
        safe_summary = summary.replace("<", "&lt;").replace(">", "&gt;")
        html_items.append(
            "<li style='margin-bottom:14px;'>"
            f"<div style='font-weight:600;color:#1f2937;'>{safe_filename}</div>"
            f"<div style='color:#4b5563;margin-top:4px;'>{safe_summary}</div>"
            "</li>"
        )

    plain = "\n".join(plain_lines)
    html = (
        "<html><body style='font-family:-apple-system,Helvetica,Arial,sans-serif;color:#111827;'>"
        f"<h2 style='color:#1f2937;margin-bottom:4px;'>Import Pipeline</h2>"
        f"<p style='color:#6b7280;margin-top:0;'>Run @ {now} — {len(entries)} new note(s) created.</p>"
        f"<ul style='padding-left:18px;'>{''.join(html_items)}</ul>"
        "</body></html>"
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = cfg["from"]
    msg["To"] = cfg["to"]
    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    return msg
