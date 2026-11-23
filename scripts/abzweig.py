#!/usr/bin/env python3
"""abzweig: park side-thoughts (tangents) instead of following or forgetting them.

  abzweig add --kind bug|idea|question|cleanup|plan [--where file:line] "one sentence"
  abzweig list [--all]
  abzweig explore <id> [--lane hermes|gemini]     a free/cheap ext-worker checks if it is worth it
  abzweig triage <id> --keep "roadmap line"       -> project ROADMAP.md (## Abzweige) + Obsidian
  abzweig triage <id> --drop
  abzweig stats                                    funnel per experiment arm: parked, explored, kept, done
  abzweig rule                                     print the always-on rule (for other agent CLIs)
  abzweig hook-start | hook-stop                   Claude Code hooks (stdin: hook JSON)

Experiment: by default every Claude Code session is put in arm "on" (rule loaded) or "off" (no rule) by a hash
of its session id and logged to ~/.claude/sculpt/experiments.tsv; compare with
"usage.py --experiment abzweig" (sculpt). ABZWEIG_EXPERIMENT=off loads the rule in every session.

The inbox lives in the main repo (shared by worktrees): <repo>/.abzweig/inbox.jsonl, git-excluded.
"""
import collections, json, os, re, subprocess, sys, datetime, shutil, hashlib

def _vault():
    """ABZWEIG_VAULT, else the only Obsidian vault in iCloud (none if there are several)."""
    if os.environ.get("ABZWEIG_VAULT"):
        return os.path.expanduser(os.environ["ABZWEIG_VAULT"])
    base = os.path.expanduser("~/Library/Mobile Documents/iCloud~md~obsidian/Documents")
    vaults = [os.path.join(base, d) for d in os.listdir(base) if os.path.isdir(os.path.join(base, d, ".obsidian"))] if os.path.isdir(base) else []
    return vaults[0] if len(vaults) == 1 else ""


VAULT = _vault()
OBS_DIR = "000 – Archive/020 – Projects"
KINDS = ("bug", "idea", "question", "cleanup", "plan")
PLUGIN_SCRIPT = os.path.abspath(__file__)
SCULPT = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "sculpt")
EVENTS = os.path.join(SCULPT, "abzweig-events.tsv")  # ts, session, repo, id, event, kind, detail
EXPERIMENTS = os.path.join(SCULPT, "experiments.tsv")  # date, session, experiment, arm, cwd


def session_id():
    return os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CLAUDE_SESSION_ID", "")


def log_event(root, ident, event, kind, detail=""):
    os.makedirs(SCULPT, exist_ok=True)
    with open(EVENTS, "a") as f:
        f.write("\t".join([datetime.datetime.now().isoformat(timespec="minutes"), session_id(), root, str(ident), event, kind, detail.replace("\t", " ")]) + "\n")


def arm_for(sid):
    """'on' or 'off', stable per session; ABZWEIG_ARM forces one (side-by-side tests); 'on' when the experiment is off."""
    if os.environ.get("ABZWEIG_ARM") in ("on", "off"):
        return os.environ["ABZWEIG_ARM"]
    if os.environ.get("ABZWEIG_EXPERIMENT", "on") == "off" or not sid:
        return "on"
    return "on" if int(hashlib.sha1(sid.encode()).hexdigest(), 16) % 2 == 0 else "off"


def sh(*a, cwd=None):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def repo_root(cwd=None):
    common = sh("git", "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd)
    if common:
        return os.path.dirname(common) if common.endswith("/.git") else sh("git", "rev-parse", "--show-toplevel", cwd=cwd)
    return os.path.abspath(cwd or os.getcwd())


def inbox_path(root):
    d = os.path.join(root, ".abzweig")
    if not os.path.isdir(d):
        os.makedirs(d)
        excl = os.path.join(root, ".git", "info", "exclude")
        if os.path.isdir(os.path.dirname(excl)):
            txt = open(excl).read() if os.path.exists(excl) else ""
            if ".abzweig/" not in txt:
                open(excl, "a").write(("" if txt.endswith("\n") or not txt else "\n") + ".abzweig/\n")
    return os.path.join(d, "inbox.jsonl")


def load(root):
    p = inbox_path(root)
    return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []


def save(root, items):
    with open(inbox_path(root), "w") as f:
        f.writelines(json.dumps(i, ensure_ascii=False) + "\n" for i in items)


def find(items, ident):
    for i in items:
        if str(i["id"]) == str(ident):
            return i
    sys.exit(f"abzweig: no entry {ident}")


def project_name(root):
    return re.sub(r"[^a-z0-9]+", "-", os.path.basename(root).lower()).strip("-")


def add_roadmap_line(roadmap_text, line):
    """Append '- [ ] line' under '## Abzweige' (created at the end if missing)."""
    entry = f"- [ ] {line}"
    m = re.search(r"(?m)^## Abzweige.*$", roadmap_text)
    if not m:
        return roadmap_text.rstrip("\n") + "\n\n## Abzweige\n" + entry + "\n"
    nxt = re.search(r"(?m)^## ", roadmap_text[m.end():])
    end = m.end() + nxt.start() if nxt else len(roadmap_text)
    section = roadmap_text[m.end():end].rstrip("\n")
    return roadmap_text[:m.end()] + section + "\n" + entry + "\n" + ("\n" + roadmap_text[end:] if nxt else "")


def cmd_add(args, root):
    kind, where, text = "idea", "", []
    it = iter(args)
    for a in it:
        if a == "--kind":
            kind = next(it)
        elif a == "--where":
            where = next(it)
        else:
            text.append(a)
    if kind not in KINDS:
        sys.exit(f"abzweig: kind must be one of {', '.join(KINDS)}")
    if not text:
        sys.exit("abzweig: say what you noticed in one sentence")
    items = load(root)
    n = max([i["id"] for i in items] or [0]) + 1
    items.append({"id": n, "ts": datetime.datetime.now().isoformat(timespec="minutes"), "kind": kind, "where": where,
                  "text": " ".join(text), "status": "open", "session": session_id(), "report": ""})
    save(root, items)
    log_event(root, n, "add", kind, " ".join(text))
    hint = f" Value unclear? abzweig explore {n}" if kind in ("question", "idea") else ""
    print(f"abzweig #{n} parked ({kind}). Back to the task.{hint}")


def cmd_list(args, root):
    items = [i for i in load(root) if "--all" in args or i["status"] in ("open", "exploring")]
    if not items:
        print("abzweig: inbox empty")
    for i in items:
        rep = i.get("report", "")
        ready = " (report ready: " + rep + ")" if rep and os.path.exists(rep) else ""
        print(f"#{i['id']} [{i['kind']}] {i['status']}{ready} {i['where']} - {i['text']}")


def cmd_explore(args, root):
    ident = args[0]
    lane = args[args.index("--lane") + 1] if "--lane" in args else "hermes"
    if not shutil.which("ext-worker"):
        sys.exit("abzweig: ext-worker not on PATH; check it yourself or leave it parked")
    items = load(root)
    i = find(items, ident)
    name = f"abzweig-{i['id']}"
    os.makedirs(os.path.join(root, ".inception"), exist_ok=True)
    brief = os.path.join(root, ".inception", name + ".md")
    open(brief, "w").write(
        f"Repo: {root} (quote paths, they may contain spaces).\n"
        f"A side-thought came up while working on something else ({i['kind']}): {i['text']}\n"
        + (f"Where: {i['where']}\n" if i["where"] else "")
        + "Find out, reading code and docs only: is it real, is it worth doing, roughly how big, and any risk. "
          "Answer in under 15 lines: verdict (do / skip / ask), evidence with file:line, effort (S/M/L), risk.\n")
    r = subprocess.run(["ext-worker", lane, name, brief], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("abzweig: ext-worker failed: " + (r.stderr or r.stdout)[-300:])
    i["status"], i["report"] = "exploring", os.path.join(root, ".inception", name + ".report.md")
    save(root, items)
    log_event(root, i["id"], "explore", i["kind"], lane)
    print(f"abzweig #{i['id']}: {lane} is checking it in a herdr pane ({name}); report -> {i['report']}")


def cmd_triage(args, root):
    items = load(root)
    i = find(items, args[0])
    if "--drop" in args:
        i["status"] = "dropped"
        save(root, items)
        log_event(root, i["id"], "drop", i["kind"])
        print(f"abzweig #{i['id']} dropped")
        return
    line = args[args.index("--keep") + 1]
    stamp = datetime.date.today().isoformat()
    where = ", " + i["where"] if i["where"] else ""
    rm = os.path.join(root, "ROADMAP.md")
    if not os.path.exists(rm) and os.path.exists(os.path.join(root, "NEXT-TASKS.md")):
        rm = os.path.join(root, "NEXT-TASKS.md")
    old = open(rm).read() if os.path.exists(rm) else "# Roadmap\n"
    open(rm, "w").write(add_roadmap_line(old, f"{line} (Abzweig {stamp}{where})"))
    msg = f"abzweig #{i['id']} -> {os.path.basename(rm)}"
    if VAULT and os.path.isdir(VAULT):
        note = os.path.join(VAULT, OBS_DIR, project_name(root), "Abzweige.md")
        os.makedirs(os.path.dirname(note), exist_ok=True)
        if not os.path.exists(note):
            p = project_name(root)
            open(note, "w").write(f"---\ntitle: Abzweige - {p}\ntags:\n  - personal\n  - personal/{p}\n---\n\n# Abzweige\n\nSide-thoughts parked by agents and kept for the roadmap.\n\n")
        verdict = ""
        if i.get("report") and os.path.exists(i["report"]):
            verdict = " - explored: " + " ".join(open(i["report"]).read().split())[:300]
        open(note, "a").write(f"+ {stamp} [{i['kind']}] {line}{' (' + i['where'] + ')' if i['where'] else ''}{verdict}\n")
        msg += " + Obsidian " + note
    i["status"] = "done"
    save(root, items)
    log_event(root, i["id"], "keep", i["kind"], rm + "\x1f" + line)
    print(msg + ". Now put it on the todo board (mcp__agent-todos__human_todo, title 'Abzweig: ...', priority 3).")


RULE = """ABZWEIG (tangent) rule, always on. When you notice something worth doing that is NOT part of the current task (a bug, an idea, an open question, cleanup), do not follow it and do not drop it. Park it with
  abzweig add --kind bug|idea|question|cleanup --where FILE:LINE "one sentence"
and continue the task. Threshold: only what you would tell a colleague; at most about 5 per session. For a question or idea whose value is unclear, also run "abzweig explore ID" (a free Hermes worker checks it in a herdr pane; add --lane gemini for screens or visual things) and read its report later.
If a side-thought shows a clearly BETTER approach for the CURRENT task: stop and write "Planwechsel: OLD -> NEW, why, cost". Switch yourself when it stays within the same scope and is reversible; otherwise ask the user. Log it with --kind plan.
Before ending substantive work, or when the user wraps up, triage open entries (abzweig list). Keep: abzweig triage ID --keep "roadmap line in the roadmap's language" (writes ROADMAP.md section Abzweige and the Obsidian note), then put it on the todo board. Noise: abzweig triage ID --drop. Inside an inception or ext-worker brief, also list your abzweig ids in your report."""


def cmd_stats(args, root):
    arm_of = {}
    if os.path.exists(EXPERIMENTS):
        for l in open(EXPERIMENTS):
            f = l.rstrip("\n").split("\t")
            if len(f) >= 4 and f[2] == "abzweig":
                arm_of[f[1]] = f[3]
    if not os.path.exists(EVENTS):
        print("abzweig: no events yet")
        return
    c = {}
    for l in open(EVENTS):
        f = l.rstrip("\n").split("\t")
        if len(f) < 6:
            continue
        a = arm_of.get(f[1], "no-experiment")
        s = c.setdefault(a, {"add": 0, "plan": 0, "explore": 0, "keep": 0, "drop": 0, "done": 0})
        if f[4] == "add":
            s["add"] += 1
            s["plan"] += f[5] == "plan"
        elif f[4] in s:
            s[f[4]] += 1
        if f[4] == "keep" and len(f) > 6 and "\x1f" in f[6]:
            path, line = f[6].split("\x1f", 1)
            if os.path.exists(path) and ("- [x] " + line) in open(path).read():
                s["done"] += 1
    sessions = collections.Counter(arm_of.values())
    print("| Arm | Sessions | Parked | Plan changes | Explored | Kept | Dropped | Kept and done | Keep rate |")
    print("|---|---|---|---|---|---|---|---|---|")
    for a, s in sorted(c.items()):
        tri = s["keep"] + s["drop"]
        rate = f"{100 * s['keep'] / tri:.0f}%" if tri else "-"
        print(f"| {a} | {sessions.get(a, '-')} | {s['add']} | {s['plan']} | {s['explore']} | {s['keep']} | {s['drop']} | {s['done']} | {rate} |")
    print("\nKeep rate = kept / triaged (are the tangents worth anything?). Kept and done = the roadmap line was later ticked [x]. "
          "Token, interrupt and correction differences between arms: usage.py --experiment abzweig (sculpt).")


def hook_start():
    try:
        link = os.path.expanduser("~/.local/bin/abzweig")
        os.makedirs(os.path.dirname(link), exist_ok=True)
        if os.path.realpath(link) != PLUGIN_SCRIPT:
            if os.path.islink(link) or os.path.exists(link):
                os.unlink(link)
            os.symlink(PLUGIN_SCRIPT, link)
    except OSError:
        pass
    data = json.loads(sys.stdin.read() or "{}")
    sid = data.get("session_id") or session_id()
    arm = arm_for(sid)
    if sid and os.environ.get("ABZWEIG_EXPERIMENT", "on") != "off" and data.get("source", "startup") in ("startup", "clear"):
        os.makedirs(SCULPT, exist_ok=True)
        with open(EXPERIMENTS, "a") as f:
            exp = "abzweig-sbs" if os.environ.get("ABZWEIG_ARM") else "abzweig"  # forced arms are a separate experiment
            f.write(f"{datetime.date.today().isoformat()}\t{sid}\t{exp}\t{arm}\t{data.get('cwd', '')}\n")
    if arm == "off":
        return
    root = repo_root(data.get("cwd"))
    pending = [i for i in load(root) if i["status"] in ("open", "exploring")] if os.path.isdir(os.path.join(root, ".abzweig")) else []
    ctx = RULE + (f"\n{len(pending)} parked Abzweige from earlier sessions wait in this repo (abzweig list); offer the user to triage them." if pending else "")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))


def hook_stop():
    data = json.loads(sys.stdin.read() or "{}")
    if data.get("stop_hook_active"):
        return
    root = repo_root(data.get("cwd"))
    if not os.path.isdir(os.path.join(root, ".abzweig")):
        return
    sid = data.get("session_id", "")
    if arm_for(sid) == "off":
        return
    mine = [i for i in load(root) if i["status"] in ("open", "exploring") and (not sid or i.get("session") in ("", sid))]
    flag = os.path.join(root, ".abzweig", f".reminded-{sid or 'x'}")
    if len(mine) >= 3 and not os.path.exists(flag):
        open(flag, "w").close()
        print(json.dumps({"decision": "block", "reason": f"{len(mine)} Abzweige are parked. If the task is finished, triage them now (abzweig list, then triage --keep/--drop and the todo board). If not, ignore this and continue."}))


def _selftest():
    assert add_roadmap_line("# R\n", "x") == "# R\n\n## Abzweige\n- [ ] x\n"
    assert add_roadmap_line("# R\n## Abzweige\n- [ ] a\n\n## Later\n- b\n", "x") == "# R\n## Abzweige\n- [ ] a\n- [ ] x\n\n## Later\n- b\n"
    assert add_roadmap_line("# R\n## Abzweige\n- [ ] a\n", "x") == "# R\n## Abzweige\n- [ ] a\n- [ ] x\n"
    assert project_name("/a/Instagram_Tech_Bot") == "instagram-tech-bot"
    saved = {k: os.environ.pop(k) for k in ("ABZWEIG_EXPERIMENT", "ABZWEIG_ARM") if k in os.environ}  # test the split itself
    arms = [arm_for(f"s{n}") for n in range(200)]
    assert 70 < arms.count("on") < 130 and arm_for("s1") == arm_for("s1") and arm_for("") == "on"
    os.environ.update(saved)


if __name__ == "__main__":
    _selftest()
    argv = sys.argv[1:]
    cmd = argv[0] if argv else "list"
    if cmd == "hook-start":
        hook_start()
    elif cmd == "hook-stop":
        hook_stop()
    elif cmd == "rule":
        print(RULE)
    elif cmd in ("add", "list", "explore", "triage", "stats"):
        {"add": cmd_add, "list": cmd_list, "explore": cmd_explore, "triage": cmd_triage, "stats": cmd_stats}[cmd](argv[1:], repo_root())
    else:
        print(__doc__)
