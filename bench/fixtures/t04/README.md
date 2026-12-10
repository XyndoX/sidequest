# weekly streak

Small pure module that counts a user's "week streak".

- `weeks.ts`: Monday-anchored week helpers (`mondayOf`, `weekKey`).
- `streak.ts`: `computeWeekStreak(dates, now)`. Weeks are Sunday-anchored in local time; one empty
  current week is forgiven (grace), but a gap of two weeks resets the streak to 0.
- `milestones.ts`: the streak values that get a celebration and the copy for them.

Run the tests with `node --experimental-strip-types --test *.test.ts` (Node 22).
