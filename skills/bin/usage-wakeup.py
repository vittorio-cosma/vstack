#!/usr/bin/env python3
"""usage-wakeup, the usage pacer: keep background sessions working across subscription limits.

Contract and rationale: ~/skills/_shared/usage-pacer.md. For people and agents:

  install | uninstall         add/remove the hooks, statusline tap and macOS timer
  status                      usage, model limits, and which sessions are parked
  priority high|normal|low [session]   who gives way first (default: normal, this session)
  park [--until room|5h|7d|fable|opus|sonnet] [note]   wait, using no tokens, then continue. Run it as
                              a background command from the session that should wait, then end the turn
  unpark <session>            forget a parked session

Called by the wiring:

  statusline [cmd]      record rate_limits from stdin, then run the original statusline cmd
  warn                  PostToolUse/UserPromptSubmit hook: tell the agent the limit is close
  gate                  PreToolUse hook: no new agents once a window is fully used (more would be paid
                        credits), on a model at its limit, or in a low-priority session while usage is ahead
  wait                  StopFailure hook (asyncRewake): park the session, sleep until the reset, then
                        exit 2, which makes Claude Code wake this same session
  tick                  macOS timer, every 2 minutes: restart parked sessions that are due and whose
                        process is gone (idle ones are retired after 1h; a reboot ends them all)

Nothing here calls a model. Interactive terminal sessions are left to Claude Code's own
`autoContinueAtUsageLimit`, so `wait` acts only on background sessions.

Env (set under `env` in settings.json, then re-run install): VSTACK_USAGE_WARN_PCT (85),
VSTACK_USAGE_MAX_WAIT_HOURS (192), VSTACK_USAGE_LEAD_PCT (10): how far weekly usage may run ahead of
the calendar before low-priority work waits, VSTACK_USAGE_GRACE seconds after the reset (90),
VSTACK_USAGE_DIR (~/.claude/vstack-usage).
"""
import datetime
import json
import os
import plistlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

WARN_PCT = float(os.environ.get("VSTACK_USAGE_WARN_PCT", 85))
MAX_WAIT = float(os.environ.get("VSTACK_USAGE_MAX_WAIT_HOURS", 192)) * 3600
LEAD_PCT = float(os.environ.get("VSTACK_USAGE_LEAD_PCT", 10))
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
AGENT = Path.home() / "Library" / "LaunchAgents" / "com.vstack.usage-pacer.plist"
WINDOWS = {"five_hour": ("5h", 5 * 3600), "seven_day": ("7d", 7 * 86400)}
FALLBACK = ("opus", "sonnet")  # a session stopped by one model's own limit continues on the first free one
MODELS = ("fable", "opus", "sonnet", "haiku")
PER_TICK = 2  # restarts per tick, so a whole fleet does not start in the same minute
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


def model_reset(name):
    """When a model's own weekly limit lifts, or None if it is not known to be limited."""
    reset = load(STATE / f"model-{name}.json")
    return reset if reset and reset > time.time() else None


def priority(session):
    for key in (session, session[:8]):
        p = load(STATE / f"priority-{key}.json")
        if p:
            return p
    return "normal"


def spent():
    """Why all work should wait: with usage credits switched on, going on would cost money."""
    for name, (label, _s) in WINDOWS.items():
        w = window(name)
        if w and w["used_percentage"] >= 100:
            return f"the {label} usage window is fully used until {clock(w['resets_at'])}"
    return None


def ahead():
    """Why low-priority work should wait now, or None if there is room for it."""
    if spent():
        return spent()
    w = window("five_hour")
    if w and w["used_percentage"] >= WARN_PCT - 15:
        return f"the 5-hour window is {w['used_percentage']:.0f}% used"
    w = window("seven_day")
    if w:
        elapsed = 100 * (1 - (w["resets_at"] - time.time()) / WINDOWS["seven_day"][1])
        if w["used_percentage"] > elapsed + LEAD_PCT:
            return f"{w['used_percentage']:.0f}% of the week's usage is gone with {elapsed:.0f}% of the week"
    return None


def cmd_status(_):
    for name, (label, _s) in WINDOWS.items():
        w = window(name)
        print(f"{label}: {w['used_percentage']:.0f}% used, resets {clock(w['resets_at'])}" if w
              else f"{label}: no current reading")
    for m in MODELS:
        if model_reset(m):
            print(f"{m}: at its own limit, resets {clock(model_reset(m))}")
    why = ahead()
    print(f"low-priority work: waits, {why}" if why else "low-priority work: may run")
    for _p, e in parked():
        print(f"parked: {e['session'][:8]} ({priority(e['session'])}) until "
              + (clock(e["due"]) if e["due"] > time.time() else "there is room" if not ready(e)
                 else "its process exits, then it restarts"))
    last = STATE / "tick"
    if sys.platform == "darwin" and not AGENT.exists():
        print("WARNING: the timer is not installed, so sessions whose process has exited stay down; run install")
    elif AGENT.exists() and (not last.exists() or time.time() - last.stat().st_mtime > 900):
        print("WARNING: the timer has not run for 15 minutes; re-run install")
    return 0


def cmd_priority(args):
    session = args[1] if len(args) > 1 else os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session or not args or args[0] not in ("high", "normal", "low"):
        sys.exit("usage: priority high|normal|low [session id]")
    save(STATE / f"priority-{session}.json", args[0])
    print(f"{session[:8]}: {args[0]}")
    return 0


# --- approaching the limit -----------------------------------------------------------------

PARK_HOW = ("commit finished work, record the next step in your task list, run "
            "`python3 ~/skills/bin/usage-wakeup.py park \"<next step>\"` as a background command, and end "
            "your turn. You are woken when there is room.")


def once(session, key):
    mark = STATE / f"warned-{session}"
    seen = load(mark, [])
    seen = seen if isinstance(seen, list) else []
    if key in seen:
        return False
    save(mark, (seen + [key])[-6:])
    return True


def cmd_warn(_):
    d = json.load(sys.stdin)
    if d.get("agent_id"):
        return 0
    text, session = None, d["session_id"]
    why = ahead() if priority(session) == "low" else None
    if spent():
        if once(session, f"spent {spent()}"):
            text = (f"{spent()}. Going on could spend paid usage credits, which is not allowed. Start "
                    f"nothing new. Instead, {PARK_HOW}")
    elif why:
        w = window("seven_day") or window("five_hour")
        if once(session, f"low {w['resets_at']}"):
            text = f"this is a low-priority session and {why}. Let running agents finish, then {PARK_HOW}"
    else:
        for name, (label, _s) in WINDOWS.items():
            w = window(name)
            limit = WARN_PCT if name == "five_hour" else max(WARN_PCT, 95)
            if w and w["used_percentage"] >= limit and once(session, f"{name} {w['resets_at']}"):
                text = (f"the {label} usage window is {w['used_percentage']:.0f}% used and resets at "
                        f"{clock(w['resets_at'])}. If the limit stops this session, it is woken "
                        "automatically after the reset, so do not schedule your own wake-up. Keep "
                        "working, but make the work safe to interrupt: commit finished work on your "
                        "branch, record the next step in your task list, and start no new agent wave "
                        "or heavy review round before the reset.")
                break
    if text:
        for f in STATE.glob("[wp]*-*"):
            if f.stat().st_mtime < time.time() - 30 * 86400:
                f.unlink(missing_ok=True)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": d["hook_event_name"],
                                                 "additionalContext": f"Vstack usage monitor: {text}"}}))
    return 0


def cmd_gate(_):
    d = json.load(sys.stdin)
    model = str((d.get("tool_input") or {}).get("model") or "").lower()
    if spent():
        why = f"{spent()}, and more could spend paid usage credits, which is not allowed"
    elif model in MODELS and model_reset(model):
        return deny(f"{model} is at its own limit until {clock(model_reset(model))}. Use another model.")
    elif not d.get("agent_id") and priority(d["session_id"]) == "low" and ahead():
        why = f"this is a low-priority session and {ahead()}"
    else:
        return 0
    return deny(f"{why}. Do not start agents now. Instead, {PARK_HOW}")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"Vstack usage pacer: {reason}"}}))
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


def model_limit(d, rec):
    """(model, reset) if one model's own limit was hit, which leaves the other models usable."""
    content = (rec or {}).get("message", {}).get("content")
    text = d.get("last_assistant_message") or json.dumps(content)
    hit = re.search(r"hit your (\w+) limit", text)
    name = hit and hit[1].lower()
    if name not in MODELS:
        return None
    week = window("seven_day")
    return name, limit_reset(rec or {}) or (week or {}).get("resets_at") or time.time() + 5 * 3600


def find_failure(path, tries=10):
    """The limit error that ended the turn; the transcript can lag the hook by a moment."""
    for _ in range(tries):
        recs = records(path)
        if recs and recs[-1].get("isApiErrorMessage"):
            return recs[-1]
        time.sleep(0.5)
    return None


def resumed_since(path, uuid):
    """Did the session work again after this failure?

    Another error (network, login, the limit again) is not work. Local commands such as /model only add user records, and Claude Code itself adds synthetic
    assistant records on resume; neither means that work continued.
    """
    recs = records(path)
    at = next((i for i, r in enumerate(recs) if r.get("uuid") == uuid), None)
    return at is None or any(
        r["type"] == "assistant" and not r.get("isApiErrorMessage")
        and r.get("message", {}).get("model") != "<synthetic>"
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
    if d.get("error") != "rate_limit" or CANCEL.exists():
        return 0
    rec = None if d.get("agent_id") else find_failure(d["transcript_path"])
    limited = model_limit(d, rec)
    if limited:
        save(STATE / f"model-{limited[0]}.json", limited[1])
    if not rec or rec.get("sessionKind") != "bg":
        return 0
    reset = limit_reset(rec) or (limited and limited[1])
    if not reset or reset - time.time() > MAX_WAIT:
        return 0

    session = d["session_id"]
    wakes = wakes_for(session, reset)
    if wakes >= MAX_WAKES:
        give_up(session)
        return 0
    entry = {"session": session, "transcript": d["transcript_path"], "uuid": rec["uuid"],
             "parked": time.time(), "reset": reset}
    other = limited and next((m for m in FALLBACK if not model_reset(m)), None)
    if other:
        # The model of a live session cannot be changed from here, so only a restart helps.
        enqueue({**entry, "due": time.time(), "model": other, "note":
                 f"The {limited[0]} limit stopped you; you now run on {other}."})
        return 0

    # Spread sessions over a minute so the whole fleet does not restart in the same second.
    stagger = zlib.crc32(session.encode()) % 60 if GRACE else 0
    entry["due"] = max(reset + GRACE + stagger, time.time() + (RETRY if wakes else 0))
    enqueue(entry)
    if not sleep_until(entry["due"], 
                       abandoned=lambda: os.getppid() == 1 or not current(entry)):
        return 0  # the process is gone and `tick` takes over, or the session was unparked
    if CANCEL.exists() or not current(entry) or not ready(entry) or worked_since(entry):
        return 0
    count_wake(session, reset)
    print(NOTICE, file=sys.stderr)
    return 2


# --- the queue of parked sessions ----------------------------------------------------------

def queue_file(session):
    return STATE / "parked" / f"{session}.json"


def enqueue(entry):
    save(queue_file(entry["session"]), entry)


def parked():
    """(path, entry) of every parked session, the most important and longest waiting first."""
    rows = [(p, load(p)) for p in (STATE / "parked").glob("*.json")]
    rank = {"high": 0, "normal": 1, "low": 2}
    return sorted(((p, e) for p, e in rows if e),
                  key=lambda r: (rank[priority(r[1]["session"])], r[1]["parked"]))


def current(entry):
    """Is this still the queued entry? It may have been unparked, or parked again, since it was read."""
    return (load(queue_file(entry["session"])) or {}).get("parked") == entry["parked"]


def update(entry):
    if current(entry):
        enqueue(entry)


def forget(entry):
    if current(entry):
        queue_file(entry["session"]).unlink(missing_ok=True)


def give_up(session, why="did not continue after its restarts"):
    log(f"{session[:8]}: {why}, given up")
    queue_file(session).unlink(missing_ok=True)
    if shutil.which("osascript"):
        subprocess.run(["osascript", "-e", f'display notification "Session {session[:8]} {why}" '
                        'with title "Vstack usage pacer"'], capture_output=True)


def ready(entry):
    return time.time() >= entry["due"] and not spent() and not (
        priority(entry["session"]) == "low" and ahead())


def worked_since(entry):
    if "uuid" in entry:
        return resumed_since(entry["transcript"], entry["uuid"])
    since = entry.get("ready")  # parked itself: it worked again if it spoke after it was due
    return bool(since) and any(
        r["type"] == "assistant" and r.get("message", {}).get("model") != "<synthetic>"
        and not r.get("isApiErrorMessage")
        and datetime.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00")).timestamp() > since
        for r in records(entry["transcript"]) if r.get("timestamp"))


def wakes_for(session, reset):
    seen = load(STATE / f"wakes-{session}", {}) or {}
    return seen.get("n", 0) if seen.get("reset") == reset else 0


def count_wake(session, reset):
    save(STATE / f"wakes-{session}", {"reset": reset, "n": wakes_for(session, reset) + 1})


def cmd_park(args):
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session:
        sys.exit("park must be run by a Claude Code session")
    until = "room"
    if args and args[0] == "--until":
        until, args = (args[1] if len(args) > 1 else ""), args[2:]
    named = {label: (window(n) or {}).get("resets_at") for n, (label, _s) in WINDOWS.items()}
    named.update({m: model_reset(m) for m in MODELS}, room=time.time())
    if until not in named:
        sys.exit(f"--until must be one of: {', '.join(named)}")
    if not named[until]:
        print(f"No reset is pending for {until}. Continue now.")
        return 0
    logs = list((Path.home() / ".claude" / "projects").glob(f"*/{session}.jsonl"))
    if not logs:
        sys.exit("no transcript found for this session")
    due = named[until] + (0 if until == "room" else GRACE)
    entry = {"session": session, "transcript": str(logs[0]), "parked": time.time(), "reset": due,
             "due": due, "note": " ".join(args)}
    enqueue(entry)
    # While the session lives, this command ending is what wakes it; after that, `tick` does.
    while not ready(entry):
        if not current(entry):
            print("No longer parked: unparked, or the pacer was uninstalled.")
            return 0
        time.sleep(min(30, max(0.1, entry["due"] - time.time())) if entry["due"] > time.time() else 30)
    if not current(entry):
        print("No longer parked: unparked, or the pacer was uninstalled.")
        return 0
    entry["ready"] = time.time()
    update(entry)
    print(notice(entry))
    return 0


def cmd_unpark(args):
    hits = [p for p, e in parked() if args and e["session"].startswith(args[0])]
    for p in hits:
        p.unlink(missing_ok=True)
    print(f"{len(hits)} unparked")
    return 0


def notice(entry):
    text = NOTICE if "uuid" in entry else NOTICE.replace(
        "the usage limit that stopped this session has reset", "this session was parked and may continue")
    return text + (f" Note: {entry['note']}" if entry.get("note") else "")


def log(line):
    STATE.mkdir(parents=True, exist_ok=True)
    with open(STATE / "pacer.log", "a") as f:
        f.write(f"{time.strftime('%F %T')} {line}\n")


def claude(*args, cwd=None):
    # Subscription only: a key in the environment would bill the API instead.
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    return subprocess.run(["claude", *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=120)


def booted():
    out = subprocess.run(["sysctl", "-n", "kern.boottime"], capture_output=True, text=True).stdout
    m = re.search(r"sec = (\d+)", out)
    return int(m[1]) if m else 0


def cmd_tick(_):
    if CANCEL.exists():
        return 0
    STATE.mkdir(parents=True, exist_ok=True)
    mark = STATE / "tick"
    last = mark.stat().st_mtime if mark.exists() else time.time()
    mark.touch()
    rows = parked()
    if not rows:
        return 0
    boot = booted()
    for _p, e in rows:
        if last < boot and e["parked"] < boot:
            e.setdefault("down", last)  # first look after a reboot: the last tick is about when the Mac went down
            update(e)
    try:
        listed = {j.get("sessionId"): j for j in json.loads(claude("agents", "--json", "--all").stdout)}
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return 0  # e.g. mid-update; look again at the next tick
    started = 0
    for _p, e in rows:
        job, name = listed.get(e["session"]), e["session"][:8]
        if not job:  # removed, unless the list was incomplete: believe it after ten minutes
            if time.time() - e.setdefault("missing", time.time()) > 600:
                log(f"{name}: removed, forgotten")
                forget(e)
            else:
                update(e)
            continue
        if e.pop("missing", None):
            update(e)
        # Claude Code also shows "stopped" from 48h after a shutdown; that was not the user.
        if job.get("state") == "stopped" and not ("down" in e and time.time() - e["down"] >= 48 * 3600):
            log(f"{name}: stopped by the user, forgotten")
            forget(e)
            continue
        if not ready(e):
            continue
        if worked_since(e):
            forget(e)
            continue
        if "ready" not in e:
            e["ready"] = time.time()
            update(e)
        # Never touch a live process: the user may be attached to it, and resuming it would fork a
        # copy. If it stays idle, Claude Code retires it and a later tick finds no process.
        if job.get("pid") or started >= PER_TICK or not current(e):
            continue
        wakes = wakes_for(e["session"], e["reset"])
        if wakes >= MAX_WAKES:
            give_up(e["session"])
            continue
        started += 1
        count_wake(e["session"], e["reset"])
        e["due"] = time.time() + RETRY * 6 ** wakes  # if this fails: again after 5 minutes, then 30
        update(e)
        model = ["--model", e["model"]] if e.get("model") else []
        try:
            r = claude("--bg", "--resume", e["session"], *model, notice(e), cwd=job["cwd"])
            log(f"{name}: restarted, exit {r.returncode} {(r.stdout + r.stderr).strip()[:300]}")
            if model and r.returncode == 0:
                # With another model Claude Code continues in a copy, so the original is finished.
                copy = re.search(r"backgrounded · (\w+)", r.stdout)
                if copy:
                    save(STATE / f"priority-{copy[1]}.json", priority(e["session"]))
                forget(e)
        except subprocess.TimeoutExpired:
            log(f"{name}: the restart command hung")
            if model and current(e):  # its copy may be running, and trying again could make a second
                give_up(e["session"], f"may not have moved to {e['model']}")
        except OSError as err:
            log(f"{name}: restart failed: {err}")
    return 0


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
    hooks.setdefault("PreToolUse", []).append({"matcher": "Agent|Workflow", "hooks": [
        {"type": "command", "command": f"{run} gate", "timeout": 10}]})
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
    code = rewrite(wire)
    if sys.platform == "darwin":
        settings = load(SETTINGS, {}) or {}
        save_timer({k: str(v) for k, v in settings.get("env", {}).items() if k.startswith("VSTACK_USAGE_")})
    else:
        print("no timer on this system: run `usage-wakeup.py tick` every 2 minutes, e.g. from cron")
    return code


def timer(env):
    path = [os.path.dirname(shutil.which("claude") or "/opt/homebrew/bin/claude"),
            "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
    return {"Label": AGENT.stem, "RunAtLoad": True, "StartInterval": 120,
            "ProgramArguments": [sys.executable, str(Path(SELF).expanduser()), "tick"],
            "EnvironmentVariables": {"PATH": ":".join(dict.fromkeys(path)), **env},
            # Otherwise macOS kills the sessions a tick has just started when the tick ends.
            "AbandonProcessGroup": True}


def launchctl(*args):
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def save_timer(env):
    AGENT.parent.mkdir(parents=True, exist_ok=True)
    AGENT.write_bytes(plistlib.dumps(timer(env)))
    domain = f"gui/{os.getuid()}"
    launchctl("bootout", f"{domain}/{AGENT.stem}")
    for _ in range(10):  # bootout returns before the old job is gone
        r = launchctl("bootstrap", domain, str(AGENT))
        if r.returncode == 0:
            print(f"timer: {AGENT.stem}, every 2 minutes")
            return
        time.sleep(0.5)
    print(f"ERROR: the timer did not start: {r.stderr.strip()}", file=sys.stderr)


def cmd_uninstall(_):
    STATE.mkdir(parents=True, exist_ok=True)
    CANCEL.touch()  # hooks that are already waiting never re-read settings.json
    if AGENT.exists():
        launchctl("bootout", f"gui/{os.getuid()}/{AGENT.stem}")
        AGENT.unlink()
    shutil.rmtree(STATE / "parked", ignore_errors=True)  # a later install must not wake old sessions
    return rewrite(strip)


COMMANDS = {n[4:]: f for n, f in list(globals().items()) if n.startswith("cmd_")}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    sys.exit(COMMANDS[sys.argv[1]](sys.argv[2:]))
