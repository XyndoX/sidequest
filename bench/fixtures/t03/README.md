# format helpers

Locale-aware formatting for the interface: money, durations, relative times, lists, compact numbers.

- `formatUsd`: US dollars, "$" before the amount. Always exactly 2 decimals, in the region's digits.
- `formatDuration`: a length of time in SI symbols ("42 s", "2 min 5 s", "2 d 13 h").
- `formatAgo`: the list form of "how long ago". It never shows seconds, and uses the date from a week on.
- `formatRelative`: the long form for tooltips and sentences ("5 minutes ago", "yesterday").

Every function takes an optional `locale` as its last argument, so tests and rare screens can pin one.
Run the tests with `node --experimental-strip-types --test *.test.ts`.
