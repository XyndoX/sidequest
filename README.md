# sidequest

**Your coding agent notices things. sidequest makes sure it neither chases them nor forgets them.**

While fixing bug A, an agent spots bug B, a stale cache, a wrong assumption in the brief. Then one of two things happens: the task balloons, or B vanishes into the agent's thinking where nobody ever sees it again. sidequest gives the agent a third option: park B as a work item in one command and get back to A.

A [Claude Code](https://claude.com/claude-code) plugin: one Python file, no dependencies, about 250 tokens of rule per session.

## How it works

```sh
sidequest add --kind bug --where src/cache.ts:42 "cache is never invalidated after logout"
# sidequest #7 parked (bug). Back to the task.
```

- **Park:** `sidequest add --kind bug|idea|question|cleanup|plan`. The agent keeps working.
- **Explore:** `sidequest explore ID` hands an unclear idea to a cheap worker model, which answers do / skip / ask with evidence. Optional, needs `ext-worker` and herdr.
- **Plan change:** if a finding contradicts the plan or shows a clearly better approach for the current task, the agent writes `Plan change: OLD -> NEW, why` before it deviates. It switches on its own only when the change is in scope and reversible; otherwise it asks you.
- **Harvest:** `sidequest harvest` collects the "Side findings", "Suspicious" and "Follow-up" sections of worker reports (`.inception/*.report.md`), so what sub-agents write down is not lost.
- **Triage:** `sidequest triage ID --keep "roadmap line"` puts a kept item under `## Side quests` in the project's `ROADMAP.md` (or `NEXT-TASKS.md`) and into a `Side quests.md` note in your Obsidian vault. `--drop` discards noise. `triage 3-9,12 --keep "..."` merges several items into one line.

Agents rarely stop to notice a side-thought by themselves, so sidequest asks at fixed points:

- A **SessionStart hook** loads the short rule and links `~/.local/bin/sidequest`.
- A **Stop hook** asks once per session. If the session changed files and parked nothing, it asks for side findings ("Side findings: none" is a valid answer). If 3 or more items are open, it suggests triage.

The inbox lives at `<repo>/.sidequest/inbox.jsonl`. It is git-excluded and shared by all worktrees of the repo, so parallel agents feed one list.

## Does it actually help? Built-in A/B test

Rules for agents are easy to add and hard to judge, so sidequest measures itself. Each session lands in arm **on** (rule loaded) or **off** (no rule) by a hash of its session id.

- `sidequest stats` shows, per arm: items parked, explored, kept and dropped, plan changes, and how many kept items were later ticked `[x]` in the roadmap. The last number is the one that matters.
- `/sculpt:usage --experiment sidequest` (with the [sculpt](https://github.com/XyndoX/sculpt) plugin) compares tokens, interrupts, corrections and your ratings per arm.

Once you have decided, set `SIDEQUEST_EXPERIMENT=off` to load the rule in every session.

## Install

```sh
claude plugin marketplace add XyndoX/sidequest
claude plugin install sidequest@sidequest
```

Restart Claude Code. Other agent CLIs can get the rule in their prompt via `sidequest rule`.

## Configuration

| Variable | Effect |
|---|---|
| `SIDEQUEST_VAULT` | Obsidian vault for the notes. Default: your iCloud Obsidian vault, if there is exactly one. |
| `SIDEQUEST_EXPERIMENT=off` | No A/B split; the rule loads in every session. |
| `SIDEQUEST_ARM=on\|off` | Force an arm, e.g. for side-by-side tests. |
| `SIDEQUEST_SESSION` | Session name for entries made outside Claude Code. |

MIT licensed.
