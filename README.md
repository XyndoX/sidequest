# sidequest

**Your coding agent notices things. sidequest makes sure it neither chases them nor forgets them.**

While fixing bug A, an agent spots bug B, a stale cache, a wrong assumption in the brief. Then one of two things happens: the task balloons, or B vanishes into the agent's thinking where nobody ever sees it again. sidequest gives the agent a third option: park B as a work item in one command and get back to A.

A [Claude Code](https://claude.com/claude-code) plugin: one Python file, no dependencies, about 300 tokens of rule per session.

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

- `sidequest stats [--since DATE] [--blind]` shows, per arm: items parked, explored, kept and dropped, plan changes, distinct roadmap lines kept, and how many of those lines were later ticked `[x]`.
- `sidequest list --blind` shuffles the inbox and hides kind and source; triage from it with `triage ID --blind ...` so `stats --blind` counts only judgements you made without knowing where an item came from.
- `sidequest audit sample | match | score` measures what the off arm can't show by itself: which side-findings the agent *noticed* (blind judge on its redacted messages) and which of them *survived* the session (parked, written to the roadmap, or told to you) instead of getting lost. Judges are in-session subagents that follow the generated `JUDGE-A.md` / `JUDGE-B.md`; packets stay in `~/.claude/sculpt/audit/`.
- `/sculpt:usage --experiment sidequest --min-prompts 3 --no-workers --by-project` (with the [sculpt](https://github.com/XyndoX/sculpt) plugin) compares tokens, interrupts, corrections and your ratings per arm, only for sessions where a person actually worked.
- `bench/run.py` is a controlled benchmark: the same task with planted side defects runs once per arm (`claude -p`, forced arm, logged as experiment `sidequest-bench`) and scores planted defects found, tests passing and cost. `bench/tasks/t01-t16` are 16 tasks (12 TypeScript, 4 Python) cut from real projects and anonymised, each with a hidden acceptance test and 3 planted side defects (a logic bug, a stale comment, a wrong doc line). `bench/run.py check bench/tasks/*.json` verifies them without running an agent.

The analysis plan, hypotheses and thresholds are in [docs/PREREG.md](docs/PREREG.md).

**First benchmark results** (Sonnet, 16 tasks, 3 repeats, blind judge; details in PREREG): without sidequest the agent reported
3 % of the planted side defects. With it, 12-22 %, and the task itself did not suffer (hidden tests passed in 239 of 240 runs). The stop
question does most of the work; the rule alone does least. Since 0.6.0 the rule includes one look-out line, which won on
the dev tasks and held on a second task set (+15 points vs off, 95 % CI +4 to +28) at about +13 % cost per session.
That is short of the pre-registered bar (+30 points over 15+ tasks), and the second set had been seen in a pilot, so it is
exploratory, not confirmed. With **Opus** as the agent the effect is much larger: 22 % of planted defects reported without
sidequest, 61 % with it (+40 points, 95 % CI +23 to +57, all 16 tasks, 2 repeats), tests passing in all runs, +20 % cost.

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
| `SIDEQUEST_EXP_NAME` | Experiment name to log a forced-arm session under (default `sidequest-sbs`; the benchmark uses `sidequest-bench`). |
| `SIDEQUEST_SESSION` | Session name for entries made outside Claude Code. |

MIT licensed.
