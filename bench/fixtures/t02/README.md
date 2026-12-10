# review diff

- `diff.ts`: parses unified diff text (`git diff`) into files, hunks and numbered lines, and turns review comments into one prompt.
- `textdiff.ts`: line and word diff between two versions of a document (longest common subsequence).

`parseDiff` fills `path` with the file's path after the change and `oldPath` with the previous one for renames.
A renamed file's additions and deletions are counted under its old path.

Run the tests with `node --experimental-strip-types --test *.test.ts`.
