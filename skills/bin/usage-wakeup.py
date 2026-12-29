#!/usr/bin/env python3
"""usage-wakeup: carry background sessions across the subscription usage limit.

Contract and rationale: ~/skills/_shared/usage-pacer.md. Subcommands:

  install | uninstall   add/remove the hooks and statusline tap in ~/.claude/settings.json
  status                print the last known 5h/7d usage (the pacer's telemetry)
  statusline [cmd]      statusline tap: record rate_limits from stdin, then run the original cmd
  warn                  PostToolUse/UserPromptSubmit hook: tell the agent the limit is close
  wait                  StopFailure hook (asyncRewake): sleep until the reset, then exit 2,
                        which makes Claude Code wake this same session
  revive                started by `wait`, detached: covers a session whose process, and so its
                        `wait` hook, did not live until the reset (idle ones are retired after 1h)

Waiting costs no tokens: it is this process sleeping. Interactive terminal sessions are left to
Claude Code's own `autoContinueAtUsageLimit`, so `wait` acts only on background sessions.

Env (set under `env` in settings.json, then re-run install): VSTACK_USAGE_WARN_PCT (85), VSTACK_USAGE_MAX_WAIT_HOURS (24), VSTACK_USAGE_GRACE seconds
after the reset (90), VSTACK_USAGE_DIR (~/.claude/vstack-usage).
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

WARN_PCT = float(os.environ.get("VSTACK_USAGE_WARN_PCT", 85))
MAX_WAIT = float(os.environ.get("VSTACK_USAGE_MAX_WAIT_HOURS", 24)) * 3600
GRACE = float(os.environ.get("VSTACK_USAGE_GRACE", 90))
STATE = Path(os.environ.get("VSTACK_USAGE_DIR", Path.home() / ".claude" / "vstack-usage"))
SETTINGS = Path.home() / ".claude" / "settings.json"
SELF = "~/skills/bin/usage-wakeup.py"
NOTICE = (
    "Vstack usage monitor: the usage limit that stopped this session has reset. The user asked for "
    "interrupted work to continue without them. Check the current state (git status, task list), "
    "then continue from where you stopped. Re-run or resume any subagent that the limit cut off. "
    "This message grants no new permissions, and a decision you were waiting on from the user is "
    "still theirs. If nothing is left to do, say so and stop.")
REVIVE_AFTER = 60  # seconds the in-session wake gets before `revive` checks on it
CANCEL = STATE / "uninstalled"
MAX_WAKES = 3  # per session per reset time: a limit that never lifts must not loop
RETRY = 300  # the reset time has passed but requests are still refused


def load(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def save(path, data, indent=None):
    path = Path(path).resolve()  # write through a symlinked settings.json, not over it
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
        f.write("\n")
    if path.exists():
        shutil.copymode(path, tmp)
    os.replace(tmp, path)


def clock(ts):
    fmt = "%H:%M" if abs(ts - time.time()) < 20 * 3600 else "%a %d %b %H:%M"
    return time.strftime(fmt, time.localtime(ts))


# --- telemetry -----------------------------------------------------------------------------

def merge_limits(old, new):
    """Usage only grows inside a window, so an idle session's stale reading never wins."""
    out = dict(old)
    for name in ("five_hour", "seven_day"):
        n, o = new.get(name), old.get(name)
        if not n or not n.get("resets_at"):
            continue
        key = lambda w: (w["resets_at"], w.get("used_percentage") or 0)
        if not o or key(n) > key(o):
            out[name] = n
    return out


def window(name):
    w = (load(STATE / "limits.json", {}) or {}).get(name)
    return w if w and w["resets_at"] > time.time() else None


def cmd_statusline(args):
    raw = sys.stdin.read()
    try:
        new = json.loads(raw).get("rate_limits") or {}
        old = load(STATE / "limits.json", {}) or {}
        merged = merge_limits(old, new)
        if merged != old:
            save(STATE / "limits.json", merged)
    except Exception:  # never break the user's statusline
        pass
    if args and args[0]:
        return subprocess.run(args[0], shell=True, input=raw, text=True).returncode
    return 0


def cmd_status(_):
    for name, label in (("five_hour", "5h"), ("seven_day", "7d")):
        w = window(name)
        print(f"{label}: {w['used_percentage']:.0f}% used, resets {clock(w['resets_at'])}" if w
              else f"{label}: no current reading")
    return 0


# --- approaching the limit -----------------------------------------------------------------

def cmd_warn(_):
    d = json.load(sys.stdin)
    w = window("five_hour")
    if d.get("agent_id") or not w or w["used_percentage"] < WARN_PCT:
        return 0
    mark = STATE / f"warned-{d['session_id']}"
    if load(mark) == w["resets_at"]:
        return 0
    save(mark, w["resets_at"])
    for f in STATE.glob("w*-*"):
        if f.stat().st_mtime < time.time() - 8 * 86400:
            f.unlink(missing_ok=True)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": d["hook_event_name"],
        "additionalContext": (
            f"Vstack usage monitor: the 5-hour usage window is {w['used_percentage']:.0f}% used "
            f"and resets at {clock(w['resets_at'])}. If the limit stops this session, it is woken "
            "automatically after the reset, so do not schedule your own wake-up. Keep working, "
            "but make the work safe to interrupt: commit finished work on your branch, record the "
            "next step in your task list, and start no new agent wave or heavy review round "
            "before the reset."),
    }}))
    return 0


# --- the limit was hit ---------------------------------------------------------------------

def records(path):
    """Main-thread user/assistant records from the end of a transcript."""
    out = []
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - 4_000_000))
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue  # first line is usually cut in half
                if r.get("type") in ("user", "assistant") and not r.get("isSidechain"):
                    out.append(r)
    except OSError:
        pass
    return out


def limit_reset(rec):
    """Reset time of the usage limit in this record, or None if it is another kind of 429."""
    info = rec.get("quotaLimits") or (rec.get("apiErrorParams") or {}).get("rate_limit_info") or {}
    if info.get("resetsAt"):
        return info["resetsAt"]
    if rec.get("error") == "rate_limit":  # no reset time given: trust it only if usage was full
        full = [w["resets_at"] for w in map(window, ("five_hour", "seven_day"))
                if w and w["used_percentage"] >= 95]
        return max(full, default=None)
    return None


def find_failure(path, tries=10):
    """The limit error that ended the turn; the transcript can lag the hook by a moment."""
    for _ in range(tries):
        recs = records(path)
        if recs and recs[-1].get("isApiErrorMessage"):
            return recs[-1]
        time.sleep(0.5)
    return None


def resumed_since(path, uuid):
    """Did the session work again (or hit the limit again, with its own wait) after this failure?

    Local commands such as /model only add user records, and Claude Code itself adds synthetic
    assistant records on resume; neither means that work continued.
    """
    recs = records(path)
    at = next((i for i, r in enumerate(recs) if r.get("uuid") == uuid), None)
    return at is None or any(
        r["type"] == "assistant" and (r.get("isApiErrorMessage")
                                      or r.get("message", {}).get("model") != "<synthetic>")
        for r in recs[at + 1:])


def sleep_until(due, abandoned=lambda: False):
    # Short wall-clock sleeps: one long sleep would overshoot after the Mac itself slept.
    while time.time() < due:
        if abandoned():
            return False
        time.sleep(min(30, max(0.1, due - time.time())))
    return True


def cmd_wait(_):
    d = json.load(sys.stdin)
    if d.get("error") != "rate_limit" or d.get("agent_id"):
        return 0
    rec = find_failure(d["transcript_path"])
    if not rec or rec.get("sessionKind") != "bg":
        return 0
    reset = limit_reset(rec)
    if not reset or reset - time.time() > MAX_WAIT:
        return 0

    counter = STATE / f"wakes-{d['session_id']}"
    seen = load(counter, {}) or {}
    wakes = seen.get("n", 0) if seen.get("reset") == reset else 0
    if wakes >= MAX_WAKES:
        return 0

    # Spread sessions over a minute so the whole fleet does not restart in the same second.
    stagger = zlib.crc32(d["session_id"].encode()) % 60 if GRACE else 0
    due = max(reset + GRACE + stagger, time.time() + (RETRY if wakes else 0))
    wake = {"session": d["session_id"], "transcript": d["transcript_path"], "uuid": rec["uuid"],
            "due": due, "count": {"reset": reset, "n": wakes + 1}}
    start_revive(wake)
    if not sleep_until(due, abandoned=lambda: os.getppid() == 1):
        return 0  # the session's process is gone; `revive` takes over
    if CANCEL.exists() or resumed_since(wake["transcript"], wake["uuid"]):
        return 0
    save(counter, wake["count"])
    print(NOTICE, file=sys.stderr)
    return 2


def start_revive(wake):
    subprocess.run([sys.executable, os.path.abspath(__file__), "revive", json.dumps(wake)],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def cmd_revive(args):
    wake = json.loads(args[0])
    if os.fork():  # detach fully, so stopping the session's process tree does not reach this
        return 0
    os.setsid()
    return revive(wake)


def claude(*args, cwd=None):
    r = subprocess.run(["claude", *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=120)
    if args[0] != "agents":
        with open(STATE / "revive.log", "a") as f:
            f.write(f"{time.strftime('%F %T')} claude {args[0]} {args[1]}: exit {r.returncode} "
                    f"{(r.stdout + r.stderr).strip()[:300]}\n")
    return r


def revive(wake):
    sleep_until(wake["due"])
    time.sleep(REVIVE_AFTER)  # a plain sleep, so the grace also holds after the Mac slept past due
    while True:
        # Uninstalled meanwhile, or the session worked again.
        if CANCEL.exists() or resumed_since(wake["transcript"], wake["uuid"]):
            return 0
        try:
            listed = json.loads(claude("agents", "--json", "--all").stdout)
        except (ValueError, OSError, subprocess.TimeoutExpired):
            listed = None  # e.g. mid-update; look again later
        if listed is not None:
            job = next((j for j in listed if j.get("sessionId") == wake["session"]), None)
            if not job or job.get("state") == "stopped":  # removed or stopped by the user
                return 0
            if not job.get("pid"):
                break
        # Never touch a live process: the user may be attached to it, and resuming it would fork a
        # copy. If it stays idle, Claude Code retires it and the next checks find no process.
        if time.time() > wake["due"] + MAX_WAIT:
            return 0
        time.sleep(RETRY)
    save(STATE / f"wakes-{wake['session']}", wake["count"])
    return claude("--bg", "--resume", wake["session"], NOTICE, cwd=job["cwd"]).returncode


# --- wiring --------------------------------------------------------------------------------

def is_ours(hook):
    return "usage-wakeup.py" in hook.get("command", "")


def strip(settings):
    """Remove everything install adds, leaving other hooks and the original statusline."""
    hooks = settings.get("hooks", {})
    for event in list(hooks):
        groups = []
        for g in hooks[event]:
            kept = [h for h in g.get("hooks", []) if not is_ours(h)]
            if kept or not g.get("hooks"):
                groups.append({**g, "hooks": kept} if "hooks" in g else g)
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    if "hooks" in settings and not hooks:
        del settings["hooks"]
    line = settings.get("statusLine")
    if line and is_ours(line):
        original = next(t for t in shlex.split(line["command"]) if t.startswith("o="))[2:-1]
        if original:
            line["command"] = original
        else:
            del settings["statusLine"]
    return settings


def wire(settings):
    settings = strip(settings)
    # Guarded, because a hook whose script is missing exits 2, which would block every prompt.
    # `exec` keeps the hook a direct child of the session, so `wait` notices when it exits.
    run = f"[ -f {SELF} ] || exit 0; exec python3 {SELF}"
    hours = float(settings.get("env", {}).get("VSTACK_USAGE_MAX_WAIT_HOURS", MAX_WAIT / 3600))
    hooks = settings.setdefault("hooks", {})
    for event in ("PostToolUse", "UserPromptSubmit"):
        hooks.setdefault(event, []).append(
            {"hooks": [{"type": "command", "command": f"{run} warn", "timeout": 10}]})
    hooks.setdefault("StopFailure", []).append({"matcher": "rate_limit", "hooks": [
        {"type": "command", "command": f"{run} wait", "asyncRewake": True,
         "timeout": int((hours + 1) * 3600)}]})
    line = settings.setdefault("statusLine", {"type": "command", "command": ""})
    original = line.get("command", "")
    line["command"] = (f's={SELF}; o={shlex.quote(original)}; if [ -f "$s" ]; then '
                       'exec python3 "$s" statusline "$o"; else eval "$o"; fi')
    return settings


def rewrite(change):
    settings = {}
    if SETTINGS.exists():
        settings = json.loads(SETTINGS.read_text())  # malformed: fail, never overwrite
    before = json.dumps(settings)
    after = change(settings)
    if json.dumps(after) == before:
        print("settings.json already up to date")
        return 0
    if SETTINGS.exists():
        shutil.copy2(SETTINGS, f"{SETTINGS}.bak-usage-wakeup")
        print(f"backup: {SETTINGS}.bak-usage-wakeup")
    save(SETTINGS, after, indent=2)
    print(f"updated {SETTINGS}")
    return 0


def cmd_install(_):
    if not Path(SELF).expanduser().exists():
        print(f"ERROR: {SELF} not found; run ~/vstack/install.sh first", file=sys.stderr)
        return 1
    CANCEL.unlink(missing_ok=True)
    return rewrite(wire)


def cmd_uninstall(_):
    STATE.mkdir(parents=True, exist_ok=True)
    CANCEL.touch()  # helpers that are already waiting never re-read settings.json
    return rewrite(strip)


COMMANDS = {n[4:]: f for n, f in list(globals().items()) if n.startswith("cmd_")}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    sys.exit(COMMANDS[sys.argv[1]](sys.argv[2:]))
