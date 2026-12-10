# usual window

Learns the 4-hour window of the day in which a user most often starts a session.

- `window.ts`: `usualWindow`, `isInWindow`, `hoursUntilWindow`. A window needs at least 3 sessions
  in the last 90 days, otherwise `usualWindow` returns null.
- `label.ts`: `windowLabel(w, locale)` for display.
- `calendar.ts`: `todaysEvent(now)`, date-based special days.

Run the tests with `node --experimental-strip-types --test *.test.ts` (Node 22).
