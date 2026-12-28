---
name: plan-code
description: "Plan a whole build before any code: a map of units in dependency order, then plans for one wave at a time."
argument-hint: "[all | <stream>] (default: next ready wave)"
disable-model-invocation: true
---

# Plan the whole build

Write no product code.

1. **Read** the design documents, existing plans, `master-state.md` and the current code. Real code
   beats documents; list contradictions.
2. **Write the map** to `docs/plan/README.md`: units small enough for one PR each, what each depends
   on, the files or tables it owns, its merge tier, and waves of units that can run in parallel. No
   two units in a wave own the same file or a migration that depends on the other. Mark status.
3. **Stop for approval of the map.** Name the assumptions that would change it most.
4. **Plan one wave:** a parallel subagent per ready unit writes `docs/plan/<unit>.md` in the `/plan`
   format. Use `/autoplan` for money, auth or data-model units. Check that the plans agree on shared
   names, types and tables.
5. **Report** the wave and what is ready to build. Run again for the next wave, updating the map with
   what the last one taught.
