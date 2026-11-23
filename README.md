# abzweig

When people think, side-thoughts pop up. We either chase them and lose the task, or forget them. Agents do the same, only inside their thinking where nobody sees it.

**abzweig** ("turn-off", German) makes agents park those side-thoughts instead:

- **Park**: `abzweig add --kind bug|idea|question|cleanup --where file:line "..."`. The agent keeps working on its task.
- **Explore**: `abzweig explore ID` lets a cheap worker (an `ext-worker` lane, by default a free NVIDIA model via Hermes) check in a herdr pane whether the idea is worth it.
- **Plan change**: when a side-thought shows a better approach for the current task, the agent states `Planwechsel: old -> new, why, cost`. It switches on its own only when the change is in scope and reversible; otherwise it asks.
- **Triage**: kept items go to the project's `ROADMAP.md` (section `## Abzweige`), an `Abzweige.md` note in Obsidian and the agent-todos board.

A SessionStart hook loads the short rule into every session and links `~/.local/bin/abzweig`. A Stop hook reminds the agent once per session to triage when 3 or more tangents are open. The inbox is `<repo>/.abzweig/inbox.jsonl`, git-excluded and shared by worktrees.

The Obsidian note goes to `ABZWEIG_VAULT`, or to your iCloud Obsidian vault if there is exactly one. `explore` needs `ext-worker` and herdr.

## Install
```sh
claude plugin marketplace add XyndoX/abzweig
claude plugin install abzweig@abzweig
```

MIT licensed.
