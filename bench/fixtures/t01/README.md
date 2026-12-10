# diff guard

Reads a unified diff (`git diff` output) and reports changes that make a check pass without solving the task.

## Rules

Hard rules fail the check:

- a deleted test file
- skipped or focused tests (`it.skip`, `describe.only`, `xit`, `@pytest.mark.skip`, `t.Skip`)
- silenced type checkers (`@ts-ignore`, `# type: ignore`) and linters (`eslint-disable`, `# noqa`)

Soft rules are only listed under "Worth a look": type escapes, empty catch blocks, TODO/FIXME markers and debug
output. Soft findings fail the check once there are more than 10 of them.

A diff that adds more than 400 lines and removes none gets a one-line note; it never fails.

## Usage

`analyzeGuard(diff)` returns a report, `formatGuard(report, baseCommit)` renders it for the agent.
Run the tests with `node --experimental-strip-types --test *.test.ts`.
