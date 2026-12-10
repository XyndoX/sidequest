import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { computeWeekStreak } from './streak.ts';

// A fixed "today": Wednesday 2026-07-08 (its week's Monday is 2026-07-06).
const NOW = new Date(2026, 6, 8);
const d = (y: number, m: number, day: number) => new Date(y, m - 1, day);

describe('computeWeekStreak', () => {
  it('is 0 with no activities', () => {
    assert.equal(computeWeekStreak([], NOW), 0);
  });
  it('counts 1 for a single activity in the current week', () => {
    assert.equal(computeWeekStreak([d(2026, 7, 7)], NOW), 1);
  });
  it('collapses multiple activities in the same week to a single week', () => {
    assert.equal(computeWeekStreak([d(2026, 7, 6), d(2026, 7, 7), d(2026, 7, 8)], NOW), 1);
  });
  it('counts consecutive weeks including the current one', () => {
    assert.equal(computeWeekStreak([d(2026, 7, 7), d(2026, 6, 30), d(2026, 6, 23)], NOW), 3);
  });
  it('applies the one-week grace: no activity this week yet, last week counts', () => {
    assert.equal(computeWeekStreak([d(2026, 6, 30), d(2026, 6, 23)], NOW), 2);
  });
  it('breaks when both the current and previous week are empty', () => {
    assert.equal(computeWeekStreak([d(2026, 6, 23), d(2026, 6, 16)], NOW), 0);
  });
  it('stops at the first gap, not counting older isolated weeks', () => {
    const dates = [d(2026, 7, 7), d(2026, 6, 30), d(2026, 6, 9), d(2026, 6, 2)];
    assert.equal(computeWeekStreak(dates, NOW), 2);
  });
  it('treats Sunday and the following Monday as different weeks (Monday anchor)', () => {
    assert.equal(computeWeekStreak([d(2026, 7, 5), d(2026, 7, 6)], NOW), 2);
  });
});
