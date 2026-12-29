#!/usr/bin/env python3
"""roadmap-publish: a gantt drawn from a plan file and its pull requests, kept current on GitHub.

Nobody types dates. Phases and slices come from the plan on the default branch; start and end
times come from the pull requests whose titles name a slice. Subcommands:

  show                  print the gantt for the repo in the current directory (used by /sync)
  publish [--all]       refresh the repo's `roadmap` branch and its GitHub Project, if changed
  install | uninstall   add/remove a macOS LaunchAgent that runs `publish --all` every 5 minutes

A repo opts in with a "plan" key in its .claude/roadmap.json (see roadmap-init.sh):

  {"plan": "docs/plans/x.md", "skip": ["A"], ...}     skip = phases PRs cannot measure

Plan format:   ## <any number>. Phase 4: name (note)        or  ## Phases 6 to 8: a, b, c
               - 4.2 (T2). What the slice is.               or  - B3 (T1). ...
A PR belongs to a slice when its title says "slice 4.2" (numbers) or "B3" (letter + number).

`publish --all` covers every ~/*/.claude/roadmap.json with a "plan". The images live on their own
branch, so main gets no bot commits and no deploys; the README embeds them (docs: sync.md).
"""
import fcntl
import hashlib
import json
import os
import plistlib
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

BRANCH = "roadmap"
LABEL = "com.vstack.roadmap-publish"
AGENT = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
LOG = Path.home() / ".claude" / "vstack-roadmap.log"
LOCK = Path.home() / ".claude" / "vstack-roadmap.lock"
EVERY = 300
HOUR, DAY = 3600, 86400
STEPS = [HOUR, 2 * HOUR, 3 * HOUR, 6 * HOUR, 12 * HOUR, DAY, 2 * DAY, 7 * DAY, 14 * DAY, 28 * DAY,
         56 * DAY, 91 * DAY, 182 * DAY, 364 * DAY]
THEMES = {
    "light": dict(bg="#ffffff", ink="#191919", dim="#666666", grid="#e7e7e7", axis="#c2c2c2",
                  done="#257de0", open="#84b9f3"),
    "dark": dict(bg="#191919", ink="#efefef", dim="#9c9c9c", grid="#303030", axis="#474747",
                 done="#338ced", open="#1757ac"),
}


class Fail(Exception):
    pass


def gh(*args, body=None):
    cmd = ["gh", *args] + (["--input", "-"] if body is not None else [])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60,
                           input=json.dumps(body) if body is not None else None)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Fail(str(e))
    if r.returncode:
        raise Fail("gh %s: %s" % (" ".join(args[:3]), (r.stderr or r.stdout).strip()[:300]))
    return r.stdout


def ghj(*args, **kw):
    return json.loads(gh(*args, **kw))


# --- model -------------------------------------------------------------------------------------

def parse_plan(text, skip=()):
    """Phases in plan order: {key, name, slices: [{id, name}]}."""
    phases, by_key, inside = [], {}, False
    for line in text.splitlines():
        h = re.match(r"##\s+(?:\d+\.\s+)?(.*)", line)
        if h:
            one = re.match(r"Phase (\w+): (.+)", h.group(1))
            many = re.match(r"Phases (\d+) to (\d+): (.+)", h.group(1))
            inside = bool(one or many)
            if one:
                found = [(one.group(1), one.group(2))]
            elif many:
                names = many.group(3).split(", ")
                keys = range(int(many.group(1)), int(many.group(2)) + 1)
                found = [(str(k), names[i] if i < len(names) else "Phase %d" % k)
                         for i, k in enumerate(keys)]
            else:
                found = []
            for key, name in found:
                name = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
                by_key[key] = {"key": key, "name": name[:1].upper() + name[1:], "slices": []}
                phases.append(by_key[key])
            continue
        s = re.match(r"- ([A-Z]\d+[a-z]?|\d+\.\d+[a-z]?)(?: \([^)]*\))?\. (.+)", line)
        if inside and s:
            key = re.match(r"[A-Z]|\d+", s.group(1)).group(0)
            if key in by_key:
                name = re.split(r"[.:;](?:\s|$)", s.group(2))[0]
                name = name if len(name) <= 90 else name[:89] + "…"
                by_key[key]["slices"].append({"id": s.group(1), "name": name})
    phases = [p for p in phases if p["slices"] and p["key"] not in skip]
    if not phases:
        raise Fail("no phases found in the plan")
    title = re.search(r"^# (?:Implementation plan: )?(.+)", text, re.M)
    title = title.group(1).strip() if title else "Roadmap"
    return title[:1].upper() + title[1:], phases


def names_slice(title, sid):
    if sid[0].isdigit() and not re.search(r"\bslices?\b", title, re.I):
        return False  # a bare "4.2" may be a version number
    return re.search(r"(?<![\w.-])" + re.escape(sid) + r"(?![\w-]|\.\d)", title) is not None


def when(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() if s else None


def attach(phases, prs, since=0):
    """Give every slice its PRs and a state, and every phase its totals."""
    for p in phases:
        for s in p["slices"]:
            s["prs"] = sorted(({"n": r["number"], "url": r["url"], "start": when(r["createdAt"]),
                                "end": when(r["mergedAt"])}
                               for r in prs if r["state"] != "CLOSED"
                               and when(r["createdAt"]) >= since and names_slice(r["title"], s["id"])),
                              key=lambda r: r["start"])
            s["state"] = ("todo" if not s["prs"] else
                          "done" if all(r["end"] for r in s["prs"]) else "open")
        runs = [r for s in p["slices"] for r in s["prs"]]
        states = [s["state"] for s in p["slices"]]
        p["done"], p["total"] = states.count("done"), len(states)
        p["open"] = [s["id"] for s in p["slices"] if s["state"] == "open"]
        p["start"] = min((r["start"] for r in runs), default=None)
        p["end"] = None if p["open"] else max((r["end"] for r in runs), default=None)
        p["status"] = ("Done" if p["done"] == p["total"] else "In Progress" if runs else "Todo")
    return phases


def load(cfg, repo):
    plan = gh("api", "-H", "Accept: application/vnd.github.raw+json",
              "repos/%s/contents/%s" % (repo, cfg["plan"]))
    title, phases = parse_plan(plan, cfg.get("skip", []))
    # PRs older than the plan cannot be its slices, whatever their titles say.
    dates = gh("api", "--paginate", "repos/%s/commits?per_page=100&path=%s" % (repo, cfg["plan"]),
               "-q", ".[].commit.committer.date").split()
    since = when(dates[-1]) if dates else 0
    main_branch = gh("api", "repos/" + repo, "-q", ".default_branch").strip()
    prs = ghj("pr", "list", "-R", repo, "--state", "all", "--limit", "5000", "--json",
              "number,title,state,createdAt,mergedAt,url,baseRefName")
    # Merged into some other branch is not merged yet.
    prs = [r for r in prs if r["state"] != "MERGED" or r["baseRefName"] == main_branch]
    return {"title": title, "phases": attach(phases, prs, since)}


def note(p):
    return "in review: " + ", ".join(p["open"]) if p["open"] else \
        {"Done": "done", "Todo": "not started"}.get(p["status"], "part done")


def window(phases, now):
    start = min((p["start"] for p in phases if p["start"]), default=now - HOUR)
    return start, max(now, start + HOUR)


def ticks(a, b, most=8):
    step = next((s for s in STEPS if (b - a) / s <= most), STEPS[-1])
    t = datetime.fromtimestamp(a).replace(hour=0, minute=0, second=0, microsecond=0)
    out = []
    while t.timestamp() <= b:
        if t.timestamp() >= a:
            out.append((t.timestamp(), t.strftime("%H:%M") if t.hour else "%d %s" % (t.day, t.strftime("%b"))))
        t += timedelta(seconds=step)
    return out


def clock(t):
    d = datetime.fromtimestamp(t).astimezone()
    return "%d %s" % (d.day, d.strftime("%b %Y, %H:%M %Z"))


def summary(phases):
    return "%d of %d slices merged, %d in review" % (
        sum(p["done"] for p in phases), sum(p["total"] for p in phases),
        sum(len(p["open"]) for p in phases))


# --- drawing -----------------------------------------------------------------------------------

def svg(model, now, theme):
    c, phases = THEMES[theme], model["phases"]
    a, b = window(phases, now)
    x0, w, top, row = 330, 440, 96, 32
    bottom = top + row * len(phases)
    height = bottom + 48

    def x(t):
        return x0 + (t - a) / (b - a) * w

    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="%d" viewBox="0 0 960 %d" '
           'role="img" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">'
           % (height, height)]

    def text(px, py, s, fill="ink", size=13, anchor="start", weight=400):
        out.append('<text x="%.1f" y="%.1f" fill="%s" font-size="%d" text-anchor="%s" font-weight="%d">%s</text>'
                   % (px, py, c[fill], size, anchor, weight, escape(s)))

    def bar(t1, t2, fill, tip):
        width = max(x(t2) - x(t1), 3)
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="14" rx="%.1f" fill="%s"><title>%s</title></rect>'
                   % (min(x(t1), x0 + w - width), y + 9, width, min(4, width / 2), c[fill], escape(tip)))

    out.append("<title>%s</title>" % escape(model["title"] + ": " + summary(phases)))
    out.append('<rect width="960" height="%d" rx="8" fill="%s"/>' % (height, c["bg"]))
    text(20, 32, model["title"], size=16, weight=600)
    text(20, 54, "%s. Updated %s." % (summary(phases), clock(now)), "dim")
    for t, label in ticks(a, b):
        out.append('<path d="M%.1f %dV%d" stroke="%s"/>' % (x(t), top, bottom, c["grid"]))
        text(x(t), top - 8, label, "dim", 11, "middle")
    for i, p in enumerate(phases):
        y = top + row * i
        name = p["name"] if len(p["name"]) <= 38 else p["name"][:37] + "…"
        text(20, y + 21, p["key"], "dim")
        text(44, y + 21, name)
        out.append('<path d="M%d %.1fH%d" stroke="%s"/>' % (x0, y + 16, x0 + w, c["grid"]))
        if p["start"]:
            out.append('<path d="M%.1f %.1fH%.1f" stroke="%s" stroke-width="2"/>'
                       % (x(p["start"]), y + 16, x(p["end"] or now), c["axis"]))
        runs = [(s, r) for s in p["slices"] for r in s["prs"]]
        for s, r in sorted(runs, key=lambda sr: sr[1]["end"] is None):
            bar(r["start"], r["end"] or now, "done" if r["end"] else "open",
                "%s (#%d) %s" % (s["id"], r["n"], s["name"]))
        text(790, y + 21, "%d/%d" % (p["done"], p["total"]))
        tail = note(p)
        text(828, y + 21, tail if len(tail) <= 20 else tail[:19] + "…", "dim", 12)
    out.append('<path d="M%d %dV%d" stroke="%s" stroke-dasharray="3 3"/>' % (x0 + w, top, bottom, c["dim"]))
    text(x0 + w, bottom + 14, "now", "dim", 11, "middle")
    for px, fill, label in ((20, "done", "pull request, opened to merged"), (240, "open", "pull request in review")):
        out.append('<rect x="%d" y="%d" width="14" height="10" rx="3" fill="%s"/>' % (px, bottom + 22, c[fill]))
        text(px + 20, bottom + 31, label, "dim", 12)
    return "\n".join(out + ["</svg>\n"])


def show(model, now, width=48):
    phases = model["phases"]
    a, b = window(phases, now)

    def col(t):
        return min(width - 1, max(0, int((t - a) / (b - a) * width)))

    head = [" "] * (width + 8)
    free = 0
    for t, label in ticks(a, b, 6):
        if col(t) >= free:
            head[col(t):col(t) + len(label)] = label
            free = col(t) + len(label) + 1
    lines = ["%s: %s (%s)" % (model["title"], summary(phases), clock(now)), "",
             " " * 34 + "".join(head).rstrip()]
    for p in phases:
        track = ["·"] * width
        runs = [r for s in p["slices"] for r in s["prs"]]
        for r in sorted(runs, key=lambda r: r["end"] is None):
            for i in range(col(r["start"]), col(r["end"] or now) + 1):
                track[i] = "█" if r["end"] else "▒"
        lines.append("%-2s %-30s %s %5s  %s" % (p["key"], p["name"][:30], "".join(track),
                                                "%d/%d" % (p["done"], p["total"]), note(p)))
    return "\n".join(lines + ["", "█ pull request, opened to merged   ▒ in review   right edge = now"])


def page(model, now, repo, plan):
    md = lambda s: s.replace("|", "\\|").replace("<", "&lt;")
    word = {"done": "Merged", "open": "In review", "todo": "Not started"}
    out = ["# " + md(model["title"]), "",
           '<picture><source media="(prefers-color-scheme: dark)" srcset="gantt-dark.svg">'
           '<img alt="Gantt chart" src="gantt-light.svg"></picture>', "",
           "Drawn from [the plan](https://github.com/%s/blob/HEAD/%s) and the pull requests that name its "
           "slices. This branch is generated: edits here are overwritten." % (repo, plan)]
    for p in model["phases"]:
        out += ["", "## %s. %s (%d/%d)" % (p["key"], md(p["name"]), p["done"], p["total"]), "",
                "| Slice | What | State | Pull requests |", "|---|---|---|---|"]
        out += ["| %s | %s | %s | %s |" % (s["id"], md(s["name"]), word[s["state"]], ", ".join(
            "[#%d](%s)" % (r["n"], r["url"]) for r in s["prs"])) for s in p["slices"]]
    return "\n".join(out) + "\n"


# --- publishing --------------------------------------------------------------------------------

def sync_project(cfg, repo, phases, now):
    """One draft item per phase. Target is the last merge, or today while a PR is open: never a guess."""
    num, owner = str(cfg["project_number"]), cfg["owner"]
    fields = {f["name"]: f for f in ghj("project", "field-list", num, "--owner", owner,
                                        "--limit", "100", "--format", "json")["fields"]}
    items = ghj("project", "item-list", num, "--owner", owner, "--limit", "1000", "--format", "json")["items"]
    options = {o["name"]: o["id"] for o in fields["Status"].get("options", [])}
    day = lambda t: datetime.fromtimestamp(t).strftime("%Y-%m-%d") if t else None
    for p in phases:
        mark = "<!-- roadmap:%s:%s -->" % (repo, p["key"])
        title = "%s. %s" % (p["key"], p["name"])
        body = "\n".join(["%d of %d slices merged. Target is the last merge, or today while a pull request "
                          "is open; it is not a forecast." % (p["done"], p["total"]), ""]
                         + ["- [%s] %s %s" % ("x" if s["state"] == "done" else " ", s["id"], s["name"])
                            for s in p["slices"]] + ["", mark])
        item = next((i for i in items if mark in ((i.get("content") or {}).get("body") or "")), None)
        if item is None:
            made = ghj("project", "item-create", num, "--owner", owner, "--title", title,
                       "--body", body, "--format", "json")
            item = {"id": made["id"]}
        elif item["content"]["body"].strip() != body or item["content"].get("title") != title:
            gh("project", "item-edit", "--id", item["content"]["id"], "--title", title, "--body", body)
        want = {"start": day(p["start"]), "status": p["status"],
                "target": day(p["end"] or (now if p["open"] else None))}
        for key, value in want.items():
            if (item.get(key) or None) == value:
                continue
            f = fields[key.capitalize()]
            edit = ["project", "item-edit", "--id", item["id"], "--project-id", cfg["project_id"],
                    "--field-id", f["id"]]
            if value is None:
                gh(*edit, "--clear")
            elif key == "status":
                if value in options:
                    gh(*edit, "--single-select-option-id", options[value])
            else:
                gh(*edit, "--date", value)


def push_files(repo, files, head):
    tree = ghj("api", "repos/%s/git/trees" % repo, body={"tree": [
        {"path": k, "mode": "100644", "type": "blob", "content": v} for k, v in files.items()]})
    commit = ghj("api", "repos/%s/git/commits" % repo, body={
        "message": "Refresh roadmap [skip ci]", "tree": tree["sha"], "parents": [head] if head else []})
    if head:
        gh("api", "-X", "PATCH", "repos/%s/git/refs/heads/%s" % (repo, BRANCH), body={"sha": commit["sha"]})
    else:
        gh("api", "repos/%s/git/refs" % repo, body={"ref": "refs/heads/" + BRANCH, "sha": commit["sha"]})


def published(repo):
    """(head sha, state) of the roadmap branch; (None, {}) when it does not exist yet."""
    refs = ghj("api", "repos/%s/git/matching-refs/heads/%s" % (repo, BRANCH))
    head = next((r["object"]["sha"] for r in refs if r["ref"] == "refs/heads/" + BRANCH), None)
    if not head:
        return None, {}
    try:
        return head, ghj("api", "-H", "Accept: application/vnd.github.raw+json",
                         "repos/%s/contents/state.json?ref=%s" % (repo, head))
    except Fail as e:
        if "404" in str(e):
            raise Fail("branch '%s' exists but was not made by this script; not touching it" % BRANCH)
        raise


def due(state, digest, source, phases, now):
    age = now - state.get("generated", 0)
    if state.get("digest") != digest or age >= DAY:
        return True
    # Open bars grow with time, so redraw them hourly even when no PR changed. New drawing code also
    # waits an hour, so two machines on different versions do not overwrite each other all day.
    return age >= HOUR and (state.get("source") != source or any(p["open"] for p in phases))


def publish(cfg, repo, now):
    model = load(cfg, repo)
    source = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    digest = hashlib.sha256(json.dumps(model, sort_keys=True).encode()).hexdigest()
    head, state = published(repo)
    if not due(state, digest, source, model["phases"], now):
        return "up to date"
    failed = None
    if cfg.get("project_id"):
        try:
            sync_project(cfg, repo, model["phases"], now)
        except (Fail, KeyError) as e:
            failed = "GitHub Project not updated: %r" % e
    files = {"gantt-%s.svg" % t: svg(model, now, t) for t in THEMES}
    files["README.md"] = page(model, now, repo, cfg["plan"])
    # Keeps Vercel from building this branch.
    files["vercel.json"] = json.dumps({"git": {"deploymentEnabled": False}}) + "\n"
    # Without the digest, the next run tries the Project again.
    files["state.json"] = json.dumps({"digest": None if failed else digest, "source": source, "generated": now}) + "\n"
    if not (failed and state.get("digest", 0) is None and now - state.get("generated", 0) < HOUR):
        push_files(repo, files, head)
    if failed:
        raise Fail(failed)
    return "published, " + summary(model["phases"])


# --- commands ----------------------------------------------------------------------------------

def config(root):
    """The repo's config, or None when it has no plan. Raises when the file is broken."""
    path = Path(root) / ".claude/roadmap.json"
    if not path.exists():
        return None
    try:
        cfg = json.loads(path.read_text())
    except ValueError as e:
        raise Fail("%s is not valid JSON: %s" % (path, e))
    return cfg if isinstance(cfg, dict) and cfg.get("plan") else None


def repo_of(root):
    r = subprocess.run(["git", "-C", str(root), "remote", "get-url", "origin"], capture_output=True, text=True)
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", r.stdout.strip())
    if not m:
        raise Fail("no GitHub origin in %s" % root)
    return m.group(1)


def here():
    """The main checkout: the config is gitignored, so linked worktrees do not have it."""
    r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                       capture_output=True, text=True)
    return Path(r.stdout.strip()).parent if r.returncode == 0 else Path.cwd()


def install():
    path = Path.home() / "vstack/orchestrator/ccpm/references/scripts/roadmap-publish.py"
    AGENT.parent.mkdir(parents=True, exist_ok=True)
    AGENT.write_bytes(plistlib.dumps({
        "Label": LABEL, "ProgramArguments": ["/usr/bin/env", "python3", str(path), "publish", "--all"],
        "StartInterval": EVERY, "RunAtLoad": True, "ProcessType": "Background",
        "StandardOutPath": str(LOG), "StandardErrorPath": str(LOG),
        "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"}}))
    domain = "gui/%d" % os.getuid()
    subprocess.run(["launchctl", "bootout", domain + "/" + LABEL], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", domain, str(AGENT)], check=True)
    print("installed: every %d minutes, log in %s" % (EVERY // 60, LOG))


def uninstall():
    subprocess.run(["launchctl", "bootout", "gui/%d/%s" % (os.getuid(), LABEL)], capture_output=True)
    if AGENT.exists():
        AGENT.unlink()
    print("uninstalled")


def main(argv):
    cmd, now = (argv or ["help"])[0], datetime.now(timezone.utc).timestamp()
    if cmd in ("install", "uninstall"):
        {"install": install, "uninstall": uninstall}[cmd]()
        return 0
    if cmd not in ("show", "publish"):
        print(__doc__)
        return 2
    every = "--all" in argv
    roots = [p.parent.parent for p in sorted(Path.home().glob("*/.claude/roadmap.json"))] if every else [here()]
    code = 0
    if cmd == "publish":  # one publisher at a time, or two could create the same Project item
        LOCK.parent.mkdir(exist_ok=True)
        lock = open(LOCK, "w")  # held until exit
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | (fcntl.LOCK_NB if every else 0))
        except BlockingIOError:
            return 0  # the timer runs again in a few minutes
    for root in roots:
        try:
            cfg = config(root)
            if not cfg:
                if not every:
                    raise Fail("no \"plan\" in %s/.claude/roadmap.json" % root)
                continue
            repo = repo_of(root)
            if cmd == "show":
                print(show(load(cfg, repo), now))
                continue
            result = publish(cfg, repo, now)
            if not every or result != "up to date":
                print(clock(now), repo, result, flush=True)
        except Exception as e:  # one broken repo must not stop the others
            print(clock(now), root.name, "FAILED:", e, file=sys.stderr, flush=True)
            code = 1
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
