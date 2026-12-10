import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseCsv } from './csv.ts';
import { postShortcode } from './links.ts';
import { toRules } from './importer.ts';

test('parseCsv keys rows by lowercased headers', () => {
  assert.deepEqual(parseCsv('Post,Keywords,Message\nabc,LINK,Hello'), [{ post: 'abc', keywords: 'LINK', message: 'Hello' }]);
});

test('parseCsv keeps commas, quotes and newlines inside quoted fields', () => {
  assert.equal(parseCsv('post,keywords\nabc,"LINK,SHOP"')[0].keywords, 'LINK,SHOP');
  assert.equal(parseCsv('post,message\nabc,"Say ""hi""\nbye"')[0].message, 'Say "hi"\nbye');
});

test('parseCsv skips blank lines, trims cells, handles CRLF and empty input', () => {
  assert.deepEqual(parseCsv('post,keywords\n\n  abc  , LINK \n'), [{ post: 'abc', keywords: 'LINK' }]);
  assert.deepEqual(parseCsv('post,keywords\r\nabc,LINK\r\n'), [{ post: 'abc', keywords: 'LINK' }]);
  assert.deepEqual(parseCsv(''), []);
});

test('postShortcode extracts the shortcode', () => {
  assert.equal(postShortcode('https://social.example/clip/ABC123'), 'ABC123');
  assert.equal(postShortcode('https://www.social.example/p/xyz_9/'), 'xyz_9');
  assert.equal(postShortcode('https://elsewhere.example/p/abc'), null);
});

test('toRules maps rows and drops incomplete ones', () => {
  const rules = toRules('post,keywords,message,whole_word\nhttps://social.example/p/aa1,"LINK, SHOP",Hi,true\n,LINK,x,\nbb2,,x,');
  assert.deepEqual(rules, [{ post: 'aa1', keywords: ['LINK', 'SHOP'], message: 'Hi', wholeWord: true }]);
});
