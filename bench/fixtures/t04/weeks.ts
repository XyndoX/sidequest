// weeks.ts: Monday-anchored calendar-week helpers (local time).

const MONDAY_OFFSET = 6; // getDay(): 0=Sun..6=Sat -> days since Monday = (getDay()+6)%7

/** Local-midnight Monday of the week containing `d`, as a fresh Date. */
export function mondayOf(d: Date): Date {
  const x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const daysSinceMonday = (x.getDay() + MONDAY_OFFSET) % 7;
  x.setDate(x.getDate() - daysSinceMonday);
  return x;
}

/** Stable per-week key (local Monday), used for set membership. */
export function weekKey(d: Date): string {
  const m = mondayOf(d);
  return `${m.getFullYear()}-${m.getMonth() + 1}-${m.getDate()}`;
}
