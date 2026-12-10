import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseCsv } from './csv.ts';

test('default delimiter is a comma', () => {
  assert.deepEqual(parseCsv('a,b\n1,2'), [{ a: '1', b: '2' }]);
  assert.deepEqual(parseCsv('a,b\n1,2', {}), [{ a: '1', b: '2' }]);
});

test('semicolon delimiter', () => {
  assert.deepEqual(parseCsv('a;b\n1;2\n3;4', { delimiter: ';' }), [{ a: '1', b: '2' }, { a: '3', b: '4' }]);
});

test('tab delimiter', () => {
  assert.deepEqual(parseCsv('A\tB\nx\ty', { delimiter: '\t' }), [{ a: 'x', b: 'y' }]);
});

test('commas are plain text and quoting still works with another delimiter', () => {
  assert.deepEqual(parseCsv('a;b\n"1;x";2,5', { delimiter: ';' }), [{ a: '1;x', b: '2,5' }]);
  assert.deepEqual(parseCsv('a;b\n"say ""hi""";2', { delimiter: ';' }), [{ a: 'say "hi"', b: '2' }]);
});
