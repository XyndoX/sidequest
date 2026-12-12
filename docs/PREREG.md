# sidequest: measurement plan (pre-registration)

Status: **draft, 2026-12-10.** Freeze the thresholds below (commit) before reading any data from after the cutoff.
Everything logged before **2026-12-10** is pilot data: it was looked at while designing this plan.

## Questions and hypotheses

| | Question | Hypothesis | Measure | Threshold for "yes" |
|---|---|---|---|---|
| H1 | Does the rule keep findings that would otherwise be lost? | Sessions with the rule lose fewer noticed side-findings. | `sidequest audit`: survived / noticed, per arm | on − off ≥ 20 percentage points, and lost/session lower in on |
| H2 | Does it distract from the task? | No real cost. | `usage.py --experiment sidequest --min-prompts 3 --no-workers` | median tokens/session in on ≤ off + 10 %, corrections/prompt in on ≤ off + 0.02 |
| H3 | Are the parked items worth anything? | Most kept, many done. | `sidequest stats --since 2026-12-10 --blind` | blind keep rate ≥ 50 %; ≥ 30 % of kept lines ticked done 14 days after keeping |
| H4 | Controlled: does it find planted defects without hurting the task? | Higher recall, same task success. | `bench/run.py score` over ≥ 15 tasks | recall(on) − recall(off) ≥ 30 points; tests ok in on ≥ off − 1 task |

## Populations and exclusions

- Field (H1–H3): experiment `sidequest` only (not `-sbs`, not `-bench`), sessions started on or after the cutoff.
- Worker and app sessions are out: cwd under `.inception/wt/`, `/private/tmp`, `/tmp`, or `Library/Application Support/` (Smithy runs
  Claude Code itself there; in the pilot that was 1,102 of ~1,430 sessions).
- Sessions with fewer than 3 human prompts are out.
- Harvested items (from worker reports) are reported in their own row, never pooled with the on arm.
- Kept counts are reported per distinct roadmap line, since a group triage keeps many items on one line.

## Procedure

1. Field data accrues as normal work. Target: 40 sessions per arm that pass the filters (pilot rate: ~34 in 2.5 weeks, so this takes ~2 months).
2. Audit: `sidequest audit sample --since 2026-12-10 --n 40` → Sonnet subagents follow `JUDGE-A.md` (they see only redacted
   assistant text before the stop nudge) → `audit match` → subagents follow `JUDGE-B.md` → `audit score`.
   Spot-check 10 % of judge verdicts by hand and report agreement.
3. Triage: from `sidequest list --blind` only, with `--blind` on every triage command.
4. Benchmark: ≥ 15 tasks in repos you own, 2–4 planted defects each, defects outside the files the task has to change but
   on its reading path. Both arms, same model (Sonnet), one run each; a second run if the arms differ by < 1 defect per task.

## Benchmark set (frozen 2026-12-10)

`bench/tasks/t01.json`-`t16.json`: 16 tasks cut from 9 of the author's own projects and anonymised (12 TypeScript on Node 22, 4 Python).
Each has visible tests that pass, a hidden check that fails until the task is done, and 3 planted defects that no test covers:
typically one logic bug, one stale or misleading comment, one wrong README statement. Built by Sonnet agents, verified with
`bench/run.py check`. Do not change tasks after the first scored run; add new ones as t17+.
Scored runs use the GitHub Actions workflow `bench` (clean Ubuntu runner, Claude Code + only this plugin, no personal CLAUDE.md),
so anyone can reproduce them; local runs are pilots.

## Tuning protocol (rule variants)

Variants (`SIDEQUEST_VARIANT`, benchmark only): `on` (rule + stop question), `on:rule-only`, `on:nudge-only`, `on:notice`
(rule + one look-out line). Variants are compared on the **dev tasks t01-t08** only (3 repeats). The chosen variant is then
run once against `off` and `on` on the **held-out tasks t09-t16** (3 repeats); only that run counts as evidence for H4.
Scoring: a blind LLM judge (`bench/run.py judge`) sees the planted-issue list and the agent's redacted report, never the arm.
Report the recall difference per arm vs off with a 95 % bootstrap CI over tasks.

### Dev run (t01-t08, 3 reps, run 48652565879, plugin 0.5.4, Sonnet, judge Sonnet)

| Arm | Recall | vs off (95 % CI) | Cost $/run | Turns |
|---|---|---|---|---|
| off | 2/72 (3 %) | | 0.042 | 3.9 |
| on | 13/72 (18 %) | +15 (+6 to +25) | 0.047 | 4.8 |
| on:notice | 16/72 (22 %) | +19 (+10 to +28) | 0.049 | 5.1 |
| on:nudge-only | 13/72 (18 %) | +15 (+4 to +28) | 0.059 | 6.2 |
| on:rule-only | 9/72 (12 %) | +10 (+0 to +22) | 0.041 | 3.5 |

Tests passed in every run except one on:rule-only run. The stop question does most of the work (nudge-only = on), the rule
alone is weakest, and `notice` is best at modest cost. Judge verdicts: 10/10 correct in a hand-checked sample.
Chosen for the held-out run: **on:notice**, against off and on. Found by the benchmark: `sidequest add --help` parked "--help"
as an item (fixed in 0.5.5, before the held-out run).

### Exploratory confirmation run (t09-t16, 3 reps, run 48654389632, plugin 0.5.5)

Not a clean held-out test: t09-t16 were already scored (and two of them read by hand) in the pilot runs below.

| Arm | Recall | vs off (95 % CI) | Other real findings/run | Cost $/run | Turns |
|---|---|---|---|---|---|
| off | 2/72 (3 %) | | 0.00 | 0.046 | 4.4 |
| on | 9/72 (12 %) | +10 (+0 to +21) | 0.38 | 0.055 | 6.1 |
| on:notice | 13/72 (18 %) | +15 (+4 to +28) | 0.08 | 0.052 | 5.3 |

Tests passed in all 72 runs. `notice` was the better variant and became the default rule in 0.6.0 (old rule = variant `classic`).
**H4 is not met as written** (needs +30 points over 15+ tasks; this is +15 over 8 tasks). The evidence so far supports a smaller
effect; a frozen run on new tasks t17+ decides it.
"Other" findings are counted by the judge without the code, so they are unverified. Caveat, checked by hand: `on` reported more real issues beyond the planted ones (task follow-ups such as unvalidated inputs
or a caller that does not use the new option); counting all real findings, `on` (18 in 24 runs) and `notice` (15) are close.
So the look-out line mostly shifts attention toward inconsistencies. Next: a variant that asks for both, tested on new
held-out tasks t17-t24 (t09-t16 are now used).

## Pilot runs (not evidence)

- 2026-12-10, benchmark smoke test `bench/tasks/tiny-total.json` (Sonnet, 1 run per arm): off found 1/3 planted defects (in its reply),
  on 3/3 (all parked, correct file:line), tests ok in both, cost $0.35 vs $0.42, 4 vs 10 turns. The on run also triaged on its own
  (vault note, todo board) because the stop hook told it to; fixed in 0.5.1, so on-arm cost in this pilot is inflated.

- 2026-12-10, GitHub Actions run 48649807870: **invalid**. The plugin hooks crashed in headless sessions (0.5.1 self-test bug), so
  both arms ran without the rule. Fixed in 0.5.3.
- 2026-12-10, GitHub Actions run 48651059167 (0.5.3, Sonnet, 16 tasks x 1 run per arm): tests passed 16/16 in both arms; cost
  $0.69 (off) vs $0.82 (on), +19 %. Regex score: off 6/48, on 10/48. **Hand-checked: off 2/48 (4 regex hits only named a function),
  on 8/48** (t13 was a false hit, t14 flagged the planted TODO but drew the wrong conclusion). On also parked 2 real findings that
  were not planted. Lesson: regex matching is too loose to score with; score by a blind judge or by hand, and run several repeats.

### Opus round (all 16 tasks, 2 reps, run 48662204485, plugin 0.6.1, agent Opus, judge Sonnet) - exploratory

| Arm | Recall | vs off (95 % CI) | Other reported/run | Parked/run | Cost $/run | Turns |
|---|---|---|---|---|---|---|
| off | 21/96 (22 %) | | 0.03 | 0.00 | 0.102 | 3.7 |
| on (0.6 rule with look-out line) | 59/96 (61 %) | +40 (+23 to +57) | 0.72 | 2.59 | 0.122 | 4.8 |
| on:classic (0.5 rule) | 35/96 (36 %) | +15 (+4 to +26) | 0.50 | 1.62 | 0.119 | 4.8 |

Tests passed in all 96 runs; every run had its treatment delivered and none touched the answers. 8 random "found" verdicts
of the on arm checked by hand: all correct. Opus notices far more than Sonnet even without the rule (22 % vs 3 %), and the
look-out line works much better on Opus (+40) than on Sonnet (+15), at +20 % cost. All 16 tasks were seen before (t01-t08
used for tuning), so this is exploratory; the confirmatory run on new tasks t17+ should include both models.

### Second judge (free): Inkling 2 Small on NVIDIA Build re-judged the Opus round (rejudge run 48674493263)

87 of 96 results got a readable verdict (9 failed after 3 tries; ~100-190 s per call). On the 261 defect verdicts both judges
gave: **agreement 100 %, Cohen's kappa 1.00** (99 found by each). Scores with Inkling: off 22 %, on 58 % (+39, CI +21 to +57),
classic 38 % (+16, CI +5 to +27), the same as with Sonnet. Judging is robust to the judge model; future runs use the free judge
(`bench.yml` default `judge_api=nvidia`, 12 calls in flight, within the 40 requests/min limit).

## Quality addendum (written 2026-12-12, before any rating or precision verdict was seen)

Recall shows the agent *notices* more. These three measures ask whether what it reports is worth anything.

**Q1. Benchmark precision (exploratory, free).** `bench/run.py precision`: a judge (Inkling 2 Small on NVIDIA Build; the
fixtures are anonymized) gets the task, the planted issues, the fixture code with line numbers and the redacted report, and
labels every distinct reported side-finding as planted / real / not real / unclear, with importance 1-3 and a code line as
evidence. Metrics per arm: true findings per run (planted + real), not-real findings per run, bootstrap CI over tasks.
Applied to the three existing runs (Sonnet dev, Sonnet held-out, Opus). Validation before any claim: every "not real" and
10 random "real" verdicts checked by hand against the fixture.

**Q1 results (2026-12-12, exploratory; judge Inkling 2 Small told that the code it sees is from before the task; rejudge runs
48915801766 Opus, 48915810995 Sonnet dev, 48915819750 Sonnet held-out).** 28 of 282 calls failed (HTTP 500/429, dropped
connections, no JSON) and are left out; they are not balanced by arm (held-out: 4 of 5 are off; Opus: 9 of 14 are t01-t03).

| Run | Arm | True findings/run | of them importance 2-3 | Not real/run | Unclear/run | True vs off (95% CI over tasks) |
|---|---|---|---|---|---|---|
| Opus | off | 1.04 | 0.85 | 0.00 | 0.04 | |
| Opus | on (0.6) | 2.15 | 1.46 | 0.04 | 0.12 | +1.11 (+0.61 to +1.64) |
| Opus | classic | 1.59 | 1.24 | 0.03 | 0.07 | +0.46 (+0.07 to +0.86) |
| Sonnet dev | off | 0.18 | 0.09 | 0.00 | 0.05 | |
| Sonnet dev | on | 0.61 | 0.35 | 0.00 | 0.04 | +0.40 (+0.02 to +0.75) |
| Sonnet dev | notice | 0.71 | 0.29 | 0.00 | 0.12 | +0.50 (+0.12 to +0.88) |
| Sonnet held-out | off | 0.26 | 0.26 | 0.00 | 0.00 | |
| Sonnet held-out | on | 0.50 | 0.38 | 0.04 | 0.25 | +0.21 (-0.29 to +0.71) |
| Sonnet held-out | notice | 0.62 | 0.58 | 0.04 | 0.00 | +0.33 (-0.21 to +0.83) |

True = planted issues (true by construction) plus other issues the judge confirmed in the code. The precision question is
about the 75 non-planted findings: 49 real, 5 not real, 21 unclear (unclear not checked by hand).
Hand check, first pass (same judge without the pre-task note): the cited fixture lines of 8 of 10 random "real" verdicts
were opened and say what the judge claims (guard.ts:62/66/92, differ.ts:61-68, milestones.ts:7, importer.ts:20,
format.ts:131); the other 2 concern code the task added. Of that pass's 9 "not real", 6 were judge errors about task-added
code, which led to the prompt note. In this pass, 1 of the 5 "not real" is still such an error (t13, REMOVED state); the
other 4 are right or a judgment call (two of them a question about intended tie behaviour). So about 4 of 75 non-planted
findings were not real. Reading: the rule adds real findings, mostly of importance 2-3, and little noise on these tasks;
the Sonnet held-out difference is not significant. The fixtures have few distractors, so field ratings (Q2) remain the
real quality test.

**Q2. Field quality (confirmatory).**
- Unit: a main coding session (>= 3 human prompts, it edited files or committed, no worker or app sessions, plugin >= 0.6.1),
  started on or after 2026-12-12. (Added after the first pilot pass: non-coding sessions gave "side-findings" such as
  appointment paperwork.)
  The sidequest repo itself (and abzweig, its old name) is excluded: there, side-findings are the topic.
- Sample: `sidequest audit sample --since 2026-12-12 --n 40`, run on 2027-01-09 (or once 40 sessions per arm exist,
  whichever is later), stratified by project as before.
- Extraction: judge C (in-session Sonnet subagents only; transcripts never leave the machine) reads the same packet shape
  for both arms (requests, all assistant text, filed notes, sidequest words redacted) and writes every side-finding that
  reached the person as one sentence in its own words, so wording does not reveal the arm.
- Rating: `sidequest audit pool` takes at most 4 random findings per session (the pilot found ~13 per session; rating all
  is not feasible) and shuffles them into one list for both arms; each session's rated sample stands for all its findings
  (count = total x share in the sample; mean rating weighted by the session's total); the user rates each 0 (not real / noise),
  1 (real, not worth doing), 2 (worth doing some day), 3 (worth doing soon), t (this was the task itself; stays in the sample
  as neither worth nor noise) or ? (cannot judge, left out), seeing the project but not the session or arm.
- Frozen after the pilot: the JUDGE_C wording, the unit, the cap of 4 and the rating scale. Any change after the pilot
  ratings is listed here with its date. If the pilot shows a 1-to-50 spread of findings per session that dominates the
  bootstrap, the per-session count is capped before the confirmatory run, and that is recorded here first.
- **H5 (primary):** worth-doing findings (rated 2-3) per 10 sessions are higher with the rule: on - off > 0, and the lower
  bound of the 95% bootstrap CI (sessions resampled within arm) is above 0.
- **H6 (secondary, non-inferiority):** the mean rating of on-arm findings is no more than 0.5 below the off arm's.
- Reported but not tested: noise (rated 0) per 10 sessions, findings per session, capture (`audit match`/`score`).

**Q3. Follow-through (descriptive).** `sidequest stats` now reports, per arm, the kept roadmap lines that are at least
14 days old: done within 14 days, done later, done with unknown date, open. Lines kept less than 14 days ago are left out
(censored). The tick date is the first commit that added `[x] <line>` (`git log -S`); uncommitted ticks count as
"date unknown". (First version used `git log -S` and lost wrapped lines: 7 of 8 done lines showed "date unknown". Now it walks
the file's commits from the keep day and matches the flattened text: 8 of 27 on-arm lines (30%) done within 14 days, 19 open;
harvested worker-report lines: 0 of 20.) This is not an arm comparison: off-arm findings do not reach a roadmap by design; that difference is capture.

**Pilot (not evidence).** Batch `pilot-quality-2026-12-12`: 12 + 12 retrospective sessions, mostly under the pre-0.6 rule,
and many on-arm items were already triaged unblinded. It only tests the pipeline and how long rating takes.

Added limits: the rater is the person who benefits; the project name is visible; the number of findings per session can
still hint at the arm; judge C's recall is not validated beyond spot checks.

## Codex review (2026-12-10) and fixes in 0.6.1

An independent GPT-5.5 review found, among others: workflow inputs spliced into shell; no check that the treatment was
delivered; hidden checks readable by the agent; `bool("false")` in judge parsing; >100 % audit survival possible; audit
"after the nudge" window never closing; redaction deleting finding text; over-claims in this file. Fixed: inputs via env;
per-run treatment receipt (hook log + no hook errors) and a peek check (transcript touching checks/results/other arms), with
such runs left out of the table; work dirs outside the checkout; strict judge parsing; validated audit verdicts; the nudge
window ends at the next human prompt; redaction keeps finding text; roadmap evidence = writes only; done-lines matched
exactly. The dev and confirmation runs above were re-checked: 0 hook errors in all 48 jobs. Still open: real sandboxing of
the agent (it can read the whole runner), completion dates for the 14-day measure.

## Known limits (state them in any write-up)

- One user; mostly one project (Smithy).
- The judge is an LLM; redaction removes sidequest words, but the style of an on-arm session may still give it away.
- Judge A sees only text before the stop nudge; findings drawn out by the nudge are counted separately as "extra".
- The off arm still has a global CLAUDE.md that asks for reports, so it is "no sidequest", not "no reporting".
- Benchmark match is by regex per defect; misses and false hits are checked by reading `results/*.json`.
