import test from "node:test";
import assert from "node:assert/strict";
import { diffTasks, diffProjects, computeDiff } from "./differ.ts";
import { makeTask, makeProject, makeCache } from "./fixtures.ts";

test("empty lists give no changes", () => {
	assert.deepEqual(diffTasks([], []), []);
});

test("all tasks are added when the cache is empty", () => {
	const changes = diffTasks([makeTask({ id: "t1" }), makeTask({ id: "t2" })], []);
	assert.deepEqual(changes, [
		{ taskId: "t1", type: "added" },
		{ taskId: "t2", type: "added" },
	]);
});

test("identical tasks give no changes", () => {
	const task = makeTask();
	assert.deepEqual(diffTasks([task], [task]), []);
});

test("removed task is detected", () => {
	const changes = diffTasks([], [makeTask({ id: "t9" })]);
	assert.deepEqual(changes, [{ taskId: "t9", type: "removed" }]);
});

test("field modification is reported with old and new value", () => {
	const changes = diffTasks([makeTask({ name: "New" })], [makeTask({ name: "Old" })]);
	assert.deepEqual(changes, [
		{ taskId: "t1", type: "modified", field: "name", oldValue: "Old", newValue: "New" },
	]);
});

test("tag order does not matter, tag names do", () => {
	const a = makeTask({ tags: [{ id: "1", name: "x" }, { id: "2", name: "y" }] });
	const b = makeTask({ tags: [{ id: "2", name: "y" }, { id: "1", name: "x" }] });
	assert.deepEqual(diffTasks([a], [b]), []);
	const c = makeTask({ tags: [{ id: "1", name: "x" }] });
	const changes = diffTasks([c], [a]);
	assert.equal(changes.length, 1);
	assert.equal(changes[0].field, "tags");
	assert.deepEqual(changes[0].oldValue, ["x", "y"]);
});

test("project status change", () => {
	const changes = diffProjects([makeProject({ status: "onHold" })], [makeProject()]);
	assert.equal(changes.length, 1);
	assert.equal(changes[0].field, "status");
});

test("computeDiff treats everything as added on first sync", () => {
	const d = computeDiff({ tasks: [makeTask()], projects: [makeProject()] }, null);
	assert.equal(d.hasChanges, true);
	assert.equal(d.taskChanges[0].type, "added");
	assert.equal(d.projectChanges[0].type, "added");
});

test("computeDiff finds cached tasks inside projects and inbox", () => {
	const cache = makeCache(
		[{ ...makeProject(), tasks: [makeTask({ id: "a" })] }],
		[makeTask({ id: "b" })]
	);
	const d = computeDiff(
		{ tasks: [makeTask({ id: "a" }), makeTask({ id: "b" })], projects: [makeProject()] },
		cache
	);
	assert.equal(d.hasChanges, false);
});
