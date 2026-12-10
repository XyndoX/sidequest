import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseOptions, DEFAULT_OPTIONS } from './options.ts';
import { optionChips } from './chips.ts';

test('parseOptions fills defaults', () => {
  assert.deepEqual(parseOptions(null), DEFAULT_OPTIONS);
  assert.deepEqual(parseOptions({ size: 'm' }), { scale: 'auto', purpose: 'auto', size: 'm' });
  assert.deepEqual(parseOptions({ scale: '' }), DEFAULT_OPTIONS);
});

test('parseOptions rejects unknown values and non-objects', () => {
  assert.equal(parseOptions({ scale: 'huge' }), null);
  assert.equal(parseOptions('micro'), null);
  assert.equal(parseOptions({ size: 3 }), null);
});

test('optionChips lists only non-auto choices', () => {
  assert.deepEqual(optionChips(null), []);
  assert.deepEqual(optionChips(DEFAULT_OPTIONS), []);
  assert.deepEqual(optionChips({ scale: 'figure', purpose: 'playset', size: 'm' }), ['Figure scale', 'Playset', 'Size M']);
});
