# Usage pacer — the L0 orchestrator's fleet-pacing function

**Not an agent.** The pacer is a *function of the L0 orchestrator* (the CCPM spine), not a separate
worker. There is no `pacer` agent file and no daemon — the orchestrator runs this logic itself each
time it is about to spend tokens (launch a fleet wave, schedule review rounds, decide parallelism).

Operating law: `~/.claude/CLAUDE.md` § Vstack law + `~/vstack/docs/architecture.md`
§ "Usage pacer". Model governance it respects: [`models.md`](models.md).

## Why it exists

One Claude **subscription** feeds the whole fleet — orchestrator, workers, reviewers, and the
meta-agents — sharing the subscription's rolling **5-hour and 7-day** windows. The pacer is not a
background daemon: watches/loops are session-bound. So the orchestrator must pace deliberately
instead of discovering a limit mid-wave. The most expensive moments are **T2 multi-round adversarial
reviews** (≥2 heavy-tier rounds on two models) — those are what the pacer schedules with the most
care.

## What it watches

- Consumption against the rolling 5h / 7d subscription windows.
- **Telemetry source:** `python3 ~/skills/bin/usage-wakeup.py status` prints the percentage used and
  the reset time of both windows, as Claude Code itself reports them. If it says "no current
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

## When the limit is hit anyway: the wake-up

`skills/bin/usage-wakeup.py` carries background sessions across the limit without the operator.
It is wired by hooks, so it does not depend on an agent remembering to do it:

1. **Watch.** A statusline tap records usage and reset times on every refresh, from any session.
2. **Approach (85% of the 5-hour window).** Each session is told once per window, after its next
   tool call or prompt: make the work safe to interrupt, start no new wave.
3. **Hit.** The limit ends the turn. A hook process sleeps until the reset plus 90 to 150 seconds,
   which costs no tokens, then wakes **the same session** with an instruction to continue. Claude
   Code retires idle background processes after about an hour, so a detached helper waits as well
   and restarts the session (same ID, same saved options) once its process is gone. The helper
   never touches a live process, since you may be attached to it.

An agent that sees the warning does not schedule its own wake-up as well; that would resume twice.

What it does not do:

- **Terminal sessions** are left to Claude Code's own `autoContinueAtUsageLimit` (on by default).
- **A reset more than 24 hours away** (usually a weekly limit) is not waited for. To
  change that, set `VSTACK_USAGE_MAX_WAIT_HOURS` under `env` in `~/.claude/settings.json`, then
  re-run `install`.
- **A session restarted without its hook** (for example by an auto-update) continues only once
  Claude Code retires it. If it is pinned, or stays alive for 24 hours past the reset, it is not
  woken.
- **A session you stopped or removed** stays that way, and nothing is woken after a Mac restart.
  If the Mac is asleep at the reset, the session continues once the Mac wakes.
- It wakes a session at most three times for one reset time, and never if someone has already
  resumed it.
- It grants nothing: permissions, merge rules and questions to the operator stay as they were.
