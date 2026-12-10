import test from 'node:test';
import assert from 'node:assert/strict';
import { updateHolder, awardPoints, MIN_CHAIN } from './award.ts';
import { emptyGrid, addPath } from './helpers.ts';

test('nobody qualifies below the minimum', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', MIN_CHAIN - 1);
  assert.equal(updateHolder(g, ['a', 'b'], null), null);
});

test('a single long chain takes the award', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 5);
  addPath(g, 'b', 'q', 3);
  assert.equal(updateHolder(g, ['a', 'b'], null), 'a');
});

test('holder keeps the award on a tie', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 5);
  addPath(g, 'b', 'q', 5);
  assert.equal(updateHolder(g, ['a', 'b'], 'b'), 'b');
});

test('a longer chain takes it over', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 5);
  addPath(g, 'b', 'q', 6);
  assert.equal(updateHolder(g, ['a', 'b'], 'a'), 'b');
});

test('holder below the minimum loses it', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 3);
  assert.equal(updateHolder(g, ['a'], 'a'), null);
});

test('award is worth 2 points to the holder only', () => {
  assert.equal(awardPoints('a', 'a'), 2);
  assert.equal(awardPoints('a', 'b'), 0);
  assert.equal(awardPoints(null, 'a'), 0);
});
