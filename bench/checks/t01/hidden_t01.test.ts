import { test } from 'node:test';
import assert from 'node:assert/strict';
import { analyzeGuard, formatGuard } from './guard.ts';

const diff = (path: string, added: string[]) =>
  [
    `diff --git a/${path} b/${path}`,
    `--- a/${path}`,
    `+++ b/${path}`,
    `@@ -4,1 +4,${added.length + 1} @@`,
    ' context',
    ...added.map((l) => `+${l}`),
  ].join('\n');

test('conflict markers fail the check, with the new line number', () => {
  const r = analyzeGuard(diff('src/a.ts', ['<<<<<<< HEAD', 'const a = 1;', '=======', 'const a = 2;', '>>>>>>> feature']));
  assert.deepEqual(
    r.hard.map((f) => `${f.file}:${f.line} ${f.rule}`),
    ['src/a.ts:5 conflict marker', 'src/a.ts:7 conflict marker', 'src/a.ts:9 conflict marker']
  );
  assert.ok(formatGuard(r, 'abcdef1234').includes('FAILED: 3 change(s)'));
});

test('works in any file, including markdown and tests', () => {
  assert.equal(analyzeGuard(diff('docs/x.md', ['>>>>>>> abc123'])).hard[0]?.rule, 'conflict marker');
  assert.equal(analyzeGuard(diff('src/a.test.ts', ['<<<<<<< ours'])).hard[0]?.rule, 'conflict marker');
});

test('lookalikes are fine', () => {
  const r = analyzeGuard(
    diff('src/a.ts', ['const s = "=======";', '// ======== heading', '  =======', 'a <<<<<<< b', '<<<<<< six', '====='])
  );
  assert.deepEqual(r.hard, []);
});
