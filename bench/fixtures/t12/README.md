# taskdiff

Diffing and rendering helpers for a task list mirror.

- `differ.ts`: `diffTasks`, `diffProjects` and `computeDiff` compare fresh data with a cached copy and list added, removed and modified items.
- `render.ts`: `renderTaskLine` and `sortTasks` turn tasks into markdown. `sortTasks` puts tasks without a due date before dated ones, flagged tasks first, completed tasks last.
- `fixtures.ts`: builders used by the tests.

Run the tests with `node --experimental-strip-types --test *.test.ts`.
