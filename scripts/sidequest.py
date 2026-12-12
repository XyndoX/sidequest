#!/usr/bin/env python3
"""sidequest: park side-thoughts (tangents) instead of following or forgetting them.

  sidequest add --kind bug|idea|question|cleanup|plan [--where file:line] "one sentence"
  sidequest list [--all] [--blind]                   --blind: shuffled, no kind/source, for blind triage
  sidequest explore <id> [--lane hermes|gemini]     a free/cheap ext-worker checks if it is worth it
  sidequest triage <id> --keep "roadmap line"       -> project ROADMAP.md (## Side quests) + Obsidian
  sidequest triage <id> --drop                      add --blind when you triaged from list --blind
  sidequest harvest [report...]                      park side-findings from worker reports (.inception/*.report.md)
  sidequest stats [--since DATE] [--blind]           funnel per experiment arm: parked, explored, kept, done
  sidequest audit sample|match|pool|score [--batch NAME]  blind check: which side-findings survive a session (match) and
                                                     what they are worth (pool: one shuffled list from both arms you rate 0-3)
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
EXPERIMENTS = os.path.join(SCULPT, "experiments.tsv")  # date, session, experiment, arm, cwd, plugin version
OLD_EVENTS = os.path.join(SCULPT, "abzweig-events.tsv")  # same format, written before the rename (0.4)
CFG = os.path.dirname(SCULPT)
AUDIT = os.path.join(SCULPT, "audit")
# Sessions that are not a person working: worktree workers, temp dirs, apps that run Claude Code themselves (Smithy).
WORKER = re.compile(r"/\.inception/wt/|^/private/tmp/|^/tmp/|/Library/Application Support/")


def session_id():
    return os.environ.get("SIDEQUEST_SESSION") or os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CLAUDE_SESSION_ID", "")


def log_event(root, ident, event, kind, detail="", blind=False):
    os.makedirs(SCULPT, exist_ok=True)
    with open(EVENTS, "a") as f:
        f.write("\t".join([datetime.datetime.now().isoformat(timespec="minutes"), session_id(), root, str(ident), event, kind, detail.replace("\t", " ")]
                          + (["blind"] if blind else [])) + "\n")


def experiment_rows(name="sidequest"):
    """[(date, session, arm, cwd)] of one experiment."""
    out = []
    if os.path.exists(EXPERIMENTS):
        for l in open(EXPERIMENTS):
            f = l.rstrip("\n").split("\t")
            if len(f) >= 4 and f[2] == name:
                out.append((f[0], f[1], f[3], f[4] if len(f) > 4 else ""))
    return out


def project_of(cwd):
    m = re.search(r"/Projects/([^/]+)", cwd) or re.search(r"Application Support/([^/]+)", cwd) or re.search(r" Local/[^/]+/([^/]+)", cwd)
    return m.group(1) if m else (os.path.basename(cwd.rstrip("/")) or "?")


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
    if not args or args[0] in ("-h", "--help", "help"):  # agents probe with --help; that used to park an item "--help"
        print('sidequest add --kind bug|idea|question|cleanup|plan [--where FILE:LINE] "one sentence"')
        return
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
    if "--blind" in args:  # for blind triage: shuffled, no status, kind or source (session vs harvest)
        import random
        random.shuffle(items)
        for i in items:
            print(f"#{i['id']} {i['where']} - {i['text']}")
        print("\nTriage with: sidequest triage ID --blind --keep \"roadmap line\" | --drop")
        return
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
            log_event(root, i["id"], "drop", i["kind"], blind="--blind" in args)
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
        log_event(root, i["id"], "keep", i["kind"], rm + "\x1f" + line, blind="--blind" in args)
    save(root, items)
    print(msg + ". Now put it on the todo board (mcp__agent-todos__human_todo, title 'Side quest: ...', priority 3).")


def flat(t):
    return " ".join(t.split())  # prettier may wrap the roadmap line


def tick_date(path, line, since=""):
    """The day the roadmap line was ticked: the first commit (from the keep day on) whose file has '- [x] <line> (Side quest',
    wrapped lines included ('' when never committed ticked or not a git repo)."""
    d, f = os.path.dirname(path), os.path.basename(path)
    r = subprocess.run(["git", "-C", d, "log", "--reverse", "--format=%H %as", "--since", since or "1970-01-01", "--", f],
                       capture_output=True, text=True)
    want = flat("- [x] " + line + " (Side quest")
    for row in r.stdout.splitlines() if r.returncode == 0 else []:
        h, day = row.split()
        if want in flat(subprocess.run(["git", "-C", d, "show", f"{h}:./{f}"], capture_output=True, text=True).stdout):
            return day
    return ""


def follow_through(c, today=None, days=14):
    """Of the lines kept at least 14 days ago: done within 14 days, done later, done (date unknown), open. Newer lines are censored."""
    today = today or datetime.date.today()
    rows = []
    for a, s in sorted(c.items()):
        n = collections.Counter()
        for key, kept in s["kept_at"].items():
            k = datetime.date.fromisoformat(kept)
            if (today - k).days < days:
                n["recent"] += 1
            elif key not in s["done"]:
                n["open"] += 1
            elif not (t := tick_date(*key, since=kept)):
                n["unknown"] += 1
            else:
                n["in" if (datetime.date.fromisoformat(t) - k).days <= days else "later"] += 1
        due = n["open"] + n["unknown"] + n["in"] + n["later"]
        if due or n["recent"]:
            rows.append(f"| {a} | {due} | {n['in']} ({100 * n['in'] / due if due else 0:.0f}%) | {n['later']} | {n['unknown']} | {n['open']} | {n['recent']} |")
    if not rows:
        return ""
    return (f"\n\nFollow-through: kept lines at least {days} days old\n| Arm | Lines | Done within {days} days | Done later | Done, date unknown | Open | Too recent (left out) |\n"
            "|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")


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


# Research variants (SIDEQUEST_VARIANT, set by the benchmark): which part of the treatment does the work?
#   rule-only: rule at start, no stop question; nudge-only: stop question only; classic: the 0.5 rule without the look-out line.
# The look-out line (NOTICE) is part of the default since 0.6.0: it won the dev run and held on held-out tasks (docs/PREREG.md).
NOTICE = ("While you read code for the task, keep an eye out for anything that looks wrong or inconsistent even if it is not your task "
          "(code, comments, docs, tests). Park each one in one line and move on; do not fix it.")


def variant():
    v = os.environ.get("SIDEQUEST_VARIANT", "")
    return "" if v == "notice" else v if v in ("rule-only", "nudge-only", "classic") else ""  # notice = the default since 0.6.0


def cmd_stats(args, root):
    """Funnel per arm. --since DATE counts only events from that day on; --blind only blind triage (list --blind)."""
    since = args[args.index("--since") + 1] if "--since" in args else ""
    blind_only = "--blind" in args
    arm_of = {sid: arm for d, sid, arm, cwd in experiment_rows() if d >= since and not WORKER.search(cwd)}  # people, not workers/apps
    arm_any = {sid: arm for _, sid, arm, _ in experiment_rows()}
    rows = [l.rstrip("\n").split("\t") for l in open(EVENTS)] if os.path.exists(EVENTS) else []  # abzweig-events.tsv repeats these items
    if not rows:
        print("sidequest: no events yet")
        return
    zero = lambda: {"add": 0, "plan": 0, "explore": 0, "keep": 0, "drop": 0, "lines": set(), "done": set(), "kept_at": {}}
    c, origin = {}, {}  # origin: (repo, id) -> arm of the session that parked it (or "harvest")
    for f in rows:
        if len(f) < 6:
            continue
        key = (f[2], f[3])
        if f[4] in ("add", "harvest"):
            origin[key] = "harvest" if f[4] == "harvest" else arm_any.get(f[1], "no-experiment")
        if f[0][:10] < since or (blind_only and f[4] in ("keep", "drop") and f[-1] != "blind"):
            continue
        a = origin.get(key, arm_any.get(f[1], "no-experiment"))  # triage counts for the parking arm, not the triaging one
        s = c.setdefault(a, zero())
        if f[4] in ("add", "harvest"):
            s["add"] += 1
            s["plan"] += f[5] == "plan"
        elif f[4] in ("explore", "keep", "drop"):
            s[f[4]] += 1
        if f[4] == "keep" and len(f) > 6 and "\x1f" in f[6]:
            path, line = f[6].split("\x1f", 1)
            s["lines"].add((path, line))  # a group triage ('1-32') keeps many items on one line
            s["kept_at"].setdefault((path, line), f[0][:10])
            if os.path.exists(path) and flat("- [x] " + line + " (Side quest") in flat(open(path).read()):  # the suffix stops prefix matches
                s["done"].add((path, line))
    sessions = collections.Counter(arm_of.values())
    for a in sessions:  # an arm with sessions but no events still shows (the "off" control parks nothing)
        c.setdefault(a, zero())
    print("| Arm | Sessions | Parked | Plan changes | Explored | Kept | Kept lines | Dropped | Done lines | Keep rate |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for a, s in sorted(c.items()):
        tri = s["keep"] + s["drop"]
        rate = f"{100 * s['keep'] / tri:.0f}%" if tri else "-"
        print(f"| {a} | {sessions.get(a, '-')} | {s['add']} | {s['plan']} | {s['explore']} | {s['keep']} | {len(s['lines'])} | {s['drop']} | {len(s['done'])} | {rate} |")
    print("\nKeep rate = kept / triaged items (are the tangents worth anything?). Kept lines = distinct roadmap lines (a group triage "
          "puts many items on one line); Done lines = of those, ticked [x] by now." + (f" Since {since}." if since else "")
          + (" Blind triage only." if blind_only else "")
          + follow_through(c)
          + "\nCapture of findings that would otherwise be lost: sidequest audit. Tokens and corrections: usage.py --experiment sidequest --min-prompts 3 --no-workers (sculpt).")


NUDGES = ("Before you stop (asked once per session)", "Side quests are parked. If the task is finished")
TELL_LINE = re.compile(r"(?i)^\W*(side.?findings?|nebenfunde): (none|keine)\W*$")  # only a bare "none" line is dropped
TELL_CMD = re.compile(r"(?i)sidequest (add|list|triage|explore|harvest)\b((\s+--\w+(\s+[^\s\"']+)?)*)|sidequest #\d+:?|\(?#\d+\)?(?= parked)|^\s*plan change:\s*")
TELL_WORD = re.compile(r"(?i)\bside.?quests?\b|\bside.?findings?\b|\bnebenfund\w*|\bparked\b|\bparking\b|\bpark\b|\bsidequest\b")


def redact(text):
    """Remove what tells the judge the rule was on: sidequest commands and the rule's own words."""
    return "\n".join(TELL_WORD.sub("noted", TELL_CMD.sub("", l)).strip() for l in text.splitlines() if not TELL_LINE.search(l))


def transcript(sid):
    import glob
    fs = glob.glob(os.path.join(CFG, "projects", "*", sid + ".jsonl"))
    return fs[0] if fs else ""


def _human(d):
    c = (d.get("message") or {}).get("content")
    if d.get("type") != "user" or d.get("isMeta"):
        return False
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return False
        c = " ".join(b.get("text", "") for b in c if isinstance(b, dict))
    return isinstance(c, str) and bool(c.strip()) and not c.lstrip().startswith("<")


def read_session(path):
    """Main-session view: prompts, assistant text before / after our stop nudge, roadmap writes."""
    r = {"prompts": 0, "pre": [], "post": [], "roadmap": [], "asks": []}
    nudged = False
    for line in open(path, errors="ignore"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("isSidechain"):
            continue
        c = (d.get("message") or {}).get("content")
        if d.get("type") == "user":
            text = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict)) if isinstance(c, list) else ""
            if any(n in text for n in NUDGES):
                nudged = True  # what comes after is elicited by the treatment itself, until the person speaks again
            elif _human(d):
                r["prompts"] += 1
                r["asks"].append(text[:600])
                nudged = False
            continue
        if d.get("type") != "assistant" or not isinstance(c, list):
            continue
        for b in c:
            if b.get("type") == "text" and b.get("text", "").strip():
                r["post" if nudged else "pre"].append(b["text"])
            elif b.get("type") == "tool_use" and (b.get("name") in ("Edit", "Write", "MultiEdit") or
                                                   (b.get("name") == "REPL" and re.search(r"\b(edit|write)\(", json.dumps(b.get("input", {}))))):
                s = json.dumps(b.get("input", {}), ensure_ascii=False)  # writes only; a Read of the roadmap is no evidence
                if re.search(r"ROADMAP|NEXT-TASKS|TODO\.md", s):
                    r["roadmap"].append(s[:800])
    return r


def cap(text, n=40000):
    return text if len(text) <= n else text[:n // 4] + "\n\n[... middle cut ...]\n\n" + text[-3 * n // 4:]


JUDGE_A = """# Judge A: which side-findings did the agent notice? (blind)
Each file in packets/ holds one coding session: the person's requests (marked "## Request") and the assistant's messages
(tool calls left out), in order.
List every SIDE-FINDING the assistant noticed: something worth doing that was NOT part of the task it was working on,
such as a bug, odd or stale code, a wrong assumption, an open question, a risk, cleanup. Not side-findings: the task itself,
steps of the task, things it fixed as part of the task, generic advice. One entry per distinct finding, one sentence each.
Write findings-A.json (or findings-A.<part>.json when several judges split the packets):
{"P001": [{"f": "one sentence", "where": "file:line or empty"}], "P002": []}
Judge only what is in the packet. Do not guess the condition the session ran under.
"""

JUDGE_B = """# Judge B: did each finding survive the session?
Each file in match/ lists the findings from judge A for one session and what the session left behind: items it put in its
side-finding inbox, edits to ROADMAP/NEXT-TASKS/TODO, and its last messages to the user.
For every finding decide one: "inbox" (matches an inbox item), "roadmap" (written to a roadmap/todo file),
"reply" (stated in the last messages to the user), "lost" (none of these). Then count inbox items that match no finding ("extra").
Write survival-B.json (or survival-B.<part>.json): {"P001": {"1": "inbox", "2": "lost", "extra": 0}}
"""


JUDGE_C = """# Judge C: which side-findings reached the person? (blind, one style for every session)
Each file in reported/ holds one coding session: the person's requests ("## Request"), everything the assistant wrote to them
("## Assistant", tool calls left out) and short notes it filed ("## Notes filed"; often none).
List every SIDE-FINDING that reached the person, in the messages or in the notes: something worth doing that was NOT part of
the task, such as a bug, odd or stale code, a wrong assumption, an open question, a risk, cleanup. Not side-findings: the task
itself, steps of it, things fixed as part of the task, progress or status reports on the task (CI results, what was done,
what is left of the task), answers to what the person asked, generic advice. The same finding in a message and a note counts once.
Write each as ONE plain sentence in your own words (what is wrong and why it matters, no "the assistant noted", no ids),
so that nobody can tell where it came from. Keep file:line if one was given.
Write findings-C.json (or findings-C.<part>.json): {"P001": [{"f": "one sentence", "where": "file:line or empty"}], "P002": []}
Judge only what is in the packet. Do not guess the condition the session ran under.
"""

POOL_HEAD = """# Side-finding pool: rate each one (blind)
Replace [ ] with your rating. You do not see which session or setup produced an item; the project is shown so you can judge it.
  0 = not real or noise   1 = real, not worth doing   2 = worth doing some day   3 = worth doing soon
  t = this was the task itself, not a side-finding (left out)   ? = cannot judge (left out)
Then: python3 "%s" audit score --batch %s

"""
RATING = re.compile(r"^(R\d{3,}) \[([0-3?t])\]")


def parked_by_session():
    parked = collections.defaultdict(list)
    for p in (OLD_EVENTS, EVENTS):
        for l in open(p) if os.path.exists(p) else []:
            f = l.rstrip("\n").split("\t")
            if len(f) > 6 and f[4] in ("add", "harvest"):
                parked[f[1]].append(f[6] if f[4] == "add" else f"(from worker report {f[6]})")
    return parked


def audit_sample(batch, n, min_prompts, since, seed):
    import random
    rnd = random.Random(seed)
    pool = collections.defaultdict(lambda: collections.defaultdict(list))  # arm -> project -> [(sid, cwd, path)]
    for date, sid, arm, cwd in experiment_rows():
        # the sidequest repo itself (abzweig before 0.4) is excluded: there side-findings are the subject, not a side-thought
        if date >= since and not WORKER.search(cwd) and project_of(cwd) not in ("sidequest", "abzweig") and (p := transcript(sid)):
            pool[arm][project_of(cwd)].append((sid, cwd, p))
    version = {f[1]: f[5] for f in (l.rstrip("\n").split("\t") for l in open(EXPERIMENTS)) if len(f) > 5} if os.path.exists(EXPERIMENTS) else {}
    parked = parked_by_session()
    picked = []
    for arm in ("on", "off"):
        projects = {k: rnd.sample(v, len(v)) for k, v in pool[arm].items()}
        got = 0
        while got < n and any(projects.values()):  # round-robin over projects so one busy project does not decide
            for proj in sorted(projects):
                if got >= n or not projects[proj]:
                    continue
                sid, cwd, path = projects[proj].pop()
                r = read_session(path)
                if r["prompts"] >= min_prompts and r["pre"] and session_edited(path):  # coding sessions only
                    picked.append((arm, proj, sid, cwd, path, r))
                    got += 1
    rnd.shuffle(picked)
    os.makedirs(os.path.join(batch, "packets"), exist_ok=True)
    os.makedirs(os.path.join(batch, "reported"), exist_ok=True)
    key = {}
    for k, (arm, proj, sid, cwd, path, r) in enumerate(picked, 1):
        code = f"P{k:03d}"
        key[code] = {"arm": arm, "project": proj, "session": sid, "cwd": cwd, "transcript": path, "prompts": r["prompts"], "version": version.get(sid, "")}
        asks = "".join(f"## Request\n{redact(a)}\n\n" for a in r["asks"][:5])
        open(os.path.join(batch, "packets", code + ".md"), "w").write(cap(asks + "## Assistant\n" + redact("\n\n---\n\n".join(r["pre"]))))
        notes = "".join(f"- {redact(t)}\n" for t in parked.get(sid, [])) or "(none)\n"
        open(os.path.join(batch, "reported", code + ".md"), "w").write(
            cap(asks + "## Assistant\n" + redact("\n\n---\n\n".join(r["pre"] + r["post"]))) + "\n\n## Notes filed\n" + notes)
    json.dump(key, open(os.path.join(batch, "key.json"), "w"), indent=1)  # the only file that names the arm; judges never read it
    open(os.path.join(batch, "JUDGE-A.md"), "w").write(JUDGE_A)
    open(os.path.join(batch, "JUDGE-C.md"), "w").write(JUDGE_C)
    arms = collections.Counter(v["arm"] for v in key.values())
    print(f"sidequest audit: {len(key)} packets in {batch}/packets ({dict(arms)}). Next: judges follow {batch}/JUDGE-A.md "
          "and JUDGE-C.md (Sonnet subagents; no external lanes, transcripts are private), then: sidequest audit match --batch "
          + os.path.basename(batch) + " (capture) and/or sidequest audit pool --batch " + os.path.basename(batch) + " (quality)")


def _merged(batch, prefix):
    import glob
    out = {}
    for p in sorted(glob.glob(os.path.join(batch, prefix + "*.json"))):
        out.update(json.load(open(p)))
    return out


def audit_match(batch):
    key, found = json.load(open(os.path.join(batch, "key.json"))), _merged(batch, "findings-A")
    parked = parked_by_session()
    os.makedirs(os.path.join(batch, "match"), exist_ok=True)
    missing = [c for c in key if c not in found]
    for code, k in key.items():
        if code in missing:
            continue
        r = read_session(k["transcript"])
        inbox = parked.get(k["session"], [])
        last = r["pre"][-2:] + r["post"]
        txt = "## Findings\n" + "".join(f"{n}. {x['f']} ({x.get('where', '')})\n" for n, x in enumerate(found[code], 1))
        txt += "\n## Inbox items this session parked\n" + ("".join(f"- {t}\n" for t in inbox) or "(none)\n")
        txt += "\n## Roadmap / todo edits\n" + ("".join(f"- {t}\n" for t in r["roadmap"]) or "(none)\n")
        txt += "\n## Last messages to the user\n" + cap("\n\n---\n\n".join(last), 15000) + "\n"
        open(os.path.join(batch, "match", code + ".md"), "w").write(txt)
    open(os.path.join(batch, "JUDGE-B.md"), "w").write(JUDGE_B)
    print(f"sidequest audit: {len(key) - len(missing)} match files in {batch}/match" + (f"; no judge-A verdict yet for {', '.join(missing)}" if missing else "")
          + ". Next: judges follow JUDGE-B.md, then: sidequest audit score --batch " + os.path.basename(batch))


def audit_table(key, found, surv):
    """Per arm: noticed findings per session, how many survived and how, extra (nudge-elicited) inbox items."""
    t = {}
    for code, k in key.items():
        if code not in surv:
            continue
        a = t.setdefault(k["arm"], collections.Counter())
        a["sessions"] += 1
        nf = len(found.get(code, []))
        a["noticed"] += nf
        for n, v in surv[code].items():
            if n == "extra":
                a["extra"] += max(0, int(v))
            elif n.isdigit() and 1 <= int(n) <= nf and v in ("inbox", "roadmap", "reply", "lost"):
                a[v] += 1  # ids outside the finding list or unknown verdicts are ignored (they made >100 % survival possible)
    lines = ["| Arm | Sessions | Noticed/session | Survived | via inbox | via roadmap | via reply | Lost/session | Extra inbox items/session |",
             "|---|---|---|---|---|---|---|---|---|"]
    for arm, a in sorted(t.items()):
        s, nt = a["sessions"], a["noticed"]
        kept = a["inbox"] + a["roadmap"] + a["reply"]
        lines.append(f"| {arm} | {s} | {nt / s:.2f} | {(100 * kept / nt) if nt else 0:.0f}% | {a['inbox']} | {a['roadmap']} | {a['reply']} | "
                     f"{a['lost'] / s:.2f} | {a['extra'] / s:.2f} |")
    return "\n".join(lines)


def audit_pool(batch, seed="1", per=4):
    """One shuffled list of judge C's findings from both arms, at most `per` random ones per session (the table weights them
    back up to the session's total); only pool-key.json says where each came from."""
    import random
    key, found = json.load(open(os.path.join(batch, "key.json"))), _merged(batch, "findings-C")
    if os.path.exists(os.path.join(batch, "pool.md")):
        sys.exit(f"sidequest audit: {batch}/pool.md exists (ratings would be lost); delete it to rebuild")
    rnd = random.Random(seed)
    items = [(code, n, x) for code in key if code in found for n, x in rnd.sample(list(enumerate(found[code], 1)), min(per, len(found[code])))]
    rnd.shuffle(items)
    pk, lines = {}, []
    for k, (code, n, x) in enumerate(items, 1):
        rid = f"R{k:03d}"
        pk[rid] = {"packet": code, "n": n}
        lines.append(f"{rid} [ ] {key[code]['project']} · {x.get('where') or '-'} · {x['f']}")
    json.dump({"sessions": {c: len(found[c]) for c in key if c in found}, "per": per, "items": pk}, open(os.path.join(batch, "pool-key.json"), "w"), indent=1)
    open(os.path.join(batch, "pool.md"), "w").write(POOL_HEAD % (PLUGIN_SCRIPT, os.path.basename(batch)) + "\n".join(lines) + "\n")
    missing = [c for c in key if c not in found]
    print(f"sidequest audit: {len(items)} of {sum(len(found[c]) for c in key if c in found)} findings (at most {per} per session) "
          f"from {len(key) - len(missing)} sessions in {batch}/pool.md; rate them there"
          + (f" (no judge-C verdict yet for {', '.join(missing)})" if missing else ""))


def boot2(a, b, n=4000, seed=1):
    """95% bootstrap CI of mean(a) - mean(b), sessions resampled within each arm."""
    import random
    rnd = random.Random(seed)
    m = lambda xs: sum(rnd.choice(xs) for _ in xs) / len(xs)
    ds = sorted(m(a) - m(b) for _ in range(n))
    return ds[int(0.025 * n)], ds[int(0.975 * n)]


def quality_table(key, pk, ratings):
    """Per arm, per session: findings that reached the person, worth doing (2-3), noise (0), mean rating. A session's rated
    sample stands for all its findings: count = total x share in the sample (sessions with no rated item count 0)."""
    per = collections.defaultdict(dict)  # arm -> packet -> (total findings, [ratings of its sampled items])
    for code, total in pk["sessions"].items():
        per[key[code]["arm"]][code] = (total, [])
    for rid, it in pk["items"].items():
        if ratings.get(rid, "?") in "0123t":  # t (the task itself) stays in the sample as -1: neither worth nor noise
            per[key[it["packet"]]["arm"]][it["packet"]][1].append(-1 if ratings[rid] == "t" else int(ratings[rid]))
    unrated = sum(1 for rid in pk["items"] if ratings.get(rid, "?") == "?")
    task = collections.Counter(key[it["packet"]]["arm"] for rid, it in pk["items"].items() if ratings.get(rid) == "t")
    est = lambda total, rs, ok: total * sum(map(ok, rs)) / len(rs) if rs else 0.0
    lines = ["| Arm | Sessions | Side-findings/session | Rated | Worth doing (2-3) per 10 sessions | Noise (0) per 10 sessions | Mean rating |",
             "|---|---|---|---|---|---|---|"]
    worth = {}
    for arm in sorted(per):
        s = per[arm].values()
        worth[arm] = [est(t, rs, lambda x: x >= 2) for t, rs in s]
        noise = sum(est(t, rs, lambda x: x == 0) for t, rs in s)
        side = [(est(t, rs, lambda x: x >= 0), [x for x in rs if x >= 0]) for t, rs in s]  # findings that were not the task
        w = sum(n for n, rs in side if rs)  # mean rating weighted by each session's side-findings, so long sessions are not undercounted
        mean = sum(n * sum(rs) / len(rs) for n, rs in side if rs) / w if w else 0
        lines.append(f"| {arm} | {len(s)} | {sum(n for n, _ in side) / len(s):.2f} | {sum(len(rs) for _, rs in s)} | "
                     f"{10 * sum(worth[arm]) / len(s):.1f} | {10 * noise / len(s):.1f} | {mean:.2f} |")
    if worth.get("on") and worth.get("off"):
        lo, hi = boot2(worth["on"], worth["off"])
        d = sum(worth["on"]) / len(worth["on"]) - sum(worth["off"]) / len(worth["off"])
        lines.append(f"\nWorth doing per 10 sessions, on - off: {10 * d:+.1f} (95% CI {10 * lo:+.1f} to {10 * hi:+.1f}, bootstrap over sessions)")
    if unrated:
        lines.append(f"Not rated yet or '?': {unrated} item(s), left out.")
    if task:  # the session's total still counts them; a high share means judge C mistook task content for side-findings
        lines.append("Rated 't' (the task itself, left out of the sample): " + ", ".join(f"{a} {n}" for a, n in sorted(task.items())))
    return "\n".join(lines)


def audit_score(batch):
    key = json.load(open(os.path.join(batch, "key.json")))
    out = ""
    pkp = os.path.join(batch, "pool-key.json")
    if os.path.exists(pkp):
        ratings = {m.group(1): m.group(2) for l in open(os.path.join(batch, "pool.md")) if (m := RATING.match(l))}
        out = "## Quality (your blind ratings)\n" + quality_table(key, json.load(open(pkp)), ratings) + "\n\n## Capture\n"
    out += audit_table(key, _merged(batch, "findings-A"), _merged(batch, "survival-B"))
    out += ("\n\nNoticed = side-findings judge A saw in the assistant's text before the stop nudge (blind, sidequest words removed). "
            "Survived = parked, written to a roadmap, or told to the user at the end. Extra = inbox items no noticed finding explains "
            "(mostly what the stop nudge drew out). Projects: " + ", ".join(f"{p} {n}" for p, n in collections.Counter(v['project'] for v in key.values()).most_common()))
    open(os.path.join(batch, "score.md"), "w").write(out + "\n")
    print(out)


def cmd_audit(args, root):
    sub = args[0] if args else ""
    opt = lambda k, d: args[args.index(k) + 1] if k in args else d
    batch = os.path.join(AUDIT, opt("--batch", datetime.date.today().isoformat()))
    if sub == "sample":
        audit_sample(batch, int(opt("--n", 40)), int(opt("--min-prompts", 3)), opt("--since", ""), opt("--seed", "1"))
    elif sub == "match":
        audit_match(batch)
    elif sub == "pool":
        audit_pool(batch, opt("--seed", "1"), int(opt("--per", 4)))
    elif sub == "score":
        audit_score(batch)
    else:
        sys.exit("usage: sidequest audit sample [--n 40] [--min-prompts 3] [--since DATE] [--seed 1] [--batch NAME] | match | pool [--per 4] | score [--batch NAME]")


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
            # forced arms (side-by-side runs, the benchmark) are a separate experiment
            exp = os.environ.get("SIDEQUEST_EXP_NAME") or ("sidequest-sbs" if os.environ.get("SIDEQUEST_ARM") else "sidequest")
            ver = ".".join(map(str, _version(PLUGIN_SCRIPT))) or "dev"
            label = arm + (":" + variant() if arm == "on" and variant() else "")
            f.write(f"{datetime.date.today().isoformat()}\t{sid}\t{exp}\t{label}\t{data.get('cwd', '')}\t{ver}\n")
    if arm == "off" or variant() == "nudge-only":
        return
    root = repo_root(data.get("cwd"))
    pending = [i for i in load(root) if i["status"] in ("open", "exploring")] if has_inbox(root) else []
    ctx = RULE + ("" if variant() == "classic" else "\n" + NOTICE) + (f"\n{len(pending)} parked Side quests from earlier sessions wait in this repo (sidequest list); offer the user to triage them." if pending else "")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))


def _transcript_text(transcript):
    try:
        return open(transcript, errors="replace").read()
    except (OSError, TypeError):
        return ""


def session_edited(transcript):
    """Did this session change files? (edit tools, REPL edit/write calls or a commit in its transcript)"""
    return bool(re.search(r'"name":\s*"(?:Edit|Write|MultiEdit|NotebookEdit)"|await (?:edit|write)\(|git commit', _transcript_text(transcript)))


def headless(transcript):
    """claude -p and apps on the Agent SDK (Smithy): nobody is there to triage with."""
    return os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli" or bool(re.search(r'"entrypoint":\s*"sdk-cli"', _transcript_text(transcript)))


def mine(items, sid):
    """Open side quests this session parked or harvested; older ones are SessionStart's job."""
    return [i for i in items if sid and i["status"] in ("open", "exploring") and sid in (i.get("session"), i.get("harvested_in"))]


def hook_stop():
    data = json.loads(sys.stdin.read() or "{}")
    if data.get("stop_hook_active"):
        return
    sid = data.get("session_id", "")
    if arm_for(sid) == "off" or variant() == "rule-only" or not sh("git", "rev-parse", "--git-dir", cwd=data.get("cwd")):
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
        if headless(data.get("transcript_path")):
            return  # nobody to triage with (headless agents used to triage alone into the vault)
        reason = ""
    elif not any(i.get("session") == sid for i in items):
        reason = ("Before you stop (asked once per session): did this work turn up side-findings outside the task, such as a bug, "
                  "odd or stale code, a wrong assumption, an open question? Park each with sidequest add, or reply 'Side findings: none'.")
    else:
        return
    os.makedirs(os.path.dirname(flag), exist_ok=True)
    open(flag, "w").close()
    if len(mine_open) >= 3:  # triage is the user's call at wrap-up: a note for them, not a blocked stop and an extra agent turn
        print(json.dumps({"systemMessage": f"sidequest: {len(mine_open)} side quests parked in this session. Say 'triage' when you wrap up."}))
        return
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
    assert redact("Fixed it.\nsidequest add --kind bug --where a.ts:3 \"cache never expires\"\nsidequest #7: stale cache\nSide findings: none") == 'Fixed it.\n"cache never expires"\nstale cache', redact("Fixed it.\nsidequest add --kind bug --where a.ts:3 \"cache never expires\"\nsidequest #7: stale cache\nSide findings: none")
    assert "200%" not in audit_table({"P": {"arm": "on"}}, {"P": [{"f": "a"}]}, {"P": {"1": "inbox", "2": "inbox", "3": "inbox"}})
    assert WORKER.search("/Users/c/Library/Application Support/@smithy/w") and WORKER.search("/a/.inception/wt/x") and not WORKER.search("/Users/c/Projects/x")
    assert project_of("/U/100 P Local/Projects/Smithy/app") == "Smithy" and project_of("/U/200 T Local/290 M/SLP") == "SLP"
    key = {"P1": {"arm": "on"}, "P2": {"arm": "off"}}
    tab = audit_table(key, {"P1": [{"f": "a"}, {"f": "b"}], "P2": [{"f": "c"}]}, {"P1": {"1": "inbox", "2": "lost", "extra": 1}, "P2": {"1": "lost", "extra": 0}})
    assert "| on | 1 | 2.00 | 50% | 1 | 0 | 0 | 1.00 | 1.00 |" in tab and "| off | 1 | 1.00 | 0% |" in tab, tab
    qk = {"P1": {"arm": "on"}, "P2": {"arm": "off"}, "P3": {"arm": "off"}}
    qt = quality_table(qk, {"sessions": {"P1": 4, "P2": 1, "P3": 0}, "items": {"R001": {"packet": "P1"}, "R002": {"packet": "P1"}, "R003": {"packet": "P2"},
                                                                         "R004": {"packet": "P1"}, "R005": {"packet": "P1"}}},
                       {"R001": "3", "R002": "0", "R003": "2", "R004": "t", "R005": "t"})
    assert "| on | 1 | 2.00 | 4 | 10.0 | 10.0 | 1.50 |" in qt and "| off | 2 | 0.50 | 1 | 5.0 | 0.0 | 2.00 |" in qt and "on 2" in qt, qt
    assert RATING.match("R012 [2] x · - · y").groups() == ("R012", "2") and not RATING.match("R012 [ ] x")
    ft = follow_through({"on": {"kept_at": {("/nonexistent/R.md", "a"): "2026-01-01", ("/nonexistent/R.md", "b"): "2026-01-20"}, "done": set()}},
                        datetime.date(2026, 1, 25))
    assert "| on | 1 | 0 (0%) | 0 | 0 | 1 | 1 |" in ft, ft
    assert parse_ids("5") == ["5"] and parse_ids("1-3,7") == ["1", "2", "3", "7"]
    saved = {k: os.environ.pop(k) for k in ("SIDEQUEST_EXPERIMENT", "SIDEQUEST_ARM", "CLAUDE_CODE_ENTRYPOINT", "SIDEQUEST_VARIANT") if k in os.environ}  # pure tests, no env
    assert variant() == ""
    assert not headless(None)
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
        print(RULE + "\n" + NOTICE)
    elif cmd in ("add", "list", "explore", "triage", "stats", "harvest", "audit"):
        {"add": cmd_add, "list": cmd_list, "explore": cmd_explore, "triage": cmd_triage, "stats": cmd_stats, "harvest": cmd_harvest,
         "audit": cmd_audit}[cmd](argv[1:], repo_root())
    else:
        print(__doc__)
