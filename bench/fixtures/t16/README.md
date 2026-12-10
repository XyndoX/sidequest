# digest

Builds the summary e-mail sent after each pipeline run.

- `manifest.py` -- `read_manifest(path)` reads `last_run_summary.txt`
- `digest.py` -- `skip_reason(config, entries)` decides whether to send,
  `build_email(entries, cfg)` builds the multipart (plain + HTML) message

The SMTP port defaults to 587 and the connection uses STARTTLS.
Sending is not part of this module; the caller passes the message to `smtplib`.

Run the tests with `python3 -m unittest -q`.
