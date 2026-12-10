// milestones.ts: week-streak values worth a moment.

// Kept sorted ascending.
export const STREAK_MILESTONES = [4, 8, 12, 26, 52] as const;

/**
 * Given the week-streak BEFORE a activity and AFTER it, return the milestone this
 * activity just crossed, or null if none. Only fires when the streak actually
 * grew (`after > before`), so a second activity in the same week (which leaves the
 * streak unchanged) never re-triggers. On a multi-week jump the highest crossed
 * milestone wins.
 */
export function reachedStreakMilestone(before: number, after: number): number | null {
  if (after <= before) return null;
  const crossed = STREAK_MILESTONES.filter((m) => m > before && m <= after);
  return crossed.length ? Math.max(...crossed) : null;
}

/** Copy for a reached milestone, e.g. "26 weeks. Earned." */
export function milestoneLine(weeks: number): string {
  return `${weeks} week${weeks === 0 ? '' : 's'}. Earned.`;
}
