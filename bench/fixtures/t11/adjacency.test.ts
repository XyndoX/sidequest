import test from 'node:test';
import assert from 'node:assert/strict';
import { adjacentNodeIds, spacingRuleSatisfied, validStationNodes } from './adjacency.ts';
import { emptyGrid, addPath, setStation } from './helpers.ts';

test('adjacent nodes of a path middle', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 3);
  assert.deepEqual(adjacentNodeIds(g, 'p1').sort(), ['p0', 'p2']);
});

test('spacing rule blocks neighbours of a station', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 3);
  setStation(g, 'p1', 'a');
  assert.equal(spacingRuleSatisfied(g, 'p0'), false);
  assert.equal(spacingRuleSatisfied(g, 'p3'), true);
});

test('valid station nodes are free, spaced and connected', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 3);
  setStation(g, 'p0', 'a');
  assert.deepEqual(validStationNodes(g, 'a'), ['p2', 'p3']);
  assert.deepEqual(validStationNodes(g, 'b'), []);
});
