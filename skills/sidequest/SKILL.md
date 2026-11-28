---
name: sidequest
description: Use when a side-thought comes up mid-task (a bug, idea, open question or cleanup outside the current task), when a better approach for the current task appears, or when the user says "sidequest", "tangents", "side quests", "what is parked", "Abzweige", "was ist geparkt" or wraps up a session with parked tangents. Parks tangents in an inbox, has a cheap worker check unclear ones, and triages kept ones into ROADMAP.md, the todo board and Obsidian.
---

# Side quest

People get side-thoughts while thinking and either chase them (losing the task) or forget them. Agents do the same: the fix for bug A notices B, then either the task balloons or B is lost in the thinking. This skill parks B as a work item and keeps the agent on A.

## 1. Park
Something worth doing that is not part of the current task:

```sh
sidequest add --kind bug|idea|question|cleanup --where FILE:LINE "one sentence"
```

Then continue the task. Threshold: only what you would tell a colleague. At most about 5 per session; more means you are wandering.

## 2. Explore (unclear value)
For a question or an idea where you can't tell if it's worth it:

```sh
sidequest explore ID              # free Hermes worker (NVIDIA) in a herdr pane, reads code only
sidequest explore ID --lane gemini  # screens, visuals, huge files
```

It answers do / skip / ask with evidence and effort. Don't wait for it; read the report at triage. Hermes miscounts sometimes: check a verdict's evidence before acting on it.

## 3. Plan change
If what you find contradicts the plan or brief (a wrong file list, a wrong assumption) or shows a clearly better approach for the CURRENT task, say it in one block BEFORE you deviate:

> Plan change: OLD -> NEW. Why: ... Cost: ...

Switch yourself when it stays in the same scope and is reversible (and log it with --kind plan). Otherwise ask the user before switching. Don't switch silently, and don't switch for "slightly nicer".

## 4. Before you finish
Park every side-finding you have not parked yet, or say "Side findings: none". In Claude Code a Stop hook asks this once per session that changed files and parked nothing; elsewhere you ask yourself.

## 5. Harvest worker reports
`sidequest harvest` parks the points under "Side findings", "Suspicious", "Follow-up" and similar headings of `.inception/*.report.md` that were not harvested yet (the Stop hook runs it too). Triage drops the noise.

## 6. Triage (end of substantive work, or when the user wraps up)
`sidequest list`, then for each entry:
- **Keep**: `sidequest triage ID --keep "roadmap line"` writes it under `## Side quests` in the project's ROADMAP.md (NEXT-TASKS.md if there is no roadmap) and appends it to the project's `Side quests.md` note in the Obsidian vault. Then put it on the todo board: `mcp__agent-todos__human_todo` with title `Side quest: ...` and priority 3 (2 for real bugs). Write the roadmap line in the roadmap's language.
- **Noise**: `sidequest triage ID --drop`.
Show the user a short list: kept / dropped / plan changes.

## Workers
In an inception or ext-worker brief, park tangents the same way (the inbox is shared by all worktrees of a repo) and list their ids in the report, so the Architect triages them.
