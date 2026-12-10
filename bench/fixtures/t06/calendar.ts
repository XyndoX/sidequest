// calendar.ts: special-day events that depend on the date alone.

export type CalendarEvent = 'earlybird' | 'sunday' | 'monday' | 'monthend';

/**
 * The ONE calendar event today, in precedence order: earlybird > sunday >
 * monday > monthend. Exactly one is returned, never a list.
 *
 * 'earlybird' is 06:00-08:59 local, matching the backend's hour slot.
 */
export function todaysEvent(now: Date): CalendarEvent | null {
  const h = now.getHours();
  if (h === 6 || h === 7) return 'earlybird';
  const day = now.getDay(); // 0 = Sunday
  if (day === 0) return 'sunday';
  if (day === 1) return 'monday';
  const tomorrow = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
  if (tomorrow.getMonth() !== now.getMonth()) return 'monthend';
  return null;
}
