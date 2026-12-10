import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseDiff, summarizeDiff } from './diff.ts';

const diff = [
  'diff --git a/a.ts b/a.ts',
  '--- a/a.ts',
  '+++ b/a.ts',
  '@@ -1,2 +1,3 @@',
  ' x',
  '-y',
  '+z',
  '+w',
  'diff --git a/logo.png b/logo.png',
  'new file mode 100644',
  'Binary files /dev/null and b/logo.png differ',
  'diff --git a/old.txt b/new.txt',
  'similarity index 100%',
  'rename from old.txt',
  'rename to new.txt',
  '',
].join('\n');

test('summarizes like git shortstat, binary files count as changed', () => {
  assert.equal(summarizeDiff(parseDiff(diff)), '3 files changed, 2 insertions(+), 1 deletion(-)');
});

test('singular forms and omitted zero parts', () => {
  const one = parseDiff(['diff --git a/a b/a', '--- a/a', '+++ b/a', '@@ -1 +1 @@', '-1', '+2', ''].join('\n'));
  assert.equal(summarizeDiff(one), '1 file changed, 1 insertion(+), 1 deletion(-)');
  const onlyAdd = parseDiff(['diff --git a/a b/a', '--- a/a', '+++ b/a', '@@ -0,0 +1,2 @@', '+1', '+2', ''].join('\n'));
  assert.equal(summarizeDiff(onlyAdd), '1 file changed, 2 insertions(+)');
  const onlyDel = parseDiff(['diff --git a/a b/a', '--- a/a', '+++ b/a', '@@ -1 +0,0 @@', '-1', ''].join('\n'));
  assert.equal(summarizeDiff(onlyDel), '1 file changed, 1 deletion(-)');
});

test('an empty diff', () => {
  assert.equal(summarizeDiff([]), 'no changes');
});
