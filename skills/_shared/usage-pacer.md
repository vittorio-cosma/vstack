# Usage pacer — keeps work going across the subscription's limits

Two halves:

- **A routine**, `skills/bin/usage-wakeup.py`: hooks plus a macOS timer. It warns, holds back, parks and
  restarts sessions. It calls no model, so it uses none of the quota it guards and no limit can stop it.
- **Judgment**, which stays with the L0 orchestrator: how big a wave to launch, what is low priority.

It is not an agent on purpose: an agent would stop at the same limit it is supposed to outlast.

Operating law: `~/.claude/CLAUDE.md` § Vstack law + `~/vstack/docs/architecture.md`
§ "Usage pacer". Model governance it respects: [`models.md`](models.md).

## Why it exists

One Claude **subscription** feeds the whole fleet — orchestrator, workers, reviewers, and the
meta-agents — sharing the subscription's rolling **5-hour and 7-day** windows. The orchestrator must pace deliberately
instead of discovering a limit mid-wave. The most expensive moments are **T2 multi-round adversarial
reviews** (≥2 heavy-tier rounds on two models) — those are what the pacer schedules with the most
care.

## What it watches

- Consumption against the rolling 5h / 7d subscription windows, and a model's own weekly limit (Fable, Opus
  or Sonnet) once a session has hit it. Claude Code gives no advance reading for those.
- **Telemetry source:** `python3 ~/skills/bin/usage-wakeup.py status` prints the percentage used and
  the reset time of both windows, as Claude Code itself reports them, then any model at its own limit,
  whether low-priority work may run, and which sessions are parked. If it says "no current
  reading", no session has refreshed it in this window yet. There is no API-billing meter because
  Vstack never touches the separately-billed API.

## Levers (in order of preference)

1. **Shrink parallelism as a window fills.** Reduce the number of concurrent worker agents in a
   wave; a near-full window runs one lane at a time, not a fan-out.
2. **Defer low-priority tasks.** Push non-urgent work later in the window; keep capacity for
   in-flight epics and anything the operator is waiting on.
3. **Schedule heavy phases away from interactive hours.** Queue T2 multi-round reviews and large
   decompositions for when the operator isn't live and the window has headroom.
4. **Queue, never drop.** Work that can't run now waits; it is not silently discarded, and the
   orchestrator reports what's queued and why in its TLDR.
5. **Budget the per-worktree cost into fleet size.** Each isolated worktree runs its own
   `npm install` (stale main-tree `node_modules` has broken a lane before) — count that setup cost
   when sizing a wave.

## The hard rule

**NEVER "solve" a limit by falling back to separately-billed API.** That path is forbidden outright
(no `ANTHROPIC_API_KEY` anywhere in Vstack). When a window is exhausted the fleet **queues and
waits** — pace to the subscription's rolling limits, never overflow to pay-per-token. If the operator
needs something now and the window is dry, the orchestrator says so and queues it, rather than
reaching for the API.

## When L0 applies it

- **Before launching a fleet wave** — size the wave to the remaining window.
- **Before scheduling T2 review rounds** — the costliest phase; place it where the window allows.
- **When reporting** (`standup` / `/sync`) — surface what's queued, deferred, or scheduled-off-hours
  so the operator sees the pacing, not just the backlog.

## No paid usage

Usage credits ("extra usage") are forbidden, like the separately-billed API. Keep them **switched off** in the
account's usage settings: that switch is the only certain block, because Claude Code does not tell a script
that credits are being spent. As a second line, once a window reads 100% the script lets no session start
agents, restarts nothing, and tells each session to park. If Fable would need credits, it is unavailable.

## The routine

**Who gives way.** Every session is `normal` unless told otherwise:
`usage-wakeup.py priority high|normal|low [session id]`.

| | Usage ahead | Close to a limit (5h 85%, 7d 95%) | Limit hit |
|---|---|---|---|
| high, normal | works on | told once per window to make work safe to interrupt | parked, woken after the reset; restarts take high first |
| low | may start no agents; told to park | same | parked until there is room again |

"Ahead" means the 5-hour window is 70% used, or the week's usage is more than 10 points ahead of the calendar.
Low-priority work therefore uses what the rest leaves over, and nothing goes unused at the end of the week.

**Which limit was hit:**

- **5-hour or weekly:** the session waits for that reset, up to 8 days.
- **One model's own limit:** no waiting. The session continues as a copy with a new ID and the same history, on `opus`, or on `sonnet` if Opus is limited too. The original stays in the list, finished.
  If both are, it waits. New work avoids that model until `status` stops listing it.

**How a session is woken.** While its process lives, a sleeping hook wakes it 90 to 150 seconds after the
reset. Claude Code retires idle processes after about an hour; from then on the timer restarts the session
(same ID, same history), at most two every two minutes. The queue is on disk, so parked sessions survive a
reboot once you have logged in again.

**A session can park itself**, for example an orchestrator with nothing useful to do before Fable returns. Run
as a background command, then end the turn:

```bash
python3 ~/skills/bin/usage-wakeup.py park [--until room|5h|7d|fable|opus|sonnet] "<next step>"
```

`room`, the default, means until a session of this priority may work: for `low`, until usage is no longer ahead;
for the others, until no window is fully used.

An agent that sees a warning does not schedule its own wake-up as well; that would resume it twice.

**What it does not do:**

- Terminal sessions are left to Claude Code's own `autoContinueAtUsageLimit` (on by default).
- It never touches a live process, since you may be attached to it. So a session stopped by a model limit
  restarts only once Claude Code retires it, usually within an hour. A pinned one stays as it is.
- A session you stopped or removed stays that way. Exception: from 48 hours after a shutdown, Claude Code
  marks parked sessions "stopped" itself, so those are restarted; use `unpark <id>` to prevent it.
- Sessions that were working, not parked, when the Mac shut down are not restarted.
- If the Mac is asleep, everything waits until it wakes. Turn off sleep for unattended days.
- It wakes a session at most three times for one reset time (restarts 5, then 30 minutes apart), then gives
  up with a Mac notification. A login or network error counts as a failed try.
- It does not answer questions or permission prompts. A session waiting for you keeps waiting.

Log: `~/.claude/vstack-usage/pacer.log`. Settings are listed at the top of the script. Undo everything with
`usage-wakeup.py uninstall`.
