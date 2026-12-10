import { test } from 'node:test';
import assert from 'node:assert/strict';
import { regionLabel, regionsPhrase } from './regions.ts';

const dims = { width: 9, depth: 9, layers: 9 };

test('regionLabel names thirds', () => {
  assert.equal(regionLabel({ x: 4, y: 4, z: 4 }, dims), 'center');
  assert.equal(regionLabel({ x: 4, y: 1, z: 4 }, dims), 'base');
  assert.equal(regionLabel({ x: 4, y: 8, z: 8 }, dims), 'top back');
  assert.equal(regionLabel({ x: 1, y: 4, z: 1 }, dims), 'front-left');
});

test('regionsPhrase joins with an Oxford comma and caps the list', () => {
  assert.equal(regionsPhrase([]), '');
  assert.equal(regionsPhrase(['base']), 'the base');
  assert.equal(regionsPhrase(['base', 'top']), 'the base and the top');
  assert.equal(regionsPhrase(['a', 'b', 'c']), 'the a, the b, and the c');
  assert.equal(regionsPhrase(['a', 'b', 'c', 'd']), 'the a, the b, the c, and 1 more spot');
  assert.equal(regionsPhrase(['a', 'b', 'c', 'd', 'e']), 'the a, the b, the c, and 2 more spots');
});
