# rule importer

Imports automation rules from a CSV file.

- `csv.ts`: `parseCsv`, a small RFC-4180-style parser (quoted fields, escaped quotes, CRLF).
- `links.ts`: `postShortcode`, extracts the shortcode from a post URL.
- `importer.ts`: `toRules`, maps CSV rows to rules.

Columns: `post`, `keywords` (separated by commas or pipes), `message`, `whole_word`.

Run the tests with `node --experimental-strip-types --test *.test.ts` (Node 22).
