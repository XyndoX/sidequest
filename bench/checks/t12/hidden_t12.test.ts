import test from "node:test";
import assert from "node:assert/strict";
import { diffTasks, computeDiff, summarizeDiff } from "./differ.ts";
import { makeTask, makeProject, makeCache } from "./fixtures.ts";

test("estimate change is reported", () => {
	const changes = diffTasks([makeTask({ estimatedMinutes: 30 })], [makeTask({ estimatedMinutes: 15 })]);
	assert.deepEqual(changes, [
		{ taskId: "t1", type: "modified", field: "estimatedMinutes", oldValue: 15, newValue: 30 },
	]);
});

test("moving a task to another project is reported", () => {
	const changes = diffTasks([makeTask({ projectId: "p2" })], [makeTask({ projectId: "p1" })]);
	assert.deepEqual(changes, [
		{ taskId: "t1", type: "modified", field: "projectId", oldValue: "p1", newValue: "p2" },
	]);
});

test("existing fields still tracked", () => {
	const changes = diffTasks([makeTask({ flagged: true })], [makeTask()]);
	assert.equal(changes.length, 1);
	assert.equal(changes[0].field, "flagged");
});

test("summarizeDiff counts task changes", () => {
	const fresh = {
		tasks: [makeTask({ id: "a", name: "x" }), makeTask({ id: "b" }), makeTask({ id: "new1" }), makeTask({ id: "new2" })],
		projects: [makeProject()],
	};
	const cache = makeCache(
		[{ ...makeProject(), tasks: [makeTask({ id: "a" }), makeTask({ id: "gone" })] }],
		[makeTask({ id: "b" })]
	);
	const d = computeDiff(fresh, cache);
	assert.equal(summarizeDiff(d), "+2 -1 ~1");
});

test("summarizeDiff counts a multi-field edit once per field", () => {
	const d = computeDiff(
		{ tasks: [makeTask({ name: "x", flagged: true })], projects: [] },
		makeCache([], [makeTask()])
	);
	assert.equal(summarizeDiff(d), "+0 -0 ~2");
});

test("summarizeDiff on no changes", () => {
	const d = computeDiff({ tasks: [], projects: [] }, null);
	assert.equal(summarizeDiff(d), "+0 -0 ~0");
});

test("project changes are not counted", () => {
	const d = computeDiff({ tasks: [], projects: [makeProject()] }, null);
	assert.equal(summarizeDiff(d), "+0 -0 ~0");
});
