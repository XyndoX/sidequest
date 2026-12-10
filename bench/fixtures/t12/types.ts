export interface TagRef {
	id: string;
	name: string;
}

export interface Task {
	id: string;
	name: string;
	note: string | null;
	completed: boolean;
	completionDate: string | null;
	dueDate: string | null;
	deferDate: string | null;
	flagged: boolean;
	estimatedMinutes: number | null;
	projectId: string | null;
	tags: TagRef[];
}

export interface Project {
	id: string;
	name: string;
	status: "active" | "onHold" | "completed" | "dropped";
	dueDate: string | null;
	deferDate: string | null;
	sequential: boolean;
}

export interface ProjectWithTasks extends Project {
	tasks: Task[];
}

export interface CacheData {
	syncedAt: string;
	projects: ProjectWithTasks[];
	inboxTasks: Task[];
}

export interface RenderSettings {
	tagPrefix: string;
	showDueDate: boolean;
	showTags: boolean;
	showEstimate: boolean;
	showLink: boolean;
}
