import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseOptions, DEFAULT_OPTIONS, OPTION_CHOICES } from './options.ts';
import { optionChips } from './chips.ts';

test('detail defaults to auto', () => {
  assert.equal(DEFAULT_OPTIONS.detail, 'auto');
  assert.equal(parseOptions(null)!.detail, 'auto');
  assert.equal(parseOptions({ size: 's' })!.detail, 'auto');
});

test('parseOptions validates detail', () => {
  assert.equal(parseOptions({ detail: 'high' })!.detail, 'high');
  assert.equal(parseOptions({ detail: 'low' })!.detail, 'low');
  assert.equal(parseOptions({ detail: 'ultra' }), null);
  assert.equal(parseOptions({ detail: 2 }), null);
});

test('detail choices start with auto and carry a hint', () => {
  const c = OPTION_CHOICES.detail.choices;
  assert.deepEqual(c.map((x) => x.value), ['auto', 'low', 'high']);
  assert.ok(c.every((x) => x.hint.length > 0));
});

test('optionChips shows detail only when not auto', () => {
  assert.deepEqual(optionChips({ scale: 'auto', purpose: 'auto', size: 'auto', detail: 'auto' }), []);
  assert.deepEqual(optionChips({ scale: 'auto', purpose: 'auto', size: 'auto', detail: 'high' }), ['High detail']);
  assert.deepEqual(
    optionChips({ scale: 'micro', purpose: 'auto', size: 'l', detail: 'low' }),
    ['Micro scale', 'Size L', 'Low detail'],
  );
});
