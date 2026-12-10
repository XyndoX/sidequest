# lockdrift

Small tool that tells you which items changed since they were last locked.

- `lockfile.py`: load/save the lock file and hash an item (a file or a directory).
- `drift.py`: `scan` finds live items, `classify` lists the new and changed ones, `mark` records items as locked.
- `config_lines.py`: reads the plain-text list files such as `private.txt`. Items listed there are never dropped from the report: they show up marked "(private)".
- `slug.py`: turns a remote URL into `owner/name`.

Run the tests with `python3 -m unittest -q`.
