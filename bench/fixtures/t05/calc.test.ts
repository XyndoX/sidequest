import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { computeTargets } from './calc.ts';
import { bmrOffset } from './constants.ts';

const base = { heightCm: 180, weightKg: 80, birthYear: 1996, nowYear: 2026, activity: 'moderate' as const, goal: 'maintain' as const };

describe('computeTargets', () => {
  it('uses the sexless average when sex is omitted', () => {
    // bmr = 800 + 1125 - 150 - 78 = 1697; x1.6 = 2715.2 -> 2715
    const t = computeTargets(base);
    assert.equal(t.kcal, 2715);
    assert.equal(t.protein_g, 160);
    assert.equal(t.fat_g, 91);
    assert.equal(t.carbs_g, 314);
  });
  it('applies the male / female offsets', () => {
    assert.equal(computeTargets({ ...base, sex: 'm' }).kcal, 2848);
    assert.equal(computeTargets({ ...base, sex: 'f' }).kcal, 2582);
    assert.equal(bmrOffset(null), -78);
  });
  it('applies the goal delta', () => {
    assert.equal(computeTargets({ ...base, goal: 'cut' }).kcal, 2315);
    assert.equal(computeTargets({ ...base, goal: 'bulk' }).kcal, 3015);
  });
  it('never goes below the kcal floor', () => {
    const t = computeTargets({ ...base, weightKg: 40, heightCm: 150, activity: 'sedentary', goal: 'cut' });
    assert.equal(t.kcal, 1200);
  });
  it('never returns negative carbs', () => {
    assert.ok(computeTargets({ ...base, weightKg: 200, heightCm: 150, activity: 'sedentary', goal: 'cut' }).carbs_g >= 0);
  });
});
