// label.ts: display text for a window.
import type { UsualWindow } from './window.ts';

function hour12(h: number): { n: number; pm: boolean } {
  const pm = h >= 12;
  const n = h % 12 === 0 ? 12 : h % 12;
  return { n, pm };
}

/** "17-21 Uhr" (de) / "5-9 pm" (en). Meridiems are only repeated when they differ. */
export function windowLabel(w: UsualWindow, locale: 'en' | 'de'): string {
  if (locale === 'de') return `${w.startHour}-${w.endHour} Uhr`;
  const a = hour12(w.startHour);
  const b = hour12(w.endHour);
  return a.pm === b.pm
    ? `${a.n}-${b.n} ${a.pm ? 'pm' : 'am'}`
    : `${a.n} ${a.pm ? 'pm' : 'am'}-${b.n} ${b.pm ? 'pm' : 'am'}`;
}
