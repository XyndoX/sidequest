import { test } from 'node:test';
import assert from 'node:assert/strict';
import { headlineOf } from './rating.ts';

test('headlineOf is null without usable data', () => {
  assert.equal(headlineOf(null), null);
  assert.equal(headlineOf(undefined), null);
  assert.equal(headlineOf({}), null);
  assert.equal(headlineOf({ forces: { maxUtilization: -1, interfaceCount: 4, overloaded: 0 } }), null);
});

test('headlineOf returns the check headline', () => {
  assert.deepEqual(
    headlineOf({ forces: { maxUtilization: 0.3, interfaceCount: 8, overloaded: 1 }, connectedComponents: 1 }),
    { text: 'Checked: buildable, 1 weak joint', color: 'text-tone-yellow' },
  );
  assert.deepEqual(
    headlineOf({ forces: { maxUtilization: 0.3, interfaceCount: 8, overloaded: 0 }, connectedComponents: 1 }),
    { text: 'Checked: every block connects', color: 'text-tone-green' },
  );
  assert.equal(
    headlineOf({ forces: { maxUtilization: 0.3, interfaceCount: 8, overloaded: 0 }, connectedComponents: 2 })!.text,
    'Checked: buildable, no weak joints',
  );
});
