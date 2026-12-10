import { test } from 'node:test';
import assert from 'node:assert/strict';
import { verdictOf, jointCheck, checkHeadline } from './rating.ts';

test('verdictOf classifies stable, delicate and fragile', () => {
  assert.equal(verdictOf(80, 90).word, 'stable');
  assert.equal(verdictOf(40, 50).word, 'delicate');
  assert.equal(verdictOf(90, 10).word, 'fragile');
});

test('jointCheck is null without usable force data', () => {
  assert.equal(jointCheck(null), null);
  assert.equal(jointCheck({}), null);
  assert.equal(jointCheck({ forces: { maxUtilization: -1, interfaceCount: 5, overloaded: 0 } }), null);
});

test('jointCheck summarises a report', () => {
  const c = jointCheck({ forces: { maxUtilization: 0.4, interfaceCount: 12, overloaded: 2 }, connectedComponents: 1 });
  assert.deepEqual(c, { joints: 12, weak: 2, connected: true });
});

test('checkHeadline pluralises weak joints', () => {
  assert.equal(checkHeadline({ joints: 5, weak: 1, connected: true }).text, 'Checked: buildable, 1 weak joint');
  assert.equal(checkHeadline({ joints: 5, weak: 3, connected: true }).text, 'Checked: buildable, 3 weak joints');
  assert.equal(checkHeadline({ joints: 5, weak: 0, connected: true }).text, 'Checked: every block connects');
});
