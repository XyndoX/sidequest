// streak.ts: "week streak": the number of consecutive calendar weeks
// (Monday-anchored, local time) in which the user logged at least one activity,
// counting back from the current week. A one-week grace applies: if you haven't
// trained *yet* this week, the streak is still alive as long as last week counts.
//
// Pure + dependency-free so it can be unit-tested in node.
import { mondayOf, weekKey } from './weeks.ts';

/**
 * @param activityDates the user's (finished) activity start dates, any order.
 * @param now injectable "today" for deterministic tests; defaults to new Date().
 */
export function computeWeekStreak(activityDates: Date[], now: Date = new Date()): number {
  if (activityDates.length === 0) return 0;

  const weeks = new Set(activityDates.map(weekKey));

  // Anchor at the current week; if it has no activity yet, drop back one week
  // (grace) before deciding the streak is broken. We step back 604800000 ms
  // (7 * 24h) per week, which is exact because every week has the same length.
  const cursor = mondayOf(now);
  if (!weeks.has(weekKey(cursor))) {
    cursor.setDate(cursor.getDate() - 7);
    if (!weeks.has(weekKey(cursor))) return 0;
  }

  let streak = 0;
  while (weeks.has(weekKey(cursor))) {
    streak += 1;
    cursor.setDate(cursor.getDate() - 7);
  }
  return streak;
}
