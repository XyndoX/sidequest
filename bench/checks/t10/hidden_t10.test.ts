import { test } from 'node:test';
import assert from 'node:assert/strict';
import { matchAllKeywords } from './matcher.ts';

test('returns every matching keyword in keyword order', () => {
  assert.deepEqual(matchAllKeywords('send me the LINK and the price', ['price', 'shop', 'link']), ['price', 'link']);
});

test('returns an empty array when nothing matches or input is empty', () => {
  assert.deepEqual(matchAllKeywords('hello there', ['link']), []);
  assert.deepEqual(matchAllKeywords('', ['link']), []);
  assert.deepEqual(matchAllKeywords('hello', []), []);
});

test('whole word by default, partial when asked', () => {
  assert.deepEqual(matchAllKeywords('linking prices', ['link', 'price']), []);
  assert.deepEqual(matchAllKeywords('linking prices', ['link', 'price'], false), ['link', 'price']);
});

test('keeps diacritic folding, returns the original keyword text', () => {
  assert.deepEqual(matchAllKeywords('qual o preco', ['PREÇO', 'frete']), ['PREÇO']);
});

test('does not repeat a keyword given twice', () => {
  assert.deepEqual(matchAllKeywords('link here', ['link', 'link']), ['link']);
});
