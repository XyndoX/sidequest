import { currentLocale } from './locale.ts';

// Dates and numbers. One rule: WORDS follow the interface language (relative-time words, list conjunctions, unit words,
// compact suffixes); DIGITS follow the region (separators). An English UI in a German region reads "$14.82" and
// "1,234.5", never "$14,82".
// Use these helpers instead of toLocale*() or hand-built "5 h ago" / "$" + n; `locale` pins one (tests, rare screens).

type When = number | string | Date;

const currentWordLocale = () => currentLocale();

/** Intl formatters are slow to build and these run per row: one per locale and options. */
const cache = new Map<string, Intl.DateTimeFormat | Intl.NumberFormat | Intl.RelativeTimeFormat>();
function memo<T extends Intl.DateTimeFormat | Intl.NumberFormat | Intl.RelativeTimeFormat>(
  kind: string,
  locale: string,
  o: object | undefined,
  make: () => T
): T {
  const key = `${kind}|${locale}|${o ? JSON.stringify(o) : ''}`;
  let f = cache.get(key) as T | undefined;
  if (!f) cache.set(key, (f = make()));
  return f;
}
const dtf = (locale: string, o?: Intl.DateTimeFormatOptions) =>
  memo('d', locale, o, () => new Intl.DateTimeFormat(locale, o));
const nf = (locale: string, o?: Intl.NumberFormatOptions) =>
  memo('n', locale, o, () => new Intl.NumberFormat(locale, o));
const rtf = (locale: string, style: Intl.RelativeTimeFormatStyle, numeric: 'auto' | 'always') =>
  memo(
    'r',
    locale,
    { style, numeric },
    () => new Intl.RelativeTimeFormat(locale, { style, numeric })
  );

const DATE: Intl.DateTimeFormatOptions = { year: 'numeric', month: 'numeric', day: 'numeric' };
const TIME: Intl.DateTimeFormatOptions = { hour: 'numeric', minute: '2-digit' };
const FIELDS = ['weekday', 'era', 'year', 'month', 'day', 'dayPeriod', 'hour', 'minute', 'second'];
/** toLocale*String's defaults: the given options, plus the date/time fields when they name none. */
const withDefaults = (o: Intl.DateTimeFormatOptions | undefined, d: Intl.DateTimeFormatOptions) =>
  o && (o.dateStyle || o.timeStyle || FIELDS.some((k) => k in o)) ? o : { ...d, ...o };

export const formatDate = (v: When, o?: Intl.DateTimeFormatOptions, locale = currentWordLocale()) =>
  dtf(locale, withDefaults(o, DATE)).format(new Date(v));

export const formatTime = (v: When, o?: Intl.DateTimeFormatOptions, locale = currentWordLocale()) =>
  dtf(locale, withDefaults(o, TIME)).format(new Date(v));

export const formatDateTime = (
  v: When,
  o?: Intl.DateTimeFormatOptions,
  locale = currentWordLocale()
) => dtf(locale, withDefaults(o, { ...DATE, ...TIME })).format(new Date(v));

/** Digits in the region's grouping and decimals (1,234.5 / 1.234,5). Counts and plain figures use this. */
export const formatNumber = (n: number, o?: Intl.NumberFormatOptions, locale = currentLocale()) =>
  nf(locale, o).format(n);

/** 1.2K, 3.4M; the suffix is a word, so it follows the interface language. */
export const formatCompact = (n: number, locale = currentWordLocale()) =>
  nf(locale, { notation: 'compact', maximumFractionDigits: 1 }).format(n);

/**
 * US dollars, one form everywhere: "$" before the amount, the region's digits, 2 decimals, up to 4 below $1 (agent costs
 * are often fractions of a cent): $0.0123, $0.84, $1,234.50 (de region: $0,84, $1.234,50). Not Intl's currency style,
 * which writes "0,84 $", "US$", "$US" or "USD" depending on the locale.
 */
export function formatUsd(v: number, locale = currentLocale()): string {
  const digits = nf(locale, {
    minimumFractionDigits: 2,
    maximumFractionDigits: Math.abs(v) < 1 ? 4 : 2,
  }).format(Math.abs(v));
  return `${v < 0 ? '-' : ''}$${digits}`;
}

// Seconds per unit, largest first; months are calendar months.
const UNITS: [Intl.RelativeTimeFormatUnit, number][] = [
  ['year', 365 * 86_400],
  ['month', 30 * 86_400],
  ['week', 7 * 86_400],
  ['day', 86_400],
  ['hour', 3600],
  ['minute', 60],
];

/**
 * Relative time in words, in the interface language. The default is the long form for tooltips and sentences
 * ("5 minutes ago", "yesterday", "in 2 days"); lists use formatAgo.
 */
export function formatRelative(ts: number, now = Date.now(), locale = currentWordLocale()): string {
  const s = Math.round((ts - now) / 1000);
  const f = rtf(locale, 'long', 'auto');
  for (const [unit, size] of UNITS)
    if (Math.abs(s) >= size) return f.format(Math.round(s / size), unit);
  return f.format(0, 'second');
}

/**
 * The list form of "how long ago", the same on every screen: "now" under a minute, "5 min ago", "5 hr ago",
 * "3 days ago" (German "vor 5 Std."), then the date from a week on ("18 Nov"; with the year when not this year).
 * Never seconds. Put the exact time (formatDateTime) in the tooltip.
 */
export function formatAgo(ts: number, now = Date.now(), locale = currentWordLocale()): string {
  const s = Math.max(0, Math.round((now - ts) / 1000));
  if (s < 60) return rtf(locale, 'short', 'auto').format(0, 'second');
  if (s > 7 * 86_400) {
    const year = new Date(ts).getFullYear() !== new Date(now).getFullYear();
    return formatDate(
      ts,
      year
        ? { day: 'numeric', month: 'short', year: 'numeric' }
        : { day: 'numeric', month: 'short' },
      locale
    );
  }
  for (const [unit, size] of UNITS.slice(3))
    if (s >= size) {
      const ago = rtf(locale, 'short', 'always').format(-Math.floor(s / size), unit);
      // English units without the abbreviation period ("5 hr ago"); German keeps "vor 5 Std.".
      return locale.startsWith('en') ? ago.replace(/\.(?= ago$)/, '') : ago;
    }
  return '';
}

/**
 * A length of time in SI symbols, which read the same in en/de/fr/it: "0.4 s" ("0,4 s"), "42 s", "2 min 5 s",
 * "1 h 2 min", "1 h" (no "0 min"), "2 d 13 h" from two days on. Digits follow the region. The app's one duration form.
 */
export function formatDuration(ms: number, locale = currentLocale()): string {
  if (ms < 10_000)
    return `${nf(locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(ms / 1000)} s`;
  const s = Math.round(ms / 1000);
  if (s < 60) return `${s} s`;
  const m = Math.floor(s / 60);
  if (m < 60) return s % 60 ? `${m} min ${s % 60} s` : `${m} min`;
  const h = Math.floor(m / 60);
  // From two days on, days and hours ("2 d 13 h") read better than "61 h 16 min".
  if (h >= 48) return h % 24 ? `${Math.floor(h / 24)} d ${h % 24} h` : `${h / 24} d`;
  return m % 60 ? `${h} h ${m % 60} min` : `${h} h`;
}

/** "A, B and C" ("A, B und C"), in the interface language. */
export const formatList = (
  items: string[],
  type: Intl.ListFormatType = 'conjunction',
  locale = currentWordLocale()
) => new Intl.ListFormat(locale, { type }).format(items);
