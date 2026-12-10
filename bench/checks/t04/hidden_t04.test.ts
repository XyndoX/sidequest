import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import * as m from './milestones.ts';

describe('nextStreakMilestone', () => {
  it('returns the smallest milestone strictly above the streak', () => {
    const f = (m as any).nextStreakMilestone;
    assert.equal(typeof f, 'function');
    assert.equal(f(0), 4);
    assert.equal(f(3), 4);
    assert.equal(f(4), 8);
    assert.equal(f(11), 12);
    assert.equal(f(12), 26);
    assert.equal(f(51), 52);
  });
  it('returns null at or past the last milestone', () => {
    const f = (m as any).nextStreakMilestone;
    assert.equal(f(52), null);
    assert.equal(f(100), null);
  });
});
