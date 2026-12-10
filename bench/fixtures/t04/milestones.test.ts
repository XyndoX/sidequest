import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { reachedStreakMilestone, STREAK_MILESTONES } from './milestones.ts';

describe('reachedStreakMilestone', () => {
  it('returns null when the streak did not grow', () => {
    assert.equal(reachedStreakMilestone(4, 4), null);
    assert.equal(reachedStreakMilestone(5, 3), null);
  });
  it('returns the milestone when a activity crosses it', () => {
    assert.equal(reachedStreakMilestone(3, 4), 4);
    assert.equal(reachedStreakMilestone(7, 8), 8);
    assert.equal(reachedStreakMilestone(51, 52), 52);
  });
  it('returns null for non-milestone increments', () => {
    assert.equal(reachedStreakMilestone(4, 5), null);
    assert.equal(reachedStreakMilestone(52, 53), null);
  });
  it('returns the highest milestone crossed on a multi-week jump', () => {
    assert.equal(reachedStreakMilestone(2, 9), 8);
    assert.equal(reachedStreakMilestone(0, 52), 52);
  });
  it('exposes the canonical milestone set', () => {
    assert.deepEqual([...STREAK_MILESTONES], [4, 8, 12, 26, 52]);
  });
});
