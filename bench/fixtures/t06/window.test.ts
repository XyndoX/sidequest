import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { usualWindow, isInWindow, MIN_SESSIONS } from './window.ts';
import { windowLabel } from './label.ts';
import { todaysEvent } from './calendar.ts';

const NOW = new Date(2026, 8, 8, 12, 0);
const at = (hour: number, n: number) =>
  Array.from({ length: n }, (_, i) => new Date(2026, 8, 7 - i, hour, 15));

describe('usualWindow', () => {
  it('is null below the minimum session count', () => {
    assert.equal(usualWindow(at(18, MIN_SESSIONS - 1), NOW), null);
  });
  it('finds the busiest 4-hour window', () => {
    const w = usualWindow([...at(18, 6), ...at(7, 2)], NOW)!;
    assert.equal(w.sessions, 6);
    assert.ok(w.startHour <= 18 && 18 < w.startHour + 4);
  });
  it('ties go to the earlier start', () => {
    const w = usualWindow(at(18, 5), NOW)!;
    assert.equal(w.startHour, 15);
  });
  it('ignores sessions older than 90 days', () => {
    const old = Array.from({ length: 10 }, () => new Date(2026, 3, 1, 6, 0));
    assert.equal(usualWindow([...old, ...at(18, 4)], NOW)!.sessions, 4);
  });
  it('wraps past midnight', () => {
    const w = usualWindow([...at(23, 3), ...at(0, 3)], NOW)!;
    assert.equal(w.sessions, 6);
    assert.ok(w.endHour < w.startHour);
  });
});

describe('isInWindow', () => {
  it('handles a wrapping window', () => {
    const w = { startHour: 22, endHour: 2, sessions: 5 };
    assert.equal(isInWindow(new Date(2026, 8, 8, 23, 30), w), true);
    assert.equal(isInWindow(new Date(2026, 8, 8, 0, 30), w), true);
    assert.equal(isInWindow(new Date(2026, 8, 8, 12, 0), w), false);
    assert.equal(isInWindow(NOW, null), false);
  });
});

describe('windowLabel', () => {
  it('formats en and de', () => {
    assert.equal(windowLabel({ startHour: 17, endHour: 21, sessions: 1 }, 'de'), '17-21 Uhr');
    assert.equal(windowLabel({ startHour: 17, endHour: 21, sessions: 1 }, 'en'), '5-9 pm');
    assert.equal(windowLabel({ startHour: 10, endHour: 14, sessions: 1 }, 'en'), '10 am-2 pm');
  });
});

describe('todaysEvent', () => {
  it('picks one event by precedence', () => {
    assert.equal(todaysEvent(new Date(2026, 8, 8, 6, 30)), 'earlybird');
    assert.equal(todaysEvent(new Date(2026, 8, 6, 12, 0)), 'sunday');
    assert.equal(todaysEvent(new Date(2026, 8, 7, 12, 0)), 'monday');
    assert.equal(todaysEvent(new Date(2026, 8, 30, 12, 0)), 'monthend');
    assert.equal(todaysEvent(new Date(2026, 8, 9, 12, 0)), null);
  });
});
