import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { computeTargets } from './calc.ts';
import { GOAL_DELTA, GOAL_LABELS } from './constants.ts';

const base = { heightCm: 180, weightKg: 80, birthYear: 1996, nowYear: 2026, activity: 'moderate' as const };

describe('recomp goal', () => {
  it('has a delta of -150 kcal and a label', () => {
    assert.equal((GOAL_DELTA as any).recomp, -150);
    assert.equal(typeof (GOAL_LABELS as any).recomp, 'string');
    assert.ok((GOAL_LABELS as any).recomp.length > 0);
  });
  it('sits between maintain and cut', () => {
    const m = computeTargets({ ...base, goal: 'maintain' }).kcal;
    const r = computeTargets({ ...base, goal: 'recomp' as any }).kcal;
    assert.equal(r, m - 150);
    assert.equal(r, 2565);
  });
  it('still respects the kcal floor', () => {
    const t = computeTargets({ ...base, weightKg: 40, heightCm: 150, activity: 'sedentary', goal: 'recomp' as any });
    assert.equal(t.kcal, 1200);
  });
});
