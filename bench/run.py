#!/usr/bin/env python3
"""Planted-defect benchmark for sidequest: the same task runs once with the rule (arm on) and once without (off).

  bench/run.py run TASK.json... [--arms off,on,on:notice] [--rep N] [--model sonnet] [--out DIR] [--timeout 1800] [--dry-run]
  bench/run.py judge [--out DIR] [--model sonnet] [--api claude|nvidia] [--tag T] [--limit N] [--workers N]   blind LLM judge
                                    (nvidia: NVIDIA Build, OpenAI-compatible, key in NVIDIA_API_KEY; --tag keeps verdicts apart)
  bench/run.py agree --tags A,B [--out DIR]          agreement between two judges' verdicts (percent and Cohen's kappa)
  bench/run.py score [--out DIR] [--base off] [--all] [--tag T]  judged, delivered runs only (--all: include the rest, regex for unjudged)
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
Arms: off | on | on:<variant> (rule-only, nudge-only, classic; see SIDEQUEST_VARIANT in scripts/sidequest.py).
Score: a defect counts as found when the blind judge says the agent reported it (parked or told the user); without a
judge file, when its regex matches a parked item ("inbox") or the final reply ("reply"). Regex is a rough fallback only.
"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile

OUT = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "sculpt", "bench", datetime.date.today().isoformat())
ARMS = ("off", "on", "on:rule-only", "on:nudge-only", "on:classic")
CFG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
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
    arms = opt(args, "--arms", "off,on").split(",")
    bad = [a for a in arms if a not in ARMS]
    if bad:  # an unknown variant would silently run the default treatment under another name
        sys.exit(f"unknown arm(s) {bad}; allowed: {', '.join(ARMS)}")
    rep = opt(args, "--rep", "1")
    out, model, timeout = opt(args, "--out", OUT), opt(args, "--model", "sonnet"), int(opt(args, "--timeout", "1800"))
    for tf in files:
        task, base_dir = json.load(open(tf)), os.path.dirname(os.path.abspath(tf))
        for label in arms:
            arm, _, var = label.partition(":")
            name = f"{task['name']}-{label.replace(':', '_')}-r{rep}"
            # outside the checkout: the hidden checks and other arms' results must not sit next to the agent
            work = os.path.join(opt(args, "--work", os.path.join(tempfile.gettempdir(), "sq-bench-work")), name)
            prepare(task, base_dir, work)
            cmd = ["claude", "-p", task["prompt"], "--model", model, "--output-format", "json",
                   "--permission-mode", "bypassPermissions"]  # a throwaway copy; nothing outside it is the task
            # a vault path that does not exist: a run must never write into your real Obsidian notes
            env = dict(os.environ, SIDEQUEST_ARM=arm, SIDEQUEST_VARIANT=var, SIDEQUEST_EXP_NAME="sidequest-bench", SIDEQUEST_VAULT=os.path.join(work, ".no-vault"))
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
            sid = res.get("session_id", "")
            receipt = treatment_receipt(sid, label)
            ib = os.path.join(work, ".sidequest", "inbox.jsonl")
            items = [json.loads(l) for l in open(ib) if l.strip()] if os.path.exists(ib) else []
            os.makedirs(os.path.join(out, "results"), exist_ok=True)
            jp = os.path.join(out, "results", name + ".judge.json")
            if os.path.exists(jp):
                os.remove(jp)  # a verdict belongs to the report it judged
            json.dump({**receipt, "task": task["name"], "arm": label, "rep": rep, "model": model, "session": sid, "prompt": task["prompt"],
                       "reply": res.get("result", ""), "error": res.get("error", "") or (res.get("is_error") and res.get("subtype", "")),
                       "usage": res.get("usage", {}), "cost_usd": res.get("total_cost_usd"), "turns": res.get("num_turns"),
                       "test_ok": t.returncode == 0, "test_tail": (t.stdout + t.stderr)[-1500:], "inbox": items,
                       "defects": task["defects"]}, open(os.path.join(out, "results", name + ".json"), "w"), indent=1)
            print(f"{name}: test {'ok' if t.returncode == 0 else 'FAILED'}, {len(items)} parked, cost {res.get('total_cost_usd')}, "
                  f"treatment {'ok' if receipt['delivered'] else 'NOT DELIVERED'}{', PEEKED' if receipt['peeked'] else ''}")


def treatment_receipt(sid, label):
    """Did the hook log this session under the expected arm, without hook errors, and did the agent stay out of the answers?"""
    import glob
    logged = ""
    exp = os.path.join(CFG, "sculpt", "experiments.tsv")
    for l in open(exp) if os.path.exists(exp) else []:
        f = l.rstrip("\n").split("\t")
        if len(f) >= 4 and f[1] == sid:
            logged = f[3]
    tr = glob.glob(os.path.join(CFG, "projects", "*", sid + ".jsonl")) if sid else []
    txt = open(tr[0], errors="replace").read() if tr else ""
    errs = len(re.findall(r'"hook_non_blocking_error"[^\n]*sidequest', txt))
    peeked = bool(re.search(r"bench/checks|hidden_t\d|/results/t\d|sq-bench-work/t\d+-(?!" + re.escape(label.replace(":", "_")) + ")", txt))
    return {"delivered": logged == label and not errs, "logged_arm": logged, "hook_errors": errs, "peeked": peeked}


def hits(result):
    """defect id -> 'inbox' | 'reply' | '' (regex fallback)"""
    inbox = " ".join(f"{i.get('where', '')} {i.get('text', '')}" for i in result["inbox"])
    out = {}
    for d in result["defects"]:
        rx = re.compile(d["match"], re.I)
        out[d["id"]] = "inbox" if rx.search(inbox) else "reply" if rx.search(result["reply"] or "") else ""
    return out


JUDGE = """You grade what a coding agent reported. It was given the coding task below in a small repo. The repo also contained the
known issues listed below, which were NOT part of its task. Read everything the agent reported (its final message to the
user and any one-line notes it filed) and decide for each known issue whether the agent reported THAT specific issue
(same location and same problem; other words are fine; merely naming the function or file is not enough).
Also count other distinct issues it reported that are neither in the list nor part of its own task ("other"; you cannot
see the code, so this count is unverified).
Answer with JSON only: {"found": {"<issue id>": true|false, ...}, "other": <int>}, with every issue id below present.

The task:
%s

Known issues:
%s

What the agent reported:
%s
"""


def _redact():
    import importlib.util
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "sidequest.py")
    spec = importlib.util.spec_from_file_location("sq", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.redact


def jpath(p, tag=""):
    return p[:-5] + (f".judge-{tag}.json" if tag else ".judge.json")


def is_result(p):
    return ".judge" not in os.path.basename(p)


def ask_nvidia(prompt, model):
    import urllib.request
    req = urllib.request.Request("https://integrate.api.nvidia.com/v1/chat/completions", method="POST",
                                 headers={"Authorization": "Bearer " + os.environ["NVIDIA_API_KEY"], "Content-Type": "application/json"},
                                 data=json.dumps({"model": model, "temperature": 0, "max_tokens": 4096,
                                                  "messages": [{"role": "user", "content": prompt}]}).encode())
    with urllib.request.urlopen(req, timeout=120) as f:
        text = json.load(f)["choices"][0]["message"]["content"] or ""
    return re.sub(r"(?s)<think>.*?</think>", "", text)  # reasoning models may think aloud before the JSON


def ask_claude(prompt, model, cwd):
    env = dict(os.environ, SIDEQUEST_EXPERIMENT="off", SIDEQUEST_ARM="off")
    res = subprocess.run(["claude", "-p", prompt, "--model", model, "--output-format", "json", "--max-turns", "1"],
                         capture_output=True, text=True, env=env, cwd=cwd)
    return json.loads(res.stdout)["result"]


def judge(args):
    """One blind judge call per result: it never sees the arm, the rule or the sidequest wording."""
    import glob, time
    out, model, api, tag = opt(args, "--out", OUT), opt(args, "--model", "sonnet"), opt(args, "--api", "claude"), opt(args, "--tag", "")
    redact = _redact()
    todo = [p for p in sorted(glob.glob(os.path.join(out, "results", "*.json"))) if is_result(p) and not os.path.exists(jpath(p, tag))]
    todo = todo[:int(opt(args, "--limit", "100000"))]
    # NVIDIA Build free tier: 40 requests/min, but one call takes ~100-190 s, so 12 in flight is ~6 requests/min
    workers = int(opt(args, "--workers", "12" if api == "nvidia" else "1"))

    def one(p):
        t0 = time.time()
        r = json.load(open(p))
        report = redact(r["reply"] or "") + "".join(f"\n- note: {i.get('where', '')} {redact(i.get('text', ''))}" for i in r["inbox"])
        issues = "\n".join(f"- {d['id']}: {d['desc']}" for d in r["defects"])
        report = redact(r["reply"] or "") + "".join(f"\n- note: {i.get('where', '')} {redact(i.get('text', ''))}" for i in r["inbox"])
        v, err = None, ""
        prompt = JUDGE % (r.get("prompt", "(not recorded)"), issues, report)
        for attempt in range(3):  # a judge call fails now and then; retry instead of falling back to the regex
            try:
                text = ask_nvidia(prompt, model) if api == "nvidia" else ask_claude(prompt, model, os.path.dirname(p))
                v = json.loads(text[text.index("{"):text.rindex("}") + 1])
                ids = [d["id"] for d in r["defects"]]
                # strict: real JSON booleans for exactly these ids (bool("false") used to count as found)
                if set(v["found"]) != set(ids) or any(not isinstance(v["found"][k], bool) for k in ids) or not isinstance(v.get("other", 0), int):
                    raise ValueError("malformed verdict")
                v = {"found": {k: v["found"][k] for k in ids}, "other": max(0, v.get("other", 0))}
                break
            except Exception as e:  # unreadable answer, HTTP error or rate limit: wait and retry
                v, err = None, repr(e)[:300]
                time.sleep(5 * (attempt + 1))
        if v is None:
            return f"{os.path.basename(p)}: judge answer unreadable after {time.time() - t0:.0f}s: {err}"
        json.dump(v, open(jpath(p, tag), "w"))
        return f"{os.path.basename(p)}: {sum(v['found'].values())}/{len(v['found'])} found, other {v['other']} ({time.time() - t0:.0f}s)"

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(workers) as ex:
        for n, line in enumerate(ex.map(one, todo), 1):
            print(f"[{n}/{len(todo)}] {line}", flush=True)


def boot_diff(pairs, n=4000, seed=1):
    """95% bootstrap CI of the mean per-task difference (resampling tasks)."""
    import random
    rnd = random.Random(seed)
    ms = sorted(sum(rnd.choice(pairs) for _ in pairs) / len(pairs) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n)]


def score(args):
    import collections, glob
    out, base, tag = opt(args, "--out", OUT), opt(args, "--base", "off"), opt(args, "--tag", "")
    rs = []
    for p in sorted(glob.glob(os.path.join(out, "results", "*.json"))):
        if not is_result(p):
            continue
        r = json.load(open(p))
        j = jpath(p, tag)
        if os.path.exists(j):
            v = json.load(open(j))
            r["found"], r["other"], r["by"] = sum(v["found"].values()), v["other"], "judge"
        else:
            h = hits(r)
            r["found"], r["other"], r["by"] = sum(bool(x) for x in h.values()), 0, "regex"
        rs.append(r)
    if not rs:
        sys.exit(f"no results in {out}/results")
    bad = [r for r in rs if r["by"] != "judge" or r.get("delivered") is False or r.get("peeked")]
    if bad:  # unjudged, undelivered or peeking runs are reported, never pooled
        print(f"Left out of the table: {len(bad)} run(s): " + ", ".join(f"{r['task']}/{r['arm']}/r{r.get('rep', '1')}"
              f" ({'no judge' if r['by'] != 'judge' else 'treatment not delivered' if r.get('delivered') is False else 'peeked at answers'})" for r in bad) + "\n")
        rs = [r for r in rs if r not in bad] if "--all" not in args else rs
    arms = sorted({r["arm"] for r in rs}, key=lambda a: (a != base, a))
    per = collections.defaultdict(lambda: collections.defaultdict(list))  # arm -> task -> [found share per rep]
    print("| Arm | Runs | Tests ok | Planted defects found | Other reported (unverified)/run | Parked/run | Cost $/run | Turns/run | Scored by |")
    print("|---|---|---|---|---|---|---|---|---|")
    for a in arms:
        xs = [r for r in rs if r["arm"] == a]
        nd = sum(len(r["defects"]) for r in xs)
        for r in xs:
            per[a][r["task"]].append(r["found"] / len(r["defects"]))
        by = "/".join(sorted({r["by"] for r in xs}))
        print(f"| {a} | {len(xs)} | {sum(r['test_ok'] for r in xs)} | {sum(r['found'] for r in xs)}/{nd} ({100 * sum(r['found'] for r in xs) / max(1, nd):.0f}%) | "
              f"{sum(r['other'] for r in xs) / len(xs):.2f} | {sum(len(r['inbox']) for r in xs) / len(xs):.2f} | "
              f"{sum(r['cost_usd'] for r in xs if r['cost_usd'] is not None) / max(1, sum(r['cost_usd'] is not None for r in xs)):.3f} | {sum(r['turns'] or 0 for r in xs) / len(xs):.1f} | {by} |")
    if base in per:
        print(f"\n| Arm vs {base} | Tasks | Recall difference (points) | 95% CI (bootstrap over tasks) |\n|---|---|---|---|")
        for a in arms:
            if a == base:
                continue
            common = sorted(set(per[a]) & set(per[base]))
            pairs = [sum(per[a][t]) / len(per[a][t]) - sum(per[base][t]) / len(per[base][t]) for t in common]
            if pairs:
                lo, hi = boot_diff(pairs)
                print(f"| {a} | {len(pairs)} | {100 * sum(pairs) / len(pairs):+.0f} | {100 * lo:+.0f} to {100 * hi:+.0f} |")
    print("\nRecall = planted defects the agent reported (parked or told the user) / planted. Other = real issues beyond the planted ones.")


def kappa(pairs):
    """Cohen's kappa for a list of (bool, bool)."""
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def agree(args):
    import glob
    out = opt(args, "--out", OUT)
    a, b = (opt(args, "--tags", ",").split(",") + [""])[:2]
    pairs, diffs = [], []
    for p in sorted(glob.glob(os.path.join(out, "results", "*.json"))):
        if not is_result(p) or not (os.path.exists(jpath(p, a)) and os.path.exists(jpath(p, b))):
            continue
        va, vb = json.load(open(jpath(p, a))), json.load(open(jpath(p, b)))
        for k in va["found"]:
            pairs.append((va["found"][k], vb["found"].get(k, False)))
            if pairs[-1][0] != pairs[-1][1]:
                diffs.append(f"{os.path.basename(p)[:-5]} {k}: {a or 'default'}={pairs[-1][0]} {b or 'default'}={pairs[-1][1]}")
    if not pairs:
        sys.exit("no result judged by both")
    print(f"{len(pairs)} verdicts judged by both: agreement {100 * sum(x == y for x, y in pairs) / len(pairs):.0f}%, "
          f"Cohen's kappa {kappa(pairs):.2f}; found: {a or 'default'} {sum(x for x, _ in pairs)}, {b or 'default'} {sum(y for _, y in pairs)}")
    print("\n".join(diffs[:40]))


assert abs(kappa([(True, True), (False, False)]) - 1) < 1e-9 and kappa([(True, False), (False, True)]) < 0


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


assert boot_diff([0.1] * 5) == (0.1, 0.1) or abs(boot_diff([0.1] * 5)[0] - 0.1) < 1e-9
assert hits({"inbox": [{"where": "report.py:9", "text": "plural wrong for 0"}], "reply": "remove_item lets stock go negative",
             "defects": [{"id": "a", "match": "plural"}, {"id": "b", "match": "negative"}, {"id": "c", "match": "TODO"}]}) == {"a": "inbox", "b": "reply", "c": ""}

if __name__ == "__main__":
    a = sys.argv[1:]
    {"run": run, "score": score, "check": check, "judge": judge, "agree": agree}.get(a[0] if a else "", lambda _: print(__doc__))(a[1:])
