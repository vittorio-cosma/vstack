# Usage pacer: keep working across the subscription's limits

All sessions share one subscription with a 5-hour and a 7-day window. `skills/bin/usage-wakeup.py`
(hooks plus a macOS timer, no model) warns, parks and restarts sessions. The orchestrator decides how
much to start.

**Never pay to get past a limit**: no separately billed API, no usage credits. Keep credits switched off
in the account settings; the script cannot see them being spent. When a window is full, work waits.

## Before starting several agents or T2 reviews

Run `python3 ~/skills/bin/usage-wakeup.py status`: both windows, any model at its own limit, whether
low-priority work may run, and parked sessions.

1. As a window fills, run fewer agents at once. Near the limit, one at a time.
2. Put off low-priority work and keep room for what the user waits for.
3. Run the heavy T2 reviews when the user is away and there is room.
4. Each worktree needs its own install; count that.
5. Report what is waiting and why. Never drop it silently.

## Priority and parking

`usage-wakeup.py priority high|normal|low [session id]`; the default is normal.

| | 5h 70% used, or week 10 points ahead | 5h 85% or week 95% | Limit hit |
|---|---|---|---|
| high, normal | works on | told to make work safe to interrupt | parked, woken after the reset, high first |
| low | no new agents, told to park | same | parked until there is room |

To park yourself, run this as a background command and end the turn. Do not also schedule a wake-up.

`python3 ~/skills/bin/usage-wakeup.py park [--until room|5h|7d|fable|opus|sonnet] "<next step>"`

If one model hits its own limit, the session continues as a copy on `opus`, or `sonnet` if Opus is limited
too. Avoid that model until `status` stops listing it.

## What it does not do

- Terminal sessions use Claude Code's own `autoContinueAtUsageLimit`.
- It never touches a live process, and a session you stopped stays stopped. Exception: 48 hours after a
  shutdown it may restart parked ones; `unpark <id>` prevents that.
- Work that was running, not parked, at a shutdown is not restarted. Nothing happens while the Mac sleeps.
- It gives up after three wake-ups for one reset and shows a notification. It answers no questions.

Log: `~/.claude/vstack-usage/pacer.log`. Settings: top of the script. Undo: `usage-wakeup.py uninstall`.
