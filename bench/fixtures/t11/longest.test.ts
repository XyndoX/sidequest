import test from 'node:test';
import assert from 'node:assert/strict';
import { longestChain } from './longest.ts';
import { emptyGrid, addPath, addLink, setStation } from './helpers.ts';

test('no links gives 0', () => {
  assert.equal(longestChain(emptyGrid(), 'a'), 0);
});

test('straight path counts links', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 5);
  assert.equal(longestChain(g, 'a'), 5);
  assert.equal(longestChain(g, 'b'), 0);
});

test('fork picks the longer arm', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 3);
  addLink(g, 'a', 'p1', 'x1');
  addLink(g, 'a', 'x1', 'x2');
  assert.equal(longestChain(g, 'a'), 4);
});

test('a rival station breaks the chain', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 6);
  setStation(g, 'p3', 'b');
  assert.equal(longestChain(g, 'a'), 3);
});

test('own station does not break the chain', () => {
  const g = emptyGrid();
  addPath(g, 'a', 'p', 6);
  setStation(g, 'p3', 'a');
  assert.equal(longestChain(g, 'a'), 6);
});
