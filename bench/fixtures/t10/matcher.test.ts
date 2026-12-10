import { test } from 'node:test';
import assert from 'node:assert/strict';
import { matchKeywords } from './matcher.ts';
import { foldDiacritics, stripSpecialCharacters } from './text.ts';

test('stripSpecialCharacters removes emoji and punctuation, keeps scripts', () => {
  assert.equal(stripSpecialCharacters('Hello 🔥 World 💪'), 'Hello World');
  assert.equal(stripSpecialCharacters('price!!??'), 'price');
  assert.equal(stripSpecialCharacters('Привет!!'), 'Привет');
});

test('foldDiacritics only touches Latin text', () => {
  assert.equal(foldDiacritics('PREÇO señor'), 'PRECO senor');
  assert.equal(foldDiacritics('й'), 'й');
});

test('whole word matching', () => {
  assert.deepEqual(matchKeywords('I want the LINK!', ['link']), { matched: true, matchedKeyword: 'link' });
  assert.equal(matchKeywords('linking now', ['link']).matched, false);
  assert.equal(matchKeywords('Привет всем', ['привет']).matched, true);
});

test('partial matching', () => {
  assert.equal(matchKeywords('linking now', ['link'], false).matched, true);
});

test('diacritics fold on both sides', () => {
  assert.equal(matchKeywords('qual o PREÇO?', ['preco']).matched, true);
  assert.equal(matchKeywords('qual o preco', ['PREÇO']).matched, true);
});

test('letter O is accepted for numeric keywords', () => {
  assert.equal(matchKeywords('send O8 please', ['08']).matched, true);
});

test('empty input never matches', () => {
  assert.equal(matchKeywords('', ['a']).matched, false);
  assert.equal(matchKeywords('hello', []).matched, false);
});
