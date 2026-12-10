// window.ts: the 4-hour window of the day a user most often shows up, learned
// from their own history of session start times.
//
// Pure: no framework, no I/O. A backend computes the same window in SQL, so if
// you change the scoring here, change that query too.
//
// TIMEZONE: this side reads the device's local clock (Date#getHours); the backend
// is pinned to one fixed zone, so a travelling user's window can drift against it.

/** A learned window. `endHour` is exclusive and may wrap past midnight. */
export type UsualWindow = {
  /** Local hour the window opens, 0-23. */
  startHour: number;
  /** Local hour it closes (exclusive), `(startHour + 4) % 24`. */
  endHour: number;
  /** How many of the scored sessions started inside it. */
  sessions: number;
};

/** Length of the window, in hours. One knob, used by every function here. */
export const WINDOW_HOURS = 4;
/** Below this many sessions in the scoring span there is nothing to learn from. */
export const MIN_SESSIONS = 4;
const SPAN_DAYS = 90;

/**
 * The most-frequent 4-hour window over the last 90 days.
 *
 * Every hour-aligned window (00-04, 01-05, ... 23-03) is scored by how many
 * session starts fall inside it; the best score wins and ties go to the EARLIER
 * start, so the answer is stable rather than dependent on input order. Windows
 * wrap midnight.
 *
 * Returns null below `MIN_SESSIONS` sessions in the span.
 */
export function usualWindow(startTimes: readonly Date[], now: Date = new Date()): UsualWindow | null {
  const cutoff = now.getTime() - SPAN_DAYS * 24 * 60 * 60 * 1000;
  const hours: number[] = [];
  for (const d of startTimes) {
    const ms = d?.getTime?.();
    if (typeof ms !== 'number' || Number.isNaN(ms) || ms < cutoff) continue;
    hours.push(d.getHours());
  }
  if (hours.length < MIN_SESSIONS) return null;

  let bestStart = 0;
  let bestCount = -1;
  for (let start = 0; start < 24; start++) {
    let count = 0;
    for (const h of hours) if ((h - start + 24) % 24 < WINDOW_HOURS) count++;
    // strict `>`: the first (earliest) start hour keeps a tie
    if (count > bestCount) {
      bestCount = count;
      bestStart = start;
    }
  }
  return { startHour: bestStart, endHour: (bestStart + WINDOW_HOURS) % 24, sessions: bestCount };
}

/** Is `now` inside the window? Wrap-safe (22-02 contains 23:30 and 00:30). */
export function isInWindow(now: Date, w: UsualWindow | null): boolean {
  if (!w) return false;
  const h = now.getHours();
  return w.startHour < w.endHour
    ? h >= w.startHour && h < w.endHour
    : h >= w.startHour || h < w.endHour;
}

/**
 * Whole hours until the window opens again. 0 while it is open. Used for an
 * "in 2 h" chip, so it rounds UP: 90 minutes to go reads "in 2 h", never
 * "in 1 h" for something that is 90 minutes away.
 */
export function hoursUntilWindow(now: Date, w: UsualWindow | null): number {
  if (!w) return 0;
  if (isInWindow(now, w)) return 0;
  const minutesNow = now.getHours() * 60 + now.getMinutes();
  const minutesStart = w.startHour * 60;
  const delta = (minutesStart - minutesNow + 24 * 60) % (24 * 60);
  return Math.floor(delta / 60);
}
