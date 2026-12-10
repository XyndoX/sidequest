import test from 'node:test';
import assert from 'node:assert/strict';
import { updateHolder } from './award.ts';
import { emptyGrid, addPath } from './helpers.ts';

test('tie for the lead with no holder: nobody gets the award', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 5);
  addPath(g, 'b', 'q', 5);
  addPath(g, 'c', 'r', 3);
  assert.equal(updateHolder(g, ['a', 'b', 'c'], null), null);
});

test('holder fell below the minimum and two others tie: nobody', () => {
  const g = emptyGrid();
  addPath(g, 'h', 'h', 3);
  addPath(g, 'a', 'p', 6);
  addPath(g, 'b', 'q', 6);
  assert.equal(updateHolder(g, ['h', 'a', 'b'], 'h'), null);
});

test('holder fell below the minimum and one other leads: that owner', () => {
  const g = emptyGrid();
  addPath(g, 'h', 'h', 3);
  addPath(g, 'a', 'p', 6);
  addPath(g, 'b', 'q', 5);
  assert.equal(updateHolder(g, ['h', 'a', 'b'], 'h'), 'a');
});

test('tie below the best chain does not matter', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 7);
  addPath(g, 'b', 'q', 5);
  addPath(g, 'c', 'r', 5);
  assert.equal(updateHolder(g, ['a', 'b', 'c'], null), 'a');
});

test('holder still above the minimum keeps it on a tie', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 5);
  addPath(g, 'b', 'q', 5);
  assert.equal(updateHolder(g, ['a', 'b'], 'a'), 'a');
});

test('nobody reaches the minimum: null', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 4);
  addPath(g, 'b', 'q', 4);
  assert.equal(updateHolder(g, ['a', 'b'], null), null);
});
