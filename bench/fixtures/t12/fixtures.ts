import type { Task, Project, CacheData, ProjectWithTasks, RenderSettings } from "./types.ts";

export function makeTask(overrides: Partial<Task> = {}): Task {
	return {
		id: "t1",
		name: "Test Task",
		note: null,
		completed: false,
		completionDate: null,
		dueDate: null,
		deferDate: null,
		flagged: false,
		estimatedMinutes: null,
		projectId: null,
		tags: [],
		...overrides,
	};
}

export function makeProject(overrides: Partial<Project> = {}): Project {
	return {
		id: "p1",
		name: "Test Project",
		status: "active",
		dueDate: null,
		deferDate: null,
		sequential: false,
		...overrides,
	};
}

export function makeCache(
	projects: ProjectWithTasks[] = [],
	inboxTasks: Task[] = []
): CacheData {
	return { syncedAt: "2025-01-01T00:00:00.000Z", projects, inboxTasks };
}

export const SETTINGS: RenderSettings = {
	tagPrefix: "ts",
	showDueDate: true,
	showTags: true,
	showEstimate: true,
	showLink: false,
};
