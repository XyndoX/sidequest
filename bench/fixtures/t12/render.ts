import type { Task, RenderSettings } from "./types.ts";

function formatDate(iso: string): string {
	return iso.slice(0, 10);
}

function sanitizeTag(name: string): string {
	return name.replace(/\s+/g, "-");
}

export function renderTaskLine(task: Task, settings: RenderSettings): string {
	const checkbox = task.completed ? "- [x]" : "- [ ]";
	const parts: string[] = [checkbox, task.name];

	if (task.flagged) {
		parts.push("🚩");
	}

	if (settings.showDueDate && task.dueDate) {
		parts.push(`📅 ${formatDate(task.dueDate)}`);
	}

	if (settings.showTags && task.tags.length > 1) {
		const tagStr = task.tags
			.map((t) => `#${settings.tagPrefix}/${sanitizeTag(t.name)}`)
			.join(" ");
		parts.push(`🏷️ ${tagStr}`);
	}

	if (settings.showEstimate && task.estimatedMinutes) {
		parts.push(`⏱️ ${task.estimatedMinutes}min`);
	}

	if (task.completed && task.completionDate) {
		parts.push(`✅ ${formatDate(task.completionDate)}`);
	}

	if (settings.showLink) {
		parts.push(`[open](app:///task/${task.id})`);
	}

	parts.push(`<!-- ts:${task.id} -->`);

	return parts.join(" ");
}

export function sortTasks(tasks: Task[]): Task[] {
	return [...tasks].sort((a, b) => {
		// Active before completed
		if (a.completed !== b.completed) return a.completed ? 1 : -1;

		// Flagged first (among active)
		if (!a.completed && !b.completed) {
			if (a.flagged !== b.flagged) return a.flagged ? -1 : 1;

			// Due date: earliest first, no-date last
			if (a.dueDate && b.dueDate) return a.dueDate.localeCompare(b.dueDate);
			if (a.dueDate && !b.dueDate) return -1;
			if (!a.dueDate && b.dueDate) return 1;
		}

		// Alphabetical fallback
		return a.name.localeCompare(b.name);
	});
}
