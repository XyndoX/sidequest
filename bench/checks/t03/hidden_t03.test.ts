import { test } from 'node:test';
import assert from 'node:assert/strict';
import { formatDuration } from './format.ts';

test('under one second reads in milliseconds', () => {
  assert.equal(formatDuration(0, 'en-US'), '0 ms');
  assert.equal(formatDuration(350, 'en-US'), '350 ms');
  assert.equal(formatDuration(349.6, 'en-US'), '350 ms');
  assert.equal(formatDuration(999, 'en-US'), '999 ms');
});

test('from one second on nothing changes', () => {
  assert.equal(formatDuration(1000, 'en-US'), '1.0 s');
  assert.equal(formatDuration(9400, 'en-US'), '9.4 s');
  assert.equal(formatDuration(42_000, 'en-US'), '42 s');
  assert.equal(formatDuration(125_000, 'en-US'), '2 min 5 s');
});
