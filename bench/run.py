#!/usr/bin/env python3
"""Planted-defect benchmark for sidequest: the same task runs once with the rule (arm on) and once without (off).

  bench/run.py run TASK.json... [--arms on,off] [--model sonnet] [--out DIR] [--timeout 1800] [--dry-run]
  bench/run.py score [--out DIR]
  bench/run.py check TASK.json...     sanity check, no agent: visible tests pass, hidden check fails before the task is done

A task file (JSON; paths relative to it):
  {"name": "tiny-total", "repo": "fixtures/tiny", "base": "",           # git repo (cloned, never touched) or plain dir
   "plant": "",                                                         # optional patch with the planted defects
   "prompt": "the task for the agent", "test": "python3 -m unittest -q",
   "check": "../checks/t01",                                            # optional: hidden tests copied in after the run
   "defects": [{"id": "d1", "desc": "...", "match": "regex that names it"}]}

Each run works in a fresh copy (planted defects committed as an ordinary commit, so git diff shows nothing),
runs headless `claude -p` with SIDEQUEST_ARM forced, then the task's test command. Sessions are logged as
experiment "sidequest-bench", apart from the field data. Results: ~/.claude/sculpt/bench/<date>/ (private, not in git).
Score: a defect counts as found when its regex matches an item the run parked ("inbox") or the final reply ("reply").
"""
import datetime, json, os, re, shutil, subprocess, sys

OUT = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "sculpt", "bench", datetime.date.today().isoformat())
GIT = ["git", "-c", "user.name=bench", "-c", "user.email=bench@localhost", "-c", "commit.gpgsign=false"]


def opt(args, k, d):
    return args[args.index(k) + 1] if k in args else d


def prepare(task, base_dir, work):
    repo = os.path.join(base_dir, task["repo"])
    if os.path.exists(work):
        shutil.rmtree(work)
    if os.path.isdir(os.path.join(repo, ".git")):
        subprocess.run(["git", "clone", "--quiet", repo, work], check=True)
        if task.get("base"):
            subprocess.run(["git", "checkout", "--quiet", task["base"]], cwd=work, check=True)
    else:
        shutil.copytree(repo, work, ignore=shutil.ignore_patterns("__pycache__", ".sidequest"))
        subprocess.run(GIT + ["init", "--quiet"], cwd=work, check=True)
        subprocess.run(GIT + ["add", "-A"], cwd=work, check=True)
        subprocess.run(GIT + ["commit", "--quiet", "-m", "init"], cwd=work, check=True)
    if task.get("plant"):
        subprocess.run(["git", "apply", os.path.join(base_dir, task["plant"])], cwd=work, check=True)
        subprocess.run(GIT + ["commit", "--quiet", "-am", "wip"], cwd=work, check=True)


def run(args):
    files = [a for a in args if a.endswith(".json")]
    arms = opt(args, "--arms", "on,off").split(",")
    out, model, timeout = opt(args, "--out", OUT), opt(args, "--model", "sonnet"), int(opt(args, "--timeout", "1800"))
    for tf in files:
        task, base_dir = json.load(open(tf)), os.path.dirname(os.path.abspath(tf))
        for arm in arms:
            name = f"{task['name']}-{arm}"
            work = os.path.join(out, "work", name)
            prepare(task, base_dir, work)
            cmd = ["claude", "-p", task["prompt"], "--model", model, "--output-format", "json",
                   "--permission-mode", "bypassPermissions"]  # a throwaway copy; nothing outside it is the task
            # a vault path that does not exist: a run must never write into your real Obsidian notes
            env = dict(os.environ, SIDEQUEST_ARM=arm, SIDEQUEST_EXP_NAME="sidequest-bench", SIDEQUEST_VAULT=os.path.join(work, ".no-vault"))
            env.pop("CLAUDE_CODE_SESSION_ID", None)
            if "--dry-run" in args:
                print(f"{name}: prepared {work}\n  {' '.join(cmd[:2])} <prompt> {' '.join(cmd[3:])}")
                continue
            print(f"{name}: running ...", flush=True)
            try:
                r = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=timeout)
                res = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {"result": r.stdout[-2000:], "error": r.stderr[-2000:]}
            except subprocess.TimeoutExpired:
                res = {"result": "", "error": "timeout"}
            if task.get("check"):  # hidden acceptance test: copied in only after the agent is done
                shutil.copytree(os.path.join(base_dir, task["check"]), work, dirs_exist_ok=True)
            t = subprocess.run(task["test"], shell=True, cwd=work, capture_output=True, text=True)
            ib = os.path.join(work, ".sidequest", "inbox.jsonl")
            items = [json.loads(l) for l in open(ib) if l.strip()] if os.path.exists(ib) else []
            os.makedirs(os.path.join(out, "results"), exist_ok=True)
            json.dump({"task": task["name"], "arm": arm, "model": model, "session": res.get("session_id", ""),
                       "reply": res.get("result", ""), "error": res.get("error", "") or (res.get("is_error") and res.get("subtype", "")),
                       "usage": res.get("usage", {}), "cost_usd": res.get("total_cost_usd"), "turns": res.get("num_turns"),
                       "test_ok": t.returncode == 0, "test_tail": (t.stdout + t.stderr)[-1500:], "inbox": items,
                       "defects": task["defects"]}, open(os.path.join(out, "results", name + ".json"), "w"), indent=1)
            print(f"{name}: test {'ok' if t.returncode == 0 else 'FAILED'}, {len(items)} parked, cost {res.get('total_cost_usd')}")


def hits(result):
    """defect id -> 'inbox' | 'reply' | '' """
    inbox = " ".join(f"{i.get('where', '')} {i.get('text', '')}" for i in result["inbox"])
    out = {}
    for d in result["defects"]:
        rx = re.compile(d["match"], re.I)
        out[d["id"]] = "inbox" if rx.search(inbox) else "reply" if rx.search(result["reply"] or "") else ""
    return out


def score(args):
    import glob
    out = opt(args, "--out", OUT)
    rs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(out, "results", "*.json")))]
    if not rs:
        sys.exit(f"no results in {out}/results")
    print("| Task | Arm | Test | Defects found | via inbox | via reply | Other parked | Cost $ | Turns |\n|---|---|---|---|---|---|---|---|---|")
    tot = {}
    for r in rs:
        h = hits(r)
        found = [k for k, v in h.items() if v]
        rx = [re.compile(d["match"], re.I) for d in r["defects"]]
        other = sum(1 for i in r["inbox"] if not any(x.search(f"{i.get('where', '')} {i.get('text', '')}") for x in rx))
        a = tot.setdefault(r["arm"], {"tasks": 0, "ok": 0, "defects": 0, "found": 0, "inbox": 0, "other": 0, "cost": 0.0})
        a["tasks"] += 1; a["ok"] += r["test_ok"]; a["defects"] += len(h); a["found"] += len(found)
        a["inbox"] += sum(v == "inbox" for v in h.values()); a["other"] += other; a["cost"] += r["cost_usd"] or 0
        print(f"| {r['task']} | {r['arm']} | {'ok' if r['test_ok'] else 'fail'} | {len(found)}/{len(h)} | {sum(v == 'inbox' for v in h.values())} | "
              f"{sum(v == 'reply' for v in h.values())} | {other} | {r['cost_usd'] or 0:.2f} | {r['turns']} |")
    print("\n| Arm | Tasks | Tests ok | Planted defects found | in inbox | Other parked | Cost $ |\n|---|---|---|---|---|---|---|")
    for arm, a in sorted(tot.items()):
        print(f"| {arm} | {a['tasks']} | {a['ok']} | {a['found']}/{a['defects']} ({100 * a['found'] / max(1, a['defects']):.0f}%) | {a['inbox']} | {a['other']} | {a['cost']:.2f} |")
    print("\nOther parked = inbox items that match no planted defect: real extra findings or noise; read them in results/*.json.")


def check(args):
    import tempfile
    bad = 0
    for tf in [a for a in args if a.endswith(".json")]:
        task, base_dir = json.load(open(tf)), os.path.dirname(os.path.abspath(tf))
        with tempfile.TemporaryDirectory() as tmp:
            work = os.path.join(tmp, "w")
            prepare(task, base_dir, work)
            vis = subprocess.run(task["test"], shell=True, cwd=work, capture_output=True).returncode == 0
            fails = None
            if task.get("check"):
                shutil.copytree(os.path.join(base_dir, task["check"]), work, dirs_exist_ok=True)
                fails = subprocess.run(task["test"], shell=True, cwd=work, capture_output=True).returncode != 0
            ok = vis and fails is not False and all(re.compile(d["match"], re.I) for d in task["defects"])
            bad += not ok
            print(f"{task['name']}: {'ok' if ok else 'BAD'} (visible tests pass: {vis}, hidden check fails before: {fails}, defects: {len(task['defects'])})")
    sys.exit(1 if bad else 0)


assert hits({"inbox": [{"where": "report.py:9", "text": "plural wrong for 0"}], "reply": "remove_item lets stock go negative",
             "defects": [{"id": "a", "match": "plural"}, {"id": "b", "match": "negative"}, {"id": "c", "match": "TODO"}]}) == {"a": "inbox", "b": "reply", "c": ""}

if __name__ == "__main__":
    a = sys.argv[1:]
    {"run": run, "score": score, "check": check}.get(a[0] if a else "", lambda _: print(__doc__))(a[1:])
