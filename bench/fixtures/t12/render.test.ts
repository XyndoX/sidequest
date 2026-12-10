import test from "node:test";
import assert from "node:assert/strict";
import { renderTaskLine, sortTasks } from "./render.ts";
import { makeTask, SETTINGS } from "./fixtures.ts";

test("open task line", () => {
	assert.equal(renderTaskLine(makeTask(), SETTINGS), "- [ ] Test Task <!-- ts:t1 -->");
});

test("flag, due date, tags and estimate", () => {
	const task = makeTask({
		flagged: true,
		dueDate: "2025-03-04T10:00:00Z",
		estimatedMinutes: 15,
		tags: [{ id: "1", name: "deep work" }, { id: "2", name: "home" }],
	});
	assert.equal(
		renderTaskLine(task, SETTINGS),
		"- [ ] Test Task 🚩 📅 2025-03-04 🏷️ #ts/deep-work #ts/home ⏱️ 15min <!-- ts:t1 -->"
	);
});

test("completed task shows completion date", () => {
	const task = makeTask({ completed: true, completionDate: "2025-01-02T00:00:00Z" });
	assert.equal(renderTaskLine(task, SETTINGS), "- [x] Test Task ✅ 2025-01-02 <!-- ts:t1 -->");
});

test("sortTasks: active first, flagged first, earliest due first, undated last", () => {
	const tasks = [
		makeTask({ id: "done", name: "A", completed: true }),
		makeTask({ id: "undated", name: "B" }),
		makeTask({ id: "late", name: "C", dueDate: "2025-05-01" }),
		makeTask({ id: "soon", name: "D", dueDate: "2025-02-01" }),
		makeTask({ id: "flag", name: "E", flagged: true }),
	];
	assert.deepEqual(sortTasks(tasks).map((t) => t.id), ["flag", "soon", "late", "undated", "done"]);
});
