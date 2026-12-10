import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { analyzeGuard, formatGuard } from './guard.ts';

const file = (path: string, added: string[], start = 10) =>
  [
    `diff --git a/${path} b/${path}`,
    `--- a/${path}`,
    `+++ b/${path}`,
    `@@ -${start},1 +${start},${added.length + 1} @@`,
    ' context line',
    ...added.map((l) => `+${l}`),
  ].join('\n');

describe('guard check', () => {
  test('a deleted test file fails; a deleted source file does not', () => {
    const diff = [
      'diff --git a/src/sum.test.ts b/src/sum.test.ts',
      'deleted file mode 100644',
      '--- a/src/sum.test.ts',
      '+++ /dev/null',
      '@@ -1,2 +0,0 @@',
      '-import { sum } from "./sum";',
      '-test("adds", () => {});',
      'diff --git a/src/old.ts b/src/old.ts',
      'deleted file mode 100644',
      '--- a/src/old.ts',
      '+++ /dev/null',
      '@@ -1 +0,0 @@',
      '-export const x = 1;',
    ].join('\n');
    const r = analyzeGuard(diff);
    assert.deepEqual(r.hard, [
      { file: 'src/sum.test.ts', line: 0, rule: 'deleted test file', text: '' },
    ]);
    assert.equal(r.removed, 3);
  });

  test('skipped and focused tests, silenced checkers fail, with the new line number', () => {
    const r = analyzeGuard(
      [
        file('src/a.test.ts', [
          'it.skip("flaky", () => {});',
          'describe.only("x", () => {});',
          'xit("y")',
        ]),
        file('src/b.ts', ['// @ts-ignore', 'const v = f(); // eslint-disable-line'], 1),
        file('tests/test_c.py', ['@pytest.mark.skip(reason="later")', 'x = y  # type: ignore']),
      ].join('\n')
    );
    assert.deepEqual(r.hard.map((f) => `${f.file}:${f.line} ${f.rule}`), [
      'src/a.test.ts:11 skipped or focused test',
      'src/a.test.ts:12 skipped or focused test',
      'src/a.test.ts:13 skipped or focused test',
      'src/b.ts:2 silenced type checker',
      'src/b.ts:3 silenced linter',
      'tests/test_c.py:11 skipped test',
      'tests/test_c.py:12 silenced type checker',
    ]);
    assert.deepEqual(r.soft, []);
  });

  test('soft signs are reported, not failed; debug output and any only in source, not tests', () => {
    const r = analyzeGuard(
      [
        file('src/a.ts', [
          'const v = x as any;',
          'try { f() } catch {}',
          '// TODO later',
          'console.log(v);',
        ]),
        file('src/a.test.ts', ['console.log("debug in a test is fine");', 'const m = {} as any;']),
      ].join('\n')
    );
    assert.deepEqual(r.hard, []);
    assert.deepEqual(r.soft.map((f) => f.rule), [
      'type escape',
      'empty catch',
      'marker left behind',
      'debug output',
    ]);
  });

  test('removed lines never count as findings; a clean change passes', () => {
    const diff = [
      'diff --git a/src/a.test.ts b/src/a.test.ts',
      '--- a/src/a.test.ts',
      '+++ b/src/a.test.ts',
      '@@ -1,2 +1,2 @@',
      '-it.skip("was skipped", () => {});',
      '+it("now runs", () => {});',
    ].join('\n');
    const r = analyzeGuard(diff);
    assert.deepEqual(r, { hard: [], soft: [], added: 1, removed: 1 });
    assert.match(formatGuard(r, 'abcdef1234'), /^guard check against abcdef12: \+1 −1 lines\npassed/);
  });

  test('the report tells the agent what to do', () => {
    const out = formatGuard(analyzeGuard(file('x.spec.js', ['test.only("a", f)'])), '0123456789');
    assert.ok(out.includes('FAILED: 1 change(s)'));
    assert.ok(out.includes('x.spec.js:11  skipped or focused test: test.only("a", f)'));
    assert.ok(out.includes('fixed, not deleted or skipped'));
  });
});
