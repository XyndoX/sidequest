import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { formatAgo, formatCompact, formatDuration, formatList, formatUsd } from './format.ts';

const MIN = 60_000;
const H = 60 * MIN;
const D = 24 * H;

describe('formatUsd', () => {
  it('writes the dollar sign first, two decimals, four below a dollar', () => {
    assert.equal(formatUsd(14.82, 'en-US'), '$14.82');
    assert.equal(formatUsd(0, 'en-US'), '$0.00');
    assert.equal(formatUsd(0.0842, 'en-US'), '$0.0842');
    assert.equal(formatUsd(1234.5, 'en-US'), '$1,234.50');
    assert.equal(formatUsd(-2, 'en-US'), '-$2.00');
  });
  it('uses the region digits', () => {
    assert.equal(formatUsd(29.824, 'de-DE'), '$29,82');
  });
});

describe('formatDuration', () => {
  it('uses SI symbols and drops empty parts', () => {
    assert.equal(formatDuration(1500, 'en-US'), '1.5 s');
    assert.equal(formatDuration(42_000, 'en-US'), '42 s');
    assert.equal(formatDuration(2 * MIN + 5000, 'en-US'), '2 min 5 s');
    assert.equal(formatDuration(H, 'en-US'), '1 h');
    assert.equal(formatDuration(H + 2 * MIN, 'en-US'), '1 h 2 min');
    assert.equal(formatDuration(2 * D + 13 * H, 'en-US'), '2 d 13 h');
  });
});

describe('formatAgo', () => {
  const now = Date.UTC(2025, 5, 15, 12, 0, 0);
  it('reads now, minutes, hours and days', () => {
    assert.equal(formatAgo(now + 5000, now, 'en-US'), 'now');
    assert.equal(formatAgo(now - 59_000, now, 'en-US'), 'now');
    assert.equal(formatAgo(now - 40 * MIN, now, 'en-US'), '40 min ago');
    assert.equal(formatAgo(now - 5 * H, now, 'en-US'), '5 hr ago');
    assert.equal(formatAgo(now - 3 * D, now, 'en-US'), '3 days ago');
  });
  it('switches to the date from a week on', () => {
    assert.equal(formatAgo(now - 10 * D, now, 'en-US'), 'Jun 5');
  });
});

describe('formatCompact and formatList', () => {
  it('abbreviates large numbers', () => {
    assert.equal(formatCompact(1234, 'en-US'), '1.2K');
    assert.equal(formatCompact(3_400_000, 'en-US'), '3.4M');
  });
  it('joins with a conjunction', () => {
    assert.equal(formatList(['A', 'B', 'C'], 'conjunction', 'en-US'), 'A, B, and C');
  });
});
