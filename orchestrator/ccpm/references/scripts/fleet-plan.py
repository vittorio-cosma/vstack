#!/usr/bin/env python3
"""Plan several epics as one fleet: check them against each other, then print launch waves.

Run from the project root:
  python3 <skill_path>/references/scripts/fleet-plan.py [--max-workers 5] [--max-tracks 3]
                                                        [--accept PATH ...] [epic ...]

With no epic names it reads every live epic in .claude/epics/. Named epics pull in the unfinished
epics they depend on. Exit 0: safe to launch. Exit 1: problems to fix first. Reads files only.
"""
import argparse
import posixpath
import re
import sys
from pathlib import Path

DONE = {"closed", "completed", "done"}
RUNNING = {"in-progress", "in_progress"}
ARCHIVES = {"archived", "archive"}
GLOB = re.compile(r"[*?{\[]")
ROUTE = re.compile(r"(?<![^/])(\[\[\.\.\.[\w-]+\]\]|\[(\.\.\.)?[\w-]+\])(?=/|$|\.\w+$)")  # app/[id], [[...slug]], [id].tsx
MIGRATION = re.compile(r"(^|/)migrat(e|ions?)(/|$)|\.sql$", re.I)


def frontmatter(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    out, key = {}, None
    if not lines or lines[0].strip() != "---":
        return out
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if key and out[key].startswith("[") and out[key].count("[") > out[key].count("]"):
            out[key] += " " + re.sub(r"(^|\s+)#\s.*", "", line).strip()  # a list wrapped over lines
            continue
        item = re.match(r"\s*-\s+(.+)", line)
        if item and key:
            out[key] = (out[key] + "\n" + item[1]).strip()
            continue
        m = re.match(r"([A-Za-z_]+):\s*(.*)", line)
        if m:
            key = m[1]
            out[key] = re.sub(r"(^|\s+)#\s.*", "", m[2]).strip()
    return out


def scalar(fm, key):
    return re.sub(r"\s+#.*", "", fm.get(key, "")).strip().strip("\"'")


def listing(fm, key):
    """Read [a, b], a bare value, or a block list of '- a' lines."""
    raw = fm.get(key, "")
    if raw.startswith("[") and (raw.count("[") > raw.count("]") or not raw.endswith("]")):
        parts = [raw]  # not closed, or text after it: keep it whole so that it is reported
    elif raw.startswith("["):
        parts = raw[1:raw.rfind("]")].split(",")
    else:
        parts = [re.sub(r"(^|\s+)#\s.*", "", p) for p in raw.split("\n")]
    return [p for p in (p.strip().strip("\"'").lstrip("#") for p in parts) if p]


def bad_path(p):
    """Why a files: entry cannot be compared, or None."""
    if re.search(r"[\s`,]", p) or p.count("[") != p.count("]"):
        return "write one plain path or glob per entry; use * for a space"
    if p.startswith(("/", "~")) or ".." in p.split("/"):
        return "must be relative to the repo root, without .."
    return None


def overlap(a, b):
    """True if two path patterns may match the same file. Errs towards True, and ignores case as macOS does."""
    def split(p):
        p = posixpath.normpath(p).casefold()
        m = GLOB.search(ROUTE.sub(lambda r: "_" * len(r[0]), p))  # a route folder is a plain name
        return ("", True) if p == "." else (p[:m.start()], True) if m else (p, False)
    (pa, ga), (pb, gb) = split(a), split(b)
    if not ga and not gb:
        return pa == pb or pa.startswith(pb + "/") or pb.startswith(pa + "/")
    if ga and gb:
        return pa.startswith(pb) or pb.startswith(pa)
    glob, plain = (pa, pb) if ga else (pb, pa)
    return plain.startswith(glob) or glob.startswith(plain + "/")


class Task:
    def __init__(self, epic, path):
        fm = frontmatter(path)
        self.epic, self.num = epic, path.stem
        self.id = f"{epic}/{self.num}"
        self.name = scalar(fm, "name") or path.stem
        self.status = scalar(fm, "status") or "open"
        self.deps = [f"{epic}/{d}" for d in listing(fm, "depends_on")]
        self.conflicts = {f"{epic}/{c}" for c in listing(fm, "conflicts_with")}
        self.parallel = scalar(fm, "parallel") != "false"
        self.files = listing(fm, "files")

    def clashes(self, other):
        if self.epic != other.epic:
            return False  # separate worktrees; cross-epic overlap is reported as a problem
        return (not self.parallel or not other.parallel
                or other.id in self.conflicts or self.id in other.conflicts
                or any(overlap(a, b) for a in self.files for b in other.files))


def load(root, names):
    """Return (epics, landed, problems). epics: name -> {deps, tasks}."""
    base, epics, landed, problems = Path(root) / ".claude/epics", {}, set(), []
    for bucket in ARCHIVES:
        landed |= {p.name for p in (base / bucket).glob("*") if p.is_dir()}
    live = {}
    for d in sorted(base.glob("*/")):
        if d.name in ARCHIVES or not (d / "epic.md").is_file():
            continue
        fm = frontmatter(d / "epic.md")
        if scalar(fm, "status") in DONE:
            landed.add(d.name)
        else:
            landed.discard(d.name)
            live[d.name] = (d, listing(fm, "depends_on_epics"))
    queue, seen = list(names or live), set()
    while queue:
        name = queue.pop(0)
        if name in seen or name in landed:
            continue
        seen.add(name)
        if name not in live:
            problems.append(f"no such epic: {name}")
            continue
        d, deps = live[name]
        tasks = [Task(name, p) for p in sorted(d.glob("*.md")) if re.fullmatch(r"[0-9]+", p.stem)]
        epics[name] = {"deps": deps, "tasks": tasks}
        queue += deps
    return epics, landed, problems


def upstream(epics, name):
    out, queue = set(), list(epics[name]["deps"])
    while queue:
        dep = queue.pop()
        if dep in out:
            continue
        out.add(dep)
        queue += epics.get(dep, {"deps": []})["deps"]
    return out


def check(epics, accept):
    problems = []
    for name, e in epics.items():
        if name in upstream(epics, name):
            problems.append(f"{name} depends on itself through depends_on_epics")
        if not e["tasks"]:
            problems.append(f"{name} has no task files: decompose it first")
        ids = {t.id for t in e["tasks"]}
        for t in e["tasks"]:
            problems += [f"{t.id} depends on a missing task: {d}" for d in t.deps if d not in ids]
            if not t.files and t.status not in DONE:
                problems.append(f"{t.id} has no files: list, so clashes with other tracks cannot be seen")
            problems += [f"{t.id} files: {p!r} {why}" for p in t.files if (why := bad_path(p))]
    names = sorted(epics)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a in upstream(epics, b) or b in upstream(epics, a):
                continue  # one lands before the other starts
            for ta in epics[a]["tasks"]:
                for tb in epics[b]["tasks"]:
                    hits = sorted({fa if fa == fb else f"{fa} ~ {fb}"
                                   for fa in ta.files for fb in tb.files
                                   if overlap(fa, fb) and not (fa in accept and fb in accept)})
                    if hits:
                        problems.append(f"{ta.id} and {tb.id} touch the same files: {', '.join(hits)}")
    return problems


def held(epics):
    """Epics that wait for one whose tasks are all done but which has not landed: name -> those epics."""
    built = {n for n, e in epics.items() if e["tasks"] and all(t.status in DONE for t in e["tasks"])}
    return {n: sorted(up) for n in epics if (up := upstream(epics, n) & built - {n})}


def waves(epics, max_workers, max_tracks):
    """Return (waves, stuck). Running tasks fill wave 1 first. Held epics are left out."""
    waiting = held(epics)
    todo = {t.id: t for n, e in epics.items() for t in e["tasks"]
            if t.status not in DONE and (n not in waiting or t.status in RUNNING)}
    active = {t.epic for t in todo.values() if t.status in RUNNING}
    out = []
    while todo:
        unfinished = {t.epic for t in todo.values()}
        active &= unfinished
        wave = [] if out else [t for t in todo.values() if t.status in RUNNING]
        ready = {}
        for t in todo.values():
            if t in wave or any(d in todo for d in t.deps):
                continue
            if any(d in unfinished for d in epics[t.epic]["deps"]):
                continue
            ready.setdefault(t.epic, []).append(t)
        # Take one task per track in turn, started tracks first, so no track starves the others.
        order = sorted(ready, key=lambda n: (n not in active, n))
        while any(ready.values()) and len(wave) < max_workers:
            for name in order:
                if name not in active and len(active) >= max_tracks:
                    ready[name] = []
                while ready[name] and len(wave) < max_workers:
                    t = ready[name].pop(0)
                    if not any(t.clashes(o) for o in wave):
                        wave.append(t)
                        active.add(name)
                        break
        if not wave:
            return out, sorted(todo)
        out.append(wave)
        for t in wave:
            del todo[t.id]
    return out, []


def positive(value):
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("epics", nargs="*")
    ap.add_argument("--max-workers", type=positive, default=5, help="workers at once, all tracks together")
    ap.add_argument("--max-tracks", type=positive, default=3, help="tracks open at once")
    ap.add_argument("--accept", action="append", default=[], metavar="PATH",
                    help="shared path you have decided to let several tracks edit")
    a = ap.parse_args(argv)
    if any(MIGRATION.search(p) for p in a.accept):
        ap.error("--accept never covers migrations: order the epics or move the work into one track")
    epics, landed, problems = load(".", a.epics)
    if not epics and not problems:
        print("No unfinished epics.")
        return 0
    problems += check(epics, set(a.accept))
    plan, stuck = waves(epics, a.max_workers, a.max_tracks)
    if stuck:
        problems.append("waiting on each other or on something missing: " + ", ".join(stuck))

    print(f"Tracks: {len(epics)}")
    for name, e in epics.items():
        left = sum(t.status not in DONE for t in e["tasks"])
        after = [d for d in e["deps"] if d not in landed]
        print(f"  {name}: {left} of {len(e['tasks'])} tasks left"
              + (f", starts after {', '.join(after)} lands" if after else ""))
    for i, wave in enumerate(plan, 1):
        print(f"\nWave {i} ({len(wave)} workers)")
        for t in sorted(wave, key=lambda t: (t.epic, int(t.num))):
            print(f"  {t.id}  {t.name}" + ("  [running]" if t.status in RUNNING else ""))
    for name, up in held(epics).items():
        print(f"\nNot scheduled: {name} waits for {', '.join(up)} to land")
    if problems:
        print("\nFix before launching:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("\nNo clashes between tracks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
