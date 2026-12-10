import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import * as m from './window.ts';

const at = (h: number, min = 0) => new Date(2026, 8, 8, h, min);
const f = (m as any).windowProgress;

describe('windowProgress', () => {
  it('is a function', () => assert.equal(typeof f, 'function'));
  it('is the elapsed fraction while inside a normal window', () => {
    const w = { startHour: 17, endHour: 21, sessions: 5 };
    assert.equal(f(at(17), w), 0);
    assert.equal(f(at(19), w), 0.5);
    assert.equal(f(at(20, 30), w), 0.875);
  });
  it('is null outside the window or without one', () => {
    const w = { startHour: 17, endHour: 21, sessions: 5 };
    assert.equal(f(at(21), w), null);
    assert.equal(f(at(9), w), null);
    assert.equal(f(at(19), null), null);
  });
  it('works across midnight', () => {
    const w = { startHour: 22, endHour: 2, sessions: 5 };
    assert.equal(f(at(23, 30), w), 0.375);
    assert.equal(f(at(0), w), 0.5);
    assert.equal(f(at(1, 59), w) < 1, true);
    assert.equal(f(at(2), w), null);
  });
});
