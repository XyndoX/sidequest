import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { formatReviewComments, parseDiff } from './diff.ts';
import { diffRows } from './textdiff.ts';

const diff = [
  'diff --git a/src/app.ts b/src/app.ts',
  'index 1111111..2222222 100644',
  '--- a/src/app.ts',
  '+++ b/src/app.ts',
  '@@ -1,3 +1,4 @@ export function app() {',
  ' const a = 1;',
  '-const b = 2;',
  '+const b = 3;',
  '+const c = 4;',
  ' return a;',
  '@@ -10,2 +11,2 @@',
  ' x',
  '-y',
  '+z',
  '\\ No newline at end of file',
  'diff --git a/neue datei.txt b/neue datei.txt',
  'new file mode 100644',
  'index 0000000..3333333',
  '--- /dev/null',
  '+++ b/neue datei.txt',
  '@@ -0,0 +1 @@',
  '+new',
  'diff --git a/gone.md b/gone.md',
  'deleted file mode 100644',
  '--- a/gone.md',
  '+++ /dev/null',
  '@@ -1 +0,0 @@',
  '-bye',
  'diff --git a/old name.txt b/new name.txt',
  'similarity index 100%',
  'rename from old name.txt',
  'rename to new name.txt',
  'diff --git a/logo.png b/logo.png',
  'new file mode 100644',
  'Binary files /dev/null and b/logo.png differ',
  'diff --git "a/tab\\there" "b/tab\\there"',
  '--- "a/tab\\there"',
  '+++ "b/tab\\there"',
  '@@ -1 +1 @@',
  '-1',
  '+2',
  '',
].join('\n');

describe('parseDiff', () => {
  const files = parseDiff(diff);

  it('finds every file with its status, path and counts', () => {
    assert.deepEqual(
      files.map((f) => [f.path, f.status, f.binary, f.additions, f.deletions, f.oldPath]),
      [
      ['src/app.ts', 'modified', false, 3, 2, null],
      ['neue datei.txt', 'added', false, 1, 0, null],
      ['gone.md', 'deleted', false, 0, 1, null],
      ['new name.txt', 'renamed', false, 0, 0, 'old name.txt'],
      ['logo.png', 'added', true, 0, 0, null],
      ['tab\there', 'modified', false, 1, 1, null],
      ]
    );
  });

  it('numbers old and new lines per hunk', () => {
    const [first, second] = files[0]!.hunks;
    assert.equal(first!.header, '@@ -1,3 +1,4 @@ export function app() {');
    assert.deepEqual(first!.lines, [
      { kind: 'ctx', oldNo: 1, newNo: 1, text: 'const a = 1;' },
      { kind: 'del', oldNo: 2, newNo: null, text: 'const b = 2;' },
      { kind: 'add', oldNo: null, newNo: 2, text: 'const b = 3;' },
      { kind: 'add', oldNo: null, newNo: 3, text: 'const c = 4;' },
      { kind: 'ctx', oldNo: 3, newNo: 4, text: 'return a;' },
    ]);
    assert.deepEqual(second!.lines.map((l) => [l.kind, l.oldNo, l.newNo]), [
      ['ctx', 10, 11],
      ['del', 11, null],
      ['add', null, 12],
    ]);
  });

  it('is empty for an empty diff', () => {
    assert.deepEqual(parseDiff(''), []);
  });
});

describe('formatReviewComments', () => {
  it('states file, line and the quoted line for every comment', () => {
    const text = formatReviewComments([
      {
        key: '1',
        path: 'src/app.ts',
        line: 3,
        side: 'new',
        quote: 'const c = 4;',
        body: 'Name this better.\nMaybe `count`.',
      },
      {
        key: '2',
        path: 'src/app.ts',
        line: 2,
        side: 'old',
        quote: 'const b = 2;',
        body: 'Why remove this?',
      },
    ]);
    assert.equal(
      text,
      'Review comments on your changes in this workspace. Please address each one:\n\n' +
        '1. src/app.ts, line 3:\n   > const c = 4;\n   Name this better.\n   Maybe `count`.\n\n' +
        '2. src/app.ts, line 2 of the previous version (a line you removed):\n   > const b = 2;\n   Why remove this?'
    );
  });
});

describe('diffRows', () => {
  it('pairs a removed line with the added line that replaced it and diffs by words', () => {
    const rows = diffRows('keep\nconst total = 1;', 'keep\nconst total = 2;');
    assert.deepEqual(rows.map((r) => r.kind), ['same', 'del', 'add']);
    assert.deepEqual(rows[1]!.parts, [
      { kind: 'same', text: 'const total = ' },
      { kind: 'del', text: '1' },
      { kind: 'same', text: ';' },
    ]);
    assert.deepEqual(rows[2]!.parts!.filter((p) => p.kind === 'add'), [{ kind: 'add', text: '2' }]);
  });

  it('leaves unchanged lines without parts', () => {
    const rows = diffRows('a\nb', 'a\nb');
    assert.deepEqual(rows.map((r) => [r.kind, r.parts]), [['same', undefined], ['same', undefined]]);
  });
});
