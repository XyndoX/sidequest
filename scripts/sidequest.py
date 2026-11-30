#!/usr/bin/env python3
"""sidequest: park side-thoughts (tangents) instead of following or forgetting them.

  sidequest add --kind bug|idea|question|cleanup|plan [--where file:line] "one sentence"
  sidequest list [--all]
  sidequest explore <id> [--lane hermes|gemini]     a free/cheap ext-worker checks if it is worth it
  sidequest triage <id> --keep "roadmap line"       -> project ROADMAP.md (## Side quests) + Obsidian
  sidequest triage <id> --drop
  sidequest harvest [report...]                      park side-findings from worker reports (.inception/*.report.md)
  sidequest stats                                    funnel per experiment arm: parked, explored, kept, done
  sidequest rule                                     print the always-on rule (for other agent CLIs)
  sidequest hook-start | hook-stop                   Claude Code hooks (stdin: hook JSON)

Experiment: by default every Claude Code session is put in arm "on" (rule loaded) or "off" (no rule) by a hash
of its session id and logged to ~/.claude/sculpt/experiments.tsv; compare with
"usage.py --experiment sidequest" (sculpt). SIDEQUEST_EXPERIMENT=off loads the rule in every session.

The inbox lives in the main repo (shared by worktrees): <repo>/.sidequest/inbox.jsonl, git-excluded.
"""
import collections, json, os, re, subprocess, sys, datetime, shutil, hashlib

def _vault():
    """SIDEQUEST_VAULT, else the only Obsidian vault in iCloud (none if there are several)."""
    if os.environ.get("SIDEQUEST_VAULT"):
        return os.path.expanduser(os.environ["SIDEQUEST_VAULT"])
    base = os.path.expanduser("~/Library/Mobile Documents/iCloud~md~obsidian/Documents")
    vaults = [os.path.join(base, d) for d in os.listdir(base) if os.path.isdir(os.path.join(base, d, ".obsidian"))] if os.path.isdir(base) else []
    return vaults[0] if len(vaults) == 1 else ""


VAULT = _vault()
OBS_DIR = "000 – Archive/020 – Projects"
KINDS = ("bug", "idea", "question", "cleanup", "plan")
PLUGIN_SCRIPT = os.path.abspath(__file__)
SCULPT = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "sculpt")
EVENTS = os.path.join(SCULPT, "sidequest-events.tsv")  # ts, session, repo, id, event, kind, detail
EXPERIMENTS = os.path.join(SCULPT, "experiments.tsv")  # date, session, experiment, arm, cwd


def session_id():
    return os.environ.get("SIDEQUEST_SESSION") or os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CLAUDE_SESSION_ID", "")


def log_event(root, ident, event, kind, detail=""):
    os.makedirs(SCULPT, exist_ok=True)
    with open(EVENTS, "a") as f:
        f.write("\t".join([datetime.datetime.now().isoformat(timespec="minutes"), session_id(), root, str(ident), event, kind, detail.replace("\t", " ")]) + "\n")


def arm_for(sid):
    """'on' or 'off', stable per session; SIDEQUEST_ARM forces one (side-by-side tests); 'on' when the experiment is off."""
    if os.environ.get("SIDEQUEST_ARM") in ("on", "off"):
        return os.environ["SIDEQUEST_ARM"]
    if os.environ.get("SIDEQUEST_EXPERIMENT", "on") == "off" or not sid:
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


def has_inbox(root):
    return any(os.path.isdir(os.path.join(root, n)) for n in (".sidequest", ".abzweig"))


def migrate_old(d, old):
    """Merge items an abzweig (<0.4) session parked in .abzweig/ into .sidequest/, then remove .abzweig/."""
    src, dst = os.path.join(old, "inbox.jsonl"), os.path.join(d, "inbox.jsonl")
    items = [json.loads(l) for l in open(dst) if l.strip()] if os.path.exists(dst) else []
    texts, n = {i["text"] for i in items}, max([i["id"] for i in items] or [0])
    new = [i for i in ([json.loads(l) for l in open(src) if l.strip()] if os.path.exists(src) else []) if i["text"] not in texts]
    for i in new:
        n += 1
        i["old_abzweig_id"], i["id"] = i["id"], n
    if new:
        with open(dst, "a") as f:
            f.writelines(json.dumps(i, ensure_ascii=False) + "\n" for i in new)
    shutil.rmtree(old)


def inbox_path(root):
    d, old = os.path.join(root, ".sidequest"), os.path.join(root, ".abzweig")
    if os.path.isdir(d) and os.path.isdir(old):
        migrate_old(d, old)  # an old session wrote to .abzweig/ after the move
    if not os.path.isdir(d):
        if os.path.isdir(old):
            os.rename(old, d)  # abzweig <0.4 inbox, ids and harvested.json stay valid
        else:
            os.makedirs(d)
        excl = os.path.join(root, ".git", "info", "exclude")
        if os.path.isdir(os.path.dirname(excl)):
            txt = open(excl).read() if os.path.exists(excl) else ""
            if ".sidequest/" not in txt:
                open(excl, "a").write(("" if txt.endswith("\n") or not txt else "\n") + ".sidequest/\n")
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
    sys.exit(f"sidequest: no entry {ident}")


def project_name(root):
    return re.sub(r"[^a-z0-9]+", "-", os.path.basename(root).lower()).strip("-")


def add_roadmap_line(roadmap_text, line):
    """Append '- [ ] line' under '## Side quests' (created at the end if missing)."""
    entry = f"- [ ] {line}"
    m = re.search(r"(?m)^## Side quests.*$", roadmap_text)
    if not m:
        return roadmap_text.rstrip("\n") + "\n\n## Side quests\n" + entry + "\n"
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
        sys.exit(f"sidequest: kind must be one of {', '.join(KINDS)}")
    if not text:
        sys.exit("sidequest: say what you noticed in one sentence")
    items = load(root)
    n = max([i["id"] for i in items] or [0]) + 1
    items.append({"id": n, "ts": datetime.datetime.now().isoformat(timespec="minutes"), "kind": kind, "where": where,
                  "text": " ".join(text), "status": "open", "session": session_id(), "report": ""})
    save(root, items)
    log_event(root, n, "add", kind, " ".join(text))
    hint = f" Value unclear? sidequest explore {n}" if kind in ("question", "idea") else ""
    print(f"sidequest #{n} parked ({kind}). Back to the task.{hint}")


def cmd_list(args, root):
    items = [i for i in load(root) if "--all" in args or i["status"] in ("open", "exploring")]
    if not items:
        print("sidequest: inbox empty")
    for i in items:
        rep = i.get("report", "")
        ready = " (report ready: " + rep + ")" if rep and os.path.exists(rep) else ""
        print(f"#{i['id']} [{i['kind']}] {i['status']}{ready} {i['where']} - {i['text']}")


def cmd_explore(args, root):
    ident = args[0]
    lane = args[args.index("--lane") + 1] if "--lane" in args else "hermes"
    if not shutil.which("ext-worker"):
        sys.exit("sidequest: ext-worker not on PATH; check it yourself or leave it parked")
    items = load(root)
    i = find(items, ident)
    name = f"sidequest-{i['id']}"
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
        sys.exit("sidequest: ext-worker failed: " + (r.stderr or r.stdout)[-300:])
    i["status"], i["report"] = "exploring", os.path.join(root, ".inception", name + ".report.md")
    save(root, items)
    log_event(root, i["id"], "explore", i["kind"], lane)
    print(f"sidequest #{i['id']}: {lane} is checking it in a herdr pane ({name}); report -> {i['report']}")


def parse_ids(spec):
    """'5' | '1-3,7' -> ['5'] | ['1', '2', '3', '7']"""
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += [str(n) for n in range(int(a), int(b) + 1)] if b else [a.strip()]
    return out


def cmd_triage(args, root):
    """One id or a group ('1-32,40'): a group shares one roadmap line, every id is logged on its own."""
    items = load(root)
    group = [find(items, n) for n in parse_ids(args[0])]
    if "--drop" in args:
        for i in group:
            i["status"] = "dropped"
            log_event(root, i["id"], "drop", i["kind"])
        save(root, items)
        print(f"sidequest {args[0]} dropped")
        return
    line = args[args.index("--keep") + 1]
    i = group[0]
    stamp = datetime.date.today().isoformat()
    ids = "#" + args[0] if len(group) > 1 else ""
    where = ", " + i["where"] if i["where"] and len(group) == 1 else ""
    rm = os.path.join(root, "ROADMAP.md")
    if not os.path.exists(rm) and os.path.exists(os.path.join(root, "NEXT-TASKS.md")):
        rm = os.path.join(root, "NEXT-TASKS.md")
    old = open(rm).read() if os.path.exists(rm) else "# Roadmap\n"
    open(rm, "w").write(add_roadmap_line(old, f"{line} (Side quest {stamp}{', ' + ids if ids else ''}{where})"))
    msg = f"sidequest {args[0]} -> {os.path.basename(rm)}"
    if VAULT and os.path.isdir(VAULT):
        note = os.path.join(VAULT, OBS_DIR, project_name(root), "Side quests.md")
        os.makedirs(os.path.dirname(note), exist_ok=True)
        if not os.path.exists(note):
            p = project_name(root)
            open(note, "w").write(f"---\ntitle: Side quests - {p}\ntags:\n  - personal\n  - personal/{p}\n---\n\n# Side quests\n\nSide-thoughts parked by agents and kept for the roadmap.\n\n")
        verdict = ""
        if len(group) == 1 and i.get("report") and os.path.exists(i["report"]):
            verdict = " - explored: " + " ".join(open(i["report"]).read().split())[:300]
        open(note, "a").write(f"+ {stamp} [{i['kind']}] {line}{' ' + ids if ids else ''}{' (' + i['where'] + ')' if where else ''}{verdict}\n")
        msg += " + Obsidian " + note
    for i in group:
        i["status"] = "done"
        log_event(root, i["id"], "keep", i["kind"], rm + "\x1f" + line)
    save(root, items)
    print(msg + ". Now put it on the todo board (mcp__agent-todos__human_todo, title 'Side quest: ...', priority 3).")


# Only headings that name side-findings; "known limits", "not done", "risks", "unverified" are documentation, not tangents.
HARVEST_HEAD = re.compile(r"(?i)nebenfund|side.?finding|side.?quest|suspicious|follow.?up")
WHERE = re.compile(r"[\w./\[\]()-]+\.(?:tsx?|jsx?|py|md|json|sql|swift|kt|sh|toml|ya?ml)(?::\d+(?:-\d+)?)?")


def harvest_items(text):
    """(kind, where, text) for each point under a report heading that reads like a side-finding."""
    out, take, para = [], False, []
    for line in text.splitlines() + ["# end"]:
        if re.match(r"^#{1,4} ", line):
            if take and para:
                out.append(" ".join(para))
            para, take = [], bool(HARVEST_HEAD.search(line))
            continue
        if not take:
            continue
        m = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)", line)
        if m:
            if para:
                out.append(" ".join(para))
            para = [m.group(1).strip()]
        elif line.strip():
            para.append(line.strip())
        elif para:
            out.append(" ".join(para))
            para = []
    res = []
    for t in out:
        t = re.sub(r"\s+", " ", t.replace("**", "")).strip()
        if len(t) < 15 or re.search(r"(?i)sidequest #?\d+|(nebenfunde|side.?findings): (keine|none)|^none\b|^nothing\b", t):
            continue  # already parked, or an explicit "nothing"
        w = WHERE.search(t)
        kind = "bug" if re.search(r"(?i)\bbug|broken|wrong|crash|\bfails?\b|regress", t) else "question"
        res.append((kind, w.group(0) if w else "", t[:300]))
    return res


def cmd_harvest(args, root, quiet=False, sid=None):
    """Park the side-findings of worker reports (.inception/*.report.md) that were not harvested yet."""
    import glob
    paths = args or sorted(glob.glob(os.path.join(root, ".inception", "*.report.md")))
    paths = [p for p in paths if not re.match(r"sidequest-\d+\.report\.md$", os.path.basename(p))]
    seen_p = os.path.join(os.path.dirname(inbox_path(root)), "harvested.json")
    seen = json.load(open(seen_p)) if os.path.exists(seen_p) else {}
    items, n = load(root), 0
    texts = {i["text"] for i in items}
    for p in paths:
        mt = str(os.path.getmtime(p))
        if seen.get(p) == mt:
            continue
        seen[p] = mt
        for kind, where, text in harvest_items(open(p, errors="replace").read()):
            if text in texts:
                continue
            ident = max([i["id"] for i in items] or [0]) + 1
            items.append({"id": ident, "ts": datetime.datetime.now().isoformat(timespec="minutes"), "kind": kind, "where": where,
                          "text": text, "status": "open", "session": "harvest:" + os.path.basename(p), "harvested_in": sid or session_id(), "report": ""})
            texts.add(text)
            log_event(root, ident, "harvest", kind, os.path.basename(p))
            n += 1
    save(root, items)
    json.dump(seen, open(seen_p, "w"))
    if not quiet:
        print(f"sidequest: harvested {n} side-findings from {len(paths)} report(s)" + (" (sidequest list)" if n else ""))
    return n


RULE = """SIDEQUEST rule (side-findings). Something worth doing that is NOT the current task (a bug, odd code, an open question, cleanup): do not fix it and do not drop it. Park it and continue:
  sidequest add --kind bug|idea|question|cleanup --where FILE:LINE "one sentence"
If what you find contradicts the plan or brief (a wrong file list, a wrong assumption, a clearly better approach), write "Plan change: OLD -> NEW, why" BEFORE you deviate and park it with --kind plan; switch yourself only when it stays in scope and is reversible, otherwise ask.
Before you finish: park every side-finding you have not parked yet, or state "Side findings: none". In a worker report, list your sidequest ids. Unclear value: sidequest explore ID (a free worker checks it). Triage when the user wraps up: sidequest list, then sidequest triage ID --keep "roadmap line" (ROADMAP.md + Obsidian; then the todo board) or --drop."""


def cmd_stats(args, root):
    arm_of = {}
    if os.path.exists(EXPERIMENTS):
        for l in open(EXPERIMENTS):
            f = l.rstrip("\n").split("\t")
            if len(f) >= 4 and f[2] == "sidequest":
                arm_of[f[1]] = f[3]
    if not os.path.exists(EVENTS):
        print("sidequest: no events yet")
        return
    c, origin = {}, {}  # origin: (repo, id) -> arm of the session that parked it (or "harvest")
    for l in open(EVENTS):
        f = l.rstrip("\n").split("\t")
        if len(f) < 6:
            continue
        key = (f[2], f[3])
        if f[4] in ("add", "harvest"):
            origin[key] = "harvest" if f[4] == "harvest" else arm_of.get(f[1], "no-experiment")
        a = origin.get(key, arm_of.get(f[1], "no-experiment"))  # triage counts for the parking arm, not the triaging one
        s = c.setdefault(a, {"add": 0, "plan": 0, "explore": 0, "keep": 0, "drop": 0, "done": 0})
        if f[4] in ("add", "harvest"):
            s["add"] += 1
            s["plan"] += f[5] == "plan"
        elif f[4] in s:
            s[f[4]] += 1
        if f[4] == "keep" and len(f) > 6 and "\x1f" in f[6]:
            path, line = f[6].split("\x1f", 1)
            flat = lambda t: " ".join(t.split())  # prettier may wrap the roadmap line
            if os.path.exists(path) and flat("- [x] " + line) in flat(open(path).read()):
                s["done"] += 1
    sessions = collections.Counter(arm_of.values())
    for a in sessions:  # an arm with sessions but no events still shows (the "off" control parks nothing)
        c.setdefault(a, {"add": 0, "plan": 0, "explore": 0, "keep": 0, "drop": 0, "done": 0})
    print("| Arm | Sessions | Parked | Plan changes | Explored | Kept | Dropped | Kept and done | Keep rate |")
    print("|---|---|---|---|---|---|---|---|---|")
    for a, s in sorted(c.items()):
        tri = s["keep"] + s["drop"]
        rate = f"{100 * s['keep'] / tri:.0f}%" if tri else "-"
        print(f"| {a} | {sessions.get(a, '-')} | {s['add']} | {s['plan']} | {s['explore']} | {s['keep']} | {s['drop']} | {s['done']} | {rate} |")
    print("\nKeep rate = kept / triaged (are the tangents worth anything?). Kept and done = the roadmap line was later ticked [x]. "
          "Token, interrupt and correction differences between arms: usage.py --experiment sidequest (sculpt).")


def _version(path):
    m = re.search(r"/(\d+)\.(\d+)\.(\d+)/", path)
    return tuple(map(int, m.groups())) if m else ()


def hook_start():
    try:
        link = os.path.expanduser("~/.local/bin/sidequest")
        os.makedirs(os.path.dirname(link), exist_ok=True)
        cur = os.path.realpath(link)
        # several plugin versions can run at once (old sessions): only ever move the link forward
        if cur != PLUGIN_SCRIPT and (not os.path.exists(cur) or _version(PLUGIN_SCRIPT) > _version(cur)):
            if os.path.islink(link) or os.path.exists(link):
                os.unlink(link)
            os.symlink(PLUGIN_SCRIPT, link)
    except OSError:
        pass
    data = json.loads(sys.stdin.read() or "{}")
    sid = data.get("session_id") or session_id()
    arm = arm_for(sid)
    if sid and os.environ.get("SIDEQUEST_EXPERIMENT", "on") != "off" and data.get("source", "startup") in ("startup", "clear"):
        os.makedirs(SCULPT, exist_ok=True)
        with open(EXPERIMENTS, "a") as f:
            exp = "sidequest-sbs" if os.environ.get("SIDEQUEST_ARM") else "sidequest"  # forced arms are a separate experiment
            f.write(f"{datetime.date.today().isoformat()}\t{sid}\t{exp}\t{arm}\t{data.get('cwd', '')}\n")
    if arm == "off":
        return
    root = repo_root(data.get("cwd"))
    pending = [i for i in load(root) if i["status"] in ("open", "exploring")] if has_inbox(root) else []
    ctx = RULE + (f"\n{len(pending)} parked Side quests from earlier sessions wait in this repo (sidequest list); offer the user to triage them." if pending else "")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))


def session_edited(transcript):
    """Did this session change files? (edit tools, REPL edit/write calls or a commit in its transcript)"""
    try:
        txt = open(transcript, errors="replace").read()
    except (OSError, TypeError):
        return False
    return bool(re.search(r'"name":\s*"(?:Edit|Write|MultiEdit|NotebookEdit)"|await (?:edit|write)\(|git commit', txt))


def mine(items, sid):
    """Open side quests this session parked or harvested; older ones are SessionStart's job."""
    return [i for i in items if sid and i["status"] in ("open", "exploring") and sid in (i.get("session"), i.get("harvested_in"))]


def hook_stop():
    data = json.loads(sys.stdin.read() or "{}")
    if data.get("stop_hook_active"):
        return
    sid = data.get("session_id", "")
    if arm_for(sid) == "off" or not sh("git", "rev-parse", "--git-dir", cwd=data.get("cwd")):
        return
    root = repo_root(data.get("cwd"))
    import glob
    if glob.glob(os.path.join(root, ".inception", "*.report.md")):
        cmd_harvest([], root, quiet=True, sid=sid)
    flag = os.path.join(SCULPT, "sidequest-asked", sid or "x")
    if os.path.exists(flag):
        return
    items = load(root) if has_inbox(root) else []
    if not session_edited(data.get("transcript_path")):
        return  # a session that changed nothing has nothing to triage; old items are announced at SessionStart
    mine_open = mine(items, sid)
    if len(mine_open) >= 3:
        reason = f"{len(mine_open)} Side quests are parked. If the task is finished, triage them now (sidequest list, then triage --keep/--drop and the todo board). If not, ignore this and continue."
    elif not any(i.get("session") == sid for i in items):
        reason = ("Before you stop (asked once per session): did this work turn up side-findings outside the task, such as a bug, "
                  "odd or stale code, a wrong assumption, an open question? Park each with sidequest add, or reply 'Side findings: none'.")
    else:
        return
    os.makedirs(os.path.dirname(flag), exist_ok=True)
    open(flag, "w").close()
    print(json.dumps({"decision": "block", "reason": reason}))


def _selftest():
    assert add_roadmap_line("# R\n", "x") == "# R\n\n## Side quests\n- [ ] x\n"
    assert add_roadmap_line("# R\n## Side quests\n- [ ] a\n\n## Later\n- b\n", "x") == "# R\n## Side quests\n- [ ] a\n- [ ] x\n\n## Later\n- b\n"
    assert add_roadmap_line("# R\n## Side quests\n- [ ] a\n", "x") == "# R\n## Side quests\n- [ ] a\n- [ ] x\n"
    assert project_name("/a/Instagram_Tech_Bot") == "instagram-tech-bot"
    assert _version("/c/sidequest/0.10.0/s.py") > _version("/c/sidequest/0.9.1/s.py") > _version("/x/s.py")
    rep = "# r\n## Done\n- did x in a.ts\n## Suspicious\n- **Bug**: foo() is wrong at src/a.ts:12, never called\n- sidequest #3 parked\nNebenfunde: keine\n## Verification\n- tsc ok here and more\n"
    assert harvest_items(rep) == [("bug", "src/a.ts:12", "Bug: foo() is wrong at src/a.ts:12, never called")], harvest_items(rep)
    lim = "# r\n## Known limits\n- grep misses $CAT .env here\n## Not done / risks\n- no screenshot taken of the UI\n## Nebenfunde\n- stale cache in src/b.ts:3 is never cleared\n"
    assert [t for _, _, t in harvest_items(lim)] == ["stale cache in src/b.ts:3 is never cleared"], harvest_items(lim)
    its = [{"status": "open", "session": "s1"}, {"status": "open", "session": ""}, {"status": "open", "session": "harvest:a", "harvested_in": "s0"},
           {"status": "open", "session": "harvest:b", "harvested_in": "s1"}, {"status": "kept", "session": "s1"}]
    assert mine(its, "s1") == [its[0], its[3]] and mine(its, "") == []
    import tempfile
    with tempfile.TemporaryDirectory() as t:  # .abzweig/ alone is renamed; a later .abzweig/ is merged by text and removed
        os.makedirs(t + "/.abzweig"); open(t + "/.abzweig/inbox.jsonl", "w").write('{"id": 1, "text": "a", "status": "open"}\n')
        assert has_inbox(t) and [i["text"] for i in load(t)] == ["a"] and not os.path.isdir(t + "/.abzweig")
        os.makedirs(t + "/.abzweig"); open(t + "/.abzweig/inbox.jsonl", "w").write('{"id": 1, "text": "a"}\n{"id": 7, "text": "b", "status": "open"}\n')
        assert [(i["id"], i["text"], i.get("old_abzweig_id")) for i in load(t)] == [(1, "a", None), (2, "b", 7)] and not os.path.isdir(t + "/.abzweig")
    assert parse_ids("5") == ["5"] and parse_ids("1-3,7") == ["1", "2", "3", "7"]
    saved = {k: os.environ.pop(k) for k in ("SIDEQUEST_EXPERIMENT", "SIDEQUEST_ARM") if k in os.environ}  # test the split itself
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
    elif cmd in ("add", "list", "explore", "triage", "stats", "harvest"):
        {"add": cmd_add, "list": cmd_list, "explore": cmd_explore, "triage": cmd_triage, "stats": cmd_stats, "harvest": cmd_harvest}[cmd](argv[1:], repo_root())
    else:
        print(__doc__)
